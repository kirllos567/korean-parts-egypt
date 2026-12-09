"""The real stock list: import fidelity, price gate, search and admin tools."""
import csv
import io
import json
import re
from decimal import Decimal

import openpyxl
import pytest
from PIL import Image

from conftest import ADDRESS, ROOT, Shopper, make_user
from app.services import inventory

WORKBOOK = ROOT / "data" / "لستة 28-11-26 -.xlsx"
HEADERS = ["الكود", "النوعية", "الصنف", "سعر البيع"]


def sheet_rows():
    ws = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)["ورقة1"]
    return [r for r in list(ws.iter_rows(values_only=True))[1:] if any(v is not None for v in r)]


def xlsx(rows, headers=HEADERS):
    wb = openpyxl.Workbook()
    wb.active.append(headers)
    for row in rows:
        wb.active.append(row)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def run(db, data, overwrite=False):
    import_id = inventory.preview(db, data, "stock.xlsx", None, overwrite)
    return inventory.commit(db, import_id, None)


@pytest.fixture
def stocked(app, db):
    """Only the real inventory, prices not yet published: the state after first setup."""
    db.execute("DELETE FROM products")
    db.execute("UPDATE settings SET value='' WHERE key='prices_published'")
    run(db, WORKBOOK.read_bytes())
    return db


def stock_all(db, quantity=3):
    db.execute("UPDATE inventory SET quantity=$1", quantity)


def product(db, code):
    return db.one("""SELECT p.*, a.name name_ar, e.name name_en FROM products p
        JOIN product_translations a ON a.product_id=p.id AND a.lang='ar'
        LEFT JOIN product_translations e ON e.product_id=p.id AND e.lang='en' WHERE p.sku=$1""", str(code))


def publish(db):
    db.execute("UPDATE settings SET value='1' WHERE key='prices_published'")


def test_every_row_is_imported_exactly(stocked):
    rows = sheet_rows()
    assert len(rows) == 211
    assert stocked.val("SELECT count(*) FROM products") == 210
    assert stocked.val("SELECT count(DISTINCT sku) FROM products") == 210
    for code, manufacturer, name, price in rows:
        p = product(stocked, code)
        assert p, code
        assert (p["manufacturer"], p["name_ar"], p["price"]) == (manufacturer, name, Decimal(price)), code
        assert p["name_en"] and re.search("[A-Za-z]", p["name_en"]), code
        assert (p["condition"], p["authenticity"], p["brand_id"], p["is_sample"]) == ("unverified", "unverified", None, False)
    assert stocked.val("SELECT count(*) FROM inventory WHERE quantity IS NOT NULL") == 0
    assert stocked.val("SELECT count(*) FROM oem_numbers") == 0
    assert stocked.val("SELECT count(*) FROM product_compatibility") == 0
    assert stocked.val("SELECT count(*) FROM product_images") == 0
    assert stocked.val("SELECT count(*) FROM product_sources") == 210
    skipped = stocked.all("SELECT * FROM import_rows WHERE action IN ('skip','error')")
    assert [(r["row_no"], r["code"], r["action"]) for r in skipped] == [(135, "4300402", "skip")]


def test_reimport_changes_nothing_and_keeps_hand_edits(stocked):
    p = product(stocked, 4300402)
    stocked.execute("UPDATE products SET price=999 WHERE id=$1", p["id"])
    again = run(stocked, WORKBOOK.read_bytes())
    assert (again["created"], again["updated"], again["skipped"], again["errors"]) == (0, 0, 1, 0)
    assert stocked.val("SELECT count(*) FROM products") == 210
    assert product(stocked, 4300402)["price"] == 999
    run(stocked, WORKBOOK.read_bytes(), overwrite=True)
    assert product(stocked, 4300402)["price"] == p["price"]


def test_new_file_updates_price_and_keeps_original(stocked):
    code, manufacturer, name, price = sheet_rows()[0]
    result = run(stocked, xlsx([[code, manufacturer, name, price + 5], [code, "OTHER BRAND", name, 10]]))
    assert (result["updated"], result["created"]) == (1, 1)
    assert stocked.val("SELECT price FROM products WHERE sku=$1", str(code)) == price + 5
    source = stocked.one("""SELECT s.* FROM product_sources s JOIN products p ON p.id=s.product_id WHERE p.sku=$1""", str(code))
    assert (source["original_price"], source["file_price"]) == (price, price + 5)
    # Same code from another maker stays a separate product.
    assert stocked.val("SELECT count(*) FROM product_sources WHERE code=$1", str(code)) == 2


def test_bad_rows_and_headers(stocked):
    with pytest.raises(inventory.FileError):
        inventory.preview(stocked, xlsx([[1, "A", "x", 5]], ["a", "b", "c", "d"]), "x.xlsx", None, False)
    with pytest.raises(inventory.FileError):
        inventory.preview(stocked, b"not a workbook", "x.xlsx", None, False)
    result = run(stocked, xlsx([[None, "A", "قطعة", 5], [9000001, "A", None, 5], [9000002, "A", "قطعة", "abc"],
                                [9000003, "A", "قطعة", -1], [9000004, "A", "قطعة", 12]]))
    assert (result["created"], result["errors"]) == (1, 4)
    assert stocked.val("SELECT count(*) FROM products") == 211


def pages_for(db, code):
    p = product(db, code)
    return [f"/{lang}{path}" for lang in ("ar", "en") for path in
            ("/", "/catalog", f"/product/{p['slug']}", f"/catalog?q={code}", f"/oem?number={code}")]


def test_prices_stay_private_until_confirmed(stocked, shop):
    stock_all(stocked)
    code = 4300402
    p = product(stocked, code)
    stocked.execute("UPDATE products SET price=7777 WHERE id=$1", p["id"])
    for url in pages_for(stocked, code) + ["/en/catalog?min_price=7000&sort=price_desc", f"/en/api/suggest?q={code}",
                                           f"/ar/api/suggest?q={code}"]:
        r = shop.get(url)
        body = r.get_data(as_text=True)
        assert r.status_code == 200, url
        assert "7777" not in body and "7,777" not in body, url
        assert '"offers"' not in body, url
    shop.post("/en/cart/add", {"product_id": p["id"], "qty": 1})
    assert "7,777" not in shop.get("/en/cart").get_data(as_text=True)
    shop.post("/en/checkout", ADDRESS)
    assert stocked.val("SELECT count(*) FROM orders") == 0
    publish(stocked)
    assert "7,777" in shop.get(f"/en/product/{p['slug']}").get_data(as_text=True)


def test_cart_maths_and_stock_deduction(stocked, shop):
    publish(stocked)
    stock_all(stocked, 10)
    a, b = product(stocked, sheet_rows()[0][0]), product(stocked, sheet_rows()[1][0])
    shop.post("/en/cart/add", {"product_id": a["id"], "qty": 2})
    shop.post("/en/cart/add", {"product_id": b["id"], "qty": 3})
    expected = a["price"] * 2 + b["price"] * 3
    assert f"{expected:,.0f}" in shop.get("/en/cart").get_data(as_text=True)
    assert shop.post("/en/checkout", ADDRESS).status_code == 302
    assert stocked.val("SELECT subtotal FROM orders") == expected
    assert [stocked.val("SELECT quantity FROM inventory WHERE product_id=$1", x["id"]) for x in (a, b)] == [8, 7]


def test_checkout_validation(stocked, shop):
    publish(stocked)
    stock_all(stocked)
    p = product(stocked, sheet_rows()[0][0])
    shop.post("/en/cart/add", {"product_id": p["id"], "qty": 1})
    for field, value in (("full_name", ""), ("phone", "12"), ("governorate_code", "ZZ"), ("address", "")):
        shop.post("/en/checkout", {**ADDRESS, field: value})
        assert stocked.val("SELECT count(*) FROM orders") == 0, field


def found(shop, query, lang="en"):
    body = shop.get(f"/{lang}/catalog", query_string={"q": query}).get_data(as_text=True)
    return set(re.findall(rf'href="/{lang}/product/([^"?#]+)"', body))


def test_search_code_names_manufacturer_and_spellings(stocked, shop):
    stock_all(stocked)
    code, manufacturer, name, _ = sheet_rows()[0]
    p = product(stocked, code)
    assert p["slug"] in found(shop, str(code))
    assert p["slug"] in found(shop, name.strip(), "ar")
    assert p["slug"] in found(shop, p["name_en"])
    assert found(shop, manufacturer.strip().lower())
    with_hamza = next(r for r in sheet_rows() if "أ" in r[2])
    assert product(stocked, with_hamza[0])["slug"] in found(shop, " ".join(with_hamza[2].replace("أ", "ا").split()), "ar")
    assert not found(shop, "zzzzqqqq")


def test_filters(stocked, admin):
    total = stocked.val("SELECT count(*) FROM products WHERE upper(btrim(regexp_replace(manufacturer,'\\s+',' ','g')))='AUTOX'")
    body = admin.get("/en/admin/products?manufacturer=AUTOX").get_data(as_text=True)
    assert total and f"{total} " in body
    assert "210 " in admin.get("/en/admin/products?stock=unverified").get_data(as_text=True)
    cheap = admin.get("/en/admin/products?sort=price_asc").get_data(as_text=True)
    assert f'>{stocked.val("SELECT sku FROM products ORDER BY price, sku LIMIT 1")}<' in cheap


def test_admin_pages_render_in_both_languages(stocked, admin):
    p = product(stocked, 4300402)
    for lang in ("ar", "en"):
        for path in ("/", "/products", "/inventory", "/import-inventory", "/imports", "/imports/1", "/imports/1?show=problems",
                     "/settings", f"/products/{p['id']}", "/products/new", "/import"):
            assert admin.get(f"/{lang}/admin{path}").status_code == 200, (lang, path)
    report = admin.get("/en/admin/imports/1/report.csv").get_data(as_text=True)
    assert report.count("\n") >= 212 and "4300402" in report
    export = list(csv.DictReader(io.StringIO(admin.get("/en/admin/inventory/export.csv").get_data(as_text=True).lstrip("﻿"))))
    assert len(export) == 210 and all(r["quantity"] == "" for r in export)


def upload(client, data, name="stock.xlsx"):
    return client.post("/en/admin/import-inventory", {"file": (io.BytesIO(data), name)}, content_type="multipart/form-data")


def test_preview_then_commit_or_cancel(stocked, admin):
    data = xlsx([[9100001, "NEW", "قطعة تجربة", 50]])
    r = upload(admin, data)
    assert r.status_code == 302 and stocked.val("SELECT count(*) FROM products") == 210  # preview writes nothing
    url = r.headers["Location"]
    assert "9100001" in admin.get(url).get_data(as_text=True)
    admin.post(url, {"decision": "cancel"})
    admin.post(url, {"decision": "commit"})
    assert stocked.val("SELECT count(*) FROM products") == 210
    url = upload(admin, data).headers["Location"]
    admin.post(url, {"decision": "commit"})
    admin.post(url, {"decision": "commit"})
    assert stocked.val("SELECT count(*) FROM products") == 211
    assert upload(admin, xlsx([[1, "a", "b", 2]], ["x", "y", "z", "w"])).status_code == 200
    assert upload(admin, b"junk", "a.exe").status_code == 200


def test_bulk_changes_need_confirmation(stocked, admin):
    ids = [r["id"] for r in stocked.all("SELECT id FROM products ORDER BY sku LIMIT 3")]
    prices = lambda: [stocked.val("SELECT price FROM products WHERE id=$1", i) for i in ids]
    before = prices()
    form = {"action": "price_percent", "value": "10", "scope": "selected", "ids": ids}
    page = admin.post("/en/admin/bulk", form)
    assert page.status_code == 200 and prices() == before
    admin.post("/en/admin/bulk", {**form, "confirm": "1"})
    assert prices() == [(x * Decimal("1.1")).quantize(Decimal("0.01")) for x in before]
    admin.post("/en/admin/bulk", {"action": "discount_percent", "value": "20", "ids": ids, "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM products WHERE sale_price IS NOT NULL") == 3
    admin.post("/en/admin/bulk", {"action": "stock_set", "value": "4", "ids": ids, "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM inventory WHERE verified AND quantity=4") == 3
    admin.post("/en/admin/bulk", {"action": "stock_unverified", "ids": ids, "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM inventory WHERE verified") == 0
    admin.post("/en/admin/bulk", {"action": "temporarily_out", "ids": ids, "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM products WHERE availability='temporarily_out'") == 3
    admin.post("/en/admin/bulk", {"action": "price_set", "value": "abc", "ids": ids, "confirm": "1"})
    admin.post("/en/admin/bulk?manufacturer=AUTOX", {"action": "hide", "scope": "filtered", "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM products WHERE NOT is_active") == stocked.val(
        "SELECT count(*) FROM products WHERE btrim(manufacturer)='AUTOX'")
    admin.post("/en/admin/bulk", {"action": "archive", "ids": ids, "confirm": "1"})
    assert stocked.val("SELECT count(*) FROM products") == 210
    assert stocked.val("SELECT count(*) FROM products WHERE archived_at IS NOT NULL") == 3


def test_bulk_over_a_thousand_products(stocked, admin):
    run(stocked, xlsx([[8000000 + i, "BULK", f"قطعة {i}", 10] for i in range(1500)]))
    ids = [r["id"] for r in stocked.all("SELECT id FROM products WHERE manufacturer='BULK'")]
    form = {"action": "price_set", "value": "15", "confirm": "1", "ids": ids}
    assert admin.post("/en/admin/bulk", form).status_code == 302
    assert stocked.val("SELECT count(*) FROM products WHERE manufacturer='BULK' AND price=15") == 1500


def test_low_stock_threshold(stocked, admin):
    p = product(stocked, 4300402)
    form = {"sku": p["sku"], "name_ar": p["name_ar"], "name_en": p["name_en"], "price": "340", "category_id": p["category_id"],
            "manufacturer": p["manufacturer"], "condition": "unverified", "authenticity": "unverified",
            "product_type": p["product_type"], "availability": "available", "quantity": "3", "low_stock_at": "5"}
    admin.post(f"/en/admin/products/{p['id']}", form)
    assert "4300402" in admin.get("/en/admin/products?stock=low").get_data(as_text=True)


def test_edit_keeps_original_arabic_and_unverified(stocked, admin):
    p = product(stocked, 3101012)
    assert "\n" in p["name_ar"]
    form = {"sku": p["sku"], "name_ar": " ".join(p["name_ar"].split()), "name_en": "Edited name", "price": "55",
            "category_id": p["category_id"], "manufacturer": p["manufacturer"].strip(), "condition": "unverified",
            "authenticity": "unverified", "product_type": p["product_type"], "availability": "available", "is_active": "on"}
    page = admin.get(f"/en/admin/products/{p['id']}").get_data(as_text=True)
    assert re.search(r'value="unverified" selected', page)
    assert admin.post(f"/en/admin/products/{p['id']}", form).status_code == 302
    after = product(stocked, 3101012)
    assert (after["name_ar"], after["manufacturer"]) == (p["name_ar"], p["manufacturer"])
    assert (after["name_en"], after["price"], after["authenticity"]) == ("Edited name", 55, "unverified")
    assert not stocked.val("SELECT verified FROM inventory WHERE product_id=$1", p["id"])
    admin.post(f"/en/admin/products/{p['id']}", {**form, "quantity": "6"})
    assert stocked.one("SELECT quantity, verified FROM inventory WHERE product_id=$1", p["id"]) == {"quantity": 6, "verified": True}
    assert stocked.val("SELECT original_price FROM product_sources WHERE product_id=$1", p["id"]) != 55


def jpeg(colour):
    out = io.BytesIO()
    Image.new("RGB", (40, 40), colour).save(out, "JPEG")
    out.seek(0)
    return out


def test_images_main_replace_remove(stocked, admin, tmp_path):
    stock_all(stocked)
    p = product(stocked, 4300402)
    base = f"/en/admin/products/{p['id']}"
    admin.post(base + "/images", {"images": [(jpeg("red"), "a.jpg"), (jpeg("blue"), "b.jpg")]}, content_type="multipart/form-data")
    images = lambda: stocked.all("SELECT * FROM product_images WHERE product_id=$1 ORDER BY sort, id", p["id"])
    first, second = images()
    admin.post(base + "/main-image", {"image_id": second["id"]})
    assert images()[0]["id"] == second["id"]
    admin.post(base + "/replace-image", {"image_id": second["id"], "image": (jpeg("green"), "c.jpg")},
               content_type="multipart/form-data")
    new_url = images()[0]["url"]
    assert new_url != second["url"] and admin.get(new_url).status_code == 200 and admin.get(second["url"]).status_code == 404
    assert new_url in admin.get(f"/en/product/{p['slug']}").get_data(as_text=True)
    admin.post(base + "/delete-image", {"image_id": first["id"]})
    assert len(images()) == 1 and admin.get(first["url"]).status_code == 404


def test_publication_and_permissions(stocked, admin, app):
    admin.post("/en/admin/publication", {"action": "publish"})
    assert stocked.val("SELECT value FROM settings WHERE key='prices_published'") == ""
    admin.post("/en/admin/publication", {"action": "publish", "confirm_currency": "on"})
    assert stocked.val("SELECT value FROM settings WHERE key='prices_published'") == "1"
    admin.post("/en/admin/publication", {"action": "unpublish"})
    assert stocked.val("SELECT value FROM settings WHERE key='prices_published'") == ""
    make_user(stocked, "customer@test.local")
    customer = Shopper(app)
    customer.login("customer@test.local")
    anonymous = Shopper(app)
    for who in (customer, anonymous):
        for path in ("/products", "/inventory", "/import-inventory", "/imports", "/imports/1/report.csv", "/inventory/export.csv"):
            assert who.get("/en/admin" + path).status_code in (302, 403, 404), path
        for path, data in (("/bulk", {"action": "archive", "scope": "filtered", "confirm": "1"}),
                           ("/publication", {"action": "publish", "confirm_currency": "on"})):
            assert who.post("/en/admin" + path, data).status_code in (302, 403, 404), path
    assert stocked.val("SELECT count(*) FROM products") == 210
    assert stocked.val("SELECT value FROM settings WHERE key='prices_published'") == ""


def test_every_product_page_and_internal_link_works(stocked, shop):
    stock_all(stocked)
    slugs = [r["slug"] for r in stocked.all("SELECT slug FROM products")]
    for slug in slugs:
        for lang in ("ar", "en"):
            assert shop.get(f"/{lang}/product/{slug}").status_code == 200, slug
    seen, queue, broken = set(), ["/ar/", "/en/"], []
    while queue and len(seen) < 400:
        url = queue.pop()
        if url in seen:
            continue
        seen.add(url)
        r = shop.get(url, follow_redirects=True)
        if r.status_code >= 400:
            broken.append((url, r.status_code))
            continue
        if "text/html" in r.content_type:
            for link in re.findall(r'(?:href|src)="(/[^"]*)"', r.get_data(as_text=True)):
                link = link.split("#")[0].replace("&amp;", "&")
                if link and not link.startswith(("//", "/ar/product/", "/en/product/", "/ar/logout", "/en/logout")):
                    queue.append(link)
    assert not broken, broken
