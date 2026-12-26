/*
 * orders.js — "Send your order" form. Appears when the cart has items; sends them to the database
 * (place_order), so the order shows up in Site B's admin. Needs the live database (window.SB).
 */
(function () {
    var box = document.getElementById("orderBox");
    var mine = document.getElementById("myOrders");
    var govs = null, busy = false, notice = null;

    // ---- What this browser remembers: the cart, the delivery details, and the keys of the customer's own orders. ----
    function load(k, d) { try { return JSON.parse(localStorage.getItem(k)) || d; } catch (e) { return d; } }
    function save(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
    var cust = load("bCust", {});
    var keys = load("bOrders", []);          // [{ key }] newest first
    var editing = load("bEdit", null);       // { key, number } while the customer is changing an order (it stays valid until the change is sent); reopen = it was confirmed and he cancelled it to change it
    if (editing && !keys.some(function (k) { return k.key === editing.key; })) setEditing(null);
    function setEditing(e) { editing = e; save("bEdit", e); sessionStorage.removeItem("bIdem"); }
    var live = new Map();                    // key -> order as the database has it now

    // A link sent by the shop (#o=KEY) opens that order on any device.
    function readLink() {
        var m = /^#o=([A-Za-z0-9-]{16,80})$/.exec(location.hash);
        if (!m) return false;
        if (!keys.some(function (k) { return k.key === m[1]; })) { keys.unshift({ key: m[1] }); keys = keys.slice(0, 5); save("bOrders", keys); }
        history.replaceState(null, "", location.pathname + location.search);
        return true;
    }

    function changes(o) {
        if (!o.before) return [];
        var out = [], old = new Map(), n = formatNumber, cur = " " + t("currency");
        var id = function (i) { return i.product_id == null ? i.sku : i.product_id; };
        o.before.items.forEach(function (i) { old.set(id(i), i); });
        o.items.forEach(function (i) {
            var b = old.get(id(i)); old.delete(id(i));
            if (!b) return out.push(t("my.added") + ": " + i.name_ar + " × " + n(i.quantity));
            if (b.quantity !== i.quantity) out.push(i.name_ar + " · " + t("my.qty") + ": " + n(b.quantity) + " ← " + n(i.quantity));
            if (Number(b.unit_price) !== Number(i.unit_price)) out.push(i.name_ar + " · " + t("my.price") + ": " + n(b.unit_price) + " ← " + n(i.unit_price) + cur);
        });
        old.forEach(function (b) { out.push(t("my.removed") + ": " + b.name_ar); });
        if (Number(o.before.shipping_fee) !== Number(o.shipping_fee)) out.push(t("my.ship") + ": " + n(o.shipping_fee) + cur);
        if (Number(o.before.discount) !== Number(o.discount)) out.push(t("my.disc") + ": " + n(o.discount) + cur);
        if (state.lang !== "ar") out = out.map(function (x) { return x.replace(" ← ", " → "); });
        return out;
    }

    function drawMine() {
        var shown = keys.filter(function (k) { return live.get(k.key); });
        mine.replaceChildren(); mine.hidden = !shown.length && !notice;
        if (mine.hidden) return;
        mine.appendChild(el("h2", null, t("my.title")));
        if (notice) { var p = el("p", "form-status " + notice.type, notice.keys.map(t).join(" ")); p.setAttribute("role", "status"); mine.appendChild(p); }
        shown.forEach(function (k) {
            var o = live.get(k.key), card = el("article", "my-order"), off = o.status === "cancelled" || o.status === "returned";
            card.appendChild(el("h3", null, t("my.order") + " " + o.number));
            card.appendChild(el("p", "my-status" + (off ? " off" : o.status === "pending" ? "" : " ok"), t("my." + o.status)));
            var ch = changes(o);
            if (ch.length) {
                var box2 = el("div", "my-changes"); box2.appendChild(el("p", null, t("my.edited")));
                var u = el("ul"); ch.forEach(function (c) { var li = el("li", null, c); li.dir = "auto"; u.appendChild(li); }); box2.appendChild(u); card.appendChild(box2);
            }
            var ul = el("ul");
            o.items.forEach(function (i) { var li = el("li", null, i.name_ar + " × " + formatNumber(i.quantity)); li.dir = "auto"; ul.appendChild(li); });
            card.appendChild(ul);
            if (Number(o.shipping_fee)) { var sh = el("p", null, t("my.ship") + ": "); sh.appendChild(money(Number(o.shipping_fee))); card.appendChild(sh); }
            var tot = el("p", null, t("cart.total") + ": "); tot.appendChild(money(Number(o.total))); card.appendChild(tot);
            // Only after the shop accepts the order. Before that the card says "waiting for our confirmation".
            if (o.status === "confirmed" || o.status === "processing") card.appendChild(el("p", "form-status success", t("my.sent")));
            var act = el("div", "my-actions");
            var wa = el("a", "wa-btn", t("my.contact"));
            wa.href = waLink(t("my.msgAsk").replace("{n}", o.number)); wa.target = "_blank"; wa.rel = "noopener";
            act.appendChild(wa);
            var mineEdit = editing && editing.key === k.key;
            var add = function (cls, key, fn) { var b = el("button", cls, t(key)); b.type = "button"; b.addEventListener("click", function () { fn(k, b); }); act.appendChild(b); };
            if (o.can_cancel && !mineEdit) { add(null, "my.edit", editOrder); add("link-btn", "my.cancel", cancelOrder); }
            if (o.can_reopen) { add(null, "my.reopen", reopenOrder); add("link-btn", "my.cancel", cancelOrder); }      // confirmed: cancel first, then edit
            if (mineEdit) add(editing.reopen ? "link-btn" : null, editing.reopen ? "my.drop" : "my.keep", keepOrder);
            if (o.status !== "pending" && !mineEdit) { var hide = el("button", "link-btn", t("my.hide")); hide.type = "button"; hide.addEventListener("click", function () { forget(k.key); drawMine(); }); act.appendChild(hide); }
            card.appendChild(act);
            if (mineEdit) card.appendChild(el("p", "section-sub", t(editing.reopen ? "my.reopening" : "my.editing")));
            else if (o.can_cancel) card.appendChild(el("p", "section-sub", t("my.editHint")));
            else if (o.can_reopen) card.appendChild(el("p", "section-sub", t("my.reopenHint")));
            else if (!off && o.status !== "delivered") card.appendChild(el("p", "section-sub", t("my.locked")));
            mine.appendChild(card);
        });
    }

    function forget(key) { keys = keys.filter(function (k) { return k.key !== key; }); live.delete(key); save("bOrders", keys); }

    function refresh() {
        if (!window.SB || !keys.length) return Promise.resolve();
        return readOrders().then(function () {
            var o = editing && live.get(editing.key);
            var gone = editing && !keys.some(function (k) { return k.key === editing.key; });      // no answer (offline) is not "gone"
            if (editing && !busy && (gone || (o && !canEdit(o)))) tooLate(); else drawMine();
        });
    }

    function canEdit(o) { return o.can_cancel || (editing && editing.reopen && o.cancelled_by_customer); }

    function readOrders() {
        return Promise.all(keys.map(function (k) {
            return window.SB.rpc("my_order", { p_key: k.key }).then(function (r) {
                if (r.error) return;
                if (!r.data || (r.data.cancelled_by_customer && !(editing && editing.reopen && editing.key === k.key))) forget(k.key); else live.set(k.key, r.data);
            });
        }));
    }

    // Edit = put the order's items in the cart. The order itself is not touched until the change is sent, so leaving in the middle never loses it.
    // The database changes it in one step (same number), refuses once the shop has confirmed, and emails the shop what changed (supabase/15).
    function editOrder(k, btn) {
        btn.disabled = true;
        window.SB.rpc("my_order", { p_key: k.key }).then(function (r) {
            if (r.error || !r.data) { notice = { type: "error", keys: ["my.err"] }; return drawMine(); }
            live.set(k.key, r.data);
            if (!r.data.can_cancel) return tooLate();
            startEdit({ key: k.key, number: r.data.number }, r.data);
        });
    }

    // The shop already confirmed it: cancel it first (the shop is told), then change it and send it again under the same number.
    function reopenOrder(k, btn) {
        if (!confirm(t("my.reopenSure"))) return;
        btn.disabled = true;
        window.SB.rpc("cancel_my_order", { p_key: k.key, p_confirmed: true }).then(function (r) {
            if (r.error) { notice = { type: "error", keys: [/already_confirmed/.test(r.error.message || "") ? "my.locked" : "my.err"] }; return refresh(); }
            live.set(k.key, r.data);
            startEdit({ key: k.key, number: r.data.number, reopen: true }, r.data);
        });
    }

    function startEdit(edit, o) {
        var skipped = false, byId = new Map(PRODUCTS.map(function (p) { return [p.sourceRow, p]; }));
        CART.clear();
        o.items.forEach(function (i) {
            var p = byId.get(i.product_id);
            if (!p || p.soldOut || !(p.price > 0)) { skipped = true; return; }
            CART.set(p.sourceRow, Math.min(MAX_QTY, (CART.get(p.sourceRow) || 0) + i.quantity));
        });
        setEditing(edit);
        notice = skipped ? { type: "error", keys: ["my.skipped"] } : null;
        clearFilters(); draw(); drawMine();
        (CART.size ? document.getElementById("cartList").closest("tfoot") : mine).scrollIntoView();
    }

    function keepOrder(k) { if (editing && editing.reopen) forget(k.key); setEditing(null); notice = null; CART.clear(); renderProducts(); draw(); drawMine(); }

    function tooLate() {
        if (editing) { setEditing(null); CART.clear(); renderProducts(); draw(); }
        notice = { type: "error", keys: ["my.late"] };
        drawMine(); mine.scrollIntoView();
    }

    function cancelOrder(k, btn) {
        var known = !!(live.get(k.key) || {}).can_reopen;
        if (!confirm(t("my.sure"))) return;
        btn.disabled = true;
        window.SB.rpc("cancel_my_order", known ? { p_key: k.key, p_confirmed: true } : { p_key: k.key }).then(function (r) {
            if (!r.error) { forget(k.key); notice = { type: "success", keys: ["my.gone"] }; return drawMine(); }
            notice = { type: "error", keys: [/already_confirmed/.test(r.error.message || "") ? "my.late" : "my.err"] };
            return refresh();
        });
    }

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
        if (CART.size === 0) { box.hidden = true; return; }
        box.hidden = false;
        box.appendChild(el("h2", null, editing ? t("order.editTitle").replace("{n}", editing.number) : t("order.title")));
        box.appendChild(el("p", "section-sub", t(editing ? (editing.reopen ? "my.reopening" : "my.editing") : "order.sub")));

        var form = el("form", "contact-form"); form.noValidate = true;
        var name = el("input"); name.type = "text"; name.autocomplete = "name"; name.maxLength = 120;
        var phone = el("input"); phone.type = "tel"; phone.inputMode = "tel"; phone.dir = "ltr"; phone.autocomplete = "tel";
        var gov = el("select"); gov.appendChild(el("option", null, t("order.choose"))).value = "";
        (govs || []).forEach(function (g) { var o = el("option", null, state.lang === "ar" ? g.name_ar : g.name_en); o.value = g.code; gov.appendChild(o); });
        var city = el("input"); city.type = "text"; city.maxLength = 120;
        var addr = el("input"); addr.type = "text"; addr.maxLength = 400; addr.autocomplete = "street-address";
        var notes = el("textarea"); notes.rows = 3; notes.maxLength = 1000;
        name.value = cust.name || ""; phone.value = cust.phone || ""; gov.value = cust.gov || ""; city.value = cust.city || ""; addr.value = cust.addr || ""; notes.value = cust.notes || "";
        var wrapAddr = field(t("order.address"), addr); wrapAddr.className = "full";
        var wrapNotes = field(t("order.notes"), notes); wrapNotes.className = "full";
        form.append(field(t("order.name"), name), field(t("order.phone"), phone), field(t("order.gov"), gov), field(t("order.city"), city), wrapAddr, wrapNotes);

        var total = 0, lines = 0;
        CART.forEach(function (qty, row) { total += qty * (PRICE_BY_ROW.get(row) || 0); lines += qty; });
        var sum = el("p", "section-sub full", t("order.items") + ": " + formatNumber(lines) + " · " + t("cart.total") + ": ");
        sum.appendChild(money(total));
        form.appendChild(sum);

        var sendKey = editing ? "order.sendEdit" : "order.send";
        var btn = el("button", null, t(sendKey)); btn.type = "submit";
        var wrapBtn = el("div", "full"); wrapBtn.appendChild(btn); form.appendChild(wrapBtn);
        var status = el("p", "form-status full"); status.setAttribute("role", "status"); form.appendChild(status);

        form.addEventListener("submit", function (e) {
            e.preventDefault(); if (busy) return;
            var ph = phone.value.replace(/\s+/g, "");
            var fail = function (key) { status.className = "form-status full error"; status.textContent = t(key); };
            if (!name.value.trim() || !gov.value || !city.value.trim() || !addr.value.trim()) return fail("order.fillAll");
            if (!/^(\+?20|0)?1[0125][0-9]{8}$/.test(ph)) return fail("order.badPhone");
            busy = true; btn.disabled = true; btn.textContent = t("order.sending");
            cust = { name: name.value.trim(), phone: ph, gov: gov.value, city: city.value.trim(), addr: addr.value.trim(), notes: notes.value.trim() }; save("bCust", cust);
            var key = sessionStorage.getItem("bIdem");
            if (!key) { key = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2); sessionStorage.setItem("bIdem", key); }
            var edit = editing, p = { full_name: name.value.trim(), phone: ph, governorate_code: gov.value, city: city.value.trim(), address: addr.value.trim(), notes: notes.value.trim(), items: items() };
            if (!edit) { p.payment_method = "cod"; p.idempotency_key = key; }
            (edit ? window.SB.rpc("edit_my_order", { p_key: edit.key, p: p }) : window.SB.rpc("place_order", { p: p })).then(function (res) {
                    if (edit && res.error && /already_confirmed/.test(res.error.message || "")) { busy = false; tooLate(); return refresh(); }
                    if (res.error) {
                        busy = false;
                        var m = res.error.message || "";
                        btn.disabled = false; btn.textContent = t(sendKey);
                        return fail(/out_of_stock/.test(m) ? "order.stock" : /price_on_request/.test(m) ? "order.noPrice" : /bad_quantity/.test(m) ? "order.qtyMax" : /rate_limited/.test(m) ? "order.rate" : /bad_phone/.test(m) ? "order.badPhone" : "order.error");
                    }
                    if (!edit) { keys.unshift({ key: key }); keys = keys.slice(0, 5); save("bOrders", keys); }
                    setEditing(null);
                    notice = null;
                    CART.clear();
                    renderProducts();
                    draw();
                    busy = false;
                    if (edit) notice = { type: "success", keys: ["my.editSent"] };
                    return refresh().then(function () { mine.scrollIntoView(); });      // the database emails the shop (supabase/13, 15)
                });
        });
        box.appendChild(form);
    }

    // Redraw only when the set of cart lines changes (not on every keystroke inside the form).
    var lastSig = "";
    window.onCartChange = function () {
        var sig = Array.from(CART.keys()).join(",") + "|" + Array.from(CART.values()).join(",");
        if (sig === lastSig) return;
        save("bCart", Array.from(CART.entries()));
        var wasEmpty = lastSig === "" || lastSig === "|";
        lastSig = sig;
        if (box.hidden || CART.size === 0 || wasEmpty) draw();
        else { var s = box.querySelector(".section-sub.full"); if (s) { var total = 0, lines = 0; CART.forEach(function (q, r) { total += q * (PRICE_BY_ROW.get(r) || 0); lines += q; }); s.textContent = t("order.items") + ": " + formatNumber(lines) + " · " + t("cart.total") + ": "; s.appendChild(money(total)); } }
    };
    window.onLangChange = function () { draw(); drawMine(); };

    // Bring back the cart from the last visit (only items that can still be ordered).
    var orderable = new Set(PRODUCTS.filter(function (p) { return !p.soldOut && p.price > 0; }).map(function (p) { return p.sourceRow; }));
    load("bCart", []).forEach(function (e) { if (orderable.has(e[0]) && e[1] > 0) CART.set(e[0], Math.min(MAX_QTY, e[1])); });
    if (CART.size) renderProducts();

    if (window.SB) {
        window.SB.from("governorates").select("code,name_en,name_ar,enabled").eq("enabled", true).order("name_en")
            .then(function (res) { govs = res.data || []; draw(); drawMine(); });
        window.SB.from("settings").select("key,value").eq("key", "whatsapp_number").then(function (res) {
            var n = res.data && res.data[0] && String(res.data[0].value || "").replace(/\D/g, "").replace(/^0(?=1)/, "20");
            if (n && n !== SHOP_WA) { SHOP_WA = n; renderProducts(); drawMine(); }
        });
        var linked = readLink();
        refresh().then(function () { if (linked && !mine.hidden) mine.scrollIntoView(); });
        window.addEventListener("hashchange", function () { if (readLink()) refresh().then(function () { mine.scrollIntoView(); }); });
        // Show the shop's confirmation or edits without a reload.
        document.addEventListener("visibilitychange", function () { if (!document.hidden) refresh(); });
        setInterval(function () { if (!document.hidden) refresh(); }, 60000);
    }
})();
