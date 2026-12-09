"""Declarative definitions for the simple admin CRUD screens.

Field = (column, kind, label_key_or_text, extra). Table and column names below are
the only identifiers ever placed into SQL by the CRUD engine.
"""
from ..services.orders import STATUSES  # noqa: F401

PERMISSIONS = ("dashboard", "products", "categories", "vehicles", "oem", "inventory", "orders", "customers", "wholesale",
               "requests", "quotations", "coupons", "reviews", "shipping", "payments", "content", "translations", "seo",
               "roles", "settings")

MODELS_SQL = "SELECT m.id v, b.name_en || ' ' || m.name_en l FROM vehicle_models m JOIN brands b ON b.id=m.brand_id ORDER BY l"
NAMES = [("name_ar", "text", "name_ar", "required"), ("name_en", "text", "name_en", "required")]


def R(perm, table, fields, columns=None, order="id", create=True, delete=True, title=None):
    return {"perm": perm, "table": table, "fields": fields, "columns": columns or [f[0] for f in fields][:6],
            "order": order, "create": create, "delete": delete, "title": title or perm}


RESOURCES = {
    "categories": R("categories", "categories", [("slug", "slug", "slug", "required"), *NAMES, ("sort", "int", "sort", None),
                    ("is_active", "bool", "active", None)], order="sort, id"),
    "brands": R("vehicles", "brands", [("slug", "slug", "slug", "required"), *NAMES, ("sort", "int", "sort", None),
                ("is_active", "bool", "active", None)], order="sort, id", title="brand"),
    "models": R("vehicles", "vehicle_models", [("brand_id", "ref", "brand", "SELECT id v, name_en l FROM brands ORDER BY sort"),
                ("slug", "slug", "slug", "required"), *NAMES, ("is_popular", "bool", "popular_models", None)],
                order="brand_id, name_en", title="model"),
    "generations": R("vehicles", "vehicle_generations", [("model_id", "ref", "model", MODELS_SQL), ("name", "text", "generation", "required"),
                     ("year_from", "int", "year_from", "required"), ("year_to", "int", "year_to", None)], title="generation"),
    "variants": R("vehicles", "vehicles", [("model_id", "ref", "model", MODELS_SQL),
                  ("generation_id", "ref?", "generation", "SELECT g.id v, m.name_en || ' ' || g.name l FROM vehicle_generations g JOIN vehicle_models m ON m.id=g.model_id ORDER BY l"),
                  ("year_from", "int", "year_from", "required"), ("year_to", "int", "year_to", None), ("engine", "text", "engine", "required"),
                  ("fuel", "choice", "fuel", ("petrol", "diesel", "lpg", "cng", "hybrid", "electric")),
                  ("transmission", "choice?", "transmission", ("manual", "automatic", "cvt", "dct")), ("is_sample", "bool", "sample_badge", None)],
                  columns=["model_id", "year_from", "year_to", "engine", "fuel", "transmission"], title="vehicles"),
    "oem": R("oem", "oem_numbers", [("product_id", "ref", "products", "SELECT id v, sku l FROM products ORDER BY sku"),
             ("number", "oem", "number", "required"), ("kind", "choice", "kind", ("primary", "alternative", "supersedes", "superseded_by")),
             ("verified", "bool", "verified", None)], order="product_id, id"),
    "coupons": R("coupons", "coupons", [("code", "text", "coupon", "required"), ("kind", "choice", "kind", ("percent", "fixed")),
                 ("value", "money", "amount", "required"), ("min_subtotal", "money", "subtotal", None), ("max_uses", "int", "max_uses", None),
                 ("starts_at", "date", "starts_at", None), ("ends_at", "date", "ends_at", None), ("enabled", "bool", "enabled", None)],
                 columns=["code", "kind", "value", "ends_at", "enabled"]),
    "reviews": R("reviews", "reviews", [("status", "choice", "status", ("pending", "approved", "rejected"))],
                 columns=["product_id", "rating", "body", "status"], order="status<>'pending', id DESC", create=False),
    "shipping": R("shipping", "governorates", [*NAMES, ("shipping_fee", "money", "shipping_fee", None), ("eta_ar", "text", "eta_ar", None),
                  ("eta_en", "text", "eta_en", None), ("enabled", "bool", "enabled", None)], create=False, delete=False),
    "payments": R("payments", "payment_methods", [*NAMES, ("instructions_ar", "textarea", "desc_ar", None),
                  ("instructions_en", "textarea", "desc_en", None), ("enabled", "bool", "enabled", None), ("sort", "int", "sort", None)],
                  columns=["code", "name_en", "provider", "enabled"], order="sort, id", create=False, delete=False),
    "currencies": R("payments", "currencies", [("code", "text", "currency", "required"), ("symbol_ar", "text", "symbol_ar", "required"),
                    ("symbol_en", "text", "symbol_en", "required"), ("egp_rate", "decimal", "egp_rate", "required"),
                    ("enabled", "bool", "enabled", None)], title="currency"),
    "content": R("content", "pages", [("slug", "slug", "slug", "required"), ("title_ar", "text", "name_ar", "required"),
                 ("title_en", "text", "name_en", "required"), ("body_ar", "textarea", "desc_ar", "required"),
                 ("body_en", "textarea", "desc_en", "required")], columns=["slug", "title_ar", "title_en"]),
    "homepage": R("content", "homepage_sections", [("enabled", "bool", "enabled", None), ("sort", "int", "sort", None)],
                  columns=["key", "enabled", "sort"], order="sort, id", create=False, delete=False, title="home"),
    "translations": R("translations", "translations", [("key", "text", "key", "required"), ("ar", "textarea", "arabic", None),
                      ("en", "textarea", "english", None)], order="key"),
    "seo": R("seo", "seo_meta", [("page_key", "text", "page_key", "required"), ("title_ar", "text", "name_ar", None),
             ("title_en", "text", "name_en", None), ("desc_ar", "textarea", "desc_ar", None), ("desc_en", "textarea", "desc_en", None)],
             columns=["page_key", "title_ar", "title_en"]),
    "roles": R("roles", "roles", [("name", "text", "role", "required"), ("permissions", "perms", "permissions", None)]),
}

# Sidebar: (permission, endpoint, kwargs, label)
NAV = [("dashboard", "admin.dashboard", {}, "dashboard"), ("products", "admin.products", {}, "products"),
       ("categories", "admin.resource", {"name": "categories"}, "categories"), ("vehicles", "admin.resource", {"name": "variants"}, "vehicles"),
       ("oem", "admin.resource", {"name": "oem"}, "oem"), ("inventory", "admin.inventory", {}, "inventory"),
       ("inventory", "admin.movements", {}, "stock_history"), ("products", "admin.manufacturers", {}, "manufacturers"),
       ("orders", "admin.orders_list", {}, "orders"), ("customers", "admin.customers", {}, "customers"),
       ("wholesale", "admin.wholesale", {}, "wholesale"), ("requests", "admin.requests_list", {}, "requests"),
       ("quotations", "admin.quotations", {}, "quotations"), ("coupons", "admin.resource", {"name": "coupons"}, "coupons"),
       ("reviews", "admin.resource", {"name": "reviews"}, "reviews"), ("shipping", "admin.resource", {"name": "shipping"}, "shipping"),
       ("payments", "admin.resource", {"name": "payments"}, "payments"), ("content", "admin.resource", {"name": "content"}, "content"),
       ("translations", "admin.resource", {"name": "translations"}, "translations"), ("seo", "admin.resource", {"name": "seo"}, "seo"),
       ("roles", "admin.resource", {"name": "roles"}, "roles"), ("settings", "admin.settings", {}, "settings")]
