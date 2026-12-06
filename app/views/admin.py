import csv
import io
import secrets
from datetime import date

from flask import Blueprint, Response, abort, current_app, flash, g, redirect, render_template, request, send_from_directory, url_for

from .. import validators as V
from ..db import DBError, IntegrityError
from ..i18n import STRINGS, translate
from ..security import audit, has_permission, requires
from ..services import catalog, files, importer, notify, orders, payments
from .admin_resources import NAV, PERMISSIONS, RESOURCES

bp = Blueprint("admin", __name__)


def db():
    return current_app.db


def like(q):
    return "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def ok(key="saved_ok"):
    flash(current_app.t(key), "ok")


def fail(key="err_value"):
    flash(current_app.t(key), "error")


@bp.before_request
def staff_only():
    if not g.user:
        return redirect(url_for("account.login", next=request.path))
    if not g.user["role_id"]:
        abort(403)


@bp.context_processor
def nav():
    return {"admin_nav": [n for n in NAV if has_permission(g.user, n[0])]}


@bp.get("/")
@requires("dashboard")
def dashboard():
    stats = db().one("""SELECT
        (SELECT COALESCE(sum(total),0) FROM orders WHERE payment_status='paid') sales_paid,
        (SELECT count(*) FROM orders WHERE status NOT IN ('delivered','cancelled','returned')) orders_open,
        (SELECT count(*) FROM orders) orders_total,
        (SELECT count(*) FROM vin_requests WHERE status='new') requests_new,
        (SELECT count(*) FROM wholesale_applications WHERE status='pending') ws_pending,
        (SELECT count(*) FROM products p JOIN inventory i ON i.product_id=p.id WHERE p.archived_at IS NULL AND i.quantity>0 AND i.quantity<=i.low_stock_at) low_stock_items,
        (SELECT count(*) FROM products p JOIN inventory i ON i.product_id=p.id WHERE p.archived_at IS NULL AND i.quantity=0) out_of_stock_items,
        (SELECT count(*) FROM orders WHERE status IN ('pending','awaiting_payment')) orders_pending,
        (SELECT count(*) FROM orders WHERE status='delivered') orders_completed,
        (SELECT count(*) FROM products WHERE archived_at IS NULL) products_total,
        (SELECT count(*) FROM shop_products) products_visible,
        (SELECT count(*) FROM products p LEFT JOIN inventory i ON i.product_id=p.id WHERE p.archived_at IS NULL AND NOT COALESCE(i.verified,false)) stock_uncounted,
        (SELECT count(*) FROM products WHERE translation_review) translations_pending,
        (SELECT count(*) FROM products WHERE category_review) categories_pending""")
    cfg = current_app.config
    warnings = [key for key, missing in (
        ("warn_prices_hidden", not catalog.flags(db())["published"]),
        ("warn_nothing_visible", not db().val("SELECT count(*) FROM shop_products")),
        ("warn_whatsapp", not g.settings.get("whatsapp_number")),
        ("warn_shipping", db().one("SELECT 1 FROM governorates WHERE enabled AND shipping_fee IS NULL")),
        ("warn_smtp", not notify.configured(cfg)),
        ("warn_paymob", not payments.Paymob(cfg).configured),
        ("warn_sample", db().one("SELECT 1 FROM products WHERE is_sample"))) if missing]
    daily = db().all("""SELECT created_at::date d, count(*) n, sum(total) total FROM orders
        WHERE created_at > now() - interval '14 days' AND status <> 'cancelled' GROUP BY 1 ORDER BY 1 DESC""")
    logs = db().all("""SELECT a.*, u.email FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT 15""") \
        if has_permission(g.user, "settings") else []
    best = db().all("""SELECT i.sku, max(i.name_ar) name_ar, max(i.name_en) name_en, sum(i.quantity) units FROM order_items i
        JOIN orders o ON o.id=i.order_id WHERE o.status NOT IN ('cancelled','returned') GROUP BY i.sku ORDER BY units DESC, i.sku LIMIT 5""")
    low, moves = [], []
    if has_permission(g.user, "inventory"):
        low = db().all("""SELECT p.id, p.sku, i.quantity, t.name FROM products p JOIN inventory i ON i.product_id=p.id
            LEFT JOIN product_translations t ON t.product_id=p.id AND t.lang='ar'
            WHERE p.archived_at IS NULL AND i.quantity <= i.low_stock_at ORDER BY i.quantity, p.sku LIMIT 10""")
        moves = db().all("""SELECT m.*, p.sku FROM inventory_movements m JOIN products p ON p.id=m.product_id
            ORDER BY m.id DESC LIMIT 8""")
    return render_template("admin/dashboard.html", stats=stats, warnings=warnings, daily=daily, logs=logs,
                           best=best, low=low, moves=moves)


# ---------------------------------------------------------------- generic CRUD
def resource_or_404(name):
    res = RESOURCES.get(name) or abort(404)
    if not has_permission(g.user, res["perm"]):
        abort(403)
    if name == "roles" and not has_permission(g.user, "*"):
        abort(403)
    return res


def options_for(field):
    _, kind, _, extra = field
    if kind.startswith("ref"):
        return [(r["v"], r["l"]) for r in db().all(extra)]
    if kind.startswith("choice"):
        return [(v, current_app.t("kind_" + v if "kind_" + v in STRINGS else v)) for v in extra]
    return []


def parse(res):
    data = {}
    for name, kind, _, extra in res["fields"]:
        raw = request.form.get(name, "").strip()
        if kind == "bool":
            data[name] = name in request.form
        elif kind == "perms":
            data[name] = [p for p in request.form.getlist(name) if p in PERMISSIONS or p == "*"]
        elif raw == "":
            if extra == "required" or kind in ("ref", "choice"):
                raise ValueError(name)
            if kind == "int" and name == "sort":
                data[name] = 0
            elif name == "min_subtotal":
                data[name] = 0
            else:
                data[name] = None
        elif kind == "int" or kind.startswith("ref"):
            data[name] = V.to_int(raw)
            if data[name] is None:
                raise ValueError(name)
        elif kind == "money":
            data[name] = V.to_money(raw)
            if data[name] is None:
                raise ValueError(name)
        elif kind == "decimal":
            data[name] = float(V.digits(raw))
        elif kind == "date":
            data[name] = date.fromisoformat(raw).isoformat() + (" 23:59:59" if name == "ends_at" else "")
        elif kind.startswith("choice"):
            if raw not in extra:
                raise ValueError(name)
            data[name] = raw
        elif kind == "slug":
            data[name] = V.slugify(raw)
        else:
            data[name] = raw[:20000]
        if kind == "oem":
            data["normalized"] = V.normalize_oem(raw)
    return data


@bp.get("/r/<name>")
def resource(name):
    res = resource_or_404(name)
    q = request.args.get("q", "").strip()
    page = V.to_int(request.args.get("page"), 1, lo=1) or 1
    where, params = "", []
    if q:
        where, params = f" WHERE CAST(t.* AS text) ILIKE $1", [like(q)]
    rows = db().all(f"SELECT * FROM {res['table']} t{where} ORDER BY {res['order']} LIMIT 51 OFFSET {(page - 1) * 50}", *params)
    labels = {f[0]: dict(options_for(f)) for f in res["fields"] if f[1].startswith("ref")}
    return render_template("admin/resource.html", name=name, res=res, rows=rows[:50], more=len(rows) > 50, page=page, q=q, labels=labels)


@bp.route("/r/<name>/<item>", methods=["GET", "POST"])
def resource_edit(name, item):
    res = resource_or_404(name)
    row = None
    if item != "new":
        row = db().one(f"SELECT * FROM {res['table']} WHERE id=$1", V.to_int(item, 0)) if res["table"] != "translations" \
            else db().one("SELECT * FROM translations WHERE key=$1", item)
        if not row:
            abort(404)
        if name == "roles" and row["name"] == "Owner" and request.method == "POST":
            abort(403)  # prevents locking every owner out
    elif not res["create"]:
        abort(404)
    key_col = "key" if res["table"] == "translations" else "id"
    if request.method == "POST":
        try:
            if request.form.get("delete"):
                if not (res["delete"] and row):
                    abort(400)
                db().execute(f"DELETE FROM {res['table']} WHERE {key_col}=$1", row[key_col])
                audit("delete", res["table"], row[key_col])
                ok("deleted_ok")
            else:
                data = parse(res)
                if row:
                    db().update(res["table"], key_col, row[key_col], data)
                else:
                    db().insert(res["table"], data, returning=key_col)
                audit("update" if row else "create", res["table"], row[key_col] if row else None, **data)
                ok()
            return redirect(url_for("admin.resource", name=name))
        except IntegrityError as exc:
            fail("err_in_use" if exc.sqlstate == "23503" else "err_value")
        except (ValueError, DBError):
            fail()
    values = request.form if request.method == "POST" else (row or {"enabled": True, "is_active": True})
    return render_template("admin/resource_form.html", name=name, res=res, row=row, values=values,
                           options={f[0]: options_for(f) for f in res["fields"]}, permissions=("*",) + PERMISSIONS)


# ---------------------------------------------------------------- products
@bp.get("/products")
@requires("products")
def products():
    return admin_inventory.manager()


PRODUCT_TEXT = ("sku", "manufacturer", "origin_country", "warranty_ar", "warranty_en", "shipping_ar", "shipping_en")


@bp.route("/products/<item>", methods=["GET", "POST"])
@requires("products")
def product_edit(item):
    p = None
    if item != "new":
        p = db().one("SELECT * FROM products WHERE id=$1", V.to_int(item, 0)) or abort(404)
    if request.method == "POST":
        f = request.form
        price, sale = V.to_money(f.get("price")), V.to_money(f.get("sale_price")) if f.get("sale_price") else None
        data = {k: f.get(k, "").strip()[:2000] or None for k in PRODUCT_TEXT}
        data.update(category_id=V.to_int(f.get("category_id")), brand_id=V.to_int(f.get("brand_id")), condition=f.get("condition"),
                    authenticity=f.get("authenticity"), product_type=f.get("product_type"), price=price, sale_price=sale,
                    cost=V.to_money(f.get("cost")) if f.get("cost") else None, is_featured="is_featured" in f,
                    is_active="is_active" in f, is_sample="is_sample" in f, auto_publish="auto_publish" in f,
                    availability=f.get("availability") or "available",
                    translation_review="translation_review" in f, category_review="category_review" in f)
        names = {l: f.get(f"name_{l}", "").strip()[:200] for l in ("ar", "en")}
        quantity = V.to_int(f.get("quantity"), lo=0, hi=1_000_000) if f.get("quantity", "").strip() else None
        if p:
            # Text boxes drop line breaks and stray spaces; an untouched name or manufacturer stays exactly as stored.
            for lang in names:
                old = db().val("SELECT name FROM product_translations WHERE product_id=$1 AND lang=$2", p["id"], lang)
                if old and " ".join(old.split()) == " ".join(names[lang].split()):
                    names[lang] = old
            if " ".join(p["manufacturer"].split()) == " ".join((data["manufacturer"] or "").split()):
                data["manufacturer"] = p["manufacturer"]
        if not (data["sku"] and data["manufacturer"] and data["category_id"] and price is not None and names["ar"]):
            fail("err_required")
        else:
            try:
                with db().transaction():
                    if p:
                        # An old form must not undo an automatic or bulk hide made since it was opened.
                        if "is_active_was" in f and f["is_active_was"] == ("1" if data["is_active"] else ""):
                            del data["is_active"]
                        db().update("products", "id", p["id"], data)
                        db().execute("UPDATE products SET updated_at=now() WHERE id=$1", p["id"])
                        pid = p["id"]
                    else:
                        data["slug"] = importer.unique_slug(db(), (names["en"] or "part") + "-" + data["sku"])
                        pid = db().insert("products", data)
                        db().execute("INSERT INTO inventory (product_id) VALUES ($1)", pid)
                    if has_permission(g.user, "inventory"):
                        if "unverify" in f:
                            orders.set_stock(db(), pid, None, "marked not entered", g.user["id"])
                        # Only a number the admin actually changed: an old form must not undo later sales.
                        elif quantity is not None and f.get("quantity", "").strip() != f.get("quantity_was", "").strip():
                            orders.set_stock(db(), pid, quantity, "product page", g.user["id"])
                        low = V.to_int(f.get("low_stock_at"), lo=0, hi=1_000_000)
                        if low is not None:
                            db().execute("UPDATE inventory SET low_stock_at=$1 WHERE product_id=$2", low, pid)
                    for lang, name in names.items():
                        if not name:
                            db().execute("DELETE FROM product_translations WHERE product_id=$1 AND lang=$2", pid, lang)
                            continue
                        db().execute("""INSERT INTO product_translations (product_id, lang, name, description) VALUES ($1,$2,$3,$4)
                            ON CONFLICT (product_id, lang) DO UPDATE SET name=EXCLUDED.name, description=EXCLUDED.description""",
                                     pid, lang, name, f.get(f"description_{lang}", "")[:8000])
                    number = f.get("oem_number", "").strip()[:60]
                    if V.normalize_oem(number):
                        db().execute("DELETE FROM oem_numbers WHERE product_id=$1 AND (kind='primary' OR normalized=$2)",
                                     pid, V.normalize_oem(number))
                        db().insert("oem_numbers", {"product_id": pid, "number": number, "normalized": V.normalize_oem(number)})
                    else:
                        db().execute("DELETE FROM oem_numbers WHERE product_id=$1 AND kind='primary'", pid)
                    audit("update" if p else "create", "products", pid, sku=data["sku"], price=str(price))
                ok()
                return redirect(url_for("admin.product_edit", item=pid))
            except DBError:
                fail()
    values = dict(request.form) if request.method == "POST" else dict(
        p or {"is_active": True, "auto_publish": True, "condition": "unverified", "authenticity": "unverified"})
    images, fitment, stock, source, low_stock_at = [], [], None, None, None
    if p:
        if request.method != "POST":
            for t in db().all("SELECT * FROM product_translations WHERE product_id=$1", p["id"]):
                values[f"name_{t['lang']}"], values[f"description_{t['lang']}"] = t["name"], t["description"]
            values["oem_number"] = db().val("SELECT number FROM oem_numbers WHERE product_id=$1 AND kind='primary'", p["id"])
        images = db().all("SELECT * FROM product_images WHERE product_id=$1 ORDER BY sort, id", p["id"])
        fitment = db().all("""SELECT pc.*, b.name_en || ' ' || m.name_en || ' ' || v.year_from || '-' || COALESCE(v.year_to::text,'') || ' ' || v.engine label
            FROM product_compatibility pc JOIN vehicles v ON v.id=pc.vehicle_id JOIN vehicle_models m ON m.id=v.model_id
            JOIN brands b ON b.id=m.brand_id WHERE product_id=$1 ORDER BY label""", p["id"])
        stock = db().val("SELECT quantity FROM inventory WHERE product_id=$1 AND verified", p["id"])
        low_stock_at = db().val("SELECT low_stock_at FROM inventory WHERE product_id=$1", p["id"])
        source = db().one("SELECT * FROM product_sources WHERE product_id=$1", p["id"])
    return render_template(
        "admin/product_form.html", p=p, v=values, images=images, fitment=fitment, stock=stock, source=source, visible=bool(p and db().one("SELECT 1 FROM shop_products WHERE id=$1", p["id"])),
        makers=catalog.manufacturers(db(), active_only=False), low_stock_at=low_stock_at,
        categories=db().all("SELECT * FROM categories ORDER BY sort"), brands=db().all("SELECT * FROM brands ORDER BY sort"),
        variants=db().all("""SELECT v.id, b.name_en || ' ' || m.name_en || ' ' || v.year_from || '-' || COALESCE(v.year_to::text,'') || ' ' || v.engine || ' ' || v.fuel label
            FROM vehicles v JOIN vehicle_models m ON m.id=v.model_id JOIN brands b ON b.id=m.brand_id ORDER BY label""") if p else [])


def remove_upload(url):
    """Delete an uploaded file once no product uses it."""
    if url.startswith("/media/") and not db().one("SELECT 1 FROM product_images WHERE url=$1", url):
        (current_app.public_dir / url.rsplit("/", 1)[-1]).unlink(missing_ok=True)


@bp.post("/products/<int:pid>/<action>")
@requires("products")
def product_action(pid, action):
    db().one("SELECT 1 FROM products WHERE id=$1", pid) or abort(404)
    f = request.form
    if action == "images":
        count = 0
        for storage in request.files.getlist("images")[:8]:
            if storage.filename:
                try:
                    name = files.save_public_image(storage, current_app.public_dir)
                except files.UploadError:
                    fail("err_file")
                    continue
                db().insert("product_images", {"product_id": pid, "url": url_for("media", name=name), "sort": 10 + count})
                count += 1
        audit("upload_images", "products", pid, count=count)
    elif action in ("delete-image", "main-image", "replace-image"):
        image = db().one("SELECT * FROM product_images WHERE id=$1 AND product_id=$2", V.to_int(f.get("image_id"), 0), pid) or abort(404)
        if action == "main-image":
            db().execute("""UPDATE product_images SET sort = COALESCE((SELECT min(sort) FROM product_images WHERE product_id=$1), 0) - 1
                WHERE id=$2""", pid, image["id"])
            ok()
        else:
            if action == "replace-image":
                storage = request.files.get("image")
                try:
                    name = files.save_public_image(storage, current_app.public_dir) if storage and storage.filename else None
                except files.UploadError:
                    name = None
                if not name:
                    fail("err_file")
                    return redirect(url_for("admin.product_edit", item=pid))
                db().update("product_images", "id", image["id"], {"url": url_for("media", name=name)})
                ok()
            else:
                db().execute("DELETE FROM product_images WHERE id=$1", image["id"])
            remove_upload(image["url"])
        audit(action.replace("-", "_"), "products", pid)
    elif action == "add-fitment":
        vid, source = V.to_int(f.get("vehicle_id")), f.get("source", "").strip()[:200]
        verified = "verified" in f
        if not vid or (verified and not source):
            fail("err_required")  # a verified claim must say where it was verified
        else:
            db().execute("""INSERT INTO product_compatibility (product_id, vehicle_id, verified, source) VALUES ($1,$2,$3,$4)
                ON CONFLICT (product_id, vehicle_id) DO UPDATE SET verified=EXCLUDED.verified, source=EXCLUDED.source""",
                         pid, vid, verified, source or None)
            audit("fitment", "products", pid, vehicle=vid, verified=verified, source=source)
            ok()
    elif action == "delete-fitment":
        db().execute("DELETE FROM product_compatibility WHERE id=$1 AND product_id=$2", V.to_int(f.get("fitment_id"), 0), pid)
        audit("delete_fitment", "products", pid)
    elif action == "archive":  # kept with its history; nothing is ever erased from here
        if not f.get("confirm"):
            fail("confirm_delete_required")
        else:
            db().execute("UPDATE products SET archived_at=COALESCE(archived_at, now()), is_featured=false, updated_at=now() WHERE id=$1", pid)
            audit("archive", "products", pid)
            ok()
    elif action == "restore":
        db().execute("UPDATE products SET archived_at=NULL, is_active=false, updated_at=now() WHERE id=$1 AND archived_at IS NOT NULL", pid)
        audit("restore", "products", pid)
        ok("restored_hidden")
    else:
        abort(404)
    return redirect(url_for("admin.product_edit", item=pid))


@bp.route("/import", methods=["GET", "POST"])
@requires("products")
def import_csv():
    result = None
    if request.method == "POST":
        upload = request.files.get("file")
        data = upload.read(5 * 1024 * 1024 + 1) if upload else b""
        if not data or len(data) > 5 * 1024 * 1024:
            fail("err_file")
        else:
            result = importer.import_products(db(), data, g.user["id"])
            audit("csv_import", "products", None, created=result["created"], updated=result["updated"], errors=len(result["errors"]))
    return render_template("admin/import.html", result=result, columns=importer.COLUMNS)


@bp.get("/import/template.csv")
@requires("products")
def import_template():
    return Response(importer.template_csv(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=products-template.csv"})


@bp.route("/inventory", methods=["GET", "POST"])
@requires("inventory")
def inventory():
    if request.method == "POST":
        pid, delta = V.to_int(request.form.get("product_id")), V.to_int(request.form.get("delta"), lo=-100000, hi=100000)
        low = V.to_int(request.form.get("low_stock_at"), lo=0)
        if not pid:
            abort(400)
        try:
            with db().transaction():
                if delta and db().val("SELECT quantity FROM inventory WHERE product_id=$1", pid) is None:
                    raise orders.OrderError("count_first")  # nothing to add to until stock has been entered
                if delta:
                    orders.move_stock(db(), pid, delta, request.form.get("reason", "")[:200] or "manual", g.user["id"])
                    audit("stock", "products", pid, delta=delta)
                if low is not None:
                    db().execute("UPDATE inventory SET low_stock_at=$1 WHERE product_id=$2", low, pid)
            ok()
        except IntegrityError:
            fail()
        except orders.OrderError as exc:
            fail(exc.args[0])
        return redirect(url_for("admin.inventory", q=request.args.get("q")))
    return admin_inventory.manager()


# ---------------------------------------------------------------- orders
def order_filter():
    q, status = request.args.get("q", "").strip(), request.args.get("status", "")
    clauses, params = [], []
    if q:
        params.append(like(q))
        clauses.append(f"(number ILIKE ${len(params)} OR phone ILIKE ${len(params)} OR full_name ILIKE ${len(params)})")
    if status in orders.STATUSES:
        params.append(status)
        clauses.append(f"status = ${len(params)}")
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), params, q, status


@bp.get("/orders")
@requires("orders")
def orders_list():
    where, params, q, status = order_filter()
    page = V.to_int(request.args.get("page"), 1, lo=1) or 1
    rows = db().all(f"SELECT * FROM orders{where} ORDER BY created_at DESC LIMIT 51 OFFSET {(page - 1) * 50}", *params)
    return render_template("admin/orders.html", rows=rows[:50], more=len(rows) > 50, page=page, q=q, status=status, statuses=orders.STATUSES)


@bp.get("/orders.csv")
@requires("orders")
def orders_export():
    where, params, _, _ = order_filter()
    cols = ("number", "created_at", "status", "payment_status", "payment_method", "full_name", "phone", "governorate_code",
            "city", "address", "subtotal", "discount", "shipping_fee", "total")
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(cols)
    for row in db().all(f"SELECT * FROM orders{where} ORDER BY created_at DESC", *params):
        writer.writerow([importer.safe_cell(row[c]) for c in cols])
    audit("export", "orders")
    return Response("﻿" + out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=orders.csv"})


@bp.route("/orders/<int:oid>", methods=["GET", "POST"])
@requires("orders")
def order_detail(oid):
    order = db().one("SELECT * FROM orders WHERE id=$1", oid) or abort(404)
    if request.method == "POST":
        f, action = request.form, request.form.get("action")
        try:
            if action == "status":
                orders.change_status(db(), oid, f.get("status"), f.get("note", "")[:500] or None, g.user["id"])
                audit("status", "orders", oid, status=f.get("status"))
                notify.send(db(), current_app.config, order["email"], f"{translate('mail_status', order['lang'])} {order['number']}",
                            f"{order['number']}: {translate(f.get('status'), order['lang'])}")
            elif action == "shipment" and f.get("carrier", "").strip():
                url = f.get("tracking_url", "").strip()
                db().insert("shipments", {"order_id": oid, "carrier": f["carrier"].strip()[:100],
                                          "tracking_number": f.get("tracking_number", "").strip()[:100] or None,
                                          "tracking_url": url[:500] if url.startswith("https://") else None})
                audit("shipment", "orders", oid)
            elif action == "fee" and V.to_money(f.get("fee")) is not None:
                if not orders.set_shipping_fee(db(), oid, V.to_money(f.get("fee"))):
                    raise orders.OrderError("status_not_allowed")
                audit("shipping_fee", "orders", oid, fee=f.get("fee"))
            elif action in ("paid", "refunded"):
                # Money actually received/returned outside a gateway: needs a reference, is audited.
                reference = f.get("reference", "").strip()[:100]
                expected = "unpaid" if action == "paid" else "paid"
                if not reference or order["payment_status"] not in (expected, "failed" if action == "paid" else expected):
                    raise orders.OrderError("err_required")
                if action == "paid" and order["status"] in ("cancelled", "returned"):
                    raise orders.OrderError("status_not_allowed")
                with db().transaction():
                    db().insert("payments", {"order_id": oid, "provider": "manual", "provider_txn_id": f"{order['number']}:{action}:{reference}",
                                             "amount": order["total"], "status": action, "details": {"by": g.user["email"]}})
                    db().update("orders", "id", oid, {"payment_status": action})
                    audit("payment_" + action, "orders", oid, reference=reference, amount=str(order["total"]))
            else:
                raise orders.OrderError("err_required")
            ok()
        except orders.OrderError as exc:
            fail(exc.args[0])
        except IntegrityError:
            fail()
        return redirect(url_for("admin.order_detail", oid=oid))
    return render_template(
        "admin/order.html", o=order, items=db().all("SELECT * FROM order_items WHERE order_id=$1", oid),
        events=db().all("SELECT * FROM order_events WHERE order_id=$1 ORDER BY id", oid),
        paid=db().all("SELECT * FROM payments WHERE order_id=$1 ORDER BY id", oid),
        moves=db().all("""SELECT m.*, p.sku FROM inventory_movements m JOIN products p ON p.id=m.product_id
            WHERE m.order_id=$1 ORDER BY m.id""", oid),
        shipments=db().all("SELECT * FROM shipments WHERE order_id=$1", oid), next_statuses=orders.TRANSITIONS[order["status"]])


# ---------------------------------------------------------------- customers & wholesale
@bp.get("/customers")
@requires("customers")
def customers():
    q = request.args.get("q", "").strip()
    rows = db().all("""SELECT u.*, r.name role_name, (SELECT count(*) FROM orders o WHERE o.user_id=u.id) n FROM users u
        LEFT JOIN roles r ON r.id=u.role_id WHERE u.email ILIKE $1 OR u.full_name ILIKE $1 OR u.phone ILIKE $1 ORDER BY u.id DESC LIMIT 100""", like(q))
    return render_template("admin/customers.html", rows=rows, q=q)


@bp.route("/customers/<int:uid>", methods=["GET", "POST"])
@requires("customers")
def customer(uid):
    user = db().one("SELECT * FROM users WHERE id=$1", uid) or abort(404)
    owner = has_permission(g.user, "*")
    if user["role_id"] and not owner:
        abort(403)  # staff accounts are managed by owners only
    if request.method == "POST":
        f, action = request.form, request.form.get("action")
        if action == "account":
            pct = V.to_money(f.get("wholesale_discount_pct") or "0")
            data = {"account_type": "wholesale" if f.get("account_type") == "wholesale" else "retail",
                    "wholesale_discount_pct": pct if pct is not None and pct <= 90 else 0}
            if uid != g.user["id"]:
                data["is_active"] = "is_active" in f
                if owner:
                    data["role_id"] = V.to_int(f.get("role_id"))
                if not data["is_active"]:
                    data["session_version"] = user["session_version"] + 1
            db().update("users", "id", uid, data)
            audit("update", "users", uid, **data)
            ok()
        elif action == "price":
            product = db().one("SELECT id FROM products WHERE sku=$1", f.get("sku", "").strip())
            price = V.to_money(f.get("price"))
            if product and price is not None:
                db().execute("""INSERT INTO customer_prices VALUES ($1,$2,$3)
                    ON CONFLICT (user_id, product_id) DO UPDATE SET price=EXCLUDED.price""", uid, product["id"], price)
                audit("customer_price", "users", uid, product=product["id"], price=str(price))
                ok()
            else:
                fail()
        elif action == "delete-price":
            db().execute("DELETE FROM customer_prices WHERE user_id=$1 AND product_id=$2", uid, V.to_int(f.get("product_id"), 0))
        return redirect(url_for("admin.customer", uid=uid))
    return render_template(
        "admin/customer.html", u=user, owner=owner, roles=db().all("SELECT * FROM roles ORDER BY id"),
        orders=db().all("SELECT * FROM orders WHERE user_id=$1 ORDER BY id DESC LIMIT 20", uid),
        prices=db().all("SELECT c.*, p.sku FROM customer_prices c JOIN products p ON p.id=c.product_id WHERE user_id=$1", uid))


@bp.route("/wholesale", methods=["GET", "POST"])
@requires("wholesale")
def wholesale():
    if request.method == "POST":
        row = db().one("SELECT * FROM wholesale_applications WHERE id=$1", V.to_int(request.form.get("id"), 0)) or abort(404)
        status = "approved" if request.form.get("decision") == "approve" else "rejected"
        with db().transaction():
            db().update("wholesale_applications", "id", row["id"], {"status": status})
            db().update("users", "id", row["user_id"], {"account_type": "wholesale" if status == "approved" else "retail"})
            audit("wholesale_" + status, "users", row["user_id"])
        ok()
        return redirect(url_for("admin.wholesale"))
    rows = db().all("""SELECT w.*, u.email FROM wholesale_applications w JOIN users u ON u.id=w.user_id
        ORDER BY w.status<>'pending', w.id DESC LIMIT 100""")
    for r in rows:
        r["files"] = db().all("SELECT * FROM attachments WHERE owner_type='wholesale' AND owner_id=$1", r["id"])
    return render_template("admin/wholesale.html", rows=rows)


@bp.get("/attachment/<int:aid>")
def attachment(aid):
    row = db().one("SELECT * FROM attachments WHERE id=$1", aid) or abort(404)
    if not has_permission(g.user, "requests" if row["owner_type"] == "request" else "wholesale"):
        abort(403)
    audit("download", "attachments", aid)
    return send_from_directory(current_app.private_dir, row["stored_name"], as_attachment=True,
                               download_name=row["original_name"], mimetype=row["mime"])


# ---------------------------------------------------------------- requests & quotations
@bp.get("/requests")
@requires("requests")
def requests_list():
    rows = db().all("SELECT * FROM vin_requests ORDER BY (status='closed'), (status<>'new'), id DESC LIMIT 100")
    return render_template("admin/requests.html", rows=rows,
                           messages=db().all("SELECT * FROM contact_messages ORDER BY id DESC LIMIT 20"))


@bp.route("/requests/<int:rid>", methods=["GET", "POST"])
@requires("requests")
def request_detail(rid):
    row = db().one("SELECT * FROM vin_requests WHERE id=$1", rid) or abort(404)
    email = db().val("SELECT email FROM users WHERE id=$1", row["user_id"]) if row["user_id"] else None
    if request.method == "POST":
        f = request.form
        if f.get("action") == "quote":
            if not has_permission(g.user, "quotations"):
                abort(403)
            amount, details = V.to_money(f.get("amount")), f.get("details", "").strip()[:4000]
            try:
                valid = date.fromisoformat(f["valid_until"]) if f.get("valid_until") else None
            except ValueError:
                valid = None
            if amount is None or not details:
                fail("err_required")
            else:
                token = secrets.token_urlsafe(24)
                with db().transaction():
                    qid = db().insert("quotations", {"number": orders.new_number("QT"), "request_id": rid, "user_id": row["user_id"],
                                                     "details": details, "amount": amount, "valid_until": valid, "token": token})
                    db().update("vin_requests", "id", rid, {"status": "quoted"})
                    audit("quotation", "quotations", qid, request=rid, amount=str(amount))
                notify.send(db(), current_app.config, email, f"{translate('mail_quote', 'ar')} {row['number']}",
                            current_app.config["SITE_URL"] + url_for("shop.quote", token=token, lang="ar"))
                ok()
        else:
            status = f.get("status") if f.get("status") in ("new", "checking", "quoted", "closed") else row["status"]
            db().update("vin_requests", "id", rid, {"status": status, "admin_notes": f.get("admin_notes", "")[:4000] or None,
                                                     "reply": f.get("reply", "")[:4000] or None})
            audit("update", "vin_requests", rid, status=status)
            ok()
        return redirect(url_for("admin.request_detail", rid=rid))
    return render_template(
        "admin/request.html", r=row, email=email,
        files=db().all("SELECT * FROM attachments WHERE owner_type='request' AND owner_id=$1", rid),
        quotes=db().all("SELECT * FROM quotations WHERE request_id=$1 ORDER BY id DESC", rid),
        site=current_app.config["SITE_URL"])


@bp.get("/quotations")
@requires("quotations")
def quotations():
    return render_template("admin/quotations.html", rows=db().all("""SELECT q.*, r.number request_number, r.phone, r.id rid
        FROM quotations q LEFT JOIN vin_requests r ON r.id=q.request_id ORDER BY q.id DESC LIMIT 100"""), site=current_app.config["SITE_URL"])


# ---------------------------------------------------------------- settings
SETTING_KEYS = ("store_name_ar", "store_name_en", "announcement_ar", "announcement_en", "whatsapp_number", "phone", "email",
                "address_ar", "address_en", "hero_title_ar", "hero_title_en", "hero_text_ar", "hero_text_en", "bank_details")


@bp.route("/settings", methods=["GET", "POST"])
@requires("settings")
def settings():
    if request.method == "POST":
        values = {k: request.form.get(k, "").strip()[:2000] for k in SETTING_KEYS}
        number = values["whatsapp_number"] = V.digits(values["whatsapp_number"]).replace("+", "").replace(" ", "")
        if number and not (number.isdigit() and 10 <= len(number) <= 15):
            fail("err_phone")
            return redirect(url_for("admin.settings"))
        upload = request.files.get("hero_image")
        if upload and upload.filename:
            try:
                values["hero_image"] = url_for("media", name=files.save_public_image(upload, current_app.public_dir, 2200))
            except files.UploadError:
                fail("err_file")
        elif request.form.get("remove_hero"):
            values["hero_image"] = ""
        for key, value in values.items():
            db().execute("INSERT INTO settings VALUES ($1,$2) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value", key, value)
        audit("update", "settings")
        ok()
        return redirect(url_for("admin.settings"))
    return render_template("admin/settings.html", keys=SETTING_KEYS)


from . import admin_inventory  # noqa: E402  (registers routes on bp)
