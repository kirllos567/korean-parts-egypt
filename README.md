# KOREAN PARTS EGYPT

Bilingual (Arabic RTL by default, English LTR) store for Korean car spare parts, with an admin dashboard.
The store name is temporary and is changed in **Admin > Settings**.

**Stack:** Python 3.13, Flask, server-rendered Jinja templates, PostgreSQL 16, hand-written CSS and a little JavaScript.

The brief preferred Next.js, TypeScript, Tailwind and Supabase. Those packages could not be installed where this
was built (network access was off), so the stack above was used instead. The database is plain PostgreSQL SQL;
hosting it on Supabase Postgres should work but has **not been tested**.

## 1. Installation

You need Python 3.12+ (built and tested on 3.13), PostgreSQL 14+ (tested on 16) and the system `libpq` library.
The app talks to `libpq` directly, so no Python database driver is needed. Linux is the tested platform.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then fill it in
```

## 2. Database setup

```bash
sudo -u postgres createuser --pwprompt kp
sudo -u postgres createdb --owner kp kp
# put the same password in DATABASE_URL inside .env
python3 manage.py migrate
```

`migrate` creates the tables and the reference data: brands, models, categories, the 27 governorates,
payment methods (only cash on delivery is switched on), staff roles, draft policy pages and SEO texts.
Run it again after every update; it applies only new files.

## 2b. Load your inventory

```bash
python3 manage.py import-inventory "data/لستة 28-11-26 -.xlsx" --dry-run                 # check only
python3 manage.py import-inventory "data/لستة 28-11-26 -.xlsx" --report import-report.csv
```

Expected on an empty database: 210 created, 1 skipped (row 135 repeats row 134, code 4300402).
Running it again changes nothing. Later files are uploaded in **Admin > Inventory > Import Inventory**.

How an import behaves:

- Required headers: `الكود`, `النوعية`, `الصنف`, `سعر البيع` (a blank first header is accepted, as in your file).
- You always see a preview first. Nothing is saved until you press **Commit import**.
- A product is identified by code **and** manufacturer. Similar names are never merged.
- Arabic names and manufacturers are stored exactly as written; the first imported values are kept for audit.
- A price or name you edited by hand is kept unless the file itself changed it, or you tick **Overwrite**.
- New English names for codes not in `data/translations_en.tsv` are left empty and flagged for review.
- Products missing from a later file are **not** deleted or hidden.
- Stock quantities are never created by an import.

## 2c. Stock and visibility rules

- New and imported products have **no stock entered** (empty, not zero). They are not public and cannot be bought.
- A product is public only while its quantity is above zero, it is marked **Available**, not hidden and not archived.
  Otherwise it is absent from the catalog, search, suggestions, sitemap and its own address (404).
- At zero it disappears by itself. Entering stock brings it back at the same address.
- With **automatic publication** switched off for a product, any change between in stock and out of stock hides it
  until you press **Show in store**.
- A product you hid or marked **Discontinued** is never published by a stock change.
- **Archive** replaces deletion: history is kept, and a restored product comes back hidden.
- Customers see "In stock" only. No page or response carries a quantity.
- One order can hold up to 20 of a product (changeable in Settings; approved wholesale accounts: 999).
- Asking for more than is in stock is refused at checkout. The order is never silently reduced.
- Stock is deducted when the order is placed and returned **once** when it is **cancelled** or **returned**.
  Recording a refund alone moves no stock.
- Every change is listed in **Admin > Stock history**, with the order that caused it.
- CSV import: a number in the `stock` column **replaces** the quantity; a blank cell leaves it unchanged.
  Do not re-upload an old CSV after sales.

Known limits: a determined person can narrow down a low quantity by trying checkouts, and anyone can reserve stock
by placing a cash-on-delivery or unpaid order. Review and cancel doubtful orders; unpaid orders do not expire.

## Updating an existing install

Back up first (section 9), replace the code but keep your `.env` and upload folder, then run `python3 manage.py migrate`.

## 3. Environment variables

| Variable | Required | Meaning |
|---|---|---|
| `APP_ENV` | yes | `development` or `production` (treated as production if missing) |
| `SECRET_KEY` | yes | At least 32 random characters: `python3 -c "import secrets;print(secrets.token_urlsafe(48))"` |
| `DATABASE_URL` | yes | `postgresql://user:password@host:5432/dbname` |
| `SITE_URL` | yes | Public address. An `https://` value turns on Secure cookies |
| `TRUST_PROXY` | behind a proxy | `1` only when your own reverse proxy sets `X-Forwarded-*` |
| `UPLOAD_DIR` | recommended | Folder for product images and customer attachments. Must persist and be backed up |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM` | optional | Email. Without it there are no emails and no self-service password reset |
| `PAYMOB_SECRET_KEY`, `PAYMOB_PUBLIC_KEY`, `PAYMOB_HMAC_SECRET`, `PAYMOB_INTEGRATION_IDS` | optional | Card payment. All four are needed |
| `PAYMOB_BASE_URL` | optional | Defaults to `https://accept.paymob.com` |

Never commit `.env`.

## 4. Admin account

```bash
python3 manage.py create-admin you@yourdomain.com      # asks for a password (12+ characters)
```

Sign in at `/ar/login` or `/en/login`; the dashboard is at `/ar/admin/` or `/en/admin/`.
Running the command again for the same email resets the password and signs out old sessions.
Staff accounts get the **Catalog manager**, **Sales** or **Content editor** role. Only an Owner can change roles.

## 5. Running it

```bash
python3 manage.py run --port 8000      # development only
```

Open http://localhost:8000.

### Sample data

```bash
python3 manage.py seed-demo      # needs APP_ENV=development
python3 manage.py purge-demo     # removes all sample products and vehicles
```

Sample items use `DEMO-` numbers, are marked as samples and are not indexed by search engines.
**They are not real parts, prices, stock or fitment.**

## 6. First-day setup in the dashboard

0. **A new install shows an empty store.** Two things are needed before customers can buy:
   - **Currency:** the spreadsheet does not name one. Check it, then **Settings > Price currency** > confirm > **Publish prices**.
   - **Stock:** in **Admin > Inventory**, type quantities in the *Enter count* column and press **Save quantities**.

1. **Settings:** store name, WhatsApp number (WhatsApp buttons stay hidden until it is set), contact details, hero text and image.
2. **Shipping settings:** a fee and delivery estimate per governorate. Until a fee is set, checkout shows
   "to be confirmed" and online payment is not offered for that order.
3. **Payment settings:** switch on the methods you accept and write the bank transfer instructions.
4. **Inventory:** search and filter, then bulk change prices, discounts, stock, availability, category or
   visibility (each change shows a confirmation screen). Review the items marked **Check translation** and
   **Check category**. Add photos on each product page.
5. **Fitment:** shoppers only see compatibility you mark as verified, and a verified entry needs a source.
   The CSV import never creates fitment by itself.
6. **Website content:** review every policy page. They are drafts, not legal advice.

## 7. Card payment (Paymob)

1. Put the four Paymob values in `.env` and restart.
2. In the Paymob dashboard set the transaction processed callback to `https://YOUR-DOMAIN/payments/paymob/webhook`.
3. Switch on the Paymob card method in **Payment settings**.
4. Test with Paymob test keys before going live.

An order is marked paid only by a callback with a valid signature, matched to the Paymob order ID saved when the
payment was started, with the right amount and currency. Card details never touch this server.
**This has been tested only with simulated callbacks, never against a real Paymob account.**

## 8. Deployment

**Online hosting (Render), owner account, backups and domain: see [DEPLOYMENT.md](DEPLOYMENT.md).**
The steps below are the alternative for your own Linux server.

On a Linux server, with `APP_ENV=production`, an `https://` `SITE_URL` and `TRUST_PROXY=1`:

```bash
pip install -r requirements.txt
python3 manage.py migrate
gunicorn -w 3 -b 127.0.0.1:8000 wsgi:app
```

Put Nginx or Caddy in front for HTTPS, forwarding `X-Forwarded-For`, `X-Forwarded-Proto` and `X-Forwarded-Host`,
and allowing request bodies up to 22 MB. Run gunicorn under systemd as a non-root user.
`/healthz` is the health check. **Gunicorn and a production deployment have not been tested.**

Host needs: a long-running Python process, PostgreSQL and a persistent disk. Serverless or static hosting will not work as is.

## 9. Backups

Back up the database **and** the upload folder, every day, to a different machine.

```bash
pg_dump --format=custom --file=kp-$(date +%F).dump "$DATABASE_URL"
tar -czf uploads-$(date +%F).tar.gz "$UPLOAD_DIR"
# restore
pg_restore --clean --if-exists --no-owner --dbname="$DATABASE_URL" kp-YYYY-MM-DD.dump
```

Set `DATABASE_URL` and `UPLOAD_DIR` in the shell first (cron does not read `.env`). The backups contain customer
data, so encrypt them. Keep a copy of `.env` somewhere safe, and practise a restore before you need one.

## 10. Tests

```bash
sudo -u postgres createdb --owner kp kp_test
TEST_DATABASE_URL=postgresql://kp:PASSWORD@127.0.0.1:5432/kp_test python3 -m pytest tests
```

The test database is **wiped on every test**. Its name must end in `_test`.

## 11. Production checklist

- [ ] `APP_ENV=production`, new `SECRET_KEY`, strong database password
- [ ] HTTPS working and `SITE_URL` starts with `https://`
- [ ] Sample data removed (`python3 manage.py purge-demo`) or never added
- [ ] Owner account created; each staff member has their own account and role
- [ ] WhatsApp number, contact details and store name set
- [ ] Shipping fee set for every governorate you serve
- [ ] Only payment methods you really accept are switched on
- [ ] Inventory imported, currency confirmed, prices published
- [ ] Quantities entered for everything you want to sell
- [ ] Condition and genuine / aftermarket type set where you know them (all start as "Not verified")
- [ ] Flagged translations and categories reviewed
- [ ] Policy pages reviewed by you and ideally a lawyer
- [ ] SMTP tested with a real order and password reset
- [ ] Paymob tested with test keys, then one small real payment (if used)
- [ ] Backups scheduled and one restore tested
- [ ] A full order placed from a real phone in both languages

## 12. What is done

- Arabic and English storefront: home, catalog with filters, sorting and paging, search suggestions, product pages
- Vehicle selector with saved vehicles; OEM number search (ignores spaces and dashes; shows verified alternatives only)
- VIN and part requests with attachments, admin quotations sent as a link
- Cart, coupons, checkout with Egyptian phone and governorates, cash on delivery, bank transfer, Paymob adapter
- Customer accounts, addresses, wishlist, order history and order tracking
- Wholesale applications and customer-specific prices
- Admin dashboard with roles, products, images, orders, content, translations, SEO
- Inventory manager with filters and bulk changes; Excel import with preview, history and reports; CSV and Excel export
- Stock history linked to orders, low-stock and out-of-stock lists, best sellers, archive/restore, manufacturer rename/merge
- "Can't find your part?" requests and featured products
- Prices stay private until the currency is confirmed; products stay private until stocked
- Search by code, Arabic name, English name or manufacturer, tolerant of common Arabic spelling differences
- Security: CSRF protection, rate limits, hashed passwords, strict content security policy, private attachments, audit log

## 13. What remains

- No product photos. A neutral placeholder is shown; images are uploaded one product at a time (no bulk matching)
- Imported items have no OEM numbers, vehicle compatibility, descriptions or specifications: the file has none.
  Choosing a vehicle offers a search of product names, clearly labelled as not a fitment check
- English names were translated from the short Arabic names and need a human check where flagged
- Not tested with real SMTP or Paymob accounts
- No courier integration; shipping is a flat fee per governorate
- No licensed parts catalog (EPC) or VIN decoder; VIN matching is done by your staff
- Saved addresses can be added and deleted, not edited
- Bulk part lists are typed or pasted into a text box; attachments accept images and PDF only
- Brand web fonts load from Google Fonts and fall back to system fonts if blocked
