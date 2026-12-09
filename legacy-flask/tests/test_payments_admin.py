import io

import pytest

from app.services import importer
from app.services.payments import Paymob
from conftest import PASSWORD, Shopper, buy, make_user, pid, stock

CFG = {"PAYMOB_SECRET_KEY": "sk", "PAYMOB_PUBLIC_KEY": "pk", "PAYMOB_HMAC_SECRET": "hm", "PAYMOB_INTEGRATION_IDS": "123"}


@pytest.fixture
def paymob(app, db, monkeypatch):
    app.config.update(CFG)
    db.execute("UPDATE payment_methods SET enabled=true WHERE code='paymob_card'")
    db.execute("UPDATE governorates SET shipping_fee=50 WHERE code='CAI'")
    monkeypatch.setattr(Paymob, "create_checkout", lambda self, order, *a: ("https://accept.paymob.com/unifiedcheckout/?x=1", str(order["id"] + 5000)))
    return Paymob(CFG)


def transaction(order, **changes):
    obj = {"id": 99, "amount_cents": int(order["total"] * 100), "currency": "EGP", "success": True, "pending": False,
           "error_occured": False, "is_refunded": False, "is_voided": False, "is_auth": False,
           "order": {"id": order["id"] + 5000, "merchant_order_id": order["number"]},
           "source_data": {"pan": "2346", "type": "card", "sub_type": "MasterCard"}}
    obj.update(changes)
    return obj


def send(app, provider, obj, signature=None):
    return app.test_client().post("/payments/paymob/webhook?hmac=" + (signature or provider.signature(obj)),
                                  json={"type": "TRANSACTION", "obj": obj})


def test_only_a_verified_callback_marks_paid(app, shop, db, paymob):
    r = buy(shop, db, method="paymob_card")
    assert r.headers["Location"].startswith("https://accept.paymob.com/")
    order = db.one("SELECT * FROM orders")
    assert (order["status"], order["payment_status"]) == ("awaiting_payment", "unpaid")
    # browser return changes nothing
    shop.get(f"/en/order/{order['number']}?returned=1&success=true")
    assert db.val("SELECT payment_status FROM orders") == "unpaid"
    assert send(app, paymob, transaction(order), "0" * 128).status_code == 403
    assert send(app, paymob, transaction(order, amount_cents=100)).json == {"result": "mismatch"}
    assert send(app, paymob, transaction(order, id=100, currency="USD")).json == {"result": "mismatch"}
    assert db.val("SELECT payment_status FROM orders") == "unpaid"
    assert send(app, paymob, transaction(order, id=101)).json == {"result": "paid"}
    send(app, paymob, transaction(order, id=101))  # replay is harmless
    row = db.one("SELECT status, payment_status FROM orders")
    assert (row["status"], row["payment_status"]) == ("confirmed", "paid")
    assert db.val("SELECT count(*) FROM payments WHERE status='paid'") == 1


def test_signed_callback_cannot_be_redirected_to_another_order(app, db, paymob):
    first, second = Shopper(app), Shopper(app)
    buy(first, db, method="paymob_card")
    buy(second, db, method="paymob_card")
    a, b = db.all("SELECT * FROM orders ORDER BY id")
    genuine = transaction(a)
    signature = paymob.signature(genuine)
    send(app, paymob, genuine)
    genuine["order"]["merchant_order_id"] = b["number"]  # unsigned field, signature still valid
    send(app, paymob, genuine, signature)
    assert db.val("SELECT payment_status FROM orders WHERE id=$1", b["id"]) == "unpaid"
    assert db.val("SELECT payment_status FROM orders WHERE id=$1", a["id"]) == "paid"


def test_webhook_rejects_everything_when_unconfigured(app):
    assert app.test_client().post("/payments/paymob/webhook?hmac=x", json={"type": "TRANSACTION", "obj": {}}).status_code == 403


def test_card_payment_hidden_without_credentials_or_fee(app, shop, db):
    db.execute("UPDATE payment_methods SET enabled=true WHERE code='paymob_card'")
    shop.post("/en/cart/add", {"product_id": pid(db), "qty": 1})
    assert 'value="paymob_card"' not in shop.get("/en/checkout").get_data(as_text=True)


ADMIN_PAGES = ["", "products", "products/new", "import", "import/template.csv", "inventory", "orders", "orders.csv", "customers",
               "wholesale", "requests", "quotations", "settings"] + [
    f"r/{n}" for n in ("categories", "brands", "models", "generations", "variants", "oem", "coupons", "reviews", "shipping",
                       "payments", "currencies", "content", "homepage", "translations", "seo", "roles")]


def test_admin_pages_open_for_owner_in_both_languages(admin, db):
    for lang in ("ar", "en"):
        for path in ADMIN_PAGES:
            assert admin.get(f"/{lang}/admin/{path}").status_code == 200, (lang, path)
    for name, table in (("categories", "categories"), ("variants", "vehicles"), ("oem", "oem_numbers"), ("shipping", "governorates"),
                        ("roles", "roles"), ("content", "pages")):
        assert admin.get(f"/en/admin/r/{name}/{db.val(f'SELECT min(id) FROM {table}')}").status_code == 200, name
    assert admin.get(f"/en/admin/products/{pid(db)}").status_code == 200


def test_admin_is_protected(app, db):
    anonymous = Shopper(app)
    assert anonymous.get("/en/admin/").status_code == 302
    make_user(db, "c@test.local")
    customer = Shopper(app)
    customer.login("c@test.local")
    for path in ADMIN_PAGES:
        assert customer.get(f"/en/admin/{path}").status_code == 403, path
    assert customer.post("/en/admin/settings", {"whatsapp_number": "201000000000"}).status_code == 403


def test_roles_limit_staff_and_block_escalation(app, db):
    staff = make_user(db, "s@test.local", "Sales")
    s = Shopper(app)
    s.login("s@test.local")
    assert s.get("/en/admin/orders").status_code == 200
    for path in ("products", "settings", "r/roles", "r/payments"):
        assert s.get(f"/en/admin/{path}").status_code == 403, path
    other = make_user(db, "o@test.local", "Owner")
    assert s.get(f"/en/admin/customers/{other}").status_code == 403
    customer = make_user(db, "c@test.local")
    s.post(f"/en/admin/customers/{customer}", {"action": "account", "role_id": db.val("SELECT id FROM roles WHERE name='Owner'"), "is_active": "on"})
    assert db.val("SELECT role_id FROM users WHERE id=$1", customer) is None
    assert staff


def test_admin_crud_and_audit(admin, db):
    admin.post("/en/admin/r/categories/new", {"slug": "Glass Parts", "name_ar": "زجاج", "name_en": "Glass", "sort": "", "is_active": "on"})
    cid = db.val("SELECT id FROM categories WHERE slug='glass-parts'")
    assert cid
    admin.post(f"/en/admin/r/categories/{cid}", {"delete": "1"})
    assert not db.val("SELECT 1 FROM categories WHERE id=$1", cid)
    used = db.val("SELECT category_id FROM products WHERE id=$1", pid(db))
    r = admin.post(f"/en/admin/r/categories/{used}", {"delete": "1"})
    assert "cannot be deleted" in r.get_data(as_text=True)
    assert db.val("SELECT count(*) FROM audit_logs") >= 2
    admin.post("/en/admin/r/translations/new", {"key": "catalog", "ar": "", "en": "Parts shop"})
    assert "Parts shop" in admin.get("/en/").get_data(as_text=True)


def test_product_create_images_fitment_inventory_delete(admin, db):
    from PIL import Image
    form = {"sku": "T-1", "name_ar": "قطعة", "name_en": "Test part", "category_id": db.val("SELECT min(id) FROM categories"),
            "manufacturer": "Maker", "condition": "new", "authenticity": "aftermarket", "product_type": "part", "price": "100",
            "oem_number": "AB-12345", "is_active": "on"}
    r = admin.post("/en/admin/products/new", form)
    product = db.val("SELECT id FROM products WHERE sku='T-1'")
    assert r.status_code == 302 and product
    assert db.val("SELECT normalized FROM oem_numbers WHERE product_id=$1", product) == "AB12345"
    admin.post(f"/en/admin/products/{product}", {**form, "price": "120"})
    assert db.val("SELECT price FROM products WHERE id=$1", product) == 120
    out = io.BytesIO()
    Image.new("RGB", (30, 30)).save(out, "JPEG")
    out.seek(0)
    admin.post(f"/en/admin/products/{product}/images", {"images": [(out, "a.jpg"), (io.BytesIO(b"nope"), "b.jpg")]},
               content_type="multipart/form-data")
    url = db.val("SELECT url FROM product_images WHERE product_id=$1", product)
    assert admin.get(url).status_code == 200 and db.val("SELECT count(*) FROM product_images WHERE product_id=$1", product) == 1
    vehicle = db.val("SELECT min(id) FROM vehicles")
    admin.post(f"/en/admin/products/{product}/add-fitment", {"vehicle_id": vehicle, "verified": "on"})
    assert not db.val("SELECT 1 FROM product_compatibility WHERE product_id=$1", product)  # needs a source
    admin.post(f"/en/admin/products/{product}/add-fitment", {"vehicle_id": vehicle, "verified": "on", "source": "supplier doc"})
    assert db.val("SELECT verified FROM product_compatibility WHERE product_id=$1", product)
    admin.post("/en/admin/inventory", {"product_id": product, "delta": "7", "reason": "delivery"})
    assert stock(db, product) is None  # never entered: a delta has nothing to add to
    admin.post("/en/admin/stock-entry", {f"count_{product}": "0"})
    admin.post("/en/admin/inventory", {"product_id": product, "delta": "7", "reason": "delivery"})
    assert stock(db, product) == 7
    admin.post("/en/admin/inventory", {"product_id": product, "delta": "-100"})
    assert stock(db, product) == 7
    archived = lambda: db.val("SELECT archived_at IS NOT NULL FROM products WHERE id=$1", product)
    admin.post(f"/en/admin/products/{product}/archive")
    assert not archived()  # needs confirmation
    admin.post(f"/en/admin/products/{product}/archive", {"confirm": "on"})
    assert archived() and db.val("SELECT count(*) FROM inventory_movements WHERE product_id=$1", product) > 0


def test_order_lifecycle_cancel_restores_stock_once_and_export(admin, shop, db):
    before = stock(db, pid(db))
    buy(shop, db, full_name="=HYPERLINK(1)")
    order = db.one("SELECT * FROM orders")
    url = f"/en/admin/orders/{order['id']}"
    admin.post(url, {"action": "status", "status": "delivered"})  # illegal jump
    assert db.val("SELECT status FROM orders") == "pending"
    admin.post(url, {"action": "fee", "fee": "60"})
    assert db.val("SELECT total FROM orders") == 420
    admin.post(url, {"action": "paid"})  # no reference
    assert db.val("SELECT payment_status FROM orders") == "unpaid"
    admin.post(url, {"action": "paid", "reference": "receipt 12"})
    assert db.val("SELECT payment_status FROM orders") == "paid"
    admin.post(url, {"action": "shipment", "carrier": "Courier", "tracking_number": "TRK1", "tracking_url": "javascript:alert(1)"})
    assert db.val("SELECT tracking_url FROM shipments") is None
    admin.post(url, {"action": "status", "status": "cancelled"})
    admin.post(url, {"action": "status", "status": "cancelled"})
    assert stock(db, pid(db)) == before
    csv = admin.get("/en/admin/orders.csv?q=" + order["number"]).get_data(as_text=True)
    assert order["number"] in csv and "'=HYPERLINK(1)" in csv


def test_settings_validate_whatsapp(admin, db):
    admin.post("/en/admin/settings", {"whatsapp_number": "abc"})
    assert db.val("SELECT value FROM settings WHERE key='whatsapp_number'") == ""
    admin.post("/en/admin/settings", {"whatsapp_number": "+20 100 000 0000", "store_name_en": "X"})
    assert db.val("SELECT value FROM settings WHERE key='whatsapp_number'") == "201000000000"


def test_csv_import(admin, db):
    template = importer.template_csv().encode()
    result = importer.import_products(db, template)
    assert (result["created"], result["errors"]) == (1, [])
    assert importer.import_products(db, template)["updated"] == 1
    rows = template.decode("utf-8-sig").splitlines()
    mixed = "\n".join([rows[0], rows[1].replace("TEMPLATE-001", "NEW-1"),
                       rows[1].replace("TEMPLATE-001", "NEW-2").replace(",100,", ",-5,")])
    count = db.val("SELECT count(*) FROM products")
    result = importer.import_products(db, mixed.encode())
    assert result["errors"] and result["created"] == 0
    assert db.val("SELECT count(*) FROM products") == count  # all or nothing
    r = admin.post("/en/admin/import", {"file": (io.BytesIO(b"nonsense\n1"), "x.csv")}, content_type="multipart/form-data")
    assert "Missing columns" in r.get_data(as_text=True)
