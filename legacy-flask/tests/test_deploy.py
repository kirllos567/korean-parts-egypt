from app import create_app
from conftest import TEST_DB


def build(tmp_path, **extra):
    return create_app({"TESTING": True, "APP_ENV": "production", "SECRET_KEY": "s" * 40, "DATABASE_URL": TEST_DB,
                       "UPLOAD_DIR": str(tmp_path), **extra})


def attempt(client, ip, **headers):
    page = client.get("/en/login", base_url="https://shop.example")
    token = page.get_data(as_text=True).split('name="csrf" value="')[1].split('"')[0]
    return client.post("/en/login", data={"email": "x@test.local", "password": "wrong-password", "csrf": token},
                       headers={"CF-Connecting-IP": ip, "X-Forwarded-For": "6.6.6.6, 10.0.0.1",
                                "X-Forwarded-Proto": "https", **headers}, base_url="https://shop.example")


def test_visitors_behind_the_proxy_are_counted_separately(app, db, tmp_path):
    live = build(tmp_path, TRUST_PROXY=True, CLIENT_IP_HEADER="CF-Connecting-IP", SITE_URL="https://shop.example")
    client = live.test_client()
    attempt(client, "41.1.1.1")
    attempt(client, "41.2.2.2")
    keys = {r["key"].split(":", 1)[1] for r in db.all("SELECT key FROM rate_limits") if "@" not in r["key"]}
    assert keys == {"41.1.1.1", "41.2.2.2"}


def test_bad_ip_header_is_ignored(app, db, tmp_path):
    live = build(tmp_path, TRUST_PROXY=True, CLIENT_IP_HEADER="CF-Connecting-IP", SITE_URL="https://shop.example")
    assert attempt(live.test_client(), "not-an-ip").status_code < 500
    assert all("not-an-ip" not in r["key"] for r in db.all("SELECT key FROM rate_limits"))


def test_site_url_falls_back_to_provider_address(app, tmp_path, monkeypatch):
    monkeypatch.delenv("SITE_URL", raising=False)
    monkeypatch.setattr("app.factory.load_env", lambda *a: None)
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://example-service.onrender.com/")
    live = build(tmp_path)
    assert live.config["SITE_URL"] == "https://example-service.onrender.com"
    assert live.config["SESSION_COOKIE_SECURE"] is True
    response = live.test_client().get("/en/")
    assert "Strict-Transport-Security" in response.headers
    assert "localhost" not in response.get_data(as_text=True)


def test_short_admin_address_requires_sign_in(shop):
    first = shop.get("/admin")
    assert first.status_code == 302 and first.location.endswith("/ar/admin/")
    second = shop.get(first.location)
    assert second.status_code == 302 and "/login" in second.location
