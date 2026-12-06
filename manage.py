#!/usr/bin/env python3
"""Management commands: migrate | create-admin | import-inventory | seed-demo | purge-demo | run"""
import argparse
import getpass
import os
import sys
from pathlib import Path

from werkzeug.security import generate_password_hash

from app import validators as V
from app.db import Database
from app.factory import ROOT, create_app, load_env
from app.services import inventory


def database():
    load_env()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set (copy .env.example to .env)")
    return Database(url)


def create_admin(args):
    db = database()
    email = V.email(args.email) or sys.exit("Invalid email")
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password (min 12 characters): ")
    if len(password) < 12:
        sys.exit("Password must be at least 12 characters")
    role = db.val("SELECT id FROM roles WHERE name='Owner'")
    existing = db.val("SELECT id FROM users WHERE lower(email)=$1", email)
    data = {"password_hash": generate_password_hash(password), "role_id": role, "is_active": True}
    if existing:
        db.update("users", "id", existing, data)
        db.execute("UPDATE users SET session_version=session_version+1 WHERE id=$1", existing)
    else:
        db.insert("users", {"email": email, "full_name": args.name, **data})
    print(f"Owner account ready: {email}")


def import_inventory(args):
    db = database()
    path = Path(args.file)
    try:
        import_id = inventory.preview(db, path.read_bytes(), path.name)
        if args.dry_run:
            result = db.one("SELECT total, created, updated, unchanged, skipped, errors FROM imports WHERE id=$1", import_id)
            print("DRY RUN, nothing saved:", dict(result))
        else:
            print("Imported:", inventory.commit(db, import_id))
    except FileNotFoundError:
        sys.exit(f"File not found: {path}")
    except inventory.FileError as exc:
        sys.exit(f"Import rejected: {exc.args[0]} {exc.args[1]}")
    for row in db.all("SELECT * FROM import_rows WHERE import_id=$1 AND (action IN ('skip','error') OR message IS NOT NULL) ORDER BY row_no", import_id):
        print(f"  row {row['row_no']} code {row['code']}: {row['action']} - {inventory.describe(row['message'])}")
    if args.report:
        Path(args.report).write_text(inventory.report_csv(db, import_id), encoding="utf-8")
    if args.dry_run:
        db.execute("DELETE FROM imports WHERE id=$1", import_id)


def purge_demo(db):
    with db.transaction():
        products = db.execute("DELETE FROM products WHERE is_sample")
        vehicles = db.execute("DELETE FROM vehicles WHERE is_sample")
    print(f"Removed {products} sample products and {vehicles} sample vehicle variants")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("migrate")
    admin = sub.add_parser("create-admin")
    admin.add_argument("email")
    admin.add_argument("--name", default="Owner")
    sub.add_parser("seed-demo")
    sub.add_parser("purge-demo")
    inv = sub.add_parser("import-inventory", help="import the Excel stock list")
    inv.add_argument("file")
    inv.add_argument("--dry-run", action="store_true")
    inv.add_argument("--report", help="write the row-by-row report to this CSV file")
    run = sub.add_parser("run")
    run.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.command == "migrate":
        print("Applied:", database().migrate(ROOT / "migrations") or "nothing (up to date)")
    elif args.command == "create-admin":
        create_admin(args)
    elif args.command == "seed-demo":
        load_env()
        if os.environ.get("APP_ENV", "production") == "production":
            sys.exit("Refusing to add sample data while APP_ENV=production")
        from seed_demo import seed
        seed(database())
    elif args.command == "purge-demo":
        purge_demo(database())
    elif args.command == "import-inventory":
        import_inventory(args)
    else:
        create_app().run(port=args.port, debug=False)


if __name__ == "__main__":
    main()
