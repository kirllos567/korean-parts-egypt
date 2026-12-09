import re
import subprocess, sys, time, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent
DOCS = ROOT.parent / 'docs'
def prep(pg):
    cfg = 'export const SUPABASE_URL="https://test.supabase.co"; export const SUPABASE_ANON_KEY="test-anon-key-1234567890";'
    pg.route("**/js/config.js", lambda r: r.fulfill(content_type="text/javascript", body=cfg))
    pg.route("**cdn.jsdelivr.net/npm/@supabase/**", lambda r: r.fulfill(content_type="text/javascript", body=(ROOT / "fake_supabase.js").read_text()))
    pg.route("**fonts.g*/**", lambda r: r.abort())
    html = (DOCS / "index.html").read_text().replace("https://*.supabase.co", "https://*.supabase.co http://127.0.0.1:8099")
    pg.route(re.compile(r"^http://127\.0\.0\.1:8090/(index\.html)?(\?.*)?(#.*)?$"), lambda r: r.fulfill(content_type="text/html", body=html))

procs = [subprocess.Popen([sys.executable, str(ROOT / "bridge.py")]), subprocess.Popen(["true"])]
time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); page = b.new_page()
        page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300]) if "request failed" in m.text else None); page.on("pageerror", lambda e: print("PAGEERR", str(e)[:300]))
        page.on("requestfailed", lambda r: print("REQFAIL", r.url[:100], r.failure))

        prep(page)
        
        page.goto("http://127.0.0.1:8099/#/admin/login"); page.reload(); page.wait_for_selector("form.auth")
        page.fill("input[name=email]", "owner@test.local"); page.fill("input[name=password]", "OwnerPass-123"); page.locator("form.auth button").click(); page.wait_for_timeout(1500)
        page.goto("http://127.0.0.1:8099/#/admin/product/new"); page.wait_for_selector("form.form")
        page.fill("input[name=sku]", "NEW1"); page.fill("input[name=name_ar]", "منتج جديد"); page.fill("input[name=price]", "99"); page.fill("input[name=stock]", "3"); page.locator("form.form button.btn.red").click(); page.wait_for_timeout(2000)
        print(page.url, page.locator(".flash").all_inner_texts())
finally:
    for pr in procs: pr.terminate()
