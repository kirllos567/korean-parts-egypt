# Korean Parts Egypt

Bilingual (Arabic RTL / English) online store for Korean car spare parts, with a staff admin area.
Built only from free services: **GitHub** (code + hosting via GitHub Pages) and **Supabase** (database, login, image storage).

- `docs/` : the website (plain HTML/CSS/JavaScript, no build step). GitHub Pages serves this folder.
- `supabase/` : database schema, security rules (Row Level Security), seed data and the database security tests.
- `tests_e2e/` : browser end-to-end test (runs the real schema on a local Postgres).
- `legacy-flask/` : the previous Python/Flask version, kept for reference. Not used.

Setup and launch steps: **SETUP.md**.

## Features
Cart and guest checkout, customer profiles (matched by phone), order management with status history, manual payments with automatic balances, stock deducted on confirmation, printable Arabic/English invoices, dashboard with date filters, reports and CSV export, audit log.

## How it works
Customers are guests (no accounts). They browse, add to cart, and place a cash-on-delivery order; track it with order number + phone.
Only people listed in the `staff` table can use `/#/admin`. All rules are enforced by Postgres (RLS and functions), not by hiding buttons:
orders are created by a database function that re-reads prices and stock itself, so a visitor cannot change prices or see other orders.
The only keys in the website are Supabase's public (anon) URL and key.

## Free-tier limits
GitHub Pages needs a public repository on the free plan. Supabase free: 500 MB database, 1 GB file storage,
project pauses after 1 week without activity, no automatic backups on the free plan. Free terms can change.
