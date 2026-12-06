import os
import re
import sys
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app  # noqa: E402
from seed_demo import seed  # noqa: E402

# This database is wiped on every test: never point it at real data.
TEST_DB = os.environ.get("TEST_DATABASE_URL", "")
PASSWORD = "Test-Password-123"


@pytest.fixture
def app(tmp_path):
    assert TEST_DB.rstrip("/").endswith("_test"), "Set TEST_DATABASE_URL to a throwaway database whose name ends in _test"
    application = create_app({"TESTING": True, "APP_ENV": "development", "SECRET_KEY": "t" * 40, "DATABASE_URL": TEST_DB,
                              "SITE_URL": "http://localhost", "UPLOAD_DIR": str(tmp_path), "RATE_LIMITS": False,
                              "SMTP_HOST": "", "PAYMOB_SECRET_KEY": "", "PAYMOB_PUBLIC_KEY": "", "PAYMOB_HMAC_SECRET": "",
                              "PAYMOB_INTEGRATION_IDS": ""})
    application.db.script("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
    application.db.migrate(ROOT / "migrations")
    seed(application.db)
    # Demo data is priced and counted; the publication gate has its own tests.
    application.db.execute("UPDATE settings SET value='1' WHERE key='prices_published'")
    yield application
    application.db.close()


@pytest.fixture
def db(app):
    return app.db


class Shopper:
    """Test client that carries the CSRF token like a real browser form."""

    def __init__(self, app):
        self.c = app.test_client()

    def get(self, path, **kw):
        return self.c.get(path, **kw)

    def token(self):
        html = self.c.get("/en/login").get_data(as_text=True)
        return re.search(r'name="csrf" value="([^"]+)"', html).group(1)

    def post(self, path, data=None, **kw):
        return self.c.post(path, data={**(data or {}), "csrf": self.token()}, **kw)

    def login(self, email, password=PASSWORD):
        return self.post("/en/login", {"email": email, "password": password})


@pytest.fixture
def shop(app):
    return Shopper(app)


def make_user(db, email, role=None):
    return db.insert("users", {"email": email, "full_name": "Test Person", "phone": "01012345678",
                               "password_hash": generate_password_hash(PASSWORD),
                               "role_id": db.val("SELECT id FROM roles WHERE name=$1", role) if role else None})


@pytest.fixture
def admin(app, db):
    make_user(db, "owner@test.local", "Owner")
    s = Shopper(app)
    assert s.login("owner@test.local").status_code == 302
    return s


def pid(db, n=1):
    return db.val("SELECT id FROM products WHERE sku=$1", f"SAMPLE-{n:03d}")


def stock(db, product_id):
    return db.val("SELECT quantity FROM inventory WHERE product_id=$1", product_id)


ADDRESS = {"full_name": "Ahmed Ali", "phone": "01012345678", "email": "", "governorate_code": "CAI",
           "city": "Nasr City", "address": "1 Test Street", "method": "cod"}


def buy(shopper, db, n=1, qty=2, **extra):
    shopper.post("/en/cart/add", {"product_id": pid(db, n), "qty": qty})
    return shopper.post("/en/checkout", {**ADDRESS, **extra})
