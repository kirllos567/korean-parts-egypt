from datetime import date
from xml.sax.saxutils import escape as xml

from flask import Blueprint, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request, session, url_for

from .. import validators as V
from ..i18n import LANGS
from ..security import login_required, rate_limit, safe_next
from ..services import catalog, files, notify, orders

bp = Blueprint("shop", __name__)
REQUEST_KINDS = ("vin", "part", "compatibility", "quote", "bulk", "delivery")
BUSINESS_TYPES = ("workshop", "garage", "mechanic", "retailer", "fleet", "other")
FUELS = ("petrol", "diesel", "lpg", "cng", "hybrid", "electric")


def db():
    return current_app.db


def brands():
    return db().all("SELECT * FROM brands WHERE is_active ORDER BY sort, id")


def models():
    return db().all("""SELECT m.*, b.slug brand_slug, b.name_ar brand_ar, b.name_en brand_en FROM vehicle_models m
        JOIN brands b ON b.id=m.brand_id WHERE b.is_active ORDER BY b.sort, m.name_en""")


@bp.get("/")
def home():
    sections = [r["key"] for r in db().all("SELECT key FROM homepage_sections WHERE enabled ORDER BY sort, id")]

    def products(args, limit=4):
        return catalog.search(db(), args, g.user, per_page=limit)[0]

    best = catalog.by_ids(db(), [r["id"] for r in db().all(
        "SELECT id FROM shop_products WHERE sales_count > 0 ORDER BY sales_count DESC LIMIT 4")], g.user)
    featured = catalog.by_ids(db(), [r["id"] for r in db().all(
        "SELECT id FROM shop_products WHERE is_featured ORDER BY updated_at DESC LIMIT 8")], g.user)
    return render_template(
        "shop/home.html", sections=sections, brands=brands(), models=models(),
        popular=[m for m in models() if m["is_popular"]],
        categories=db().all("""SELECT c.*, (SELECT count(*) FROM shop_products p WHERE p.category_id=c.id) n
            FROM categories c WHERE is_active AND slug <> 'uncategorized' ORDER BY sort, id"""),
        best=best, featured=featured, newest=products({}, 8), genuine=products({"authenticity": "genuine_oem"}),
        aftermarket=products({"authenticity": "aftermarket"}),
        reviews=db().all("""SELECT r.rating, r.body, u.full_name, p.slug, t.name product FROM reviews r JOIN users u ON u.id=r.user_id
            JOIN shop_products p ON p.id=r.product_id JOIN product_translations t ON t.product_id=p.id AND t.lang=$1
            WHERE r.status='approved' AND NOT p.is_sample ORDER BY r.created_at DESC LIMIT 3""", g.lang))


@bp.get("/catalog")
def catalog_page():
    products, total, page, pages = catalog.search(db(), request.args, g.user)
    published = catalog.flags(db())["published"]
    # Vehicle-brand and fitment filters are only offered once there is verified data behind them.
    has_brands = db().one("SELECT 1 FROM shop_products WHERE brand_id IS NOT NULL")
    has_fitment = db().one("SELECT 1 FROM product_compatibility WHERE verified")
    return render_template("shop/catalog.html", products=products, total=total, page=page, pages=pages,
                           brands=brands() if has_brands else [], models=models() if has_fitment else [],
                           manufacturers=catalog.manufacturers(db()),
                           sorts=[s for s in catalog.SORTS if published or s not in catalog.PRICE_SORTS])


@bp.get("/product/<slug>")
def product(slug):
    p = catalog.by_slug(db(), slug, g.user) or abort(404)
    related_ids = [r["id"] for r in db().all(
        "SELECT id FROM shop_products WHERE category_id=$1 AND id<>$2 ORDER BY sales_count DESC LIMIT 4", p["category_id"], p["id"])]
    reviews = db().all("""SELECT r.*, u.full_name FROM reviews r JOIN users u ON u.id=r.user_id
        WHERE product_id=$1 AND status='approved' ORDER BY created_at DESC""", p["id"])
    can_review = bool(g.user and db().one("""SELECT 1 FROM order_items i JOIN orders o ON o.id=i.order_id
        WHERE o.user_id=$1 AND i.product_id=$2 AND o.status='delivered'""", g.user["id"], p["id"]))
    return render_template(
        "shop/product.html", p=p, reviews=reviews, can_review=can_review, fitment=catalog.fitment(db(), p["id"]),
        images=db().all("SELECT * FROM product_images WHERE product_id=$1 ORDER BY sort, id", p["id"]),
        numbers=db().all("SELECT * FROM oem_numbers WHERE product_id=$1 AND (kind='primary' OR verified) ORDER BY kind<>'primary', id", p["id"]),
        related=catalog.by_ids(db(), related_ids, g.user),
        absolute=current_app.config["SITE_URL"])


@bp.post("/product/<slug>/review")
@login_required
def review(slug):
    p = catalog.by_slug(db(), slug) or abort(404)
    rating, body = V.to_int(request.form.get("rating"), lo=1, hi=5), request.form.get("body", "").strip()[:1500]
    bought = db().one("""SELECT 1 FROM order_items i JOIN orders o ON o.id=i.order_id
        WHERE o.user_id=$1 AND i.product_id=$2 AND o.status='delivered'""", g.user["id"], p["id"])
    if not bought:
        abort(403)
    if rating and body:
        db().execute("""INSERT INTO reviews (product_id, user_id, rating, body) VALUES ($1,$2,$3,$4)
            ON CONFLICT (product_id, user_id) DO UPDATE SET rating=EXCLUDED.rating, body=EXCLUDED.body, status='pending'""",
                     p["id"], g.user["id"], rating, body)
        flash(current_app.t("review_sent"), "ok")
    return redirect(url_for("shop.product", slug=slug))


@bp.get("/oem")
def oem():
    q = request.args.get("q", "").strip()[:60]
    norm, products = catalog.oem_lookup(db(), q, g.user) if q else ("", [])
    # A supplier code is not an OEM number; offer it separately and say so.
    by_code = catalog.by_ids(db(), [r["id"] for r in db().all(
        """SELECT p.id FROM shop_products p LEFT JOIN product_sources s ON s.product_id=p.id
           WHERE upper(p.sku)=upper($1) OR s.code=$1 LIMIT 10""", q)], g.user) if q and not products else []
    return render_template("shop/oem.html", q=q, norm=norm, products=products, by_code=by_code)


@bp.get("/api/suggest")
def suggest():
    q = request.args.get("q", "").strip()[:60]
    if len(q) < 2:
        return jsonify([])
    rows = catalog.search(db(), {"q": q, "sort": "popular"}, g.user, per_page=6)[0]
    return jsonify([{"name": r.get(f"name_{g.lang}") or r.get("name_ar") or r.get("name_en"), "oem": r["oem_number"] or r["sku"],
                     "url": url_for("shop.product", slug=r["slug"])} for r in rows])


@bp.get("/vehicle")
def vehicle():
    """Cascading selector. Works with plain GET submits; JavaScript auto-submits."""
    a = request.args
    brand = db().one("SELECT * FROM brands WHERE slug=$1 AND is_active", a.get("brand", ""))
    model_list = db().all("SELECT * FROM vehicle_models WHERE brand_id=$1 ORDER BY name_en", brand["id"]) if brand else []
    model = next((m for m in model_list if str(m["id"]) == a.get("model")), None)
    variants = db().all("""SELECT v.*, g.name generation FROM vehicles v LEFT JOIN vehicle_generations g ON g.id=v.generation_id
        WHERE v.model_id=$1 ORDER BY year_from, engine""", model["id"]) if model else []
    years = sorted({y for v in variants for y in range(v["year_from"], (v["year_to"] or date.today().year) + 1)}, reverse=True)
    year = V.to_int(a.get("year"))
    pool = [v for v in variants if year and v["year_from"] <= year <= (v["year_to"] or 2100)]
    steps, chosen = [], {}
    for field in ("generation", "engine", "fuel", "transmission"):
        options = sorted({v[field] for v in pool if v[field]})
        if not options:
            continue
        value = a.get(field) if a.get(field) in options else (options[0] if len(options) == 1 else "")
        steps.append((field, options, value))
        if not value:
            break
        chosen[field] = value
        pool = [v for v in pool if v[field] == value]
    complete = bool(pool) and all(value for _, _, value in steps)
    products = []
    if complete:
        ids = [r["product_id"] for r in db().all(
            f"SELECT DISTINCT product_id FROM product_compatibility WHERE verified AND vehicle_id IN ({','.join(str(int(v['id'])) for v in pool)})")]
        products = catalog.by_ids(db(), ids, g.user)
    return render_template("shop/vehicle.html", brands=brands(), brand=brand, models=model_list, model=model, years=years,
                           year=year, steps=steps, complete=complete, products=products, matches=pool if complete else [],
                           has_variants=bool(variants))


@bp.post("/vehicle/save")
@login_required
def save_vehicle():
    vid = V.to_int(request.form.get("vehicle_id"))
    if vid and db().one("SELECT 1 FROM vehicles WHERE id=$1", vid):
        db().execute("INSERT INTO saved_vehicles (user_id, vehicle_id) VALUES ($1,$2) ON CONFLICT DO NOTHING", g.user["id"], vid)
        flash(current_app.t("saved_ok"), "ok")
    return redirect(url_for("account.vehicles"))


@bp.route("/request", methods=["GET", "POST"])
def service_request():
    source = request.form if request.method == "POST" else request.args
    kind = source.get("kind") if source.get("kind") in REQUEST_KINDS else "vin"
    product_id = V.to_int(source.get("product"))
    product = (catalog.by_ids(db(), [product_id], g.user) or [None])[0] if product_id else None
    error, done = None, None
    if request.method == "POST":
        rate_limit("request", 8, 3600)
        f = {k: request.form.get(k, "").strip() for k in
             ("full_name", "vin", "brand", "model", "year", "engine", "part_needed", "part_number", "notes", "phone", "whatsapp")}
        phone = V.egypt_phone(f["phone"])
        wa = V.egypt_phone(f["whatsapp"]) if f["whatsapp"] else None
        vin = V.vin(f["vin"]) if f["vin"] else None
        if not f["part_needed"]:
            error = "err_required"
        elif not phone or (f["whatsapp"] and not wa):
            error = "err_phone"
        elif f["vin"] and not vin:
            error = "err_vin"
        else:
            try:
                prepared = files.prepare_attachments(request.files.getlist("files"))
            except files.UploadError:
                error = "err_file"
        if not error:
            number = orders.new_number("RQ")
            with db().transaction():
                rid = db().insert("vin_requests", {
                    "number": number, "user_id": g.user["id"] if g.user else None, "kind": kind,
                    "product_id": product["id"] if product else None, "full_name": f["full_name"][:100] or None, "vin": vin,
                    "brand": f["brand"][:60] or None, "model": f["model"][:60] or None, "year": V.to_int(f["year"], lo=1980, hi=2100),
                    "engine": f["engine"][:80] or None, "part_needed": f["part_needed"][:4000],
                    "part_number": f["part_number"][:80] or None, "notes": f["notes"][:2000] or None,
                    "phone": phone, "whatsapp": wa})
                files.store_attachments(db(), current_app.private_dir, prepared, "request", rid)
            notify.send(db(), current_app.config, g.settings.get("email"), f"New request {number}",
                        f"Request {number} ({kind}) from {phone}")
            done = {"number": number, "message": " | ".join(filter(None, [
                current_app.t("wa_vin"), number, vin, f["brand"], f["model"], f["year"], f["part_needed"][:200], f["part_number"]]))}
        else:
            flash(current_app.t(error), "error")
    return render_template("shop/request.html", kind=kind, product=product, done=done, brands=brands(), kinds=REQUEST_KINDS)


@bp.route("/quote/<token>", methods=["GET", "POST"])
def quote(token):
    q = db().one("SELECT * FROM quotations WHERE token=$1", token) or abort(404)
    expired = bool(q["valid_until"] and q["valid_until"] < date.today())
    if request.method == "POST" and q["status"] == "sent" and not expired:
        answer = "accepted" if request.form.get("answer") == "accept" else "declined"
        db().execute("UPDATE quotations SET status=$1 WHERE id=$2", answer, q["id"])
        return redirect(url_for("shop.quote", token=token))
    return render_template("shop/quote.html", q=q, expired=expired)


@bp.route("/wholesale", methods=["GET", "POST"])
def wholesale():
    application = db().one("SELECT * FROM wholesale_applications WHERE user_id=$1 ORDER BY id DESC LIMIT 1", g.user["id"]) if g.user else None
    if request.method == "POST":
        if not g.user:
            return redirect(url_for("account.login", next=request.path))
        rate_limit("wholesale", 5, 3600)
        f = {k: request.form.get(k, "").strip() for k in ("business_name", "business_type", "governorate_code", "address", "phone", "tax_id", "notes")}
        gov = db().one("SELECT code FROM governorates WHERE code=$1", f["governorate_code"])
        phone = V.egypt_phone(f["phone"])
        error = None
        if application and application["status"] != "rejected":
            error = "err_value"
        elif not (f["business_name"] and f["address"] and gov and f["business_type"] in BUSINESS_TYPES):
            error = "err_required"
        elif not phone:
            error = "err_phone"
        else:
            try:
                prepared = files.prepare_attachments(request.files.getlist("files"))
            except files.UploadError:
                error = "err_file"
        if error:
            flash(current_app.t(error), "error")
        else:
            with db().transaction():
                aid = db().insert("wholesale_applications", {
                    "user_id": g.user["id"], "business_name": f["business_name"][:150], "business_type": f["business_type"],
                    "governorate_code": gov["code"], "address": f["address"][:300], "phone": phone,
                    "tax_id": f["tax_id"][:60] or None, "notes": f["notes"][:2000] or None})
                files.store_attachments(db(), current_app.private_dir, prepared, "wholesale", aid)
            flash(current_app.t("saved_ok"), "ok")
            return redirect(url_for("shop.wholesale"))
    return render_template("shop/wholesale.html", application=application, types=BUSINESS_TYPES,
                           governorates=db().all("SELECT * FROM governorates ORDER BY id"))


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        rate_limit("contact", 5, 3600)
        name, phone, message = (request.form.get(k, "").strip() for k in ("name", "phone", "message"))
        if not (name and message):
            flash(current_app.t("err_required"), "error")
        elif not V.egypt_phone(phone):
            flash(current_app.t("err_phone"), "error")
        else:
            db().insert("contact_messages", {"name": name[:100], "phone": V.egypt_phone(phone), "message": message[:3000]})
            flash(current_app.t("message_sent"), "ok")
            return redirect(url_for("shop.contact"))
    return render_template("shop/contact.html")


@bp.get("/info/<slug>")
def info(slug):
    page = db().one("SELECT * FROM pages WHERE slug=$1", slug) or abort(404)
    return render_template("shop/page.html", page=page)


@bp.post("/newsletter")
def newsletter():
    rate_limit("newsletter", 5, 3600)
    address = V.email(request.form.get("email"))
    if address:
        db().execute("INSERT INTO newsletter (email, lang) VALUES ($1,$2) ON CONFLICT DO NOTHING", address, g.lang)
        flash(current_app.t("subscribed"), "ok")
    else:
        flash(current_app.t("err_email"), "error")
    return redirect(url_for("shop.home"))


@bp.post("/currency")
def currency():
    code = request.form.get("code", "")
    if db().one("SELECT 1 FROM currencies WHERE code=$1 AND enabled", code):
        session["currency"] = code
    return redirect(safe_next(request.form.get("next"), url_for("shop.home")))


def register_root(app):
    @app.get("/robots.txt")
    def robots():
        lines = ["User-agent: *"]
        for lang in LANGS:
            lines += [f"Disallow: /{lang}/{p}" for p in ("admin", "account", "cart", "checkout", "quote", "order", "track", "reset")]
        lines.append(f"Sitemap: {app.config['SITE_URL']}/sitemap.xml")
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        base = app.config["SITE_URL"]
        paths = ["", "catalog", "oem", "vehicle", "request", "wholesale", "contact"]
        paths += [f"info/{r['slug']}" for r in app.db.all("SELECT slug FROM pages")]
        # Sample products are never offered to search engines.
        paths += [f"product/{r['slug']}" for r in app.db.all("SELECT slug FROM shop_products WHERE NOT is_sample")]
        urls = []
        for path in paths:
            alternates = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{xml(f"{base}/{l}/{path}")}"/>' for l in LANGS)
            urls += [f"<url><loc>{xml(f'{base}/{l}/{path}')}</loc>{alternates}</url>" for l in LANGS]
        return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                        'xmlns:xhtml="http://www.w3.org/1999/xhtml">' + "".join(urls) + "</urlset>", mimetype="application/xml")
