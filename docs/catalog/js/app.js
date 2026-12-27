/*
 * app.js — the "brain" of the page.
 * It reads PRODUCTS (data.js, generated from your Excel file) and I18N (i18n.js),
 * builds the product table, and reacts to typing, clicks and language changes.
 *
 * SECURITY NOTE: product text is inserted with textContent (never innerHTML),
 * so even if a name contained <script>, the browser would show it as plain
 * text and not run it.
 */

// ---------- 1. State: everything that can change lives here ----------
const state = {
    lang: "en",
    query: "",
    maker: "all",     // matches product.makerBase
    car: "all",       // matches one of the labels from carsOf(product.name)
    sort: "sheet"
};

// What the contact form is currently showing (kept as KEYS so it can be
// re-translated when the language changes).
const formView = { errors: {}, status: null };

// ---------- 2. Small helpers ----------
const $ = (id) => document.getElementById(id);

function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
}

function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
}

// "nu-latn" = always show 0-9 digits (also in Arabic).
function locale() { return state.lang === "ar" ? "ar-EG-u-nu-latn" : "en-US"; }
function formatNumber(n) { return new Intl.NumberFormat(locale()).format(n); }

// Normalise text for searching: lowercase and unify Arabic letter variants,
// so "اكسنت" finds "أكسنت" and "طلمبه" finds "طلمبة".
function normalize(text) {
    return String(text === null || text === undefined ? "" : text)
        .toLowerCase()
        .replace(/[ً-ْـ]/g, "")   // Arabic diacritics + tatweel
        .replace(/[أإآ]/g, "ا")
        .replace(/ى/g, "ي")
        .replace(/ة/g, "ه")
        .trim();
}

function saveLang(lang) { try { localStorage.setItem("lang", lang); } catch (e) { /* ignore */ } }
function loadLang() { try { return localStorage.getItem("lang"); } catch (e) { return null; } }

// ---------- 3. Data rules ----------
// Search text of each product is built once (name + code + maker).
const SEARCH_TEXT = new Map(PRODUCTS.map((p) => [p, normalize(p.name + " " + p.code + " " + p.maker)]));

// ---- Cars: which car a part is for is worked out from its name (first car named wins). ----
const OTHER_CAR = "قطع عامة / موديل مش محدد";
const CARS = [
    ["النترا", /النتر|الانتر|elantra|\b(md|ad|hd|cn7)\b/],
    ["اكسنت", /اكسنت|اكسينت|accent|\b(rb|br)\b/],
    ["فيرنا", /فيرنا|verna/],
    ["اتوس", /اتوس|atos/],
    ["اكسيل", /اكسيل|excel/],
    ["توسان", /توسان|tucson|\bnx4\b/],
    ["سوناتا", /سوناتا|sonata|\b(nf|yf)\b/],
    ["ماتريكس", /ماتريكس|matrix/],
    ["لانوس", /لانوس|lanos/],
    ["نوبيرا", /نوبيرا|nubira/],
    ["سيراتو", /سيراتو|سوراتو|cerato/],
    ["كارينز", /كارينز|كارنز|carens/],
    ["جتس", /جتس|جتز|getz/],
    ["سبورتاج", /سبورتاج|sportag/],
    ["سول", /(^|[\s\-(])سول($|[\s\-)\d])|\bsoul\b/],
    ["بيكانتو", /بيكانتو|picanto/],
    ["I10", /\bi10\b|\bاي10\b/],
    ["I30", /\bi30\b|\bاي30\b/],
    ["IX35", /\bix35\b/],
    ["افيو", /افيو|aveo/],
    ["اوبترا", /اوبترا|optra/],
    ["تيفولي", /تيفولي|tivoli/],
    ["ريو", /(^|[\s\-(])ريو($|[\s\-)\d])|\brio\b/],
    ["سولاريس", /سولاريس|solaris/],
    ["كريتا", /كريتا|creta/]
];
// A part gets one label per car written in its name, as written there: "نيو اكسنت", "اكسنت RB", "النترا MD" ...
// A part that names several cars (e.g. "نيو سوراتو و النترا") is listed under each of them.
const CAR_CODES = { "اكسنت": ["rb", "br"], "النترا": ["md", "ad", "hd", "cn7"], "توسان": ["nx4"], "سوناتا": ["nf", "yf"] };
const CAR_FAMILY = new Map();   // label -> plain car name (used to keep a car's variants next to each other)
function carsOf(name) {
    const n = normalize(name);
    const out = [];
    CARS.forEach(([car, re]) => {
        const m = re.exec(n);
        if (!m) return;
        const isNew = /نيو\s*$/.test(n.slice(Math.max(0, m.index - 5), m.index));
        const code = (CAR_CODES[car] || []).find((c) => new RegExp("(^|[^a-z0-9])" + c + "([^a-z0-9]|$)").test(n));
        const k13 = car === "اكسنت" && /1300/.test(n);
        const label = (isNew ? "نيو " : "") + car + (code ? " " + code.toUpperCase() : "") + (k13 ? " 1300" : "");
        CAR_FAMILY.set(label, car);
        if (!out.includes(label)) out.push(label);
    });
    return out.length ? out : [OTHER_CAR];
}
const CAR_OF = new Map(PRODUCTS.map((p) => [p, carsOf(p.name)]));

function carGroups() {
    const counts = new Map(), family = new Map();   // label -> products ; plain car -> products
    PRODUCTS.forEach((p) => {
        const labels = CAR_OF.get(p);
        labels.forEach((l) => counts.set(l, (counts.get(l) || 0) + 1));
        new Set(labels.map((l) => CAR_FAMILY.get(l) || l)).forEach((f) => family.set(f, (family.get(f) || 0) + 1));
    });
    const fam = (l) => CAR_FAMILY.get(l) || l;
    // Biggest car first; inside a car the plain name first, then its variants (new / RB / MD ...). "General parts" last.
    return [...counts.entries()]
        .map(([name, count]) => ({ name, count }))
        .sort((x, y) => (x.name === OTHER_CAR) - (y.name === OTHER_CAR)
            || family.get(fam(y.name)) - family.get(fam(x.name))
            || fam(x.name).localeCompare(fam(y.name), "ar")
            || (x.name === fam(x.name) ? -1 : 0) - (y.name === fam(y.name) ? -1 : 0)
            || y.count - x.count || x.name.localeCompare(y.name, "ar"));
}

function makerGroups() {
    const counts = new Map();
    PRODUCTS.forEach((p) => counts.set(p.makerBase, (counts.get(p.makerBase) || 0) + 1));
    return [...counts.entries()]
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name));
}

function filteredProducts() {
    const words = normalize(state.query).split(/\s+/).filter(Boolean);
    const list = PRODUCTS.filter((p) =>
        (state.maker === "all" || p.makerBase === state.maker) &&
        (state.car === "all" || CAR_OF.get(p).includes(state.car)) &&
        words.every((w) => SEARCH_TEXT.get(p).includes(w))
    );
    if (state.sort === "priceAsc") list.sort((a, b) => (a.price > 0 ? 0 : 1) - (b.price > 0 ? 0 : 1) || a.price - b.price || a.sourceRow - b.sourceRow);
    else if (state.sort === "priceDesc") list.sort((a, b) => b.price - a.price || a.sourceRow - b.sourceRow);
    else if (state.sort === "name") list.sort((a, b) => a.name.localeCompare(b.name, "ar") || a.sourceRow - b.sourceRow);
    return list;   // "sheet" = original Excel order (PRODUCTS is already in that order)
}

function filtersActive() {
    return state.query.trim() !== "" || state.maker !== "all" || state.car !== "all";
}

// ---------- 4. Rendering ----------
function buildCell(labelKey, className) {
    const td = document.createElement("td");
    td.dataset.label = t(labelKey);        // used by the phone layout ("card" view)
    if (className) td.className = className;
    return td;
}

// ---- Cart quantities (kept while the page is open, survive filtering and language changes) ----
const CART = new Map();   // sourceRow -> quantity
const MAX_QTY = 3000;   // keep equal to Admin > Settings > max_order_qty

const PRICE_BY_ROW = new Map(PRODUCTS.map((p) => [p.sourceRow, p.price]));

function money(n) {
    const unit = el("small", "cur", t("currency"));
    const b = el("b", null, formatNumber(n));
    const box = el("span", "money" + (n ? "" : " zero"));
    box.append(b, unit);
    return box;
}

// ---- WhatsApp: orders and price questions go to the shop's number (Admin > Settings can change it). ----
let SHOP_WA = "201270641975";
function waLink(text) { return "https://wa.me/" + SHOP_WA + "?text=" + encodeURIComponent(text); }
function askPriceLink(p) {
    const a = el("a", "wa-btn wa-small", t("price.ask"));
    a.href = waLink(t("price.askMsg").replace("{item}", p.name + (p.maker ? " (" + p.maker + ")" : "")));
    a.target = "_blank"; a.rel = "noopener";
    return a;
}

function cartTotal() {
    let sum = 0;
    CART.forEach((qty, row) => { sum += qty * (PRICE_BY_ROW.get(row) || 0); });
    return sum;
}

// Everything the customer chose, listed next to the grand total: name, unit price, and a quantity that can be edited here too.
// Lines are updated in place (not rebuilt), so the button being pressed is never replaced under the finger.
const PRODUCT_BY_ROW = new Map(PRODUCTS.map((p) => [p.sourceRow, p]));
function renderCartList() {
    const list = $("cartList");
    const lines = new Map([...list.children].map((li) => [li.dataset.cartRow, li]));
    lines.forEach((li, row) => { if (!CART.has(Number(row))) li.remove(); });
    CART.forEach((qty, row) => {
        const p = PRODUCT_BY_ROW.get(row);
        const old = lines.get(String(row));
        if (old) { old.querySelector(".qty-input").value = String(qty); return; }
        if (!p) return;
        const li = el("li");
        li.dataset.cartRow = String(row);
        const name = el("bdi", null, p.name);
        name.lang = "ar";
        const remove = el("button", "cart-remove", "✕");
        remove.type = "button";
        remove.title = t("cart.remove");
        remove.setAttribute("aria-label", t("cart.remove") + ": " + p.name);
        remove.addEventListener("click", () => setQty(p, 0));
        li.append(name, money(p.price), buildQtyControl(p), remove);
        list.append(li);
    });
    list.closest("tr").hidden = list.children.length === 0;
}

// The one place a quantity changes: updates the cart, every copy of the part on the page, and the totals.
function setQty(p, n) {
    n = Math.max(0, Math.min(MAX_QTY, Number.isFinite(n) ? Math.floor(n) : 0));
    if (n === 0) CART.delete(p.sourceRow); else CART.set(p.sourceRow, n);
    document.querySelectorAll('input[data-row="' + p.sourceRow + '"]').forEach((o) => { o.value = String(n); });
    document.querySelectorAll('td[data-row-total="' + p.sourceRow + '"]').forEach((o) => { o.replaceChildren(money(n * p.price)); });
    updateGrandTotal();
}

// "Confirm order" under the total: takes the customer to the order form (or to the contact form if the database is unreachable).
$("confirmOrder").addEventListener("click", () => {
    const form = $("orderBox");
    (form.hidden ? $("contact") : form).scrollIntoView();
});

function updateGrandTotal() {
    renderCartList();
    $("grandTotal").replaceChildren(money(cartTotal()));
    $("confirmOrder").hidden = CART.size === 0;
    if (window.onCartChange) window.onCartChange();
}

// Quantity IS the cart: "-  0  +" is always shown, there is no add button. Changing it updates the line total and the grand total.
function buildQtyControl(p, totalCell) {
    const box = el("div", "add-ctl");
    const minus = el("button", "qty-btn", "−");
    const plus = el("button", "qty-btn", "+");
    const input = el("input", "qty-input");
    minus.type = plus.type = "button";
    if (p.soldOut) { plus.disabled = true; input.disabled = true; box.classList.add("sold-out"); }
    minus.setAttribute("aria-label", t("row.less"));
    plus.setAttribute("aria-label", t("row.more"));
    input.type = "number"; input.min = "0"; input.max = String(MAX_QTY); input.step = "1"; input.inputMode = "numeric";
    input.setAttribute("aria-label", t("col.qty") + ": " + p.name);
    input.dataset.row = String(p.sourceRow);
    const now = () => CART.get(p.sourceRow) || 0;
    input.value = String(now());
    if (totalCell) {                                       // the line total of a table row (the cart list has none)
        totalCell.dataset.rowTotal = String(p.sourceRow);
        totalCell.replaceChildren(money(now() * p.price));
    }
    minus.addEventListener("click", () => setQty(p, now() - 1));
    plus.addEventListener("click", () => setQty(p, now() + 1));
    input.addEventListener("change", () => setQty(p, parseInt(input.value, 10)));
    // Tapping the box: a 0 disappears, any other number is selected, so what is typed replaces it. Leaving it empty brings the number back.
    input.addEventListener("focus", () => {
        if (now() === 0) input.value = "";
        else setTimeout(() => { if (document.activeElement === input) input.select(); });
    });
    input.addEventListener("blur", () => { input.value = String(now()); });
    box.append(minus, input, plus);
    return box;
}

function buildRow(p) {
    const tr = document.createElement("tr");
    tr.dataset.row = p.sourceRow;

    const maker = buildCell("col.maker", "c-maker");
    const makerText = document.createElement("bdi");
    makerText.textContent = p.maker;
    maker.appendChild(makerText);

    const name = buildCell("col.name", "c-name");
    name.lang = "ar";                                      // product names are Arabic in both site languages
    name.dir = "auto";
    name.textContent = p.name;

    const price = buildCell("col.price", "c-price");
    const total = buildCell("col.total", "c-total");
    const qty = buildCell("col.qty", "c-qty");
    if (p.price > 0) {
        price.appendChild(money(p.price));
        qty.appendChild(buildQtyControl(p, total));
    } else {                                               // no price yet: ask on WhatsApp instead of ordering
        tr.classList.add("no-price");
        price.textContent = t("price.none");
        qty.appendChild(askPriceLink(p));
        total.textContent = "—";
    }

    tr.append(name, maker, price, qty, total);
    return tr;
}

function renderCarStrip() {
    const box = $("makerStrip");
    box.replaceChildren();
    // Header line under the brand name: only the cars that are actually listed.
    const tag = document.querySelector(".logo-text small");
    if (tag) {
        // A scrolling ticker: the track holds the list twice, and slides left by exactly one copy, forever.
        tag.replaceChildren(); tag.dir = state.lang === "ar" ? "rtl" : "ltr";
        const names = carGroups().filter((g) => g.name !== OTHER_CAR).map((g) => g.name);
        const track = document.createElement("span"); track.className = "ticker-track";
        for (let copy = 0; copy < 2; copy++) {
            const part = document.createElement("span"); part.className = "ticker-part";
            if (copy) part.setAttribute("aria-hidden", "true");
            names.forEach((n) => { const b = document.createElement("span"); b.className = "tick-item"; b.textContent = n; part.append(b); });
            track.append(part);
        }
        track.style.setProperty("--ticker-secs", Math.max(20, names.length * 2.2) + "s");
        tag.append(track);
    }
    carGroups().forEach((g) => {
        const label = g.name === OTHER_CAR ? t("car.other") : g.name;
        const item = el("button", "flex-item" + (state.car === g.name ? " on" : ""), label + " (" + formatNumber(g.count) + ")");
        item.type = "button";
        item.setAttribute("aria-pressed", String(state.car === g.name));
        item.addEventListener("click", () => {
            state.car = state.car === g.name ? "all" : g.name;   // click again to show everything
            state.query = "";
            renderCarStrip();
            renderProducts();
            $("products").scrollIntoView();
        });
        box.appendChild(item);
    });
}

// Dropdowns are built once per language so keyboard focus is never lost.
function buildSelects() {
    const maker = $("makerSelect");
    maker.replaceChildren();
    const all = el("option", null, t("filter.makerAll") + " (" + formatNumber(PRODUCTS.length) + ")");
    all.value = "all";
    maker.appendChild(all);
    makerGroups().forEach((g) => {
        const o = el("option", null, g.name + " (" + formatNumber(g.count) + ")");
        o.value = g.name;
        maker.appendChild(o);
    });

    const sort = $("sortSelect");
    sort.replaceChildren();
    [["sheet", "sort.sheet"], ["priceAsc", "sort.priceAsc"], ["priceDesc", "sort.priceDesc"], ["name", "sort.name"]]
        .forEach(([value, key]) => {
            const o = el("option", null, t(key));
            o.value = value;
            sort.appendChild(o);
        });
}

function syncControls() {
    $("makerSelect").value = state.maker;
    $("sortSelect").value = state.sort;
    if ($("searchInput").value !== state.query) $("searchInput").value = state.query;
    if ($("tableSearch").value !== state.query) $("tableSearch").value = state.query;
}

function activeFiltersText() {
    const parts = [];
    if (state.query.trim()) parts.push(t("filters.search").replace("{q}", state.query.trim()));
    if (state.car !== "all") parts.push(t("filter.car") + ": " + (state.car === OTHER_CAR ? t("car.other") : state.car));
    if (state.maker !== "all") parts.push(t("filter.maker") + ": " + state.maker);
    return parts.join(" · ");
}

function renderProducts() {
    syncControls();
    const list = filteredProducts();
    const body = $("itemsBody");
    const frag = document.createDocumentFragment();
    // One header per car; parts keep the chosen sort inside each car. Biggest car first, "general parts" last.
    const groups = new Map();
    list.forEach((p) => CAR_OF.get(p).forEach((c) => { (groups.get(c) || groups.set(c, []).get(c)).push(p); }));
    const order = new Map(carGroups().map((g, i) => [g.name, i]));
    [...groups.entries()]
        .sort((x, y) => order.get(x[0]) - order.get(y[0]))
        .forEach(([car, items]) => {
            const head = document.createElement("tr");
            head.className = "car-head";
            const th = document.createElement("th");
            th.colSpan = 5;
            th.scope = "colgroup";
            th.textContent = (car === OTHER_CAR ? t("car.other") : car) + " (" + formatNumber(items.length) + ")";
            head.appendChild(th);
            frag.appendChild(head);
            items.forEach((p) => frag.appendChild(buildRow(p)));
        });
    body.replaceChildren(frag);

    updateGrandTotal();
    $("resultCount").textContent = t("products.count").replace("{n}", formatNumber(list.length));
    $("activeFilters").textContent = activeFiltersText();
    $("clearFiltersTop").hidden = !filtersActive();
    $("emptyState").hidden = list.length > 0;
    $("itemsTable").hidden = list.length === 0;
}

// ---------- 5. Language (English <-> Arabic) ----------
function applyLanguage() {
    const html = document.documentElement;
    html.lang = state.lang;
    html.dir = state.lang === "ar" ? "rtl" : "ltr";

    document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => { node.placeholder = t(node.dataset.i18nPlaceholder); });
    document.querySelectorAll("[data-i18n-aria]").forEach((node) => { node.setAttribute("aria-label", t(node.dataset.i18nAria)); });

    document.title = state.lang === "ar"
        ? "مورّدك الموثوق لقطع الغيار الكورية"
        : "Your Trusted Korean Spare Parts Supplier";

    $("productsSub").textContent = t("products.sub").replace("{n}", formatNumber(PRODUCTS.length));

    $("cartList").replaceChildren();       // rebuilt below in the new language
    renderCarStrip();
    buildSelects();
    renderProducts();
    renderFormView();
    if (window.onLangChange) window.onLangChange();
}

// ---------- 6. Actions ----------
function askAbout(p) {
    $("fMessage").value = p.name + " (" + p.maker + ")";
    $("contact").scrollIntoView();
    $("fName").focus({ preventScroll: true });
}

function setQuery(value) {
    state.query = value;
    renderProducts();
}

function runHeroSearch(event) {
    event.preventDefault();
    state.query = $("searchInput").value;
    state.maker = "all";
    state.car = "all";
    renderCarStrip();
    renderProducts();
    $("products").scrollIntoView();
}

function clearFilters() {
    state.query = "";
    state.maker = "all";
    state.car = "all";
    renderCarStrip();
    renderProducts();
}

// ---------- 7. Contact form ----------
function validateInquiry() {
    const errors = {};
    const name = $("fName").value.trim();
    const phone = $("fPhone").value.trim();
    const message = $("fMessage").value.trim();

    if (name.length < 2) errors.name = "err.name";

    const phoneDigits = phone.replace(/[\s\-().]/g, "");
    if (!/^\+?\d{8,15}$/.test(phoneDigits)) errors.phone = "err.phone";

    if (message.length < 3) errors.message = "err.message";
    return errors;
}

const FIELD_IDS = { name: "fName", phone: "fPhone", message: "fMessage" };
const ERROR_IDS = { name: "eName", phone: "ePhone", message: "eMessage" };

function renderFormView() {
    Object.keys(FIELD_IDS).forEach((field) => {
        const key = formView.errors[field];
        $(ERROR_IDS[field]).textContent = key ? t(key) : "";
        if (key) $(FIELD_IDS[field]).setAttribute("aria-invalid", "true");
        else $(FIELD_IDS[field]).removeAttribute("aria-invalid");
    });
    const status = $("formStatus");
    if (formView.status) {
        status.className = "form-status full " + formView.status.type;
        status.textContent = t(formView.status.key);
    } else {
        status.className = "form-status full";
        status.textContent = "";
    }
}

function submitInquiry(event) {
    event.preventDefault();
    formView.errors = validateInquiry();
    const firstBad = Object.keys(formView.errors)[0];

    if (firstBad) {
        formView.status = { type: "error", key: "form.fixErrors" };
        renderFormView();
        $(FIELD_IDS[firstBad]).focus();
    } else {
        if (!window.SB) {   // database not reachable: keep the old demo behaviour
            formView.status = { type: "notice", key: "form.demo" };
            renderFormView();
            return;
        }
        const phone = $("fPhone").value.replace(/\s+/g, "");
        formView.status = { type: "notice", key: "form.sending" };
        renderFormView();
        window.SB.rpc("submit_inquiry", { p: { kind: "part", full_name: $("fName").value.trim(), phone: phone, message: $("fMessage").value.trim() } })
            .then(({ error }) => {
                if (error) {
                    formView.status = { type: "error", key: /rate_limited/.test(error.message || "") ? "form.rate" : "form.sendError" };
                } else {
                    formView.status = { type: "success", key: "form.sent" };
                    $("contactForm").reset();
                }
                renderFormView();
            });
    }
}

// ---------- 8. Start ----------
function onReady(fn) { if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", fn); else fn(); }
onReady(() => {
    const saved = loadLang();
    if (saved === "ar" || saved === "en") state.lang = saved;
    else state.lang = (navigator.language || "").toLowerCase().startsWith("ar") ? "ar" : "en";

    $("searchForm").addEventListener("submit", runHeroSearch);
    $("searchInput").addEventListener("input", (e) => setQuery(e.target.value));
    $("tableSearch").addEventListener("input", (e) => setQuery(e.target.value));
    $("makerSelect").addEventListener("change", (e) => { state.maker = e.target.value; renderProducts(); });
    $("sortSelect").addEventListener("change", (e) => { state.sort = e.target.value; renderProducts(); });
    $("clearFilters").addEventListener("click", clearFilters);
    $("clearFiltersTop").addEventListener("click", clearFilters);
    $("contactForm").addEventListener("submit", submitInquiry);

    $("langBtn").addEventListener("click", () => {
        state.lang = state.lang === "en" ? "ar" : "en";
        saveLang(state.lang);
        applyLanguage();
    });

    const toggle = $("menuToggle");
    const nav = $("mainNav");
    const closeMenu = () => { nav.classList.remove("open"); toggle.setAttribute("aria-expanded", "false"); };
    toggle.addEventListener("click", () => {
        const open = nav.classList.toggle("open");
        toggle.setAttribute("aria-expanded", String(open));
    });
    nav.addEventListener("click", (e) => { if (e.target.tagName === "A") closeMenu(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMenu(); });
    document.addEventListener("click", (e) => { if (!e.target.closest(".site-header")) closeMenu(); });

    applyLanguage();
});
