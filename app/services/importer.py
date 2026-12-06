"""CSV product import. All rows are validated; any error rolls the whole file back."""
import csv
import io
import re

from ..validators import normalize_oem, slugify, to_int, to_money
from .orders import set_stock

COLUMNS = ["product_id", "name_en", "name_ar", "oem_number", "manufacturer", "brand", "category", "compatible_vehicles",
           "year_range", "price", "cost", "stock", "condition", "authenticity", "description_en", "description_ar", "image_urls"]

SAMPLE_ROW = {"product_id": "TEMPLATE-001", "name_en": "SAMPLE oil filter (delete me)", "name_ar": "فلتر زيت تجريبي (امسحه)",
              "oem_number": "DEMO-00000", "manufacturer": "Sample Manufacturer", "brand": "hyundai", "category": "filters",
              "compatible_vehicles": "", "year_range": "", "price": "100", "cost": "60", "stock": "0", "condition": "new",
              "authenticity": "aftermarket", "description_en": "Template row only.", "description_ar": "صف للشرح فقط.", "image_urls": ""}


def template_csv():
    out = io.StringIO()
    w = csv.DictWriter(out, COLUMNS)
    w.writeheader()
    w.writerow(SAMPLE_ROW)
    return "﻿" + out.getvalue()


def safe_cell(value):
    """Neutralise spreadsheet formula injection on export."""
    s = "" if value is None else str(value)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


class _Abort(Exception):
    pass


def import_products(db, data: bytes, user_id=None, max_rows=5000):
    result = {"created": 0, "updated": 0, "errors": [], "warnings": []}
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        result["errors"].append("File must be UTF-8 encoded.")
        return result
    reader = csv.DictReader(io.StringIO(text))
    missing = set(COLUMNS) - {"authenticity", "compatible_vehicles", "year_range", "cost", "image_urls"} - set(reader.fieldnames or [])
    if missing:
        result["errors"].append("Missing columns: " + ", ".join(sorted(missing)))
        return result
    try:
        with db.transaction():
            for n, row in enumerate(reader, start=2):
                if n > max_rows + 1:
                    result["errors"].append(f"More than {max_rows} rows.")
                    break
                _import_row(db, n, {k: (v or "").strip() for k, v in row.items() if k}, result, user_id)
            if result["errors"]:
                raise _Abort
    except _Abort:
        result["created"] = result["updated"] = 0
    return result


def _import_row(db, n, r, result, user_id):
    errors = []
    sku = r.get("product_id", "")
    category = db.val("SELECT id FROM categories WHERE slug=$1", r.get("category", ""))
    brand = db.val("SELECT id FROM brands WHERE slug=$1", r["brand"]) if r.get("brand") else None
    price = to_money(r.get("price"))
    cost = to_money(r.get("cost")) if r.get("cost") else None
    stock = to_int(r.get("stock"), lo=0, hi=1_000_000)
    authenticity = r.get("authenticity") or "unverified"  # never assume either way
    if not sku:
        errors.append("product_id is required")
    if not (r.get("name_en") and r.get("name_ar")):
        errors.append("both names are required")
    if not r.get("manufacturer"):
        errors.append("manufacturer is required")
    if not category:
        errors.append("unknown category slug")
    if r.get("brand") and not brand:
        errors.append("unknown brand slug")
    if price is None:
        errors.append("invalid price")
    if stock is None and r.get("stock"):
        errors.append("invalid stock")
    condition = r.get("condition") or "unverified"
    if condition not in ("unverified", "new", "used", "refurbished"):
        errors.append("condition must be new, used, refurbished or blank")
    if authenticity not in ("unverified", "genuine_oem", "aftermarket"):
        errors.append("authenticity must be genuine_oem, aftermarket or blank")
    urls = [u for u in re.split(r"[|;\s]+", r.get("image_urls", "")) if u]
    if any(not u.startswith("https://") for u in urls):
        errors.append("image_urls must start with https://")
    if errors:
        result["errors"].append(f"Row {n}: " + "; ".join(errors))
        return
    data = {"category_id": category, "brand_id": brand, "manufacturer": r["manufacturer"], "condition": condition,
            "authenticity": authenticity, "price": price, "cost": cost}
    pid = db.val("SELECT id FROM products WHERE sku=$1", sku)
    if pid:
        db.execute("UPDATE products SET sale_price=NULL WHERE id=$1 AND sale_price >= $2", pid, price)
        db.update("products", "id", pid, data)
        result["updated"] += 1
    else:
        pid = db.insert("products", {"sku": sku, "slug": unique_slug(db, r["name_en"] + "-" + sku), **data})
        db.execute("INSERT INTO inventory (product_id) VALUES ($1)", pid)
        result["created"] += 1
    for lang in ("ar", "en"):
        db.execute("""INSERT INTO product_translations (product_id, lang, name, description) VALUES ($1,$2,$3,$4)
            ON CONFLICT (product_id, lang) DO UPDATE SET name=EXCLUDED.name, description=EXCLUDED.description""",
                   pid, lang, r[f"name_{lang}"], r.get(f"description_{lang}", ""))
    norm = normalize_oem(r.get("oem_number"))
    if norm:
        db.execute("DELETE FROM oem_numbers WHERE product_id=$1 AND (kind='primary' OR normalized=$2)", pid, norm)
        db.insert("oem_numbers", {"product_id": pid, "number": r["oem_number"], "normalized": norm, "kind": "primary"})
    if stock is not None:  # a blank cell leaves the stock as it is
        set_stock(db, pid, stock, "csv import", user_id)
    if urls:
        db.execute("DELETE FROM product_images WHERE product_id=$1", pid)
        for i, url in enumerate(urls[:8]):
            db.insert("product_images", {"product_id": pid, "url": url, "sort": i})
    if r.get("compatible_vehicles") or r.get("year_range"):
        result["warnings"].append(f"Row {n}: fitment text is not auto-applied. Add it per product after verification.")


def unique_slug(db, base):
    slug = root = slugify(base)
    i = 2
    while db.one("SELECT 1 FROM products WHERE slug=$1", slug):
        slug = f"{root}-{i}"
        i += 1
    return slug
