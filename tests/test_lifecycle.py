"""Stock lifecycle: NULL until entered, automatic publishing, manual states, history and restoration."""
import io
import threading

from openpyxl import load_workbook

from app.services import orders
from conftest import ADDRESS, Shopper, buy, make_user, pid, stock

ROW = "SELECT * FROM products WHERE id=$1"


def public(db, p):
    return bool(db.val("SELECT 1 FROM shop_products WHERE id=$1", p))


def bulk(admin, action, p):
    return admin.post("/en/admin/bulk", {"action": action, "ids": [p], "confirm": "1"})


def product_form(db, p):
    row = db.one(ROW, p)
    names = {r["lang"]: r["name"] for r in db.all("SELECT lang, name FROM product_translations WHERE product_id=$1", p)}
    return {"sku": row["sku"], "name_ar": names["ar"], "name_en": names["en"], "price": str(row["price"]),
            "category_id": row["category_id"], "manufacturer": row["manufacturer"], "condition": row["condition"],
            "authenticity": row["authenticity"], "product_type": row["product_type"], "availability": "available"}


def new_product(admin, db, sku="NEW-1", **extra):
    form = {"sku": sku, "name_ar": "قطعة جديدة", "name_en": "New part", "price": "100", "manufacturer": "Maker",
            "category_id": db.val("SELECT min(id) FROM categories"), "condition": "unverified",
            "authenticity": "unverified", "product_type": "part", "is_active": "on", "auto_publish": "on", **extra}
    assert admin.post("/en/admin/products/new", form).status_code == 302
    return db.val("SELECT id FROM products WHERE sku=$1", sku)


def test_new_product_has_null_stock_and_is_hidden(admin, db, shop):
    p = new_product(admin, db)
    assert stock(db, p) is None and not public(db, p)
    slug = db.val("SELECT slug FROM products WHERE id=$1", p)
    assert shop.get(f"/en/product/{slug}").status_code == 404
    shop.post("/en/cart/add", {"product_id": p, "qty": 1})
    shop.post("/en/checkout", ADDRESS)
    assert db.val("SELECT count(*) FROM orders") == 0
    orders.set_stock(db, p, 2, "count")
    assert public(db, p) and shop.get(f"/en/product/{slug}").status_code == 200


def test_zero_hides_and_restock_republishes(db):
    p = pid(db)
    orders.set_stock(db, p, 0, "count")
    assert not public(db, p)
    orders.set_stock(db, p, 3, "count")
    assert public(db, p)


def test_manual_hide_and_discontinued_survive_restocking(admin, db):
    p = pid(db)
    for action, restore in (("hide", "show"), ("discontinued", "available")):
        bulk(admin, action, p)
        orders.set_stock(db, p, 0, "count")
        orders.set_stock(db, p, 9, "count")
        assert not public(db, p), action
        bulk(admin, restore, p)
        assert public(db, p)


def test_without_automatic_publishing_restock_waits_for_the_owner(admin, db):
    p = pid(db)
    bulk(admin, "auto_off", p)
    assert public(db, p)  # switching the setting alone changes nothing
    orders.set_stock(db, p, 2, "count")
    assert public(db, p)  # an ordinary recount does not hide it
    orders.set_stock(db, p, 0, "count")
    orders.set_stock(db, p, 5, "count")
    assert not public(db, p)
    bulk(admin, "show", p)
    assert public(db, p)


def test_archive_and_restore(admin, db):
    p = pid(db)
    history = db.val("SELECT count(*) FROM inventory_movements WHERE product_id=$1", p)
    bulk(admin, "archive", p)
    orders.set_stock(db, p, 7, "count")
    assert not public(db, p)
    sku = db.val("SELECT sku FROM products WHERE id=$1", p)
    assert sku not in admin.get("/en/admin/inventory").get_data(as_text=True).split("<tbody>")[1].split("</tbody>")[0]
    assert sku in admin.get("/en/admin/inventory?stock=archived").get_data(as_text=True)
    bulk(admin, "restore", p)
    row = db.one(ROW, p)
    assert row["archived_at"] is None and not row["is_active"] and not public(db, p)
    assert db.val("SELECT count(*) FROM inventory_movements WHERE product_id=$1", p) > history


def test_old_form_does_not_republish_a_held_product(admin, db):
    p = pid(db)
    form = {**product_form(db, p), "is_active": "on", "is_active_was": "1"}
    bulk(admin, "hide", p)  # hidden after the form was opened
    admin.post(f"/en/admin/products/{p}", form)
    assert not db.one(ROW, p)["is_active"]
    admin.post(f"/en/admin/products/{p}", {**form, "is_active_was": ""})  # ticking the box on a fresh form works
    assert db.one(ROW, p)["is_active"]


def test_movements_are_linked_to_orders_and_restored_once(admin, shop, db):
    p, before = pid(db), stock(db, pid(db))
    buy(shop, db)
    order = db.one("SELECT * FROM orders")
    admin.post(f"/en/admin/orders/{order['id']}", {"action": "paid", "reference": "R1"})
    admin.post(f"/en/admin/orders/{order['id']}", {"action": "refunded", "reference": "R2"})
    assert stock(db, p) == before - 2  # a refund alone moves no stock
    for _ in range(2):
        admin.post(f"/en/admin/orders/{order['id']}", {"action": "status", "status": "cancelled"})
    assert stock(db, p) == before
    rows = db.all("SELECT delta, quantity_after FROM inventory_movements WHERE order_id=$1 ORDER BY id", order["id"])
    assert [(r["delta"], r["quantity_after"]) for r in rows] == [(-2, before - 2), (2, before)]
    sku = db.val("SELECT sku FROM products WHERE id=$1", p)
    page = admin.get(f"/en/admin/movements?q={sku}").get_data(as_text=True)
    assert order["number"] in page
    detail = admin.get(f"/en/admin/orders/{order['id']}").get_data(as_text=True)
    assert "wa.me/201012345678" in detail and "tel:01012345678" in detail


def test_cancel_after_stock_was_cleared_keeps_it_unknown(admin, shop, db):
    p = pid(db)
    buy(shop, db)
    orders.set_stock(db, p, None, "marked not entered")
    orders.change_status(db, db.val("SELECT id FROM orders"), "cancelled")
    assert stock(db, p) is None and not public(db, p)


def test_two_shoppers_cannot_buy_the_same_last_unit(app, db):
    p = pid(db)
    for attempt in range(5):
        orders.set_stock(db, p, 1, "count")
        gate, results = threading.Barrier(2), []
        customer = {k: v for k, v in ADDRESS.items() if k != "method"}

        def place():
            gate.wait()
            try:
                orders.place_order(db, {str(p): 1}, dict(customer), "cod")
                results.append("ok")
            except orders.OrderError:
                results.append("refused")

        threads = [threading.Thread(target=place) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(20)
        assert sorted(results) == ["ok", "refused"], (attempt, results)
        assert stock(db, p) == 0


def test_manufacturer_rename(admin, db):
    p = pid(db)
    old = db.val("SELECT manufacturer FROM products WHERE id=$1", p).strip()
    count = db.val("SELECT count(*) FROM products WHERE btrim(manufacturer)=$1", old)
    assert admin.get("/en/admin/manufacturers").status_code == 200
    admin.post("/en/admin/manufacturers", {"old": old, "new": "Renamed Maker"})
    assert db.val("SELECT count(*) FROM products WHERE manufacturer='Renamed Maker'") == count


def test_excel_export_keeps_unentered_stock_blank_and_blocks_formulas(admin, db):
    p = new_product(admin, db, name_en="=1+1", manufacturer="@evil")
    r = admin.get("/en/admin/inventory/export.xlsx")
    sheet = load_workbook(io.BytesIO(r.data)).active
    header = [c.value for c in sheet[1]]
    row = next(dict(zip(header, [c.value for c in cells])) for cells in sheet.iter_rows(min_row=2) if cells[0].value == "NEW-1")
    assert row["quantity"] is None and row["name_en"] == "'=1+1" and row["manufacturer"] == "'@evil"


def test_csv_import_blank_stock_stays_null(admin, db):
    header = "product_id,name_en,name_ar,category,brand,oem_number,manufacturer,condition,price,stock,description_en,description_ar"
    category = db.val("SELECT slug FROM categories ORDER BY id LIMIT 1")
    data = f"{header}\nCSV-1,Part,قطعة,{category},,,Maker,,50,,,\n".encode()
    admin.post("/en/admin/import", {"file": (io.BytesIO(data), "a.csv")}, content_type="multipart/form-data")
    row = db.one("SELECT p.*, i.quantity FROM products p JOIN inventory i ON i.product_id=p.id WHERE sku='CSV-1'")
    assert row["quantity"] is None and row["condition"] == row["authenticity"] == "unverified"


def test_part_request_keeps_notes_and_stays_private(app, shop, admin, db):
    r = shop.post("/en/request", {"kind": "part", "part_needed": "bumper", "phone": "01012345678", "vin": "KMHDU46D08U123456",
                                  "notes": "call after 6"})
    assert r.status_code == 200
    row = db.one("SELECT * FROM vin_requests")
    assert row["notes"] == "call after 6"
    assert "call after 6" in admin.get(f"/en/admin/requests/{row['id']}").get_data(as_text=True)
    make_user(db, "c@test.local")
    customer = Shopper(app)
    customer.login("c@test.local")
    for who in (customer, Shopper(app)):
        response = who.get(f"/en/admin/requests/{row['id']}")
        assert response.status_code in (302, 403) and "KMHDU46D08U123456" not in response.get_data(as_text=True)


def test_dashboard_pages_and_featured_products(admin, shop, db):
    buy(shop, db)
    page = admin.get("/en/admin/").get_data(as_text=True)
    for text in ("Best sellers", "Pending orders", "Completed orders", "Out-of-stock products", "Stock history"):
        assert text in page, text
    assert "Featured products" in shop.get("/en/").get_data(as_text=True)
    assert shop.get("/en/info/payment").status_code == 200
    assert shop.get("/ar/info/payment").status_code == 200
