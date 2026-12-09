# Free deployment: Render (free web service) + Supabase (free Postgres)

Paid alternative with persistent disk and no sleeping: see `DEPLOYMENT-PAID.md`.
Day-to-day admin instructions (products, stock, orders, checklist) are in `DEPLOYMENT-PAID.md` too and apply unchanged.

## Free-tier limits (be aware)
- **Render free web service:** sleeps after ~15 min without visits; the next visitor waits ~30-60 s. ~750 instance-hours/month. No Shell, no persistent disk. Render may change free terms.
- **Supabase free project:** 500 MB database; the project is **paused after 1 week of no activity** (resume it in the dashboard). No automatic backups on the free plan: export weekly (`pg_dump`).
- Uploaded product images and attachments are stored **inside the database** (table `file_blobs`), so they survive Render restarts but count toward the 500 MB.
- Do **not** use Render's free Postgres: it is deleted after 30 days.

## Steps
1. **Supabase:** create a free project (region close to Egypt, e.g. Frankfurt). Choose a strong database password.
   Project > Connect > **Session pooler** connection string (works over IPv4; Render free has no IPv6). It looks like
   `postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`
2. **Render:** New > Blueprint > pick this repository (or let Claude create the service). Free plan.
3. In the Render service > Environment, type yourself (never in chat or GitHub):
   - `DATABASE_URL` = the Supabase string from step 1
   - `SITE_URL` = `https://<your-service>.onrender.com`
   - first owner login, once: `ADMIN_EMAIL`, `ADMIN_PASSWORD` (12+ characters). **Delete `ADMIN_PASSWORD` after the first successful deploy.**
4. Deploy. Tables are created automatically at each start. Open `/admin`, sign in, import your inventory.
5. Every push to `main` redeploys automatically.
