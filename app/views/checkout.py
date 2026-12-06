import secrets

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from .. import validators as V
from ..security import rate_limit, safe_next
from ..i18n import translate
from ..services import catalog, notify, orders, payments

bp = Blueprint("checkout", __name__)


def db():
    return current_app.db


def cart():
    return {k: v for k, v in session.get("cart", {}).items() if k.isdigit()}


def save_cart(value):
    session["cart"] = value


@bp.get("/cart")
def view_cart():
    items = cart()
    q = orders.quote_cart(db(), items, g.user, session.get("coupon"))
    if q["adjusted"] and catalog.flags(db())["published"]:  # keep the cart while prices are only paused
        save_cart({str(l["product"]["id"]): l["qty"] for l in q["lines"]})
        flash(current_app.t("items_unavailable" if len(q["lines"]) < len(items) else "qty_limited"), "error")
    return render_template("shop/cart.html", q=q, published=catalog.flags(db())["published"])


@bp.post("/cart/add")
def add():
    pid, qty = V.to_int(request.form.get("product_id")), V.to_int(request.form.get("qty"), 1, lo=1, hi=999) or 1
    product = (catalog.by_ids(db(), [pid], g.user) or [None])[0] if pid else None
    if not product or not product["purchasable"]:
        published = catalog.flags(db())["published"]
        flash(current_app.t("not_orderable" if published else "prices_not_published"), "error")
        return redirect(url_for("shop.catalog_page"))
    items = cart()
    if str(pid) not in items and len(items) >= 60:
        abort(400)
    limit = product["max_qty"]  # per-order limit, not the stock level
    wanted = items.get(str(pid), 0) + qty
    items[str(pid)] = min(wanted, limit)
    save_cart(items)
    flash(current_app.t("qty_limited" if wanted > limit else "added_cart"), "ok")
    if request.form.get("buy_now"):
        return redirect(url_for("checkout.checkout"))
    return redirect(safe_next(request.form.get("next"), url_for("checkout.view_cart")))


@bp.post("/cart/update")
def update():
    items = cart()
    remove = request.form.get("remove")
    for pid in list(items):
        qty = V.to_int(request.form.get(f"qty_{pid}"), items[pid], lo=0, hi=999)
        if pid == remove or qty == 0:
            del items[pid]
        else:
            items[pid] = qty
    save_cart(items)
    if "coupon" in request.form:
        code = request.form["coupon"].strip()[:40]
        if code:
            rate_limit("coupon", 20, 600)
            q = orders.quote_cart(db(), items, g.user, code)
            if q["coupon"]:
                session["coupon"] = q["coupon"]["code"]
                if request.form.get("apply_coupon"):
                    flash(current_app.t("coupon_ok"), "ok")
            else:
                session.pop("coupon", None)
                flash(current_app.t("coupon_bad"), "error")
        else:
            session.pop("coupon", None)
    return redirect(url_for("checkout.view_cart"))


@bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    items = cart()
    if not items or not catalog.flags(db())["published"]:
        return redirect(url_for("checkout.view_cart"))
    methods = db().all("SELECT * FROM payment_methods WHERE enabled ORDER BY sort, id")
    paymob = payments.Paymob(current_app.config)
    methods = [m for m in methods if m["provider"] != "paymob" or paymob.configured]
    saved = db().all("SELECT * FROM addresses WHERE user_id=$1 ORDER BY id DESC", g.user["id"]) if g.user else []
    use = next((a for a in saved if str(a["id"]) == request.args.get("address")), saved[0] if saved else None)
    form = request.form if request.method == "POST" else {
        "full_name": (use or g.user or {}).get("full_name", ""), "phone": (use or g.user or {}).get("phone") or "",
        "email": (g.user or {}).get("email", ""), "governorate_code": (use or {}).get("governorate_code", request.args.get("gov", "")),
        "city": (use or {}).get("city", ""), "address": (use or {}).get("address", "")}
    if request.method == "POST" and not request.form.get("recalculate"):
        rate_limit("checkout", 15, 3600)
        data = {k: request.form.get(k, "").strip()[:300] for k in ("full_name", "phone", "email", "governorate_code", "city", "address", "notes")}
        error = None
        if not all(data[k] for k in ("full_name", "governorate_code", "city", "address")):
            error = "err_required"
        elif not V.egypt_phone(data["phone"]):
            error = "err_phone"
        elif data["email"] and not V.email(data["email"]):
            error = "err_email"
        elif request.form.get("method") not in [m["code"] for m in methods]:
            error = "no_payment_methods"
        if not error:
            data["phone"] = V.egypt_phone(data["phone"])
            data["email"] = V.email(data["email"])
            data["notes"] = data["notes"] or None
            try:
                order = orders.place_order(db(), items, data, request.form["method"], g.user, session.get("coupon"), g.lang,
                                           request.form.get("idempotency_key", "")[:64] or None)
            except orders.OrderError as exc:
                error = exc.args[0]
                if error == "qty_unavailable":
                    names = [l["product"].get(f"name_{g.lang}") or l["product"]["name_ar"] for l in exc.args[1]]
                    flash(f"{current_app.t(error)} {'، '.join(names) if g.lang == 'ar' else ', '.join(names)}", "error")
                    return redirect(url_for("checkout.view_cart"))
                if error in ("qty_limited", "items_unavailable"):
                    return redirect(url_for("checkout.view_cart"))
            else:
                session.pop("cart", None)
                session.pop("coupon", None)
                session["orders"] = (session.get("orders", []) + [order["number"]])[-10:]
                if order.get("repeat"):  # no second email or second payment attempt
                    return redirect(url_for("checkout.done", number=order["number"]))
                notify.send(db(), current_app.config, order["email"], f"{translate('mail_order', g.lang)} {order['number']}",
                            f"{translate('mail_order', g.lang)} {order['number']}\n{translate('mail_total', g.lang)}: {order['total']}")
                notify.send(db(), current_app.config, g.settings.get("email"), f"New order {order['number']}",
                            f"New order {order['number']} from {order['phone']}")
                if db().val("SELECT provider FROM payment_methods WHERE code=$1", order["payment_method"]) == "paymob":
                    return start_payment(order)
                return redirect(url_for("checkout.done", number=order["number"]))
        if error:
            flash(current_app.t(error), "error")
    q = orders.quote_cart(db(), items, g.user, session.get("coupon"), form.get("governorate_code"))
    return render_template("shop/checkout.html", q=q, form=form, methods=methods, saved=saved,
                           governorates=db().all("SELECT * FROM governorates WHERE enabled ORDER BY id"),
                           idempotency_key=request.form.get("idempotency_key") or secrets.token_urlsafe(24))


def owned_order(number):
    """Visible to the buyer's browser session or the signed-in owner only."""
    order = db().one("SELECT * FROM orders WHERE number=$1", number)
    if order and (number in session.get("orders", []) or (g.user and order["user_id"] == g.user["id"])):
        return order
    abort(404)


def start_payment(order):
    site = current_app.config["SITE_URL"]
    try:
        url, provider_order = payments.Paymob(current_app.config).create_checkout(
            order, f"{site}/payments/paymob/webhook", site + url_for("checkout.done", number=order["number"], returned=1))
    except payments.PaymentError:
        current_app.logger.exception("paymob")
        flash(current_app.t("payment_start_failed"), "error")
        return redirect(url_for("checkout.done", number=order["number"]))
    db().execute("""INSERT INTO payments (order_id, provider, provider_txn_id, amount, status)
        VALUES ($1,'paymob_intent',$2,$3,'created') ON CONFLICT (provider, provider_txn_id) DO NOTHING""",
                 order["id"], provider_order, order["total"])
    return redirect(url)


@bp.post("/order/<number>/pay")
def pay(number):
    order = owned_order(number)
    rate_limit("pay", 10, 3600)
    method = db().one("SELECT * FROM payment_methods WHERE code=$1", order["payment_method"])
    if method["provider"] != "paymob" or order["payment_status"] == "paid" or order["status"] != "awaiting_payment":
        abort(400)
    return start_payment(order)


def order_context(order):
    return {"order": order,
            "items": db().all("SELECT * FROM order_items WHERE order_id=$1 ORDER BY id", order["id"]),
            "events": db().all("SELECT status, created_at FROM order_events WHERE order_id=$1 ORDER BY id", order["id"]),
            "shipments": db().all("SELECT * FROM shipments WHERE order_id=$1 ORDER BY id", order["id"]),
            "method": db().one("SELECT * FROM payment_methods WHERE code=$1", order["payment_method"])}


@bp.get("/order/<number>")
def done(number):
    return render_template("shop/order.html", fresh=True, **order_context(owned_order(number)))


@bp.route("/track", methods=["GET", "POST"])
def track():
    context = {}
    if request.method == "POST":
        rate_limit("track", 15, 600)
        number = request.form.get("number", "").strip().upper()
        phone = V.egypt_phone(request.form.get("phone"))
        order = db().one("SELECT * FROM orders WHERE number=$1 AND phone=$2", number, phone or "")
        if order:
            context = order_context(order)
        else:
            flash(current_app.t("not_found_order"), "error")
    return render_template("shop/track.html", **context)


def register_webhook(app):
    @app.post("/payments/paymob/webhook", endpoint="paymob_webhook")
    def paymob_webhook():
        provider = payments.Paymob(app.config)
        body = request.get_json(silent=True) or {}
        obj = body.get("obj")
        if body.get("type") != "TRANSACTION" or not isinstance(obj, dict) or not provider.verify(obj, request.args.get("hmac", "")):
            return {"error": "invalid signature"}, 403
        outcome = payments.record_transaction(app.db, obj)
        app.logger.info("paymob transaction %s: %s", obj.get("id"), outcome)
        return {"result": outcome}
