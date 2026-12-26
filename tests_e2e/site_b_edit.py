"""Site B: a customer edits his order until the shop confirms it, and never after. Local database only."""
import subprocess, sys, time, pathlib, os, glob
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent; os.chdir(R); (R / "shots").mkdir(exist_ok=True)
env = {**os.environ, "PGPASSWORD": "kp_local_pw"}
P = ["psql", "-q", "-At", "-v", "ON_ERROR_STOP=1", "-h", "127.0.0.1", "-U", "kp"]
subprocess.run(P + ["-d", "postgres", "-c", "drop database if exists kp_e2e", "-c", "create database kp_e2e"], env=env, check=True)
fs = ["tests/stub_supabase.sql", "01_schema.sql", "02_seed.sql", "04_business_system.sql", "05_edit_order.sql", "06_manual_availability.sql", "07_availability_manual_only.sql", "08_customer_account.sql", "09_stock_drives_availability.sql", "10_site_b_products.sql", "11_site_b_products_list_xlsx.sql", "12_site_b_order_flow.sql"]
subprocess.run(P + ["-d", "kp_e2e"] + sum([["-f", "../supabase/" + f] for f in fs], []) + ["-f", "seed_e2e.sql"], env=env, check=True, stdout=subprocess.DEVNULL)
def sql(q): return subprocess.run(P + ["-d", "kp_e2e", "-c", q], env=env, check=True, capture_output=True, text=True).stdout.strip()
OWNER = sql("select user_id from staff limit 1") if sql("select to_regclass('staff')") else "11111111-1111-1111-1111-111111111111"
def shop_confirms(n): sql(f"set request.jwt.claim.sub='{OWNER}'; select set_order_status((select id from orders where number='{n}'),'confirmed')")
orders = lambda: sql("select string_agg(number||':'||status,' ' order by id) from orders")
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
        n2 = sql("select max(id) from orders"); n2 = sql(f"select number from orders where id={n2}")
        check("sending the edit replaces the order", orders() == f"{n1}:cancelled {n2}:pending" and p.locator(".my-order").count() == 1 and "التعديل وصلنا" in mine() and cart() == "", (orders(), mine()))
        check("new quantities saved, shop sees what it replaces", sql(f"select string_agg(quantity::text,',' order by quantity) from order_items i join orders o on o.id=order_id where number='{n2}'") == "1,5" and f"تعديل للطلب رقم {n1}" in sql(f"select notes from orders where number='{n2}'"))
        check("the edit note does not pile up in the customer's own notes", p.evaluate("JSON.parse(localStorage.bCust).notes") == "")

        # the shop confirms while the customer is in the middle of an edit
        btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0); shop_confirms(n2); send()
        check("confirmed meanwhile: the edit is refused, the order stands", orders() == f"{n1}:cancelled {n2}:confirmed" and "اتأكد خلاص" in mine() and cart() == "", (orders(), mine()))
        check("no edit or cancel button after confirmation", btn("عدّل الطلب").count() == 0 and btn("إلغاء الطلب").count() == 0 and "مبقاش ينفع يتعدل" in mine())
        p.locator("#myOrders").screenshot(path="shots/edit_4_confirmed.png")
        k2 = p.evaluate("JSON.parse(localStorage.bOrders)[0].key")
        check("the database itself refuses", "already_confirmed" in p.evaluate("k=>SB.rpc('cancel_my_order',{p_key:k}).then(r=>r.error&&r.error.message)", k2))

        # the exact race: confirmed after the new version was placed, before the old one was cancelled
        load(); plus(0); send(); n3 = sql("select number from orders order by id desc limit 1"); btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0)
        p.evaluate("()=>{const o=SB.rpc.bind(SB);window._o=o;SB.rpc=async(n,a)=>{if(n==='cancel_my_order'&&!window._hit){window._hit=1;await new Promise(r=>setTimeout(r,1500));}return o(n,a)}}")
        p.locator("#orderBox form button").click(); p.wait_for_timeout(900); shop_confirms(n3); p.wait_for_timeout(2500)
        check("race: the confirmed one stands, the new one is cancelled", orders().split()[-2] == f"{n3}:confirmed" and orders().split()[-1].endswith(":cancelled") and "اتأكد خلاص" in mine(), (orders(), mine()))

        # over the limit of orders per hour: the edit is refused and the original is untouched
        sql("delete from rate_limit"); load(); plus(0); send(); btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0); before = orders()
        sql("insert into rate_limit(bucket) select 'order:01155550001' from generate_series(1,5)"); send()
        check("a refused edit leaves the original order", orders() == before and before.endswith(":pending") and p.locator("#orderBox .form-status.error").count() == 1, orders())
        sql("delete from rate_limit"); btn("سيب الطلب").click()

        # connection lost between the two steps: finished on the next check
        load(); plus(0); send(); btn("عدّل الطلب").click(); p.wait_for_timeout(700); plus(0)
        p.evaluate("()=>{const o=SB.rpc.bind(SB);window._o=o;SB.rpc=async(n,a)=>n==='cancel_my_order'?{error:{message:'Failed to fetch'}}:o(n,a)}"); send()
        two = orders().split()[-2:]; p.evaluate("SB.rpc=window._o"); load(); tick()
        check("lost connection: old version is cancelled on the next visit", [x.split(":")[1] for x in two] == ["pending", "pending"] and [x.split(":")[1] for x in orders().split()[-2:]] == ["cancelled", "pending"], (two, orders()))
        # confirmed while editing and the page just sits there
        btn("عدّل الطلب").click(); p.wait_for_timeout(700); shop_confirms(orders().split()[-1].split(":")[0]); tick()
        check("open page closes the edit by itself after confirmation", cart() == "" and "اتأكد خلاص" in mine() and p.locator("#orderBox").is_hidden(), mine())
        load(); plus(0); send(); last = orders().split()[-1].split(":")[0]; btn("إلغاء الطلب").click(); p.wait_for_timeout(800)
        check("customer can cancel before confirmation", orders().endswith(f"{last}:cancelled") and "اتلغى" in mine(), orders())
        check("no page overflow on phone", p.evaluate("document.documentElement.scrollWidth<=innerWidth")); check("no script errors", not errs, errs)
finally: srv.kill()
sys.exit(bad > 0)
