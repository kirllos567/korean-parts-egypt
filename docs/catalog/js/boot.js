/*
 * boot.js — connects this page to its own Supabase database (Site B project).
 * It replaces the PRODUCTS snapshot (data.js) with the live products, then starts app.js.
 * If the database cannot be reached within a few seconds the page keeps working from data.js.
 */
(function () {
    var SB_URL = "https://pehpnzxcbenakhsohsxh.supabase.co";
    var SB_KEY = "sb_publishable_6HwRIRHHxg9kmGtSAogMWg_9n0aiyZz";
    window.SB = null;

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
            window.SB = r.sb;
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
