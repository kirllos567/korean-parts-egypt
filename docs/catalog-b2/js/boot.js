/*
 * boot.js — connects this page to its own Supabase database (Site B project).
 * It replaces the PRODUCTS snapshot (data.js) with the live products, then starts app.js.
 * If the database cannot be reached within a few seconds the page keeps working from data.js.
 */
(function () {
    var SB_URL = "https://pehpnzxcbenakhsohsxh.supabase.co";
    var SB_KEY = "sb_publishable_6HwRIRHHxg9kmGtSAogMWg_9n0aiyZz";
    window.SB = null;

    // ---- B2 IS A TEST PAGE ----
    // It reads the real products, but must never write to the real shop: orders, inquiries and cancellations stop here.
    // When B2's design replaces B1, copy only the design (index.html, style.css, app.js), not this file or orders.js.
    var BLOCKED = ["place_order", "submit_inquiry", "cancel_my_order"];
    function testOnly(sb) {
        var real = sb.rpc.bind(sb);
        sb.rpc = function (name) {
            if (BLOCKED.indexOf(name) >= 0) return Promise.resolve({ data: null, error: { message: "b2_test_page" } });
            return real.apply(null, arguments);
        };
        return sb;
    }
    ["order.error", "form.sendError", "my.err"].forEach(function (k) {
        I18N.en[k] = "Test version (B2): nothing was sent.";
        I18N.ar[k] = "نسخة تجريبية (B2): لم يتم إرسال أي شيء.";
    });

    function loadScript(src) {
        return new Promise(function (resolve) {
            var s = document.createElement("script");
            s.src = src; s.onload = resolve; s.onerror = resolve;
            document.body.appendChild(s);
        });
    }

    var fromDb = import("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm").then(function (m) {
        var sb = m.createClient(SB_URL, SB_KEY);
        return sb.from("products")
            .select("id,manufacturer,name_ar,oem_number,price,sale_price,in_stock")
            .eq("is_active", true).order("id").range(0, 4999)
            .then(function (res) { return res.error || !res.data ? null : { sb: sb, rows: res.data }; });
    }).catch(function () { return null; });

    var timeout = new Promise(function (resolve) { setTimeout(function () { resolve(null); }, 6000); });

    Promise.race([fromDb, timeout]).then(function (r) {
        if (r) {
            window.SB = testOnly(r.sb);
            var rows = r.rows.map(function (x) {
                return {
                    sourceRow: x.id, code: x.oem_number || "", maker: x.manufacturer || "",
                    makerBase: (x.manufacturer || "").replace(/\s*\(.*\)\s*$/, "").trim(),
                    name: x.name_ar, price: Number(x.sale_price != null ? x.sale_price : x.price),
                    soldOut: x.in_stock === false
                };
            });
            PRODUCTS.splice.apply(PRODUCTS, [0, PRODUCTS.length].concat(rows));
        }
        return loadScript("./js/app.js?v=3");
    }).then(function () { return loadScript("./js/orders.js?v=3"); });
})();
