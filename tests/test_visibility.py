"""Business rules: hidden until counted, gone at zero, quantities never shown to customers."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest

from conftest import ADDRESS, Shopper, make_user
from test_inventory import product, publish, stocked  # noqa: F401  (fixture)
from app.services import catalog, orders

SECRET = 7341
CODE = 4300402


def set_stock(db, pid, quantity):
    with db.transaction():
        orders.set_stock(db, pid, quantity, "test")


def public_paths(p):
    return [f"/{lang}{path}" for lang in ("ar", "en") for path in
            ("/", "/catalog", f"/catalog?q={CODE}", f"/oem?q={CODE}", f"/api/suggest?q={CODE}", "/vehicle",
             f"/request?kind=quote&product={p['id']}")] + ["/sitemap.xml"]


def visible_anywhere(shop, p):
    found = [path for path in public_paths(p) if p["slug"] in shop.get(path).get_data(as_text=True)]
    found += [f"/{l}/product" for l in ("ar", "en") if shop.get(f"/{l}/product/{p['slug']}").status_code != 404]
    return found


def results(shop, url="/en/catalog"):
    return int(re.search(r"(\d+) results", shop.get(url).get_data(as_text=True)).group(1))


def test_nothing_is_public_until_stock_is_entered(stocked, shop):
    publish(stocked)
    assert stocked.val("SELECT count(*) FROM products") == 210
    assert results(shop) == 0 and stocked.val("SELECT count(*) FROM shop_products") == 0
    assert visible_anywhere(shop, product(stocked, CODE)) == []
    assert "/product/" not in shop.get("/sitemap.xml").get_data(as_text=True)


def test_full_cycle_add_buy_zero_replenish_cancel(stocked, app):
    publish(stocked)
    p = product(stocked, CODE)
    have = lambda: stocked.val("SELECT quantity FROM inventory WHERE product_id=$1", p["id"])
    made = lambda: stocked.val("SELECT count(*) FROM orders")

    def buy(quantity):
        s = Shopper(app)
        s.post("/en/cart/add", {"product_id": p["id"], "qty": quantity})
        s.post("/en/checkout", ADDRESS)
        return s

    set_stock(stocked, p["id"], 2)
    assert results(Shopper(app)) == 1
    buy(3)
    assert (made(), have()) == (0, 2)
    buyer = buy(1)
    assert (made(), have()) == (1, 1)
    buy(1)
    assert (made(), have()) == (2, 0)
    assert visible_anywhere(Shopper(app), p) == []
    buy(1)
    assert (made(), have()) == (2, 0)
    number = stocked.val("SELECT number FROM orders ORDER BY id LIMIT 1")
    assert buyer.get(f"/en/order/{number}").status_code == 200  # the buyer keeps the order after a sell-out
    set_stock(stocked, p["id"], 4)
    assert Shopper(app).get(f"/en/product/{p['slug']}").status_code == 200  # same address as before
    with stocked.transaction():
        orders.change_status(stocked, stocked.val("SELECT min(id) FROM orders"), "cancelled")
    assert have() == 5


@pytest.mark.parametrize("column,value", [("availability", "unavailable"), ("availability", "temporarily_out"), ("is_active", False)])
def test_switched_off_products_are_hidden(stocked, shop, column, value):
    p = product(stocked, CODE)
    set_stock(stocked, p["id"], 5)
    stocked.update("products", "id", p["id"], {column: value})
    assert visible_anywhere(shop, p) == []


def test_no_customer_response_contains_the_quantity(stocked, app):
    publish(stocked)
    p = product(stocked, CODE)
    set_stock(stocked, p["id"], SECRET)
    make_user(stocked, "buyer@test.local")
    s = Shopper(app)
    s.login("buyer@test.local")
    s.post("/en/account/wishlist", {"product_id": p["id"]})
    s.post("/en/cart/add", {"product_id": p["id"], "qty": 1})
    paths = public_paths(p) + [f"/{l}{x}" for l in ("ar", "en") for x in
                               (f"/product/{p['slug']}", "/cart", "/checkout", "/account/wishlist")]
    for path in paths:
        body = s.get(path).get_data(as_text=True)
        assert not re.search(r"\b7[,]?341\b", body), path
    r = s.post("/en/checkout", ADDRESS)
    order_page = s.get(r.headers["Location"]).get_data(as_text=True)
    assert not re.search(r"\b7[,]?34[01]\b", order_page)
    row = catalog.by_slug(stocked, p["slug"])
    assert not set(catalog.PRIVATE) & set(row)


def test_limits_and_messages_do_not_depend_on_stock(stocked, app):
    publish(stocked)
    p = product(stocked, CODE)
    pages = []
    for quantity in (1, 3, 500):
        set_stock(stocked, p["id"], quantity)
        s = Shopper(app)
        page = s.get(f"/en/product/{p['slug']}").get_data(as_text=True)
        assert 'max="20"' in page
        s.post("/en/cart/add", {"product_id": p["id"], "qty": 15})
        cart = s.get("/en/cart").get_data(as_text=True)
        assert f'name="qty_{p["id"]}" value="15"' in cart
        pages.append(re.sub(r'(name="csrf" value=)"[^"]+"', r"\1", cart))
    assert len(set(pages)) == 1  # identical cart whatever the stock is
    s = Shopper(app)
    s.post("/en/cart/add", {"product_id": p["id"], "qty": 999})
    assert f'name="qty_{p["id"]}" value="20"' in s.get("/en/cart").get_data(as_text=True)


@pytest.mark.parametrize("value", ["low", "out", "unverified", "in", "1"])
def test_public_stock_filter_is_ignored(stocked, shop, value):
    set_stock(stocked, product(stocked, CODE)["id"], 1)
    set_stock(stocked, product(stocked, 1100132)["id"], 50)
    assert results(shop, f"/en/catalog?stock={value}") == 2


def test_double_submit_and_race_for_last_unit(stocked, db):
    publish(stocked)
    p = product(stocked, CODE)
    customer = {k: ADDRESS[k] for k in ("full_name", "phone", "governorate_code", "city", "address")}
    set_stock(stocked, p["id"], 5)

    def same_click(_):
        return orders.place_order(stocked, {str(p["id"]): 1}, dict(customer), "cod", idempotency_key="one-click")["id"]

    with ThreadPoolExecutor(5) as pool:
        ids = set(pool.map(same_click, range(5)))
    assert len(ids) == 1 and stocked.val("SELECT quantity FROM inventory WHERE product_id=$1", p["id"]) == 4


@pytest.mark.parametrize("target", ["/\t/evil.example", "/\r/evil.example", "//evil.example", "/\\evil.example", "https://evil.example"])
def test_no_open_redirect(app, db, target):
    make_user(db, "x@test.local")
    r = Shopper(app).post("/en/login", {"email": "x@test.local", "password": "Test-Password-123"}, query_string={"next": target})
    assert r.status_code == 302 and "evil" not in r.headers["Location"]


def test_old_product_form_does_not_undo_a_sale(stocked, admin):
    p = product(stocked, CODE)
    set_stock(stocked, p["id"], 5)
    form = {"sku": p["sku"], "name_ar": p["name_ar"], "name_en": p["name_en"], "price": "340", "category_id": p["category_id"],
            "manufacturer": p["manufacturer"], "condition": "unverified", "authenticity": "unverified",
            "product_type": p["product_type"], "availability": "available", "is_active": "on", "quantity": "5", "quantity_was": "5"}
    set_stock(stocked, p["id"], 3)  # sold while the form was open
    admin.post(f"/en/admin/products/{p['id']}", form)
    have = lambda: stocked.val("SELECT quantity FROM inventory WHERE product_id=$1", p["id"])
    assert have() == 3
    admin.post(f"/en/admin/products/{p['id']}", {**form, "quantity": "8"})
    assert have() == 8


def test_stock_count_from_the_inventory_table(stocked, admin, shop):
    a, b, c = (product(stocked, code) for code in (CODE, 1100132, 1100133))
    admin.post("/en/admin/stock-entry", {f"count_{a['id']}": "4", f"count_{b['id']}": "0", f"count_{c['id']}": ""})
    rows = {r["product_id"]: (r["quantity"], r["verified"]) for r in stocked.all(
        "SELECT * FROM inventory WHERE product_id IN ($1,$2,$3)", a["id"], b["id"], c["id"])}
    assert rows == {a["id"]: (4, True), b["id"]: (0, True), c["id"]: (None, False)}
    assert results(shop) == 1
    admin.post("/en/admin/stock-entry", {f"count_{a['id']}": "9", f"count_{b['id']}": "-2"})  # one bad box: nothing saved
    assert stocked.val("SELECT quantity FROM inventory WHERE product_id=$1", a["id"]) == 4


def test_every_admin_route_refuses_strangers(stocked, app):
    make_user(stocked, "customer@test.local")
    customer = Shopper(app)
    customer.login("customer@test.local")
    rules = [r for r in app.url_map.iter_rules() if r.endpoint.startswith("admin.")]
    assert len(rules) > 20
    for rule in rules:
        values = {"lang": "en", "item": "1", "pid": 1, "name": "categories", "action": "delete", "import_id": 1,
                  "oid": 1, "uid": 1, "rid": 1, "aid": 1}
        path = rule.build({k: values[k] for k in rule.arguments})[1]
        for who in (customer, Shopper(app)):
            for method in rule.methods & {"GET", "POST"}:
                r = who.get(path) if method == "GET" else who.post(path, {"confirm": "1", "action": "delete"})
                assert r.status_code in (403, 404) or (r.status_code == 302 and "/login" in r.headers["Location"]), (method, path, r.status_code)
    assert stocked.val("SELECT count(*) FROM products") == 210
