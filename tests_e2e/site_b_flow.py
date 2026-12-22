"""Site B journey on a local database: order -> WhatsApp -> shop edits -> customer sees it -> cancel-to-edit -> accept."""
import subprocess, sys, time, pathlib, re, os, urllib.parse
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent; os.chdir(R); (R / "shots").mkdir(exist_ok=True)
env = {**os.environ, "PGPASSWORD": "kp_local_pw"}
P = ["psql", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-U", "kp"]
subprocess.run(P + ["-d", "postgres", "-c", "drop database if exists kp_e2e", "-c", "create database kp_e2e"], env=env, check=True)
fs = ["tests/stub_supabase.sql", "01_schema.sql", "02_seed.sql", "04_business_system.sql", "05_edit_order.sql", "06_manual_availability.sql", "07_availability_manual_only.sql", "08_customer_account.sql", "09_stock_drives_availability.sql", "10_site_b_products.sql", "11_site_b_products_list_xlsx.sql", "12_site_b_order_flow.sql"]
subprocess.run(P + ["-d", "kp_e2e"] + sum([["-f", "../supabase/" + f] for f in fs], []) + ["-f", "seed_e2e.sql"], env=env, check=True, stdout=subprocess.DEVNULL)
subprocess.run(P + ["-d", "kp_e2e", "-c", "insert into settings(key,value) values('max_order_qty','3000') on conflict (key) do update set value=excluded.value"], env=env, check=True)
srv = subprocess.Popen([sys.executable, "bridge.py"]); time.sleep(1.5); bad = 0
def check(n, c, x=""):
    global bad; bad += not c; print(("PASS " if c else "FAIL ") + n + ("" if c else " :: " + str(x)))
fake = (R / "fake_supabase.js").read_text(); U = "http://127.0.0.1:8099/catalog/"
def prep(ctx, errs, wa):
    ctx.route("**cdn.jsdelivr.net/**", lambda r: r.fulfill(content_type="text/javascript", body=fake))
    ctx.route("**fonts.g*/**", lambda r: r.abort())
    ctx.route("https://wa.me/**", lambda r: (wa.append(r.request.url), r.fulfill(content_type="text/html", body="wa")))
    ctx.on("page", lambda p: (p.on("pageerror", lambda e: errs.append(str(e))), p.on("dialog", lambda d: d.accept())))
txt = lambda u: urllib.parse.unquote(u.split("text=")[1])
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        errs, wa, awa = [], [], []
        c = b.new_context(viewport={"width": 390, "height": 844}, locale="ar-EG"); prep(c, errs, wa)
        ad = b.new_context(viewport={"width": 1200, "height": 900}); prep(ad, errs, awa)
        p = c.new_page(); p.goto(U); p.wait_for_selector("#itemsBody tr")
        n = p.locator("tr.no-price").count(); check("7 bumpers shown without a price", p.evaluate("PRODUCTS.filter(x=>!(x.price>0)).length") == 7 and n >= 7, n)
        big = p.evaluate("""async()=>{const x=PRODUCTS.find(p=>p.price>0).sourceRow, go=async(q,k)=>{const r=await SB.rpc('place_order',{p:{full_name:'Big Buyer',phone:'01155550009',governorate_code:'CAI',city:'x',address:'abc',idempotency_key:k,items:[{product_id:x,qty:q}]}});return r.error?r.error.message:'ok'};return [await go(3000,'big-key-00000000001'),await go(3001,'big-key-00000000002')]}""")
        check("3000 of one item is accepted, 3001 is not", big[0] == "ok" and "bad_quantity" in big[1], big)
        qi = p.locator(".qty-input").first; qi.fill("3000"); qi.press("Tab"); check("3000 fits in the quantity box", qi.input_value() == "3000" and qi.evaluate("e=>e.scrollWidth<=e.clientWidth")); qi.fill("0"); qi.press("Tab")
        l = p.locator("tr.no-price a").first; check("ask-price link goes to the shop's WhatsApp", l.get_attribute("href").startswith("https://wa.me/201270641975?text=") and "اكصدام" in txt(l.get_attribute("href")))
        l.scroll_into_view_if_needed(); p.screenshot(path="shots/b_price.png")
        plus = p.locator("tr:not(.no-price):not(.car-head) .qty-btn:last-child"); plus.nth(0).click(); plus.nth(0).click(); plus.nth(1).click()
        p.reload(); p.wait_for_selector("#orderBox form"); check("cart survives a reload", p.evaluate("CART.size") == 2)
        f = p.locator("#orderBox form"); f.locator("input").nth(0).fill("عميل تجربة"); f.locator("input").nth(1).fill("01155550001"); f.locator("select").select_option("CAI"); f.locator("input").nth(2).fill("مدينة نصر"); f.locator("input").nth(3).fill("شارع 1")
        f.locator("button").click(); p.wait_for_selector(".my-order"); p.wait_for_timeout(700)
        check("order opens WhatsApp to the shop with the order in it", len(wa) == 1 and "201270641975" in wa[0] and "عميل تجربة" in txt(wa[0]) and "الإجمالي" in txt(wa[0]), wa); print(txt(wa[0]) if wa else "")
        check("cart emptied, order shown as waiting", p.evaluate("CART.size") == 0 and "مستني" in p.locator(".my-status").inner_text())
        p.locator("#myOrders").screenshot(path="shots/b_mine.png")
        a = ad.new_page(); a.goto(U + "admin/"); a.fill("input[type=email]", "owner@test.local"); a.fill("input[type=password]", "OwnerPass-123"); a.locator("form button").click(); a.wait_for_timeout(800)
        a.goto(U + "admin/#/admin/orders"); a.locator("td a[href*='/admin/order/']").first.click(); a.wait_for_selector("text=اقبل الطلب"); oid = a.url.split("/")[-1]
        cols = a.evaluate("[...document.querySelectorAll('.st-row .btn'),document.querySelector('h1 .tag')].map(e=>getComputedStyle(e).backgroundColor)"); check("every status has its own colour", len(cols) == 8 == len(set(cols)), cols)
        a.set_viewport_size({"width": 476, "height": 900}); a.screenshot(path="shots/b_colors.png", full_page=True); a.set_viewport_size({"width": 1200, "height": 900})
        a.locator("input.w80").first.fill("5"); a.locator("button", has_text="احفظ التعديلات").click(); a.wait_for_timeout(1000)
        check("shop edit opens WhatsApp to the customer with the change", len(awa) == 1 and "wa.me/201155550001" in awa[0] and "الكمية من 2 إلى 5" in txt(awa[0]) and "#o=" in txt(awa[0]), awa and txt(awa[-1])); print(txt(awa[0]) if awa else "")
        a.screenshot(path="shots/b_admin.png", full_page=True)
        p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_selector(".my-changes"); check("customer sees what changed", "الكمية: 2 ← 5" in p.locator(".my-changes").inner_text(), p.locator(".my-changes").inner_text())
        p.locator("#myOrders").screenshot(path="shots/b_edited.png")
        link = re.search(r"http\S+#o=\S+", txt(awa[0])).group(0); c2 = b.new_context(locale="ar-EG"); prep(c2, errs, []); q = c2.new_page(); q.goto(link); q.wait_for_selector(".my-order"); check("link opens the order on another device", "#o=" not in q.url)
        p.locator(".my-order button", has_text="عدّل الطلب").click(); p.wait_for_selector("#orderBox form"); p.wait_for_timeout(400)
        check("edit cancels the order and refills the cart", p.evaluate("[...CART.values()].sort().join()") == "1,5" and p.locator(".my-order").count() == 0, p.evaluate("[...CART.values()]"))
        check("details are kept", p.locator("#orderBox input").nth(0).input_value() == "عميل تجربة" and p.locator("#orderBox select").input_value() == "CAI")
        p.locator("#orderBox form button").click(); p.wait_for_selector(".my-order"); p.wait_for_timeout(500)
        a.goto(U + "admin/#/admin/orders"); a.wait_for_timeout(800); check("old order is cancelled in the admin", a.locator(".st-cancelled").count() == 1)
        a.locator("td a[href*='/admin/order/']").first.click(); a.locator("button", has_text="اقبل الطلب").click(); a.wait_for_timeout(1000)
        check("accept opens WhatsApp to the customer", len(awa) == 2 and "اتقبل" in txt(awa[1]), awa); print(txt(awa[-1]))
        p.locator(".my-order button", has_text="عدّل الطلب").click(); p.wait_for_timeout(700)
        check("customer cannot cancel after acceptance", "بدأنا فيه" in p.locator("#myOrders").inner_text() and p.evaluate("CART.size") == 0 and "اتقبل" in p.locator(".my-status").inner_text(), p.locator("#myOrders").inner_text())
        p.locator("#myOrders").screenshot(path="shots/b_accepted.png")
        check("no page overflow on phone", p.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        check("no script errors", not errs, errs)
finally: srv.kill()
sys.exit(bad > 0)
