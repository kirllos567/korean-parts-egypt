import subprocess, sys, time, pathlib
import re
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent
procs = [subprocess.Popen([sys.executable, str(ROOT / "bridge.py")]), subprocess.Popen([sys.executable, "-m", "http.server", "8090", "-d", str(ROOT.parent / "docs")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
time.sleep(1.5)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"]); page = b.new_page()
        page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300])); page.on("pageerror", lambda e: print("PAGEERR", str(e)[:300]))
        page.on("requestfailed", lambda r: print("REQFAIL", r.url[:100], r.failure))

        page.route("**cdn.jsdelivr.net/npm/@supabase/**", lambda r: r.fulfill(content_type="text/javascript", body=(ROOT / "fake_supabase.js").read_text()))
        page.route("**fonts.g*/**", lambda r: r.abort())
        exec(open("e2e.py").read().split("results = []")[0].split("def prep")[1].join(["def prep",""]) if False else "")
        page.goto("http://127.0.0.1:8090/"); page.wait_for_timeout(2500); print(page.locator("body").inner_text()[:300])
finally:
    for pr in procs: pr.terminate()
