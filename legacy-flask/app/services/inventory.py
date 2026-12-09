"""Excel inventory import: validate, preview, commit, report.

Identity of a product is (product code, manufacturer). Importing the same file again changes nothing.
Values from the file are stored untouched in product_sources and import_rows. Hand edits made in the
dashboard are kept unless the file itself changed that value, or the admin asks to overwrite.
"""
import csv
import hashlib
import io
import re
import zipfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

from ..text import suggest_category
from ..validators import slugify
from .importer import safe_cell, unique_slug

MAX_BYTES = 5 * 1024 * 1024
MAX_ROWS = 5000
# Header texts accepted in columns A-D. The supplier's own file leaves A1 empty.
HEADERS = (("", "الكود"), ("النوعية",), ("الصنف",), ("سعر البيع",))
TRANSLATIONS = Path(__file__).resolve().parent.parent.parent / "data" / "translations_en.tsv"


class FileError(Exception):
    """The whole file is unusable. args: (translation key, detail)."""


def _collapse(value):
    return " ".join(str(value or "").split())


def manufacturer_key(value):
    return _collapse(value).upper()


def translations():
    """{(code, arabic name): (english, needs_review)} for names translated in advance."""
    out = {}
    if TRANSLATIONS.exists():
        for line in TRANSLATIONS.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                code, english, review, arabic = line.split("\t")
                out[(code, _collapse(arabic))] = (english, review == "1")
    return out


def _text(cell):
    if cell is None:
        return ""
    if isinstance(cell, float) and cell.is_integer():
        cell = int(cell)
    return str(cell)


def read_workbook(data: bytes):
    """Return the data rows as dicts, keeping the cell text exactly as written."""
    import openpyxl

    if not data or len(data) > MAX_BYTES:
        raise FileError("imp_bad_file", "")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if sum(i.file_size for i in archive.infolist()) > 40 * 1024 * 1024:
                raise FileError("imp_bad_file", "")
        book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        sheet = book["ورقة1"] if "ورقة1" in book.sheetnames else book.worksheets[0]
        sheet.reset_dimensions()
        raw = []
        for i, row in enumerate(sheet.iter_rows(values_only=True)):
            if i > MAX_ROWS:
                raise FileError("imp_too_many", str(MAX_ROWS))
            raw.append(list(row[:4]) + [None] * (4 - len(row[:4])))
    except FileError:
        raise
    except Exception:  # openpyxl raises many unrelated types for damaged files
        raise FileError("imp_bad_file", "")
    if not raw:
        raise FileError("imp_empty", "")
    found = [_collapse(c) for c in raw[0]]
    if any(found[i] not in accepted for i, accepted in enumerate(HEADERS)):
        raise FileError("imp_bad_headers", " | ".join(h or "-" for h in found))
    rows = [{"row_no": n, "code": _text(r[0]).strip(), "manufacturer": _text(r[1]), "name": _text(r[2]), "price": _text(r[3]).strip()}
            for n, r in enumerate(raw[1:], start=2) if any(c not in (None, "") for c in r)]
    if not rows:
        raise FileError("imp_empty", "")
    return rows


def _price(text):
    try:
        value = Decimal(text.replace(",", ""))
        if not value.is_finite() or value <= 0 or value >= Decimal("10000000000"):
            return None
        return value.quantize(Decimal("0.01")) if value == value.quantize(Decimal("0.01")) else None
    except (InvalidOperation, ValueError):
        return None


def plan(db, rows, overwrite=False):
    """Decide what each row would do against the current database. Writes nothing."""
    seen, codes, out = {}, {}, []
    for row in rows:
        item = {**row, "action": "error", "message": "", "product_id": None}
        out.append(item)
        code, key, price = row["code"], manufacturer_key(row["manufacturer"]), _price(row["price"])
        problems = []
        if not code or len(code) > 60:
            problems.append("missing_code")
        if not key:
            problems.append("missing_manufacturer")
        if not row["name"].strip():
            problems.append("missing_name")
        if price is None:
            problems.append("bad_price")
        if problems:
            item["message"] = ",".join(problems)
            continue
        item["amount"], item["key"] = price, key
        first = seen.get((code, key))
        if first:
            same = first["name"] == row["name"] and first["amount"] == price
            item["action"] = "skip" if same else "error"
            item["message"] = f"{'duplicate_row' if same else 'conflicting_row'}:{first['row_no']}"
            continue
        seen[(code, key)] = item
        if code in codes and codes[code] != key:
            item["message"] = "shared_code"
        codes.setdefault(code, key)

        current = db.one("""SELECT s.*, p.price, p.manufacturer, t.name FROM product_sources s JOIN products p ON p.id=s.product_id
            LEFT JOIN product_translations t ON t.product_id=p.id AND t.lang='ar' WHERE s.code=$1 AND s.manufacturer_key=$2""", code, key)
        if current:
            item["product_id"] = current["product_id"]
            changed = (current["file_price"] != price or current["file_name"] != row["name"]
                       or current["file_manufacturer"] != row["manufacturer"])
            differs = overwrite and (current["price"] != price or current["name"] != row["name"]
                                     or current["manufacturer"] != row["manufacturer"])
            item["action"] = "update" if changed or differs else "unchanged"
            if current["file_price"] != price:
                item["message"] = f"price_changed:{current['file_price']}"
        elif db.one("SELECT 1 FROM products p WHERE p.sku=$1 AND NOT EXISTS (SELECT 1 FROM product_sources s WHERE s.product_id=p.id)", code):
            item["action"], item["message"] = "error", "sku_taken"
        else:
            item["action"] = "create"
    return out


def counts(items):
    c = {k: sum(1 for i in items if i["action"] == k) for k in ("create", "update", "unchanged", "skip", "error")}
    return {"total": len(items), "created": c["create"], "updated": c["update"], "unchanged": c["unchanged"],
            "skipped": c["skip"], "errors": c["error"]}


def _store_rows(db, import_id, items):
    db.execute("DELETE FROM import_rows WHERE import_id=$1", import_id)
    for i in items:
        db.insert("import_rows", {"import_id": import_id, "row_no": i["row_no"], "code": i["code"], "manufacturer": i["manufacturer"],
                                  "name": i["name"], "price": i["price"], "action": i["action"], "message": i["message"] or None,
                                  "product_id": i["product_id"]})


def preview(db, data: bytes, filename, user_id=None, overwrite=False):
    items = plan(db, read_workbook(data), overwrite)
    with db.transaction():
        import_id = db.insert("imports", {"filename": filename[:200], "sha256": hashlib.sha256(data).hexdigest(),
                                          "user_id": user_id, "overwrite_manual": overwrite, **counts(items)})
        _store_rows(db, import_id, items)
    return import_id


def commit(db, import_id, user_id=None):
    """Apply a previewed import. The plan is recomputed so it reflects the database as it is now."""
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(72031)")  # one inventory import at a time
        record = db.one("SELECT * FROM imports WHERE id=$1 FOR UPDATE", import_id)
        if not record or record["status"] != "previewed":
            raise FileError("imp_already_done", "")
        stored = db.all("SELECT row_no, code, manufacturer, name, price FROM import_rows WHERE import_id=$1 ORDER BY row_no", import_id)
        items = plan(db, [dict(r) for r in stored], record["overwrite_manual"])
        known = translations()
        categories = {r["slug"]: r["id"] for r in db.all("SELECT id, slug FROM categories")}
        for item in items:
            if item["action"] == "create":
                item["product_id"] = _create(db, item, import_id, known, categories)
            elif item["action"] in ("update", "unchanged"):
                _update(db, item, import_id, record["overwrite_manual"], known)
        _store_rows(db, import_id, items)
        result = counts(items)
        db.update("imports", "id", import_id, {"status": "committed", **result})
        db.execute("UPDATE imports SET committed_at=now() WHERE id=$1", import_id)
    return result


def _create(db, item, import_id, known, categories):
    code, name = item["code"], item["name"]
    sku = code
    if db.one("SELECT 1 FROM products WHERE sku=$1", sku):
        sku = base = f"{code}-{slugify(item['key'])}"
        n = 2
        while db.one("SELECT 1 FROM products WHERE sku=$1", sku):
            sku, n = f"{base}-{n}", n + 1
    english, review = known.get((code, _collapse(name)), (None, True))
    slug, category_review = suggest_category(name)
    pid = db.insert("products", {
        "sku": sku, "slug": unique_slug(db, f"{english or 'part'}-{sku}"), "category_id": categories[slug],
        "manufacturer": item["manufacturer"], "price": item["amount"], "product_type": "maintenance" if slug == "maintenance" else "part",
        # The file says nothing about these, so they are recorded as unverified rather than guessed.
        "condition": "unverified", "authenticity": "unverified",
        "translation_review": review, "category_review": category_review})
    db.execute("INSERT INTO product_translations (product_id, lang, name) VALUES ($1,'ar',$2)", pid, name)
    if english:
        db.execute("INSERT INTO product_translations (product_id, lang, name) VALUES ($1,'en',$2)", pid, english)
    db.execute("INSERT INTO inventory (product_id) VALUES ($1)", pid)  # stock not entered (NULL)
    db.insert("product_sources", {
        "product_id": pid, "code": code, "manufacturer_key": item["key"], "original_manufacturer": item["manufacturer"],
        "original_name": name, "original_price": item["amount"], "file_manufacturer": item["manufacturer"],
        "file_name": name, "file_price": item["amount"], "first_import_id": import_id, "last_import_id": import_id},
        returning="product_id")
    return pid


def _update(db, item, import_id, overwrite, known):
    pid, name, price = item["product_id"], item["name"], item["amount"]
    source = db.one("SELECT * FROM product_sources WHERE product_id=$1 FOR UPDATE", pid)
    if overwrite or source["file_price"] != price:
        db.execute("UPDATE products SET sale_price=NULL WHERE id=$1 AND sale_price >= $2", pid, price)
        db.update("products", "id", pid, {"price": price})
    if overwrite or source["file_manufacturer"] != item["manufacturer"]:
        db.update("products", "id", pid, {"manufacturer": item["manufacturer"]})
    current = db.val("SELECT name FROM product_translations WHERE product_id=$1 AND lang='ar'", pid)
    if current != name and (overwrite or source["file_name"] != name):
        db.execute("""INSERT INTO product_translations (product_id, lang, name) VALUES ($1,'ar',$2)
            ON CONFLICT (product_id, lang) DO UPDATE SET name=EXCLUDED.name""", pid, name)
        db.execute("UPDATE products SET translation_review=true WHERE id=$1", pid)
    db.update("product_sources", "product_id", pid, {"file_manufacturer": item["manufacturer"], "file_name": name,
                                                     "file_price": price, "last_import_id": import_id})
    if item["action"] == "update":
        db.execute("UPDATE products SET updated_at=now() WHERE id=$1", pid)


MESSAGES = {
    "missing_code": ("الكود فاضي", "Product code is missing"),
    "missing_manufacturer": ("النوعية فاضية", "Manufacturer is missing"),
    "missing_name": ("اسم الصنف فاضي", "Description is missing"),
    "bad_price": ("السعر مش رقم صحيح أكبر من صفر", "Price is not a valid amount above zero"),
    "duplicate_row": ("متكرر بالظبط من سطر {}", "Exact duplicate of row {}"),
    "conflicting_row": ("نفس الكود والنوعية بتاع سطر {} لكن الاسم أو السعر مختلف", "Same code and manufacturer as row {} but a different name or price"),
    "shared_code": ("الكود ده مستخدم مع نوعية تانية في الملف", "This code is also used by another manufacturer in the file"),
    "sku_taken": ("الكود مستخدم لمنتج متضاف من بره الاستيراد", "Code already belongs to a product that was not imported from Excel"),
    "price_changed": ("السعر في الملف اتغير (كان {})", "File price changed (was {})"),
}


def describe(message, lang="en"):
    if not message:
        return ""
    index = 0 if lang == "ar" else 1
    parts = []
    for token in message.split(","):
        key, _, argument = token.partition(":")
        parts.append(MESSAGES.get(key, (key, key))[index].format(argument))
    return "، ".join(parts) if lang == "ar" else "; ".join(parts)


def report_csv(db, import_id):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["row", "code", "manufacturer", "name", "price", "result", "details"])
    for r in db.all("SELECT * FROM import_rows WHERE import_id=$1 ORDER BY row_no", import_id):
        writer.writerow([r["row_no"], *(safe_cell(r[k]) for k in ("code", "manufacturer", "name", "price")),
                         r["action"], describe(r["message"])])
    return "﻿" + out.getvalue()
