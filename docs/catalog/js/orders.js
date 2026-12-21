/*
 * orders.js — "Send your order" form. Appears when the cart has items; sends them to the database
 * (place_order), so the order shows up in Site B's admin. Needs the live database (window.SB).
 */
(function () {
    var box = document.getElementById("orderBox");
    var govs = null, result = null, busy = false;

    function field(label, input) {
        var l = el("label"); l.appendChild(el("span", null, label)); l.appendChild(input); return l;
    }

    function items() {
        var out = [];
        CART.forEach(function (qty, row) { out.push({ product_id: row, qty: qty }); });
        return out;
    }

    function draw() {
        if (!window.SB) { box.hidden = true; return; }
        box.replaceChildren();
        if (result) {
            box.hidden = false;
            box.appendChild(el("h2", null, t("order.title")));
            var ok = el("p", "form-status full success", t("order.done") + " ");
            var num = el("strong", null, result); num.dir = "ltr"; ok.appendChild(num);
            box.appendChild(ok);
            box.appendChild(el("p", "section-sub", t("order.keep")));
            return;
        }
        if (CART.size === 0) { box.hidden = true; return; }
        box.hidden = false;
        box.appendChild(el("h2", null, t("order.title")));
        box.appendChild(el("p", "section-sub", t("order.sub")));

        var form = el("form", "contact-form"); form.noValidate = true;
        var name = el("input"); name.type = "text"; name.autocomplete = "name"; name.maxLength = 120;
        var phone = el("input"); phone.type = "tel"; phone.inputMode = "tel"; phone.dir = "ltr"; phone.autocomplete = "tel";
        var gov = el("select"); gov.appendChild(el("option", null, t("order.choose"))).value = "";
        (govs || []).forEach(function (g) { var o = el("option", null, state.lang === "ar" ? g.name_ar : g.name_en); o.value = g.code; gov.appendChild(o); });
        var city = el("input"); city.type = "text"; city.maxLength = 120;
        var addr = el("input"); addr.type = "text"; addr.maxLength = 400; addr.autocomplete = "street-address";
        var notes = el("textarea"); notes.rows = 3; notes.maxLength = 1000;
        var wrapAddr = field(t("order.address"), addr); wrapAddr.className = "full";
        var wrapNotes = field(t("order.notes"), notes); wrapNotes.className = "full";
        form.append(field(t("order.name"), name), field(t("order.phone"), phone), field(t("order.gov"), gov), field(t("order.city"), city), wrapAddr, wrapNotes);

        var total = 0, lines = 0;
        CART.forEach(function (qty, row) { total += qty * (PRICE_BY_ROW.get(row) || 0); lines += qty; });
        var sum = el("p", "section-sub full", t("order.items") + ": " + formatNumber(lines) + " · " + t("cart.total") + ": ");
        sum.appendChild(money(total));
        form.appendChild(sum);

        var btn = el("button", null, t("order.send")); btn.type = "submit";
        var wrapBtn = el("div", "full"); wrapBtn.appendChild(btn); form.appendChild(wrapBtn);
        var status = el("p", "form-status full"); status.setAttribute("role", "status"); form.appendChild(status);

        form.addEventListener("submit", function (e) {
            e.preventDefault(); if (busy) return;
            var ph = phone.value.replace(/\s+/g, "");
            var fail = function (key) { status.className = "form-status full error"; status.textContent = t(key); };
            if (!name.value.trim() || !gov.value || !city.value.trim() || !addr.value.trim()) return fail("order.fillAll");
            if (!/^(\+?20|0)?1[0125][0-9]{8}$/.test(ph)) return fail("order.badPhone");
            busy = true; btn.disabled = true; btn.textContent = t("order.sending");
            var key = sessionStorage.getItem("bIdem");
            if (!key) { key = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2); sessionStorage.setItem("bIdem", key); }
            window.SB.rpc("place_order", { p: { full_name: name.value.trim(), phone: ph, governorate_code: gov.value, city: city.value.trim(), address: addr.value.trim(), notes: notes.value.trim(), payment_method: "cod", idempotency_key: key, items: items() } })
                .then(function (res) {
                    busy = false;
                    if (res.error) {
                        var m = res.error.message || "";
                        btn.disabled = false; btn.textContent = t("order.send");
                        return fail(/out_of_stock/.test(m) ? "order.stock" : /rate_limited/.test(m) ? "order.rate" : /bad_phone/.test(m) ? "order.badPhone" : "order.error");
                    }
                    sessionStorage.removeItem("bIdem");
                    result = res.data && res.data.number;
                    CART.clear();
                    renderProducts();
                    draw();
                    box.scrollIntoView();
                });
        });
        box.appendChild(form);
    }

    // Redraw only when the set of cart lines changes (not on every keystroke inside the form).
    var lastSig = "";
    window.onCartChange = function () {
        var sig = Array.from(CART.keys()).join(",") + "|" + Array.from(CART.values()).join(",");
        if (sig === lastSig) return;
        var wasEmpty = lastSig === "" || lastSig === "|";
        lastSig = sig;
        if (result && CART.size) result = null;
        if (box.hidden || CART.size === 0 || wasEmpty) draw();
        else { var s = box.querySelector(".section-sub.full"); if (s) { var total = 0, lines = 0; CART.forEach(function (q, r) { total += q * (PRICE_BY_ROW.get(r) || 0); lines += q; }); s.textContent = t("order.items") + ": " + formatNumber(lines) + " · " + t("cart.total") + ": "; s.appendChild(money(total)); } }
    };
    window.onLangChange = draw;

    if (window.SB) {
        window.SB.from("governorates").select("code,name_en,name_ar,enabled").eq("enabled", true).order("name_en")
            .then(function (res) { govs = res.data || []; draw(); });
    }
})();
