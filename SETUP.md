# Setup (about 15 minutes, all free)

## 1. Supabase
1. supabase.com > New project (free). Pick a region near Egypt (e.g. Frankfurt). Keep the database password to yourself (this site never needs it).
2. **SQL Editor** > New query: paste `supabase/01_schema.sql` > Run. Then `02_seed.sql` > Run. Then `03_storage.sql` > Run. Then `04_business_system.sql` > Run (customers, payments, invoices, reports, stock policy). Then run your catalog import (`05_catalog_import.sql`, kept out of Git because it holds the private price list; stock stays empty, so nothing shows to customers until you count stock).
   **Upgrading a database that already ran 01-03:** run only `04_business_system.sql` (and `05` if the catalog is not imported). It keeps every existing order and turns existing customers into profiles by phone number.
3. **Authentication > Sign In / Providers**: turn **OFF** "Allow new users to sign up". (Customers do not need accounts.)
4. **Authentication > Users > Add user > Create new user**: your email + a strong password, tick "Auto Confirm User".
5. **SQL Editor**: run (with your email):
   ```sql
   insert into staff (user_id, role, full_name)
   select id, 'owner', 'Owner' from auth.users where email = 'YOU@EXAMPLE.COM';
   ```
6. **Project Settings > API**: copy the **Project URL** and the **anon / publishable** key. Put them in `docs/js/config.js`
   (or send them to Claude). They are public by design. **Never** put the service_role key anywhere.

## 2. GitHub Pages
Repository must be **public** (free plan). Settings > Pages > Source: **GitHub Actions**. Push to `main` redeploys automatically.
Site: `https://<user>.github.io/<repo>/`  Admin: the same address + `#/admin`.

## 3. First use
The catalog is loaded by `05_catalog_import.sql` (or Admin > **Import inventory**). Then **Stock count** (a product shows to customers only with counted stock above 0).
Settings: WhatsApp number, phone, shipping fee per governorate, then **Publish prices**.

## Tests
- `supabase/tests/run.sh` : database security + business scenario tests (needs local Postgres): payments, balances, reversals, overpayment, stock policy, last-unit, price snapshots, permissions.
- `tests_e2e/setup_db.sh && python3 tests_e2e/e2e.py` : browser journey test.

## Business rules built in
- Stock is checked when the customer orders and **deducted once when staff confirm** the order; cancel/return gives it back once.
- Payments are permanent rows. Fix mistakes with **Reverse** (owner only, reason required), never by editing.
- Customers are matched by phone number only. Orders keep price snapshots, so changing a catalogue price never changes old orders or invoices.
- Customers cannot read stock quantities, customers, payments or the audit log (database privileges, not hidden buttons).
