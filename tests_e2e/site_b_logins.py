"""Site B admin: every entry is recorded with its device; only the owner sees the page. Local database only."""
import subprocess, sys, time, pathlib, os, glob
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent; os.chdir(R); (R / "shots").mkdir(exist_ok=True)
env = {**os.environ, "PGPASSWORD": "kp_local_pw"}
P = ["psql", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-U", "kp"]
subprocess.run(P + ["-d", "postgres", "-c", "drop database if exists kp_e2e", "-c", "create database kp_e2e"], env=env, check=True)
fs = ["tests/stub_supabase.sql", "01_schema.sql", "02_seed.sql", "04_business_system.sql", "05_edit_order.sql", "06_manual_availability.sql", "07_availability_manual_only.sql", "08_customer_account.sql", "09_stock_drives_availability.sql", "12_site_b_order_flow.sql"]
subprocess.run(P + ["-d", "kp_e2e"] + sum([["-f", "../supabase/" + f] for f in fs], []) + ["-f", "seed_e2e.sql", "-f", "../supabase/tests/stub_sessions.sql", "-f", "../supabase/16_site_b_admin_logins.sql"], env=env, check=True, stdout=subprocess.DEVNULL)
def sql(q): return subprocess.run(P + ["-d", "kp_e2e", "-c", q], env=env, check=True, capture_output=True, text=True).stdout.strip()
OWNER, MAIL, PW = sql("select u.id||' '||u.email||' '||u.password from staff s join auth.users u on u.id=s.user_id where s.role='owner' limit 1").split()
sql("delete from admin_logins")
srv = subprocess.Popen([sys.executable, "bridge.py"]); time.sleep(1.5); bad = 0
def check(n, c, x=""):
    global bad; bad += not c; print(("PASS " if c else "FAIL ") + n + ("" if c else " :: " + str(x)))
fake = (R / "fake_supabase.js").read_text(); U = "http://127.0.0.1:8099/catalog/admin/"
PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1"
PC = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36"
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome") + glob.glob("/opt/pw-browsers/chromium-*/*/chrome") + ["/usr/bin/google-chrome"])[0], args=["--no-sandbox"])
        errs = []
        def enter(ua, w, h, lg):
            c = b.new_context(viewport={"width": w, "height": h}, user_agent=ua); c.route("**cdn.jsdelivr.net/**", lambda r: r.fulfill(content_type="text/javascript", body=fake))
            c.add_init_script(f"try{{localStorage.getItem('lang')||localStorage.setItem('lang','{lg}')}}catch(e){{}}")
            p = c.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto(U + "#/admin/login"); p.fill("input[name=email]", MAIL); p.fill("input[name=password]", PW); p.click("form button"); p.wait_for_selector(".admin-nav"); p.wait_for_timeout(500); return p
        p1 = enter(PC, 1280, 800, "en"); check("signing in is recorded", sql("select count(*)||max(kind)||max(ip) from admin_logins") == "1login41.32.5.6", sql("select * from admin_logins"))
        p1.reload(); p1.wait_for_selector(".admin-nav"); p1.wait_for_timeout(400); check("a refresh is not a new entry", sql("select count(*) from admin_logins") == "1")
        sql("update admin_logins set created_at = now() - interval '9 days'")
        p2 = enter(PHONE, 390, 844, "ar"); check("the phone is recorded", sql("select count(*) from admin_logins where user_agent like '%iPhone%'") == "1")
        for p, n in ((p1, "pc"), (p2, "phone")):
            p.goto(U + "#/admin/logins"); p.reload(); p.wait_for_selector("h1"); p.wait_for_timeout(700); p.screenshot(path=f"shots/logins_{n}.png", full_page=True)
        t = p1.locator(".admin-body").inner_text(); check("both devices are listed by name", "Chrome on Windows" in t and "Safari on iPhone" in t and "New device" in t and MAIL in t, t)
        check("arabic page", "Safari على iPhone" in p2.locator(".admin-body").inner_text(), p2.locator(".admin-body").inner_text())
        check("no side-scroll on the phone", p2.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        sql(f"update staff set role='staff' where user_id='{OWNER}'"); p1.reload(); p1.wait_for_selector("h1,.flash"); p1.wait_for_timeout(500)
        check("staff who are not the owner cannot see it", p1.locator("a[href='#/admin/logins']").count() == 0 and "Owner only" in p1.locator(".admin-body").inner_text() and "iPhone" not in p1.locator(".admin-body").inner_text())
        sql("drop function record_admin_visit(text)"); p1.goto(U + "#/admin/orders"); p1.reload(); p1.wait_for_timeout(1200); check("a failing log never blocks the admin", p1.locator(".admin-nav").count() == 1)
        check("no page errors", not errs, errs)
finally: srv.terminate()
sys.exit(bool(bad))
