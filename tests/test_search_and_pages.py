import json
import re

import pytest

from app import validators as V
from conftest import pid


def text(response):
    return response.get_data(as_text=True)


@pytest.mark.parametrize("raw", ["DEMO-00001", "demo 00001", "DEMO00001", " demo-000 01 ", "DEMO-٠٠٠٠١"])
def test_oem_search_normalises_input(shop, raw):
    assert "sample-oil-filter-sample-001" in text(shop.get("/en/oem", query_string={"q": raw}))


def test_oem_no_result_offers_request_and_short_input(shop):
    assert "Request this part" in text(shop.get("/en/oem?q=ZZZZ99999"))
    assert "at least 4" in text(shop.get("/en/oem?q=ab"))


def test_unverified_alternative_number_is_hidden(shop, db):
    assert "sample-oil-filter" in text(shop.get("/en/oem?q=DEMO90001"))
    db.execute("UPDATE oem_numbers SET verified=false WHERE normalized='DEMO90001'")
    assert "sample-oil-filter" not in text(shop.get("/en/oem?q=DEMO90001"))


def test_vehicle_filter_uses_verified_fitment_only(shop, db):
    model = db.val("SELECT id FROM vehicle_models WHERE slug='elantra'")
    url = f"/en/vehicle?brand=hyundai&model={model}&year=2018"
    html = text(shop.get(url))
    assert "sample-oil-filter" in html and "sample-timing-belt" not in html
    db.execute("UPDATE product_compatibility SET verified=false")
    assert "sample-oil-filter" not in text(shop.get(url))
    assert "sample-oil-filter" not in text(shop.get(f"/en/catalog?model={model}"))


def test_catalog_filters(shop):
    html = text(shop.get("/en/catalog?authenticity=genuine_oem&condition=used"))
    assert "sample-used-headlight" in html and "sample-oil-filter" not in html
    assert "sample-radiator" not in text(shop.get("/en/catalog?stock=1&category=cooling"))
    cheap_first = text(shop.get("/en/catalog?sort=price_asc"))
    assert cheap_first.index("sample-oil-filter") < cheap_first.index("sample-used-headlight")


def test_hostile_query_input_is_harmless(shop, db):
    for q in ["'; DROP TABLE products;--", "%", "<script>alert(1)</script>", "\\", "\x00"]:
        r = shop.get("/en/catalog", query_string={"q": q, "category": q, "sort": q, "page": q, "min": q, "year": q})
        assert r.status_code == 200
        assert "<script>alert(1)" not in text(r)
    assert db.val("SELECT count(*) FROM products") == 8


def test_arabic_is_rtl_english_is_ltr_and_switch_keeps_page(shop):
    ar, en = text(shop.get("/ar/catalog?category=brakes")), text(shop.get("/en/catalog?category=brakes"))
    assert 'lang="ar" dir="rtl"' in ar and 'lang="en" dir="ltr"' in en
    assert 'href="/en/catalog?category=brakes"' in ar
    assert '<bdi dir="ltr">DEMO-00002</bdi>' in ar
    assert shop.get("/").headers["Location"].endswith("/ar/")


def test_every_translation_has_both_languages_and_no_template_key_is_missing():
    from pathlib import Path
    from app.i18n import STRINGS
    assert all(v["ar"].strip() and v["en"].strip() for v in STRINGS.values())
    used = set()
    for path in Path(__file__).resolve().parent.parent.joinpath("app").rglob("*"):
        if path.suffix in (".html", ".py"):
            used |= set(re.findall(r"\bt\(['\"]([a-z0-9_]+)['\"]\)", path.read_text(encoding="utf-8")))
    assert not used - set(STRINGS), used - set(STRINGS)


def test_public_pages_in_both_languages(shop, db):
    paths = ["", "catalog", "oem", "vehicle", "request", "wholesale", "contact", "cart", "track", "login", "register", "forgot",
             "product/" + db.val("SELECT slug FROM products WHERE id=$1", pid(db))]
    paths += ["info/" + r["slug"] for r in db.all("SELECT slug FROM pages")]
    for lang in ("ar", "en"):
        for path in paths:
            assert shop.get(f"/{lang}/{path}").status_code == 200, (lang, path)


def test_no_broken_internal_links(shop):
    seen, queue = set(), ["/ar/", "/en/"]
    while queue and len(seen) < 250:
        path = queue.pop()
        if path in seen:
            continue
        seen.add(path)
        r = shop.get(path, follow_redirects=True)
        assert r.status_code == 200, path
        if "text/html" in r.content_type:
            for link in re.findall(r'href="(/(?:ar|en|static)[^"#]*)"', text(r)):
                queue.append(link.replace("&amp;", "&"))
    assert len(seen) > 40


def test_seo(shop, db):
    sitemap = text(shop.get("/sitemap.xml"))
    assert "/ar/info/faq" in sitemap and "sample-" not in sitemap  # samples are never indexed
    assert "Sitemap:" in text(shop.get("/robots.txt"))
    slug = db.val("SELECT slug FROM products WHERE id=$1", pid(db))
    assert "application/ld+json" not in text(shop.get(f"/en/product/{slug}"))
    db.execute("UPDATE products SET is_sample=false WHERE id=$1", pid(db))
    html = text(shop.get(f"/en/product/{slug}"))
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    assert data["offers"]["priceCurrency"] == "EGP" and data["mpn"] == "DEMO-00001"
    assert 'rel="canonical"' in html and 'hreflang="ar"' in html


def test_whatsapp_hidden_until_configured_then_contextual(shop, db):
    slug = db.val("SELECT slug FROM products WHERE id=$1", pid(db))
    assert "wa.me" not in text(shop.get(f"/en/product/{slug}"))
    db.execute("UPDATE settings SET value='201000000000' WHERE key='whatsapp_number'")
    html = text(shop.get(f"/en/product/{slug}"))
    assert "wa.me/201000000000?text=" in html and "DEMO-00001" in html


def test_validators():
    assert V.egypt_phone("+20 101 234 5678") == "01012345678"
    assert V.egypt_phone("٠١١١٢٣٤٥٦٧٨") == "01112345678"
    assert V.egypt_phone("01312345678") is None and V.egypt_phone("0101234567") is None
    assert V.vin("kmhdh41ebcu123456") == "KMHDH41EBCU123456"
    assert V.vin("KMHDH41EBCU12345") is None and V.vin("IMHDH41EBCU123456") is None


def test_security_headers_csrf_and_errors(shop, app):
    r = shop.get("/en/")
    assert "script-src 'self'" in r.headers["Content-Security-Policy"] and r.headers["X-Frame-Options"] == "DENY"
    assert app.test_client().post("/en/contact", data={"name": "x"}).status_code == 400
    assert shop.get("/en/nope").status_code == 404 and "Page not found" in text(shop.get("/en/nope"))


def test_production_config_is_enforced():
    from app import create_app
    with pytest.raises(RuntimeError):
        create_app({"SECRET_KEY": "short", "DATABASE_URL": "postgresql://x"})


def test_admin_labels_are_all_translated():
    from app.i18n import STRINGS
    from app.views.admin_resources import NAV, RESOURCES
    keys = {n[3] for n in NAV}
    for res in RESOURCES.values():
        keys |= {f[2] for f in res["fields"]} | set(res["columns"]) | {res["title"]}
        for f in res["fields"]:
            if f[1].startswith("choice"):
                keys |= {"kind_" + v if "kind_" + v in STRINGS else v for v in f[3]}
    known_columns = {c for res in RESOURCES.values() for c in res["columns"]}
    labels = {f[0] for res in RESOURCES.values() for f in res["fields"]}
    missing = {k for k in keys if k not in STRINGS and not (k in known_columns and k in labels)}
    assert not missing, missing


def test_pagination_keeps_filters(shop, db):
    for i in range(20):
        new = db.val("""INSERT INTO products (sku, slug, category_id, manufacturer, condition, authenticity, price)
            SELECT 'P' || $1, 'p-' || $1, category_id, 'M', 'new', 'aftermarket', 10 FROM products LIMIT 1 RETURNING id""", i)
        db.execute("INSERT INTO product_translations VALUES ($1,'en','Bulk item','')", new)
        db.execute("INSERT INTO inventory (product_id, quantity) VALUES ($1, 1)", new)
    html = text(shop.get("/en/catalog?authenticity=aftermarket"))
    assert "/en/catalog?authenticity=aftermarket&amp;page=2" in html
    assert shop.get("/en/catalog?authenticity=aftermarket&page=2").status_code == 200
    assert shop.get("/en/catalog?page=999").status_code == 200


def test_timestamps_are_in_cairo_time(db):
    from zoneinfo import ZoneInfo
    value = db.val("SELECT TIMESTAMPTZ '2026-01-15 12:00:00+00'")
    assert value.utcoffset() == ZoneInfo("Africa/Cairo").utcoffset(value.replace(tzinfo=None))
