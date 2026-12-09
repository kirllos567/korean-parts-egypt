# Setup (about 15 minutes, all free)

## 1. Supabase
1. supabase.com > New project (free). Pick a region near Egypt (e.g. Frankfurt). Keep the database password to yourself (this site never needs it).
2. **SQL Editor** > New query: paste `supabase/01_schema.sql` > Run. Then `02_seed.sql` > Run. Then `03_storage.sql` > Run.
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
Admin > **Import inventory**: upload the supplier Excel file, check the preview, run the import. Then **Stock count** (a product shows to customers only with counted stock above 0).
Settings: WhatsApp number, phone, shipping fee per governorate, then **Publish prices**.

## Tests
- `supabase/tests/run.sh` : database security tests (needs local Postgres).
- `tests_e2e/setup_db.sh && python3 tests_e2e/e2e.py` : browser journey test.
