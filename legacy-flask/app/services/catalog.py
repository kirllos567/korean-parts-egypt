from ..text import search_terms
from ..validators import normalize_oem, to_int, to_money
from .pricing import unit_price

PER_PAGE = 12
SORTS = {"newest": "p.created_at DESC, p.id DESC", "popular": "p.sales_count DESC, p.id DESC", "code": "p.sku",
         "price_asc": "COALESCE(p.sale_price,p.price), p.id", "price_desc": "COALESCE(p.sale_price,p.price) DESC, p.id"}
PRICE_SORTS = ("price_asc", "price_desc")
# "OEM (FC10A)" and "OEM " are filtered together; the stored name is never changed.
MFR = r"upper(btrim(regexp_replace(p.manufacturer, '\s*\(.*\)\s*$', '')))"
WHOLESALE_MAX = 999

_BASE = """FROM products p
 JOIN categories c ON c.id = p.category_id LEFT JOIN brands b ON b.id = p.brand_id
 LEFT JOIN inventory i ON i.product_id = p.id
 LEFT JOIN product_translations ta ON ta.product_id = p.id AND ta.lang = 'ar'
 LEFT JOIN product_translations te ON te.product_id = p.id AND te.lang = 'en'"""

# Storefront queries only ever see products with stock (see migrations/004_visibility.sql).
_SHOP = _BASE.replace("FROM products p", "FROM shop_products p")
# Never handed to a customer-facing template or response.
PRIVATE = ("quantity", "low_stock_at", "stock_verified", "sales_count", "cost")

_COLS = """p.*, c.slug category_slug, c.name_ar category_ar, c.name_en category_en, b.name_ar brand_ar, b.name_en brand_en,
 COALESCE(i.quantity,0) quantity, COALESCE(i.low_stock_at,2) low_stock_at, COALESCE(i.verified,false) stock_verified,
 ta.name name_ar, te.name name_en, ta.description description_ar, te.description description_en,
 (SELECT url FROM product_images x WHERE x.product_id = p.id ORDER BY sort, id LIMIT 1) image,
 (SELECT number FROM oem_numbers o WHERE o.product_id = p.id AND o.kind = 'primary' ORDER BY id LIMIT 1) oem_number"""

STOCK_FILTERS = {
    "unverified": "p.availability='available' AND NOT COALESCE(i.verified,false)",
    "in": "p.availability='available' AND i.verified AND i.quantity > 0",
    "low": "p.availability='available' AND i.verified AND i.quantity > 0 AND i.quantity <= i.low_stock_at",
    "out": "p.availability='available' AND i.verified AND i.quantity = 0",
    "temporarily_out": "p.availability='temporarily_out'",
    "unavailable": "p.availability='unavailable'",
    "discontinued": "p.availability='discontinued'",
    "archived": "p.archived_at IS NOT NULL",
}


def flags(db):
    values = {r["key"]: r["value"] for r in db.all(
        "SELECT key, value FROM settings WHERE key IN ('prices_published','max_order_qty')")}
    return {"published": values.get("prices_published") == "1",
            "max_order_qty": to_int(values.get("max_order_qty"), 20, lo=1, hi=WHOLESALE_MAX) or 20}


class Where:
    def __init__(self, active_only=True):
        self.parts, self.params = ["p.is_active" if active_only else "true"], []

    def add(self, clause, *values):
        """clause uses '?' for each value."""
        pieces = clause.split("?")
        assert len(pieces) == len(values) + 1
        text = pieces[0]
        for value, piece in zip(values, pieces[1:]):
            self.params.append(value)
            text += f"${len(self.params)}" + piece
        self.parts.append(text)

    @property
    def sql(self):
        return " WHERE " + " AND ".join(self.parts)


def _like(s):
    return "%" + s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def add_search(w, q):
    """Every word must appear in a name, the code or the manufacturer (Arabic spelling folded)."""
    terms = search_terms(q)
    if not terms:
        return
    blob = "kp_norm(concat_ws(' ', ta.name, te.name, p.sku, p.manufacturer))"
    groups, values = [], []
    for options in terms:
        groups.append("(" + " OR ".join(f"{blob} LIKE ?" for _ in options) + ")")
        values += [_like(o) for o in options]
    clause = "(" + " AND ".join(groups)
    norm = normalize_oem(q)
    if len(norm) >= 4:
        clause += " OR EXISTS (SELECT 1 FROM oem_numbers o WHERE o.product_id=p.id AND (o.kind='primary' OR o.verified) AND o.normalized LIKE ?)"
        values.append(norm + "%")
    w.add(clause + ")", *values)


def build_filters(args, published=True, active_only=True):
    w = Where(active_only)
    q = (args.get("q") or "").strip()[:80]
    if q:
        add_search(w, q)
    if args.get("category"):
        w.add("c.slug = ?", args["category"])
    if args.get("manufacturer"):
        w.add(f"{MFR} = ?", args["manufacturer"].strip().upper())
    if args.get("brand"):
        w.add("b.slug = ?", args["brand"])
    if args.get("condition") in ("new", "used", "refurbished"):
        w.add("p.condition = ?", args["condition"])
    if args.get("authenticity") in ("genuine_oem", "aftermarket"):
        w.add("p.authenticity = ?", args["authenticity"])
    if args.get("type") in ("part", "accessory", "maintenance"):
        w.add("p.product_type = ?", args["type"])
    # Stock filters are an admin tool; on the storefront they would reveal stock levels.
    if not active_only and args.get("stock") in STOCK_FILTERS:
        w.add(STOCK_FILTERS[args["stock"]])
    if published:  # a price range would otherwise reveal hidden prices
        for key, op in (("min", ">="), ("max", "<=")):
            value = to_money(args.get(key)) if args.get(key) else None
            if value is not None:
                w.add(f"COALESCE(p.sale_price,p.price) {op} ?", value)
    # Vehicle filtering: verified fitment rows only, never name matching.
    model, year, vehicle = to_int(args.get("model")), to_int(args.get("year"), lo=1980, hi=2100), to_int(args.get("vehicle"))
    if vehicle:
        w.add("EXISTS (SELECT 1 FROM product_compatibility pc WHERE pc.product_id=p.id AND pc.verified AND pc.vehicle_id = ?)", vehicle)
    elif model or year:
        sub, values = [], []
        if model:
            sub.append("v.model_id = ?")
            values.append(model)
        if year:
            sub.append("v.year_from <= ? AND COALESCE(v.year_to, 2100) >= ?")
            values += [year, year]
        w.add("EXISTS (SELECT 1 FROM product_compatibility pc JOIN vehicles v ON v.id=pc.vehicle_id "
              "WHERE pc.product_id=p.id AND pc.verified AND " + " AND ".join(sub) + ")", *values)
    return w


def manufacturers(db, active_only=True):
    table = "shop_products" if active_only else "products"
    return db.all(f"SELECT {MFR} name, count(*) n FROM {table} p GROUP BY 1 ORDER BY 1")


def search(db, args, user=None, per_page=PER_PAGE):
    published = flags(db)["published"]
    w = build_filters(args, published)
    total = db.val(f"SELECT count(*) {_SHOP}{w.sql}", *w.params)
    pages = max(1, -(-total // per_page))
    page = min(to_int(args.get("page"), 1, lo=1) or 1, pages)
    sort = args.get("sort")
    if sort in PRICE_SORTS and not published:
        sort = None
    order = SORTS.get(sort, SORTS["newest"])
    rows = db.all(f"SELECT {_COLS} {_SHOP}{w.sql} ORDER BY {order} LIMIT {int(per_page)} OFFSET {(page - 1) * int(per_page)}", *w.params)
    return decorate(db, rows, user), total, page, pages


def by_ids(db, ids, user=None, active_only=True):
    ids = [int(i) for i in ids]
    if not ids:
        return []
    base = _SHOP if active_only else _BASE
    marks = ",".join(f"${i}" for i in range(1, len(ids) + 1))
    return decorate(db, db.all(f"SELECT {_COLS} {base} WHERE p.id IN ({marks}) ORDER BY p.id", *ids), user)


def by_slug(db, slug, user=None):
    rows = db.all(f"SELECT {_COLS} {_SHOP} WHERE p.slug = $1", slug)
    return decorate(db, rows, user)[0] if rows else None


def stock_state(p):
    if p["archived_at"]:
        return "archived"
    if p["availability"] != "available":
        return p["availability"]
    if not p["stock_verified"]:
        return "unverified"
    if p["quantity"] <= 0:
        return "out"
    return "low" if p["quantity"] <= p["low_stock_at"] else "in"


def decorate(db, rows, user=None):
    """Everything the storefront shows goes through here: price publication gate and removal of stock figures."""
    if not rows:
        return rows
    mode = flags(db)
    special = {}
    if user and user["account_type"] == "wholesale":
        special = {r["product_id"]: r["price"] for r in db.all("SELECT product_id, price FROM customer_prices WHERE user_id=$1", user["id"])}
    for r in rows:
        r["state"] = "in"  # only stocked products reach the storefront
        r["purchasable"] = mode["published"]
        # The same limit for every product, so it says nothing about stock.
        limit = WHOLESALE_MAX if user and user["account_type"] == "wholesale" else mode["max_order_qty"]
        r["max_qty"] = limit if r["purchasable"] else 0
        if mode["published"]:
            r["unit_price"] = unit_price(r, user, special.get(r["id"]))
        else:
            r["unit_price"] = r["price"] = r["sale_price"] = None
        for key in PRIVATE:
            r.pop(key, None)
    return rows


def oem_lookup(db, raw, user=None):
    norm = normalize_oem(raw)
    if len(norm) < 4:
        return norm, []
    ids = [r["product_id"] for r in db.all(
        "SELECT DISTINCT product_id FROM oem_numbers WHERE normalized = $1 AND (kind='primary' OR verified) LIMIT 50", norm)]
    products = by_ids(db, ids, user)
    for p in products:
        p["numbers"] = db.all("SELECT * FROM oem_numbers WHERE product_id=$1 AND (kind='primary' OR verified) ORDER BY kind<>'primary', id", p["id"])
        p["fitment"] = fitment(db, p["id"])
    return norm, products


def fitment(db, product_id):
    return db.all("""SELECT v.*, m.name_ar model_ar, m.name_en model_en, b.name_ar brand_ar, b.name_en brand_en, g.name generation
        FROM product_compatibility pc JOIN vehicles v ON v.id = pc.vehicle_id JOIN vehicle_models m ON m.id=v.model_id
        JOIN brands b ON b.id=m.brand_id LEFT JOIN vehicle_generations g ON g.id=v.generation_id
        WHERE pc.product_id=$1 AND pc.verified ORDER BY b.sort, m.name_en, v.year_from""", product_id)
