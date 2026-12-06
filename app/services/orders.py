import secrets
from decimal import Decimal, ROUND_HALF_UP

from . import catalog

STATUSES = ("pending", "confirmed", "awaiting_payment", "processing", "preparing", "shipped", "delivered", "cancelled", "returned")
TRANSITIONS = {
    "pending": ("confirmed", "awaiting_payment", "cancelled"),
    "awaiting_payment": ("confirmed", "pending", "cancelled"),
    "confirmed": ("awaiting_payment", "processing", "preparing", "cancelled"),
    "processing": ("preparing", "cancelled"),
    "preparing": ("shipped", "cancelled"),
    "shipped": ("delivered", "returned"),
    "delivered": ("returned",),
    "cancelled": (), "returned": (),
}


class OrderError(Exception):
    """args[0] is a translation key; args[1], if present, lists the affected order lines."""


def new_number(prefix):
    return f"{prefix}-" + "".join(secrets.choice("23456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(8))


def find_coupon(db, code, subtotal, lock=False):
    if not code:
        return None, Decimal("0.00")
    c = db.one("""SELECT * FROM coupons WHERE upper(code)=upper($1) AND enabled
        AND (starts_at IS NULL OR starts_at <= now()) AND (ends_at IS NULL OR ends_at >= now())
        AND (max_uses IS NULL OR used_count < max_uses)""" + (" FOR UPDATE" if lock else ""), code.strip())
    if not c or subtotal < c["min_subtotal"]:
        return None, Decimal("0.00")
    amount = subtotal * c["value"] / 100 if c["kind"] == "percent" else c["value"]
    return c, min(amount, subtotal).quantize(Decimal("0.01"), ROUND_HALF_UP)


def quote_cart(db, cart, user=None, coupon_code=None, governorate=None):
    """Price a {product_id: qty} cart from current database values only."""
    products = {p["id"]: p for p in catalog.by_ids(db, cart.keys(), user)}
    lines, subtotal, adjusted = [], Decimal("0.00"), False
    for pid, qty in cart.items():
        p = products.get(int(pid))
        if not p or not p["purchasable"]:
            adjusted = True
            continue
        q = max(1, min(int(qty), p["max_qty"]))
        adjusted |= q != int(qty)
        total = p["unit_price"] * q
        lines.append({"product": p, "qty": q, "total": total})
        subtotal += total
    coupon, discount = find_coupon(db, coupon_code, subtotal)
    fee = None
    if governorate:
        fee = db.val("SELECT shipping_fee FROM governorates WHERE code=$1 AND enabled", governorate)
    return {"lines": lines, "subtotal": subtotal, "coupon": coupon, "discount": discount, "shipping": fee,
            "total": subtotal - discount + (fee or 0), "adjusted": adjusted,
            "count": sum(l["qty"] for l in lines)}


def place_order(db, cart, customer, method_code, user=None, coupon_code=None, lang="ar", idempotency_key=None):
    """Create the order and reserve stock atomically. Never marks anything as paid."""
    with db.transaction():
        if idempotency_key:
            # A double click waits here until the first request has committed.
            db.one("SELECT pg_advisory_xact_lock(hashtext($1))", idempotency_key)
            existing = db.one("SELECT * FROM orders WHERE idempotency_key=$1", idempotency_key)
            if existing:
                return {**existing, "repeat": True}
        if not catalog.flags(db)["published"]:
            raise OrderError("prices_not_published")
        method = db.one("SELECT * FROM payment_methods WHERE code=$1 AND enabled", method_code)
        if not method:
            raise OrderError("no_payment_methods")
        if not db.one("SELECT 1 FROM governorates WHERE code=$1 AND enabled", customer["governorate_code"]):
            raise OrderError("err_required")
        # Lock rows in a stable order so two shoppers cannot buy the same last unit.
        for pid in sorted(int(i) for i in cart):
            db.one("SELECT quantity FROM inventory WHERE product_id=$1 FOR UPDATE", pid)
        q = quote_cart(db, cart, user, None, customer["governorate_code"])
        if len(q["lines"]) != len(cart):
            raise OrderError("items_unavailable")
        if not q["lines"]:
            raise OrderError("cart_empty")
        if q["adjusted"]:
            raise OrderError("qty_limited")
        coupon, discount = find_coupon(db, coupon_code, q["subtotal"], lock=True)
        if coupon_code and not coupon:
            raise OrderError("coupon_bad")
        if method["provider"] != "manual" and q["shipping"] is None:
            raise OrderError("online_needs_fee")
        # Rows are locked above. Refuse without saying how many there are.
        short = [line for line in q["lines"]
                 if line["qty"] > (db.val("SELECT quantity FROM inventory WHERE product_id=$1", line["product"]["id"]) or 0)]
        if short:
            raise OrderError("qty_unavailable", short)
        total = q["subtotal"] - discount + (q["shipping"] or 0)
        status = "awaiting_payment" if method["provider"] != "manual" or method["code"] == "bank_transfer" else "pending"
        order_id = db.insert("orders", {
            "number": new_number("KP"), "user_id": user["id"] if user else None, "status": status,
            "payment_method": method_code, **customer, "subtotal": q["subtotal"], "discount": discount,
            "shipping_fee": q["shipping"], "total": total, "coupon_code": coupon["code"] if coupon else None,
            "lang": lang, "idempotency_key": idempotency_key})
        for line in q["lines"]:
            p = line["product"]
            db.insert("order_items", {"order_id": order_id, "product_id": p["id"], "sku": p["sku"],
                                      "name_ar": p["name_ar"] or p["name_en"], "name_en": p["name_en"] or p["name_ar"],
                                      "oem_number": p["oem_number"], "condition": p["condition"], "authenticity": p["authenticity"],
                                      "unit_price": p["unit_price"], "quantity": line["qty"], "stock_reserved": True})
            move_stock(db, p["id"], -line["qty"], f"order {order_id}", order_id=order_id)
            db.execute("UPDATE products SET sales_count = sales_count + $1 WHERE id=$2", line["qty"], p["id"])
        if coupon:
            db.execute("UPDATE coupons SET used_count = used_count + 1 WHERE id=$1", coupon["id"])
        db.insert("order_events", {"order_id": order_id, "status": status})
        return db.one("SELECT * FROM orders WHERE id=$1", order_id)


def _locked_quantity(db, product_id):
    """Current quantity with the row locked. None means stock was never entered."""
    db.execute("INSERT INTO inventory (product_id) VALUES ($1) ON CONFLICT DO NOTHING", product_id)
    return db.val("SELECT quantity FROM inventory WHERE product_id=$1 FOR UPDATE", product_id)


def _write_stock(db, product_id, old, new, delta, reason, user_id=None, order_id=None):
    db.execute("UPDATE inventory SET quantity=$1, updated_at=now() WHERE product_id=$2", new, product_id)
    db.insert("inventory_movements", {"product_id": product_id, "delta": delta, "reason": reason, "user_id": user_id,
                                      "order_id": order_id, "quantity_after": new})
    # With automatic publishing off, selling out or restocking holds the product until it is published by hand.
    # Stock changes never switch a hidden, discontinued or archived product back on.
    if new is not None and ((old or 0) > 0) != (new > 0):
        db.execute("UPDATE products SET is_active=false WHERE id=$1 AND NOT auto_publish", product_id)


def move_stock(db, product_id, delta, reason, user_id=None, order_id=None):
    """Add or remove units. Stock that was never entered stays unknown."""
    with db.transaction():
        old = _locked_quantity(db, product_id)
        _write_stock(db, product_id, old, None if old is None else old + delta, delta, reason, user_id, order_id)


def change_status(db, order_id, new_status, note=None, user_id=None):
    with db.transaction():
        order = db.one("SELECT * FROM orders WHERE id=$1 FOR UPDATE", order_id)
        if not order or new_status not in TRANSITIONS.get(order["status"], ()):
            raise OrderError("status_not_allowed")
        db.update("orders", "id", order_id, {"status": new_status})
        db.insert("order_events", {"order_id": order_id, "status": new_status, "note": note, "user_id": user_id})
        if new_status in ("cancelled", "returned") and not order["stock_released"]:
            for item in db.all("SELECT * FROM order_items WHERE order_id=$1 AND product_id IS NOT NULL", order_id):
                if item["stock_reserved"]:
                    move_stock(db, item["product_id"], item["quantity"], f"{new_status} order {order_id}", user_id, order_id=order_id)
                db.execute("UPDATE products SET sales_count = GREATEST(sales_count - $1, 0) WHERE id=$2", item["quantity"], item["product_id"])
            db.update("orders", "id", order_id, {"stock_released": True})


def set_stock(db, product_id, quantity, reason, user_id=None):
    """Record a counted quantity; None returns the product to "stock not entered"."""
    with db.transaction():
        old = _locked_quantity(db, product_id)
        _write_stock(db, product_id, old, quantity, (quantity or 0) - (old or 0), reason, user_id)


def set_shipping_fee(db, order_id, fee):
    """For orders placed before the governorate fee was configured."""
    return db.execute("""UPDATE orders SET shipping_fee=$1::numeric, total = subtotal - discount + $1::numeric
        WHERE id=$2 AND payment_status='unpaid' AND status NOT IN ('cancelled','returned','delivered')""", fee, order_id)
