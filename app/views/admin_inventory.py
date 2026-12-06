"""Inventory manager, bulk changes, Excel import and price publication."""
import csv
import io
from decimal import Decimal, InvalidOperation

from flask import Response, abort, current_app, flash, g, redirect, render_template, request, url_for
from openpyxl import Workbook

from .. import validators as V
from ..security import audit, has_permission, requires
from ..services import catalog, inventory, orders
from ..services.importer import safe_cell
from .admin import bp, db, fail, ok

PER_PAGE = 50
ADMIN_SORTS = ("code", "price_asc", "price_desc", "newest")
REVIEW = {"translation": "p.translation_review", "category": "p.category_review"}
# action -> (permission, needs a value, label key)
ACTIONS = {
    "price_percent": ("products", True, "bulk_price_percent"), "price_multiply": ("products", True, "bulk_price_multiply"),
    "price_set": ("products", True, "bulk_price_set"), "discount_percent": ("products", True, "bulk_discount"),
    "discount_clear": ("products", False, "bulk_discount_clear"), "stock_set": ("inventory", True, "bulk_stock_set"),
    "stock_unverified": ("inventory", False, "bulk_stock_unverified"), "available": ("inventory", False, "bulk_available"),
    "temporarily_out": ("inventory", False, "temporarily_out"), "unavailable": ("inventory", False, "unavailable"),
    "discontinued": ("inventory", False, "bulk_discontinued"), "auto_on": ("products", False, "bulk_auto_on"),
    "auto_off": ("products", False, "bulk_auto_off"), "set_category": ("products", True, "bulk_set_category"), "reviewed_translation": ("products", False, "bulk_reviewed_translation"),
    "reviewed_category": ("products", False, "bulk_reviewed_category"), "show": ("products", False, "bulk_show"),
    "hide": ("products", False, "bulk_hide"), "archive": ("products", False, "bulk_archive"),
    "restore": ("products", False, "bulk_restore"),
}


def filtered(args):
    w = catalog.build_filters({k: args.get(k, "") for k in ("q", "category", "manufacturer", "stock")}, True, active_only=False)
    if args.get("review") in REVIEW:
        w.add(REVIEW[args["review"]])
    if args.get("stock") != "archived":
        w.add("p.archived_at IS NULL")
    return w


def manager():
    args = request.args
    w = filtered(args)
    total = db().val(f"SELECT count(*) {catalog._BASE}{w.sql}", *w.params)
    pages = max(1, -(-total // PER_PAGE))
    page = min(V.to_int(args.get("page"), 1, lo=1) or 1, pages)
    sort = args.get("sort") if args.get("sort") in ADMIN_SORTS else "code"
    rows = db().all(f"SELECT {catalog._COLS} {catalog._BASE}{w.sql} ORDER BY {catalog.SORTS[sort]} "
                    f"LIMIT {PER_PAGE} OFFSET {(page - 1) * PER_PAGE}", *w.params)
    for row in rows:
        row["state"] = catalog.stock_state(row)
        row["visible"] = bool(row["is_active"] and not row["archived_at"] and row["availability"] == "available"
                              and row["stock_verified"] and row["quantity"] > 0)
    moves = db().all("SELECT m.*, p.sku FROM inventory_movements m JOIN products p ON p.id=m.product_id ORDER BY m.id DESC LIMIT 20")
    return render_template(
        "admin/inventory.html", rows=rows, total=total, page=page, pages=pages, sort=sort, sorts=ADMIN_SORTS, moves=moves,
        manufacturers=catalog.manufacturers(db(), active_only=False), states=list(catalog.STOCK_FILTERS),
        categories=db().all("SELECT * FROM categories ORDER BY sort, id"), mode=catalog.flags(db()),
        actions={k: v for k, v in ACTIONS.items() if has_permission(g.user, v[0])})


def _decimal(text, low, high):
    try:
        value = Decimal(V.digits(text or "").strip())
    except (InvalidOperation, ValueError):
        return None
    return value if value.is_finite() and low <= value <= high else None


def _bulk_value(action, raw):
    if action == "price_percent":
        return _decimal(raw, Decimal("-90"), Decimal("500"))
    if action == "price_multiply":
        return _decimal(raw, Decimal("0.000001"), Decimal("100000"))
    if action == "price_set":
        return _decimal(raw, Decimal("0.01"), Decimal("100000000"))
    if action == "discount_percent":
        return _decimal(raw, Decimal("1"), Decimal("90"))
    if action == "stock_set":
        return V.to_int(raw, lo=0, hi=1_000_000)
    if action == "set_category":
        return db().val("SELECT id FROM categories WHERE id=$1", V.to_int(raw, 0))
    return True


def _apply(action, value, pid):
    if action in ("price_percent", "price_multiply", "price_set"):
        old = db().one("SELECT price, sale_price FROM products WHERE id=$1 FOR UPDATE", pid)
        factor = 1 + value / 100 if action == "price_percent" else value
        price = value if action == "price_set" else old["price"] * factor
        price = max(price.quantize(Decimal("0.01")), Decimal("0.01"))
        sale = old["sale_price"] if old["sale_price"] is not None and old["sale_price"] < price else None
        db().update("products", "id", pid, {"price": price, "sale_price": sale})
    elif action == "discount_percent":
        db().execute("""UPDATE products SET sale_price = NULLIF(round(price * (100 - $1::numeric) / 100, 2), price) WHERE id=$2""", value, pid)
    elif action == "discount_clear":
        db().execute("UPDATE products SET sale_price=NULL WHERE id=$1", pid)
    elif action == "stock_set":
        orders.set_stock(db(), pid, value, "bulk update", g.user["id"])
    elif action == "stock_unverified":
        orders.set_stock(db(), pid, None, "marked not entered", g.user["id"])
    elif action in ("available", "temporarily_out", "unavailable", "discontinued"):
        db().update("products", "id", pid, {"availability": action})
    elif action == "set_category":
        db().update("products", "id", pid, {"category_id": value, "category_review": False})
    elif action == "reviewed_translation":
        # A product without an English name still needs one.
        db().execute("""UPDATE products SET translation_review=false WHERE id=$1
            AND EXISTS (SELECT 1 FROM product_translations t WHERE t.product_id=$1 AND t.lang='en' AND t.name<>'')""", pid)
    elif action == "reviewed_category":
        db().execute("UPDATE products SET category_review=false WHERE id=$1 AND category_id <> "
                     "(SELECT id FROM categories WHERE slug='uncategorized')", pid)
    elif action in ("show", "hide"):
        db().update("products", "id", pid, {"is_active": action == "show"})
    elif action in ("auto_on", "auto_off"):
        db().update("products", "id", pid, {"auto_publish": action == "auto_on"})
    elif action == "archive":
        db().execute("UPDATE products SET archived_at=COALESCE(archived_at, now()), is_featured=false WHERE id=$1", pid)
    elif action == "restore":  # comes back hidden, to be checked before it is published
        db().execute("UPDATE products SET archived_at=NULL, is_active=false WHERE id=$1 AND archived_at IS NOT NULL", pid)
    db().execute("UPDATE products SET updated_at=now() WHERE id=$1", pid)


@bp.post("/bulk")
@requires("inventory")
def bulk():
    f = request.form
    action = f.get("action")
    if action not in ACTIONS:
        fail("choose_action")
        return redirect(url_for("admin.inventory", **request.args))
    permission, needs_value, label = ACTIONS[action]
    if not has_permission(g.user, permission):
        abort(403)
    value = _bulk_value(action, f.get("value_category") if action == "set_category" else f.get("value"))
    if f.get("scope") == "filtered":
        w = filtered(request.args)
        ids = [r["id"] for r in db().all(f"SELECT p.id {catalog._BASE}{w.sql} ORDER BY p.sku", *w.params)]
    else:
        ids = [i for i in (V.to_int(x) for x in f.getlist("ids")) if i]
    if not ids:
        fail("nothing_selected")
    elif needs_value and value is None:
        fail("err_value")
    elif not f.get("confirm"):
        marks = ",".join(f"${i}" for i in range(1, len(ids[:20]) + 1))
        sample = db().all(f"""SELECT p.sku, p.price, t.name FROM products p LEFT JOIN product_translations t
            ON t.product_id=p.id AND t.lang='ar' WHERE p.id IN ({marks}) ORDER BY p.sku""", *ids[:20])
        return render_template("admin/bulk_confirm.html", ids=ids, sample=sample, action=action, label=label,
                               value=f.get("value") if needs_value and action != "set_category" else None,
                               value_category=f.get("value_category"),
                               category=db().one("SELECT * FROM categories WHERE id=$1", value) if action == "set_category" else None)
    else:
        with db().transaction():
            for pid in ids:
                if db().one("SELECT 1 FROM products WHERE id=$1", pid):
                    _apply(action, value, pid)
            audit("bulk_" + action, "products", None, count=len(ids), value=str(value), ids=ids[:500])
        flash(f"{current_app.t('bulk_done')}: {len(ids)}", "ok")
    return redirect(url_for("admin.inventory", **request.args))


@bp.post("/stock-entry")
@requires("inventory")
def stock_entry():
    """Counted quantities typed into the inventory table. Empty boxes are left alone."""
    entries = {}
    for key, raw in request.form.items():
        if key.startswith("count_") and raw.strip():
            pid, quantity = V.to_int(key[6:]), V.to_int(V.digits(raw).strip(), lo=0, hi=1_000_000)
            if pid is None or quantity is None:
                fail("err_value")
                return redirect(url_for("admin.inventory", **request.args))
            entries[pid] = quantity
    if not entries:
        fail("nothing_selected")
    else:
        with db().transaction():
            for pid in sorted(entries):
                if db().one("SELECT 1 FROM products WHERE id=$1", pid):
                    orders.set_stock(db(), pid, entries[pid], "stock count", g.user["id"])
            audit("stock_count", "products", None, counts=entries)
        flash(f"{current_app.t('bulk_done')}: {len(entries)}", "ok")
    return redirect(url_for("admin.inventory", **request.args))


EXPORT_COLUMNS = ("sku", "supplier_code", "manufacturer", "name_ar", "name_en", "category_slug", "price", "sale_price",
                  "availability", "stock_verified", "quantity", "is_active", "auto_publish", "translation_review",
                  "category_review", "original_manufacturer", "original_name", "original_price")


def export_rows():
    w = filtered(request.args)
    rows = db().all(f"""SELECT {catalog._COLS}, s.code supplier_code, s.original_manufacturer, s.original_name, s.original_price
        {catalog._BASE} LEFT JOIN product_sources s ON s.product_id=p.id{w.sql} ORDER BY p.sku""", *w.params)
    for r in rows:
        if not r["stock_verified"]:
            r["quantity"] = None  # stock not entered is blank, not zero
    audit("export", "products")
    return rows


@bp.get("/inventory/export.csv")
@requires("inventory")
def inventory_export():
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(EXPORT_COLUMNS)
    for r in export_rows():
        writer.writerow([safe_cell(r[c]) for c in EXPORT_COLUMNS])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=inventory.csv"})


@bp.get("/inventory/export.xlsx")
@requires("inventory")
def inventory_export_xlsx():
    book = Workbook()
    sheet = book.active
    sheet.title = "Inventory"
    sheet.append(EXPORT_COLUMNS)
    numbers = ("price", "sale_price", "quantity", "original_price")
    for r in export_rows():
        sheet.append([r[c] if c in numbers else safe_cell(r[c]) for c in EXPORT_COLUMNS])
    out = io.BytesIO()
    book.save(out)
    return Response(out.getvalue(), mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=inventory.xlsx"})


@bp.get("/movements")
@requires("inventory")
def movements():
    q = request.args.get("q", "").strip()[:80]
    page = V.to_int(request.args.get("page"), 1, lo=1) or 1
    where, params = (" WHERE p.sku=$1", [q]) if q else ("", [])
    rows = db().all(f"""SELECT m.*, p.sku, u.email, o.number order_number FROM inventory_movements m
        JOIN products p ON p.id=m.product_id LEFT JOIN users u ON u.id=m.user_id LEFT JOIN orders o ON o.id=m.order_id{where}
        ORDER BY m.id DESC LIMIT 101 OFFSET {(page - 1) * 100}""", *params)
    return render_template("admin/movements.html", rows=rows[:100], more=len(rows) > 100, page=page, q=q)


@bp.route("/manufacturers", methods=["GET", "POST"])
@requires("products")
def manufacturers():
    """Manufacturers are the names on the products; renaming one renames (or merges) it everywhere."""
    if request.method == "POST":
        old = request.form.get("old", "").strip()
        new = " ".join(request.form.get("new", "").split())[:120]
        if not (old and new):
            fail("err_required")
        else:
            count = db().execute("UPDATE products SET manufacturer=$1, updated_at=now() WHERE btrim(manufacturer)=$2", new, old)
            audit("manufacturer_rename", "products", None, old=old, new=new, count=count)
            flash(f"{current_app.t('bulk_done')}: {count}", "ok")
        return redirect(url_for("admin.manufacturers"))
    return render_template("admin/manufacturers.html", rows=db().all(
        "SELECT btrim(manufacturer) name, count(*) n FROM products GROUP BY 1 ORDER BY 1"))


@bp.route("/import-inventory", methods=["GET", "POST"])
@requires("products")
def import_inventory():
    if not has_permission(g.user, "inventory"):
        abort(403)
    if request.method == "POST":
        upload = request.files.get("file")
        name = (upload.filename or "") if upload else ""
        try:
            if not name.lower().endswith(".xlsx"):
                raise inventory.FileError("imp_bad_file", "")
            data = upload.read(inventory.MAX_BYTES + 1)
            import_id = inventory.preview(db(), data, name, g.user["id"], "overwrite" in request.form)
        except inventory.FileError as exc:
            flash(f"{current_app.t(exc.args[0])} {exc.args[1]}".strip(), "error")
        else:
            audit("import_preview", "imports", import_id, filename=name)
            return redirect(url_for("admin.import_detail", import_id=import_id))
    return render_template("admin/import_inventory.html")


@bp.get("/imports")
@requires("products")
def imports():
    return render_template("admin/imports.html", rows=db().all(
        "SELECT i.*, u.email FROM imports i LEFT JOIN users u ON u.id=i.user_id ORDER BY i.id DESC LIMIT 100"))


@bp.route("/imports/<int:import_id>", methods=["GET", "POST"])
@requires("products")
def import_detail(import_id):
    record = db().one("SELECT * FROM imports WHERE id=$1", import_id) or abort(404)
    if request.method == "POST":
        if not has_permission(g.user, "inventory"):
            abort(403)
        if request.form.get("decision") == "commit":
            try:
                result = inventory.commit(db(), import_id, g.user["id"])
                audit("import_commit", "imports", import_id, **result)
                ok("import_done")
            except inventory.FileError as exc:
                fail(exc.args[0])
        elif record["status"] == "previewed":
            db().update("imports", "id", import_id, {"status": "cancelled"})
            ok()
        return redirect(url_for("admin.import_detail", import_id=import_id))
    show = request.args.get("show", "all")
    clause = " AND (action IN ('skip','error') OR message IS NOT NULL)" if show == "problems" else ""
    rows = db().all(f"SELECT * FROM import_rows WHERE import_id=$1{clause} ORDER BY row_no", import_id)
    for r in rows:
        r["details"] = inventory.describe(r["message"], g.lang)
    return render_template("admin/import_detail.html", r=record, rows=rows, show=show)


@bp.get("/imports/<int:import_id>/report.csv")
@requires("products")
def import_report(import_id):
    db().one("SELECT 1 FROM imports WHERE id=$1", import_id) or abort(404)
    return Response(inventory.report_csv(db(), import_id), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=import-{import_id}.csv"})


@bp.post("/publication")
@requires("settings")
def publication():
    f = request.form
    if f.get("action") == "publish":
        if not f.get("confirm_currency"):
            fail("confirm_currency_required")
        else:
            db().execute("UPDATE settings SET value='1' WHERE key='prices_published'")
            audit("prices_published", "settings", None, currency="EGP")
            ok("prices_now_public")
    elif f.get("action") == "unpublish":
        db().execute("UPDATE settings SET value='' WHERE key='prices_published'")
        audit("prices_hidden", "settings")
        ok()
    elif f.get("action") == "limit":
        value = V.to_int(f.get("max_order_qty"), lo=1, hi=catalog.WHOLESALE_MAX)
        if value is None:
            fail("err_value")
        else:
            db().execute("UPDATE settings SET value=$1 WHERE key='max_order_qty'", str(value))
            audit("max_order_qty", "settings", None, value=value)
            ok()
    return redirect(url_for("admin.settings"))
