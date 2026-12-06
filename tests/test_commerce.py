import io
from decimal import Decimal

from PIL import Image

from conftest import ADDRESS, PASSWORD, Shopper, buy, make_user, pid, stock


def order_row(db):
    return db.one("SELECT * FROM orders ORDER BY id DESC LIMIT 1")


def test_register_login_logout(shop, db):
    data = {"full_name": "Mona", "email": "Mona@Test.local", "phone": "01112345678", "password": PASSWORD}
    assert shop.post("/en/register", data).status_code == 302
    assert db.val("SELECT password_hash FROM users WHERE email='mona@test.local'") != PASSWORD
    assert shop.get("/en/account").status_code == 200
    shop.post("/en/logout")
    assert shop.get("/en/account").status_code == 302
    assert "Wrong email or password" in shop.login("mona@test.local", "nope").get_data(as_text=True)
    assert shop.login("mona@test.local").status_code == 302
    assert "already registered" in Shopper(shop.c.application).post("/en/register", data).get_data(as_text=True)


def test_open_redirect_blocked(app, db):
    make_user(db, "a@test.local")
    r = Shopper(app).post("/en/login?next=//evil.example", {"email": "a@test.local", "password": PASSWORD})
    assert r.headers["Location"] == "/en/account"


def test_login_rate_limit(app, shop):
    app.config["RATE_LIMITS"] = True
    codes = [shop.login("x@test.local", "bad").status_code for _ in range(10)]
    assert 429 in codes


def test_password_reset_requires_email_service_and_token_is_single_use(app, shop, db):
    assert "not configured" in shop.post("/en/forgot", {"email": "a@test.local"}).get_data(as_text=True)
    from app.security import token_hash
    uid = make_user(db, "a@test.local")
    db.execute("INSERT INTO password_resets VALUES ($1,$2, now() + interval '1 hour')", token_hash("tok"), uid)
    assert shop.post("/en/reset/tok", {"password": "Brand-New-Pass-1"}).status_code == 302
    assert shop.get("/en/reset/tok").status_code == 302
    assert shop.login("a@test.local", "Brand-New-Pass-1").status_code == 302


def test_cash_order_reserves_stock_and_is_not_paid(shop, db):
    before = stock(db, pid(db))
    r = buy(shop, db)
    order = order_row(db)
    assert r.headers["Location"].endswith(order["number"])
    assert (order["status"], order["payment_status"], order["total"]) == ("pending", "unpaid", Decimal("360.00"))
    assert order["shipping_fee"] is None  # no fee is invented
    assert stock(db, pid(db)) == before - 2
    assert shop.get(f"/en/order/{order['number']}").status_code == 200


def test_shipping_fee_and_coupon_are_server_side(shop, db):
    db.execute("UPDATE governorates SET shipping_fee=70 WHERE code='CAI'")
    db.execute("INSERT INTO coupons (code, kind, value, max_uses) VALUES ('TEN','percent',10,1)")
    shop.post("/en/cart/add", {"product_id": pid(db), "qty": 2})
    shop.post("/en/cart/update", {"coupon": "ten", "apply_coupon": "1"})
    shop.post("/en/checkout", {**ADDRESS, "total": "1", "price": "1"})
    order = order_row(db)
    assert (order["subtotal"], order["discount"], order["shipping_fee"], order["total"]) == (360, 36, 70, 394)
    assert db.val("SELECT used_count FROM coupons") == 1


def test_checkout_validation_and_double_submit(shop, db):
    shop.post("/en/cart/add", {"product_id": pid(db), "qty": 1})
    r = shop.post("/en/checkout", {**ADDRESS, "phone": "12345"})
    assert "valid Egyptian mobile" in r.get_data(as_text=True)
    shop.post("/en/checkout", {**ADDRESS, "method": "paymob_card"})  # not enabled
    assert db.val("SELECT count(*) FROM orders") == 0
    key = {**ADDRESS, "idempotency_key": "same-key"}
    shop.post("/en/checkout", key)
    shop.post("/en/cart/add", {"product_id": pid(db), "qty": 1})
    shop.post("/en/checkout", key)
    assert db.val("SELECT count(*) FROM orders") == 1


def test_cannot_oversell(app, db):
    first, second = Shopper(app), Shopper(app)
    for s in (first, second):
        s.post("/en/cart/add", {"product_id": pid(db, 4), "qty": 5})  # only 1 in stock
    first.post("/en/checkout", ADDRESS)
    assert db.val("SELECT count(*) FROM orders") == 0 and stock(db, pid(db, 4)) == 1  # refused, not trimmed
    first.post("/en/cart/update", {f"qty_{pid(db, 4)}": 1})
    second.post("/en/cart/update", {f"qty_{pid(db, 4)}": 1})
    first.post("/en/checkout", ADDRESS)
    second.post("/en/checkout", ADDRESS)
    assert db.val("SELECT count(*) FROM orders") == 1 and stock(db, pid(db, 4)) == 0


def test_concurrent_orders_for_last_unit(app, db):
    from concurrent.futures import ThreadPoolExecutor
    from app.services import orders
    product = str(pid(db, 4))
    customer = {k: ADDRESS[k] for k in ("full_name", "phone", "governorate_code", "city", "address")}

    def attempt(_):
        try:
            orders.place_order(db, {product: 1}, dict(customer), "cod")
            return True
        except orders.OrderError:
            return False

    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(attempt, range(4)))
    assert results.count(True) == 1 and stock(db, int(product)) == 0


def test_orders_are_private_and_trackable_by_phone(app, shop, db):
    buy(shop, db)
    number = order_row(db)["number"]
    stranger = Shopper(app)
    assert stranger.get(f"/en/order/{number}").status_code == 404
    assert "No order matches" in stranger.post("/en/track", {"number": number, "phone": "01199999999"}).get_data(as_text=True)
    assert "DEMO-00001" in stranger.post("/en/track", {"number": number.lower(), "phone": "+201012345678"}).get_data(as_text=True)


def png():
    out = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(out, "PNG")
    out.seek(0)
    return out


def test_vin_request_with_attachment(shop, admin, db):
    data = {"kind": "vin", "phone": "01012345678", "part_needed": "Water pump", "vin": "KMHDH41EBCU123456"}
    r = shop.post("/en/request", {**data, "files": (png(), "photo.png")}, content_type="multipart/form-data")
    assert "Your request was received" in r.get_data(as_text=True)
    row = db.one("SELECT * FROM attachments")
    assert row["mime"] == "image/webp" and row["stored_name"] != "photo.png"
    assert shop.get(f"/en/admin/attachment/{row['id']}").status_code == 302  # login required
    assert admin.get(f"/en/admin/attachment/{row['id']}").status_code == 200
    assert "17 characters" in shop.post("/en/request", {**data, "vin": "123"}).get_data(as_text=True)
    bad = shop.post("/en/request", {**data, "files": (io.BytesIO(b"<?php echo 1;"), "x.png")}, content_type="multipart/form-data")
    assert "File rejected" in bad.get_data(as_text=True)
    assert db.val("SELECT count(*) FROM vin_requests") == 1


def test_quotation_flow(shop, admin, db):
    shop.post("/en/request", {"kind": "quote", "phone": "01012345678", "part_needed": "Gearbox mount"})
    rid = db.val("SELECT id FROM vin_requests")
    admin.post(f"/en/admin/requests/{rid}", {"action": "quote", "amount": "1500", "details": "Aftermarket mount"})
    q = db.one("SELECT * FROM quotations")
    assert "Aftermarket mount" in shop.get(f"/en/quote/{q['token']}").get_data(as_text=True)
    shop.post(f"/en/quote/{q['token']}", {"answer": "accept"})
    assert db.val("SELECT status FROM quotations") == "accepted"
    assert shop.get("/en/quote/guess").status_code == 404


def test_wholesale_approval_and_pricing(app, admin, db):
    uid = make_user(db, "ws@test.local")
    ws = Shopper(app)
    ws.login("ws@test.local")
    ws.post("/en/wholesale", {"business_name": "Workshop", "business_type": "workshop", "governorate_code": "GIZ",
                             "address": "x", "phone": "01012345678"})
    application = db.val("SELECT id FROM wholesale_applications")
    slug = "/en/product/sample-oil-filter-sample-001"
    assert "180" in ws.get(slug).get_data(as_text=True)
    admin.post("/en/admin/wholesale", {"id": application, "decision": "approve"})
    admin.post(f"/en/admin/customers/{uid}", {"action": "price", "sku": "SAMPLE-001", "price": "140"})
    assert ">140<" in ws.get(slug).get_data(as_text=True)
    assert ">140<" not in Shopper(app).get(slug).get_data(as_text=True)
    buy(ws, db, qty=1)
    assert order_row(db)["total"] == 140


def test_wishlist_addresses_vehicles_and_review_rule(app, admin, db):
    make_user(db, "c@test.local")
    c = Shopper(app)
    c.login("c@test.local")
    c.post("/en/account/wishlist", {"product_id": pid(db)})
    assert "sample-oil-filter" in c.get("/en/account/wishlist").get_data(as_text=True)
    c.post("/en/account/addresses", {**ADDRESS, "label": "Home"})
    assert "Home" in c.get("/en/account/addresses").get_data(as_text=True)
    c.post("/en/vehicle/save", {"vehicle_id": db.val("SELECT min(id) FROM vehicles")})
    assert "Elantra" in c.get("/en/account/vehicles").get_data(as_text=True)
    review = "/en/product/sample-oil-filter-sample-001/review"
    assert c.post(review, {"rating": 5, "body": "good"}).status_code == 403
    buy(c, db, qty=1)
    oid = order_row(db)["id"]
    for status in ("confirmed", "preparing", "shipped", "delivered"):
        admin.post(f"/en/admin/orders/{oid}", {"action": "status", "status": status})
    assert c.post(review, {"rating": 5, "body": "good"}).status_code == 302
    assert db.val("SELECT status FROM reviews") == "pending"
    for path in ("/en/account", "/en/account/profile", "/en/account/requests", f"/en/account/orders/{order_row(db)['number']}"):
        assert c.get(path).status_code == 200
