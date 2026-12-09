"""SAMPLE data for development only. Nothing here is a real part, number or fitment."""
from app.services.importer import unique_slug
from app.services.orders import move_stock

NOTE_EN = "SAMPLE PRODUCT for testing. Not a real part, number, price or fitment."
NOTE_AR = "منتج تجريبي للاختبار فقط. القطعة والرقم والسعر والتوافق مش حقيقيين."

ITEMS = [  # category, brand, en, ar, authenticity, condition, price, sale, stock
    ("filters", "hyundai", "Sample oil filter", "فلتر زيت (عينة)", "genuine_oem", "new", 180, None, 25),
    ("brakes", "hyundai", "Sample front brake pad set", "طقم تيل فرامل أمامي (عينة)", "aftermarket", "new", 950, 850, 8),
    ("suspension", "kia", "Sample front shock absorber", "مساعد أمامي (عينة)", "aftermarket", "new", 1900, None, 4),
    ("lights", "kia", "Sample used headlight assembly", "فانوس أمامي استيراد (عينة)", "genuine_oem", "used", 3200, None, 1),
    ("cooling", "hyundai", "Sample radiator", "ردياتير (عينة)", "aftermarket", "new", 2600, None, 0),
    ("sensors", "kia", "Sample oxygen sensor", "حساس أكسجين (عينة)", "genuine_oem", "new", 1450, None, 6),
    ("engine", "hyundai", "Sample timing belt kit", "طقم سير كاتينة (عينة)", "aftermarket", "new", 2100, None, 12),
    ("accessories", "kia", "Sample floor mat set", "طقم دواسات (عينة)", "aftermarket", "new", 600, None, 15),
]


def seed(db):
    if db.val("SELECT count(*) FROM products WHERE is_sample"):
        print("Sample data already present")
        return
    with db.transaction():
        vehicles = {}
        for brand, model, engine in (("hyundai", "elantra", "1.6 SAMPLE"), ("kia", "cerato", "1.6 SAMPLE")):
            mid = db.val("SELECT m.id FROM vehicle_models m JOIN brands b ON b.id=m.brand_id WHERE b.slug=$1 AND m.slug=$2", brand, model)
            vehicles[brand] = db.insert("vehicles", {"model_id": mid, "year_from": 2016, "year_to": 2020, "engine": engine,
                                                     "fuel": "petrol", "transmission": "automatic", "is_sample": True})
        for i, (cat, brand, en, ar, auth, cond, price, sale, stock) in enumerate(ITEMS, 1):
            sku = f"SAMPLE-{i:03d}"
            pid = db.insert("products", {
                "sku": sku, "slug": unique_slug(db, f"{en}-{sku}"), "manufacturer": "Sample Manufacturer", "condition": cond,
                "category_id": db.val("SELECT id FROM categories WHERE slug=$1", cat),
                "brand_id": db.val("SELECT id FROM brands WHERE slug=$1", brand),
                "authenticity": auth, "price": price, "sale_price": sale, "is_sample": True, "is_featured": i <= 4})
            for lang, name, text in (("en", en, NOTE_EN), ("ar", ar, NOTE_AR)):
                db.insert("product_translations", {"product_id": pid, "lang": lang, "name": name, "description": text}, returning="product_id")
            db.insert("oem_numbers", {"product_id": pid, "number": f"DEMO-{i:05d}", "normalized": f"DEMO{i:05d}"})
            if i == 1:
                db.insert("oem_numbers", {"product_id": pid, "number": "DEMO-90001", "normalized": "DEMO90001", "kind": "alternative", "verified": True})
            db.execute("INSERT INTO inventory (product_id, quantity) VALUES ($1, 0)", pid)
            if stock:
                move_stock(db, pid, stock, "sample seed")
            if i in (1, 2, 3, 6):
                db.insert("product_compatibility", {"product_id": pid, "vehicle_id": vehicles[brand], "verified": True, "source": "SAMPLE DATA"})
    print(f"Added {len(ITEMS)} sample products (remove with: python manage.py purge-demo)")
