import logging
import os
import re
from datetime import timedelta
from decimal import Decimal
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import quote

from flask import Flask, Response, abort, g, redirect, render_template, request, session, url_for
from markupsafe import Markup, escape
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from .db import Database
from .services import files
from .i18n import LANGS, translate
from .security import check_csrf, csrf_token, has_permission

ROOT = Path(__file__).resolve().parent.parent


def load_env(path=ROOT / ".env"):
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def client_ip_from(wsgi_app, header):
    """Take the visitor's address from a header the edge proxy overwrites (e.g. CF-Connecting-IP).

    Behind two or more proxies the last X-Forwarded-For entry is a proxy, which would put every
    visitor in the same rate-limit bucket.
    """
    key = "HTTP_" + header.upper().replace("-", "_")

    def wrapped(environ, start_response):
        try:
            environ["REMOTE_ADDR"] = str(ip_address(environ.get(key, "").strip()))
        except ValueError:
            pass
        return wsgi_app(environ, start_response)
    return wrapped


def create_app(overrides=None):
    load_env()
    app = Flask(__name__)
    env = os.environ
    app.config.update({k: v for k, v in env.items() if k.startswith(("PAYMOB_", "SMTP_", "MAIL_"))})
    app.config.update(
        APP_ENV=env.get("APP_ENV", "production"),
        SECRET_KEY=env.get("SECRET_KEY", ""),
        DATABASE_URL=env.get("DATABASE_URL", ""),
        # Render provides RENDER_EXTERNAL_URL; SITE_URL overrides it once a custom domain is connected.
        SITE_URL=(env.get("SITE_URL") or env.get("RENDER_EXTERNAL_URL") or "http://localhost:8000").rstrip("/"),
        UPLOAD_DIR=env.get("UPLOAD_DIR", str(ROOT / "var" / "uploads")),
        TRUST_PROXY=env.get("TRUST_PROXY", "0") == "1",
        CLIENT_IP_HEADER=env.get("CLIENT_IP_HEADER", ""),
        MAX_CONTENT_LENGTH=22 * 1024 * 1024,
        MAX_FORM_PARTS=20000,  # a bulk change posts one field per selected product
        MAX_FORM_MEMORY_SIZE=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=14), RATE_LIMITS=True,
    )
    app.config.update(overrides or {})
    production = app.config["APP_ENV"] == "production"
    if not app.config["DATABASE_URL"]:
        raise RuntimeError("DATABASE_URL is not set (see .env.example)")
    if len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("SECRET_KEY must be at least 32 characters (see .env.example)")
    app.config.setdefault("SESSION_COOKIE_SECURE", False)
    app.config["SESSION_COOKIE_SECURE"] = app.config["SITE_URL"].startswith("https://")
    if app.config["TRUST_PROXY"]:
        if app.config.get("CLIENT_IP_HEADER"):  # inner layer, so it wins over X-Forwarded-For
            app.wsgi_app = client_ip_from(app.wsgi_app, app.config["CLIENT_IP_HEADER"])
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.db = Database(app.config["DATABASE_URL"])
    logging.basicConfig(level=logging.INFO if production else logging.DEBUG)

    from .views import account, admin, checkout, shop
    app.register_blueprint(shop.bp, url_prefix="/<any(ar,en):lang>")
    app.register_blueprint(checkout.bp, url_prefix="/<any(ar,en):lang>")
    app.register_blueprint(account.bp, url_prefix="/<any(ar,en):lang>")
    app.register_blueprint(admin.bp, url_prefix="/<any(ar,en):lang>/admin")
    checkout.register_webhook(app)
    shop.register_root(app)

    @app.url_value_preprocessor
    def pull_lang(endpoint, values):
        g.lang = (values or {}).pop("lang", None) or "ar"

    @app.url_defaults
    def push_lang(endpoint, values):
        if "lang" not in values and app.url_map.is_endpoint_expecting(endpoint, "lang"):
            values["lang"] = g.get("lang", "ar")

    @app.get("/")
    def root():
        return redirect(url_for("shop.home", lang="ar"))

    @app.get("/admin")
    def admin_shortcut():
        return redirect(url_for("admin.dashboard", lang="ar"))

    @app.get("/healthz")
    def healthz():
        app.db.val("SELECT 1")
        return {"ok": True}

    @app.get("/media/<path:name>")
    def media(name):
        blob = files.get_blob(app.db, name) or abort(404)
        response = Response(blob["data"], mimetype=blob["mime"])
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response

    @app.before_request
    def prepare():
        g.user = None
        g.settings, g.overrides = {}, {}
        if request.endpoint in ("static", "media"):
            return
        uid = session.get("uid")
        if uid:
            user = app.db.one("""SELECT u.*, r.permissions, r.name role_name FROM users u LEFT JOIN roles r ON r.id=u.role_id
                WHERE u.id=$1 AND u.is_active""", uid)
            if user and user["session_version"] == session.get("sv"):
                g.user = user
            else:
                session.pop("uid", None)
        g.settings = {r["key"]: r["value"] for r in app.db.all("SELECT key, value FROM settings")}
        g.overrides = {r["key"]: r for r in app.db.all("SELECT key, ar, en FROM translations")}
        if request.method == "POST" and request.endpoint != "paymob_webhook":
            check_csrf()

    @app.after_request
    def headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Content-Security-Policy",
                                    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                                    "font-src https://fonts.gstatic.com; img-src 'self' https: data:; frame-ancestors 'none'; base-uri 'self'; "
                                    "form-action 'self' https://accept.paymob.com; object-src 'none'")
        if app.config["SITE_URL"].startswith("https://"):
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        if g.get("user"):
            response.headers.setdefault("Cache-Control", "private, no-store")
        return response

    def t(key):
        return translate(key, g.get("lang", "ar"), g.get("overrides"))

    def pick(row, field):
        """Localised column with fallback to the other language."""
        lang = g.get("lang", "ar")
        other = "en" if lang == "ar" else "ar"
        return (row.get(f"{field}_{lang}") or row.get(f"{field}_{other}") or "") if row else ""

    def setting(key):
        return g.get("settings", {}).get(f"{key}_{g.get('lang', 'ar')}") or g.get("settings", {}).get(key, "")

    def money(value, convert=False):
        if value is None:
            return t("shipping_tbc")
        symbol = "ج.م" if g.lang == "ar" else "EGP"
        amount = Decimal(value)
        code = session.get("currency")
        if convert and code and code != "EGP":
            c = app.db.one("SELECT * FROM currencies WHERE code=$1 AND enabled", code)
            if c:
                amount, symbol = amount / c["egp_rate"], pick(c, "symbol")
        text = f"{amount:,.2f}".removesuffix(".00")
        return Markup('<span class="money"><bdi>{}</bdi> {}</span>').format(text, symbol)

    def wa_link(message=""):
        number = re.sub(r"\D", "", g.get("settings", {}).get("whatsapp_number", ""))
        return f"https://wa.me/{number}?text={quote(message)}" if number else None

    def switch_lang_url(lang):
        parts = request.full_path.rstrip("?").split("/")
        if len(parts) > 1 and parts[1].split("?")[0] in LANGS:
            parts[1] = lang + parts[1][2:]
            return "/".join(parts)
        return f"/{lang}/"

    def page_url(**changes):
        args = {**request.view_args, **request.args.to_dict(), **changes} if request.view_args else {**request.args.to_dict(), **changes}
        return url_for(request.endpoint, **{k: v for k, v in args.items() if v not in (None, "")})

    def seo(key):
        return app.db.one("SELECT * FROM seo_meta WHERE page_key=$1", key)

    @app.template_filter("richtext")
    def richtext(text):
        """Safe mini-markup for page content: '## heading', '**bold**', blank-line paragraphs."""
        out = []
        for block in re.split(r"\n\s*\n|\n(?=## )", (text or "").replace("\r", "")):
            block = block.strip()
            if not block:
                continue
            tag = "p"
            if block.startswith("## "):
                head, _, rest = block[3:].partition("\n")
                out.append(f"<h2>{escape(head)}</h2>")
                block = rest.strip()
                if not block:
                    continue
            body = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", str(escape(block))).replace("\n", "<br>")
            out.append(f"<{tag}>{body}</{tag}>")
        return Markup("".join(out))

    app.jinja_env.globals.update(
        t=t, pick=pick, setting=setting, money=money, wa_link=wa_link, csrf_token=csrf_token, page_url=page_url,
        switch_lang_url=switch_lang_url, has_permission=has_permission, seo=seo,
        cart_count=lambda: sum(session.get("cart", {}).values()),
        nav_categories=lambda: app.db.all("SELECT * FROM categories WHERE is_active ORDER BY sort, id"),
        enabled_currencies=lambda: app.db.all("SELECT * FROM currencies WHERE enabled ORDER BY id"))
    app.jinja_env.trim_blocks = app.jinja_env.lstrip_blocks = True
    app.t = t

    def error_page(code):
        return render_template("error.html", code=code, text=t("too_many" if code == 429 else f"err_{code}")), code

    @app.errorhandler(HTTPException)
    def http_error(exc):
        if exc.code and exc.code >= 400:
            if request.path.startswith(("/en/", "/en")):
                g.lang = "en"
            return error_page(exc.code if exc.code in (400, 403, 404, 413, 429) else 400)
        return exc

    @app.errorhandler(Exception)
    def server_error(exc):
        app.logger.exception("unhandled error")
        try:
            return error_page(500)
        except Exception:
            return Response("Internal server error", 500)

    return app
