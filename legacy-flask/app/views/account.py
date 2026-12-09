import secrets

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .. import validators as V
from ..db import IntegrityError
from ..security import login_required, rate_limit, safe_next, sign_in, token_hash
from ..services import catalog, notify
from .checkout import order_context

bp = Blueprint("account", __name__)
_DUMMY_HASH = generate_password_hash("timing-equaliser")


def db():
    return current_app.db


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        address = (request.form.get("email") or "").strip().lower()[:254]
        rate_limit("login-ip", 20, 900)
        rate_limit("login-user", 8, 900, identity=address)
        user = db().one("SELECT * FROM users WHERE lower(email)=$1 AND is_active", address)
        valid = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, request.form.get("password", ""))
        if user and valid:
            sign_in(user)
            return redirect(safe_next(request.args.get("next"), url_for("account.overview")))
        flash(current_app.t("bad_login"), "error")
    return render_template("account/auth.html", mode="login")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        rate_limit("register", 6, 3600)
        name = request.form.get("full_name", "").strip()[:100]
        address, phone = V.email(request.form.get("email")), V.egypt_phone(request.form.get("phone"))
        password = request.form.get("password", "")
        error = ("err_required" if not name else "err_email" if not address else "err_phone" if not phone
                 else "err_password" if not 10 <= len(password) <= 200 else None)
        if not error:
            try:
                uid = db().insert("users", {"email": address, "password_hash": generate_password_hash(password),
                                            "full_name": name, "phone": phone})
            except IntegrityError:
                error = "email_taken"
            else:
                sign_in(db().one("SELECT * FROM users WHERE id=$1", uid))
                return redirect(safe_next(request.args.get("next"), url_for("account.overview")))
        flash(current_app.t(error), "error")
    return render_template("account/auth.html", mode="register")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("shop.home"))


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        rate_limit("forgot", 5, 3600)
        if not notify.configured(current_app.config):
            flash(current_app.t("reset_unavailable"), "error")
        else:
            user = db().one("SELECT * FROM users WHERE lower(email)=$1 AND is_active", (request.form.get("email") or "").strip().lower())
            if user:
                token = secrets.token_urlsafe(32)
                db().execute("INSERT INTO password_resets (token_hash, user_id, expires_at) VALUES ($1,$2, now() + interval '1 hour')",
                             token_hash(token), user["id"])
                link = current_app.config["SITE_URL"] + url_for("account.reset", token=token)
                notify.send(db(), current_app.config, user["email"], current_app.t("reset_password"), f"{current_app.t('mail_reset')}: {link}")
            flash(current_app.t("reset_sent"), "ok")
    return render_template("account/auth.html", mode="forgot")


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    row = db().one("SELECT * FROM password_resets WHERE token_hash=$1 AND NOT used AND expires_at > now()", token_hash(token))
    if not row:
        flash(current_app.t("reset_bad"), "error")
        return redirect(url_for("account.forgot"))
    if request.method == "POST":
        password = request.form.get("password", "")
        if not 10 <= len(password) <= 200:
            flash(current_app.t("err_password"), "error")
        else:
            with db().transaction():
                db().execute("UPDATE users SET password_hash=$1, session_version=session_version+1 WHERE id=$2",
                             generate_password_hash(password), row["user_id"])
                db().execute("UPDATE password_resets SET used=true WHERE user_id=$1", row["user_id"])
            flash(current_app.t("password_changed"), "ok")
            return redirect(url_for("account.login"))
    return render_template("account/auth.html", mode="reset")


@bp.get("/account")
@login_required
def overview():
    return render_template("account/orders.html", tab="orders",
                           orders=db().all("SELECT * FROM orders WHERE user_id=$1 ORDER BY created_at DESC", g.user["id"]))


@bp.get("/account/orders/<number>")
@login_required
def order(number):
    row = db().one("SELECT * FROM orders WHERE number=$1 AND user_id=$2", number, g.user["id"]) or abort(404)
    return render_template("shop/order.html", fresh=False, **order_context(row))


@bp.route("/account/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name, phone = request.form.get("full_name", "").strip()[:100], V.egypt_phone(request.form.get("phone"))
        new = request.form.get("new_password", "")
        if not name or not phone:
            flash(current_app.t("err_required" if not name else "err_phone"), "error")
        elif new and (len(new) < 10 or not check_password_hash(g.user["password_hash"], request.form.get("password", ""))):
            flash(current_app.t("err_password" if len(new) < 10 else "bad_login"), "error")
        else:
            data = {"full_name": name, "phone": phone}
            if new:
                data.update(password_hash=generate_password_hash(new), session_version=g.user["session_version"] + 1)
                session["sv"] = data["session_version"]
            db().update("users", "id", g.user["id"], data)
            flash(current_app.t("saved_ok"), "ok")
            return redirect(url_for("account.profile"))
    return render_template("account/profile.html", tab="profile")


@bp.route("/account/addresses", methods=["GET", "POST"])
@login_required
def addresses():
    if request.method == "POST":
        if request.form.get("delete"):
            db().execute("DELETE FROM addresses WHERE id=$1 AND user_id=$2", V.to_int(request.form["delete"], 0), g.user["id"])
        else:
            f = {k: request.form.get(k, "").strip()[:300] for k in ("label", "full_name", "phone", "governorate_code", "city", "address")}
            gov = db().one("SELECT 1 FROM governorates WHERE code=$1", f["governorate_code"])
            if not (f["full_name"] and f["city"] and f["address"] and gov):
                flash(current_app.t("err_required"), "error")
            elif not V.egypt_phone(f["phone"]):
                flash(current_app.t("err_phone"), "error")
            else:
                f["phone"] = V.egypt_phone(f["phone"])
                db().insert("addresses", {"user_id": g.user["id"], **f})
                flash(current_app.t("saved_ok"), "ok")
        return redirect(url_for("account.addresses"))
    return render_template("account/addresses.html", tab="addresses",
                           rows=db().all("SELECT * FROM addresses WHERE user_id=$1 ORDER BY id", g.user["id"]),
                           governorates=db().all("SELECT * FROM governorates ORDER BY id"))


@bp.route("/account/vehicles", methods=["GET", "POST"])
@login_required
def vehicles():
    if request.method == "POST":
        db().execute("DELETE FROM saved_vehicles WHERE user_id=$1 AND vehicle_id=$2", g.user["id"], V.to_int(request.form.get("delete"), 0))
        return redirect(url_for("account.vehicles"))
    return render_template("account/vehicles.html", tab="vehicles", rows=db().all("""SELECT v.*, m.name_ar model_ar, m.name_en model_en,
        b.name_ar brand_ar, b.name_en brand_en FROM saved_vehicles s JOIN vehicles v ON v.id=s.vehicle_id
        JOIN vehicle_models m ON m.id=v.model_id JOIN brands b ON b.id=m.brand_id WHERE s.user_id=$1""", g.user["id"]))


@bp.route("/account/wishlist", methods=["GET", "POST"])
@login_required
def wishlist():
    if request.method == "POST":
        pid = V.to_int(request.form.get("product_id"), 0)
        if request.form.get("remove"):
            db().execute("DELETE FROM wishlists WHERE user_id=$1 AND product_id=$2", g.user["id"], pid)
        elif db().one("SELECT 1 FROM shop_products WHERE id=$1", pid):
            db().execute("INSERT INTO wishlists (user_id, product_id) VALUES ($1,$2) ON CONFLICT DO NOTHING", g.user["id"], pid)
            flash(current_app.t("saved_ok"), "ok")
        return redirect(safe_next(request.form.get("next"), url_for("account.wishlist")))
    ids = [r["product_id"] for r in db().all("SELECT product_id FROM wishlists WHERE user_id=$1", g.user["id"])]
    return render_template("account/wishlist.html", tab="wishlist", products=catalog.by_ids(db(), ids, g.user))


@bp.get("/account/requests")
@login_required
def my_requests():
    return render_template("account/requests.html", tab="requests",
                           rows=db().all("SELECT * FROM vin_requests WHERE user_id=$1 ORDER BY id DESC", g.user["id"]),
                           quotes=db().all("SELECT * FROM quotations WHERE user_id=$1 ORDER BY id DESC", g.user["id"]))
