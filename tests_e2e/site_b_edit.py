"""Site B: a customer edits his order (same number) until the shop confirms it; after that he must cancel it first. The shop is emailed what changed. Local database only."""
import json, subprocess, sys, time, pathlib, os, glob
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent; os.chdir(R); (R / "shots").mkdir(exist_ok=True)
env = {**os.environ, "PGPASSWORD": "kp_local_pw"}
P = ["psql", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-U", "kp"]
subprocess.run(P + ["-d", "postgres", "-c", "drop database if exists kp_e2e", "-c", "create database kp_e2e"], env=env, check=True)
fs = ["tests/stub_supabase.sql", "01_schema.sql", "02_seed.sql", "04_business_system.sql", "05_edit_order.sql", "06_manual_availability.sql", "07_availability_manual_only.sql", "08_customer_account.sql", "09_stock_drives_availability.sql", "10_site_b_products.sql", "11_site_b_products_list_xlsx.sql", "12_site_b_order_flow.sql", "tests/stub_net.sql"]
subprocess.run(P + ["-d", "kp_e2e"] + sum([["-f", "../supabase/" + f] for f in fs], []) + ["-f", "seed_e2e.sql"], env=env, check=True, stdout=subprocess.DEVNULL)
mail13 = (R.parent / "supabase/13_site_b_order_email.sql").read_text().replace("create extension if not exists pg_net;", "")
subprocess.run(P + ["-d", "kp_e2e"], input=mail13 + (R.parent / "supabase/15_site_b_customer_edit.sql").read_text() + "select connect_order_email('https://script.google.com/macros/s/t/exec'); delete from net.calls;", text=True, env=env, check=True, stdout=subprocess.DEVNULL)
def sql(q): return subprocess.run(P + ["-d", "kp_e2e", "-c", q], env=env, check=True, capture_output=True, text=True).stdout.strip()
OWNER = sql("select user_id from staff limit 1") if sql("select to_regclass('staff')") else "11111111-1111-1111-1111-111111111111"
def shop_confirms(n): sql(f"set request.jwt.claim.sub='{OWNER}'; select set_order_status((select id from orders where number='{n}'),'confirmed')")
orders = lambda: sql("select string_agg(number||':'||status,' ' order by id) from orders")
mails = lambda: json.loads(sql("select coalesce(json_agg(body order by id),'[]') from net.calls"))
srv = subprocess.Popen([sys.executable, "bridge.py"]); time.sleep(1.5); bad = 0
def check(n, c, x=""):
    global bad; bad += not c; print(("PASS " if c else "FAIL ") + n + ("" if c else " :: " + str(x)))
fake = (R / "fake_supabase.js").read_text(); U = "http://127.0.0.1:8099/catalog/"
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome") + glob.glob("/opt/pw-browsers/chromium-*/*/chrome") + ["/usr/bin/google-chrome"])[0], args=["--no-sandbox"])
        errs = []
        c = b.new_context(viewport={"width": 390, "height": 844}); c.route("**cdn.jsdelivr.net/**", lambda r: r.fulfill(content_type="text/javascript", body=fake))
        c.on("page", lambda p: (p.on("pageerror", lambda e: errs.append(str(e))), p.on("dialog", lambda d: d.accept())))
        c.add_init_script("try{localStorage.getItem('lang')||localStorage.setItem('lang','ar')}catch(e){}")
        p = c.new_page()
        def load(): p.goto(U); p.wait_for_selector("#itemsBody tr"); p.wait_for_timeout(600)
        plus = lambda i, n=1: [p.locator("#itemsBody tr:not(.no-price):not(.car-head) .qty-btn:last-child").nth(i).click() for _ in range(n)]
        cart = lambda: p.evaluate("[...CART.values()].sort().join()")
        mine = lambda: p.locator("#myOrders").inner_text()
        def send(): p.locator("#orderBox form button").click(); p.wait_for_timeout(1500)
        def tick(): p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_timeout(800)
        btn = lambda x: p.locator(".my-order", has=p.locator("button", has_text=x)).first.locator("button", has_text=x)      # newest order first
        load(); plus(0, 2); plus(1)
        f = p.locator("#orderBox form"); f.locator("input").nth(0).fill("عميل تجربة"); f.locator("input").nth(1).fill("01155550001"); f.locator("select").select_option("CAI"); f.locator("input").nth(2).fill("مدينة نصر"); f.locator("input").nth(3).fill("شارع 1")
        send(); n1 = sql("select number from orders"); check("order sent and waiting", orders() == f"{n1}:pending" and btn("عدّل الطلب").count() == 1, orders())
        p.locator("#myOrders").screenshot(path="shots/edit_1_waiting.png")

        btn("عدّل الطلب").click(); p.wait_for_timeout(700)
        check("editing fills the cart and leaves the order alone", cart() == "1,2" and orders() == f"{n1}:pending", (cart(), orders()))
        p.wait_for_timeout(2500); check("the chosen items are on the screen", p.evaluate("(()=>{const r=cartList.getBoundingClientRect();return r.top>=60&&r.top<500})()")); p.screenshot(path="shots/edit_2_cart.png"); p.locator("#orderBox").screenshot(path="shots/edit_3_form.png")
        load(); check("a reload keeps the edit going", "تعديل الطلب رقم" in p.locator("#orderBox h2").inner_text() and cart() == "1,2")
        btn("سيب الطلب").click(); p.wait_for_timeout(300); check("leaving the edit keeps the order", cart() == "" and orders() == f"{n1}:pending" and btn("عدّل الطلب").count() == 1)

        btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0, 3); p.locator(".cart-remove").nth(1).click(); plus(2); send()
        check("sending the edit keeps the same order and number", orders() == f"{n1}:pending" and p.locator(".my-order").count() == 1 and "التعديل وصلنا" in mine() and cart() == "", (orders(), mine()))
        m = mails(); ch = " | ".join(c["s"] for c in m[-1].get("changes", [])); print("   email:", ch)
        check("the shop is emailed exactly what changed", len(m) == 2 and m[-1]["kind"] == "edited" and m[-1]["number"] == n1 and len(m[-1]["changes"]) == 3 and all(x in ch for x in ["زيادة 3", "شال صنف", "زوّد صنف جديد"]), ch)
        pathlib.Path("shots/mail_edit.json").write_text(json.dumps(m[-1], ensure_ascii=False))

        # the shop confirms while the customer is in the middle of an edit
        btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0); before = sql("select sum(quantity) from order_items"); shop_confirms(n1); send()
        check("confirmed meanwhile: the edit is refused, the order stands", orders() == f"{n1}:confirmed" and sql("select sum(quantity) from order_items") == before and "اتأكد خلاص" in mine() and cart() == "" and len(mails()) == 2, (orders(), mine()))
        check("after confirmation: only cancel-then-edit is offered", btn("عدّل الطلب").count() == 0 and btn("إلغاء الطلب وتعديله").count() == 1 and "لازم تلغيه الأول" in mine(), mine())
        p.locator("#myOrders").screenshot(path="shots/edit_4_confirmed.png")

        btn("إلغاء الطلب وتعديله").click(); p.wait_for_timeout(900); m = mails()
        check("cancelled first, shop told it was confirmed, items in the cart", orders() == f"{n1}:cancelled" and m[-1]["kind"] == "cancelled" and m[-1]["was_confirmed"] is True and cart() == "1,5", (orders(), cart()))
        load(); check("a reload keeps the cancelled order open for editing", cart() == "1,5" and "تعديل الطلب رقم" in p.locator("#orderBox h2").inner_text() and "ملغي لحد ما تبعت" in mine(), mine()); p.locator("#myOrders").screenshot(path="shots/edit_5_reopen.png")
        plus(3); send(); m = mails()
        check("sent again: same number, waiting for confirmation, shop told", orders() == f"{n1}:pending" and m[-1]["kind"] == "edited" and m[-1]["reopened"] is True and len(m[-1]["changes"]) == 1 and btn("عدّل الطلب").count() == 1, (orders(), m[-1].get("changes")))

        # and so on: a second round, then the customer gives up
        shop_confirms(n1); tick(); btn("إلغاء الطلب وتعديله").click(); p.wait_for_timeout(900); btn("مش عايز الطلب").click(); p.wait_for_timeout(400)
        check("giving up leaves it cancelled and clears the page", orders() == f"{n1}:cancelled" and cart() == "" and p.locator(".my-order").count() == 0)

        # an open page notices the confirmation by itself
        sql("delete from rate_limit"); load(); plus(0); send(); n2 = sql("select number from orders order by id desc limit 1"); btn("عدّل الطلب").click(); p.wait_for_timeout(700); shop_confirms(n2); tick()
        check("open page closes the edit by itself after confirmation", cart() == "" and "اتأكد خلاص" in mine() and p.locator("#orderBox").is_hidden(), mine())
        sql(f"set request.jwt.claim.sub='{OWNER}'; select set_order_status((select id from orders where number='{n2}'),'processing')"); tick()
        check("being prepared: closed", btn("إلغاء الطلب").count() == 0 and "بدأنا نجهز" in mine(), mine())
        load(); plus(0); send(); n3 = sql("select number from orders order by id desc limit 1"); btn("إلغاء الطلب").click(); p.wait_for_timeout(800)
        check("customer can cancel before confirmation, shop told", orders().endswith(f"{n3}:cancelled") and mails()[-1]["was_confirmed"] is False and "اتلغى" in mine(), orders())

        # admin: history shows the change; accepting an order that changed while the page was open is stopped
        load(); plus(0); send(); n4 = sql("select number from orders order by id desc limit 1"); oid = sql(f"select id from orders where number='{n4}'")
        ad = b.new_context(viewport={"width": 1200, "height": 1000}, locale="ar-EG"); ad.route("**cdn.jsdelivr.net/**", lambda r: r.fulfill(content_type="text/javascript", body=fake)); ad.route("https://wa.me/**", lambda r: r.fulfill(body="wa"))
        ad.add_init_script(f"localStorage.setItem('fake_token','{OWNER}');localStorage.getItem('lang')||localStorage.setItem('lang','ar')"); q = ad.new_page(); q.on("pageerror", lambda e: errs.append(str(e))); q.on("dialog", lambda d: d.accept())
        q.goto(U + "admin/#/admin/order/" + oid); q.wait_for_selector(".btn.st-confirmed")
        btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0, 2); send()
        q.locator(".btn.st-confirmed").first.click(); q.wait_for_timeout(1200)
        check("admin: confirming a changed order is stopped and the new version is shown", orders().endswith(f"{n4}:pending") and "العميل عدّل الطلب" in q.locator(".timeline").inner_text() and "زيادة 2" in q.locator(".timeline").inner_text(), orders())
        q.locator(".timeline").screenshot(path="shots/admin_history.png")
        q.locator(".btn.st-confirmed").first.click(); q.wait_for_timeout(1200); check("admin: then confirming works", orders().endswith(f"{n4}:confirmed"), orders())
        check("no page overflow on phone", p.evaluate("document.documentElement.scrollWidth<=innerWidth")); check("no script errors", not errs, errs)
finally: srv.kill()
sys.exit(bad > 0)
