import { sb, h, t, lang, pick, pname, setting, settings, money, date, errText, flash, cart, normOEM, waLink, pricesPublished, renderBody, setLang } from "./lib.js";

const PAGE = 24;
const fold = (s) => String(s || "").toLowerCase().replace(/[ً-ٰٟـ]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي");
const safeWord = (w) => w.replace(/[,()%*\\"'`;]/g, "");
export const go = (hash) => { location.hash = hash; };
const qs = (o) => { const p = new URLSearchParams(); Object.entries(o).forEach(([k, v]) => v !== "" && v != null && p.set(k, v)); const s = p.toString(); return s ? "?" + s : ""; };

// ---------------------------------------------------------------- layout
export function layout(...main) {
  const store = setting("store_name") || "Korean Parts Egypt";
  document.title = store;
  const nav = [["#/catalog", t("catalog")], ["#/oem", t("oem_search")], ["#/request", t("vin_request")], ["#/wholesale", t("wholesale")], ["#/contact", t("contact")]];
  const here = location.hash.split("?")[0];
  const badge = h("b", { class: "badge", hidden: !cart.count() }, cart.count());
  window.addEventListener("cartchange", () => { badge.textContent = cart.count(); badge.hidden = !cart.count(); });
  const q = new URLSearchParams(location.hash.split("?")[1] || "").get("q") || "";
  const search = h("form", { class: "search", role: "search", onsubmit: (e) => { e.preventDefault(); go("#/catalog" + qs({ q: e.target.q.value.trim() })); } },
    h("input", { type: "search", name: "q", value: q, placeholder: t("search_ph"), "aria-label": t("search"), autocomplete: "off", maxLength: 80 }),
    h("button", { "aria-label": t("search") }, "🔍"));
  const wa = waLink(t("wa_generic"));
  return h("div", {},
    h("a", { class: "skip", href: "#main" }, t("skip")),
    h("div", { class: "announce" }, h("div", { class: "wrap" }, h("span", {}, setting("announcement")),
      h("span", { class: "announce-links" }, h("a", { href: "#/track" }, t("track_order")), settings.phone && h("a", { href: "tel:" + settings.phone }, h("bdi", { dir: "ltr" }, settings.phone))))),
    h("header", { class: "top" },
      h("div", { class: "wrap top-row" },
        h("a", { class: "logo", href: "#/" }, h("span", { class: "logo-mark", "aria-hidden": "true" }), h("span", {}, store)), search,
        h("nav", { class: "actions" },
          h("a", { class: "lang", href: "#", onclick: (e) => { e.preventDefault(); setLang(lang === "ar" ? "en" : "ar"); } }, lang === "ar" ? "English" : "عربي"),
          h("a", { href: "#/cart" }, "🛒 ", h("span", {}, t("cart")), badge))),
      h("nav", { class: "mainnav" }, h("div", { class: "wrap" }, nav.map(([href, label]) => h("a", { href, "aria-current": here === href ? "page" : false }, label))))),
    h("main", { id: "main" }, ...main),
    h("footer", { class: "foot" },
      h("div", { class: "wrap foot-grid" },
        h("div", {}, h("p", { class: "logo" }, h("span", { class: "logo-mark", "aria-hidden": "true" }), h("span", {}, store)), h("p", {}, t("independent")), setting("address") && h("p", {}, setting("address")),
          settings.email && h("p", {}, h("a", { href: "mailto:" + settings.email }, settings.email))),
        h("div", {}, h("h2", {}, t("shop")), nav.map(([href, label]) => h("a", { href }, label)), h("a", { href: "#/track" }, t("track_order"))),
        h("div", {}, h("h2", {}, t("information")), ["about", "shipping", "returns", "payment", "warranty", "privacy", "terms", "faq"].map((s) => h("a", { href: "#/page/" + s }, t("page_" + s))))),
      h("div", { class: "wrap foot-legal" }, "© ", store, " · ", t("rights"))),
    wa && h("a", { class: "wa-float", href: wa, target: "_blank", rel: "noopener", "aria-label": "WhatsApp" }, "WA"));
}

// ---------------------------------------------------------------- product cards
function priceEl(p, big) {
  if (!pricesPublished()) return h("p", { class: "price-ask" + (big ? " big" : "") }, t("price_on_request"));
  const unit = p.sale_price ?? p.price;
  return h("p", { class: "price" + (big ? " big" : "") }, money(unit), p.sale_price != null && h("s", {}, " " + money(p.price)));
}
function badges(p) {
  return h("p", { class: "tags" }, p.authenticity !== "unverified" && h("span", { class: "tag " + (p.authenticity === "genuine_oem" ? "oem" : "") }, t(p.authenticity)),
    p.condition !== "unverified" && h("span", { class: "tag " + (p.condition === "new" ? "" : "used") }, t(p.condition)));
}
function addButton(p, small) {
  if (!pricesPublished()) return h("a", { class: "btn small-btn", href: "#/request" + qs({ kind: "part", part: p.sku }) }, t("ask_us"));
  return h("button", { class: "btn red" + (small ? " small-btn" : ""), type: "button", onclick: () => { cart.add(p.id, 1); flash(t("added_cart")); } }, t("add_cart"));
}
export function card(p) {
  const img = p.images?.[0];
  return h("article", { class: "card" },
    h("a", { class: "card-img", href: "#/p/" + p.id, tabIndex: -1, "aria-hidden": "true" }, img ? h("img", { src: img, alt: "", loading: "lazy", decoding: "async" }) : h("span", { class: "icon" }, "⚙")),
    h("div", { class: "card-body" }, badges(p),
      h("h3", {}, h("a", { href: "#/p/" + p.id }, pname(p))),
      h("p", { class: "partno" }, h("span", {}, t("sku") + " "), h("bdi", { dir: "ltr" }, p.sku)),
      p.manufacturer && h("p", { class: "muted small" }, h("bdi", {}, p.manufacturer)),
      priceEl(p),
      h("p", {}, h("span", { class: "stock in" }, t("in_stock"))),
      h("div", { class: "card-foot" }, h("a", { class: "btn ghost small-btn", href: "#/p/" + p.id }, t("view_details")), addButton(p, true))));
}
const grid = (items) => h("div", { class: "grid" }, items.map(card));
const LIST = "id,sku,name_ar,name_en,manufacturer,condition,authenticity,price,sale_price,in_stock,images,category_id,is_featured";

async function categories() { return (await sb.from("categories").select("*").eq("is_active", true).order("sort")).data || []; }

// ---------------------------------------------------------------- sections (Mobis genuine / Korean)
const SECTIONS = [["genuine_oem", "sec_genuine", "sec_genuine_t"], ["aftermarket", "sec_korean", "sec_korean_t"]];
const sectionCards = () => h("div", { class: "sections" }, SECTIONS.map(([a, ti, tx]) =>
  h("a", { class: "section-card", href: "#/catalog" + qs({ authenticity: a }) }, h("h3", {}, t(ti)), h("p", {}, t(tx)), h("span", { class: "btn red" }, t("open_section")))));
function stepper(max, val = 1, min = 1, onChange) {
  const input = h("input", { type: "number", min, max, value: val, "aria-label": t("quantity") });
  const set = (n) => { input.value = Math.max(min, Math.min(max, Number.isFinite(n) ? n : min)); onChange?.(); };
  input.addEventListener("input", () => onChange?.());
  input.addEventListener("change", () => set(parseInt(input.value, 10)));
  const cur = () => parseInt(input.value, 10) || 0;
  const el = h("div", { class: "stepper" },
    h("button", { type: "button", "aria-label": "−", onclick: () => set(cur() - 1) }, "−"), input,
    h("button", { type: "button", "aria-label": "+", onclick: () => set(cur() + 1) }, "+"));
  return { el, input };
}
// Set a product's quantity in the cart to exactly n (0 removes it).
function cartSet(id, n) {
  const items = cart.get().filter((i) => i.id !== id);
  if (n > 0) items.push({ id, qty: n });
  cart.set(items);
}
// A product row. The quantity IS the cart: changing it updates the cart straight away, there is no add button.
// The row total and the table's grand total follow the quantity live.
function rowEl(p, onChange) {
  const img = p.images?.[0], ask = !pricesPublished(), unit = Number(p.sale_price ?? p.price);
  const start = Math.min(99, cart.get().find((i) => i.id === p.id)?.qty || 0);
  const total = h("td", { class: "pt-total" }, ask ? "" : money(unit * start));
  const st = stepper(99, start, 0, () => { const n = row.qty(); total.textContent = money(unit * n); cartSet(p.id, n); onChange?.(); });
  const row = h("tr", {},
    h("td", { class: "pt-img" }, h("a", { href: "#/p/" + p.id, tabIndex: -1, "aria-hidden": "true" }, img ? h("img", { src: img, alt: "", loading: "lazy", decoding: "async" }) : h("span", { class: "icon" }, "⚙"))),
    h("td", { class: "pt-name" }, h("a", { href: "#/p/" + p.id }, pname(p))),
    h("td", {}, p.manufacturer || "—"),
    h("td", { class: "pt-price" }, ask ? t("price_on_request") : priceEl(p)),
    h("td", {}, ask ? h("a", { class: "btn small-btn", href: "#/request" + qs({ kind: "part", part: p.sku }) }, t("ask_us")) : st.el), total);
  row.qty = () => Math.max(0, Math.min(99, parseInt(st.input.value, 10) || 0));
  row.sum = () => (ask ? 0 : unit * row.qty());
  return row;
}
function table(items) {
  const grand = h("strong", { class: "grand" }, money(0));
  const rows = [];
  const update = () => { grand.textContent = money(rows.reduce((n, r) => n + r.sum(), 0)); };
  items.forEach((p) => rows.push(rowEl(p, update)));
  update();
  return h("div", { class: "ptable-wrap" }, h("table", { class: "ptable" },
    h("thead", {}, h("tr", {}, [t("col_image"), t("col_product"), t("col_vendor"), t("price"), t("quantity"), t("line_total")].map((x) => h("th", {}, x)))),
    h("tbody", {}, rows),
    pricesPublished() && h("tfoot", {}, h("tr", {}, h("td", { colSpan: 5 }, t("grand_total")), h("td", {}, grand)))));
}

// ---------------------------------------------------------------- home
export async function home() {
  const hero = h("section", { class: "hero", style: settings.hero_image ? `--photo:url('${encodeURI(settings.hero_image)}')` : false },
    h("div", { class: "wrap hero-grid" },
      h("div", { class: "hero-copy" }, h("h1", {}, setting("hero_title")), h("p", {}, setting("hero_text")),
        h("p", {}, h("a", { class: "btn red", href: "#/catalog" }, t("catalog")), " ", h("a", { class: "btn outline", href: "#/request" }, t("cant_find")))),
      h("div", { class: "finder" }, h("form", { onsubmit: (e) => { e.preventDefault(); go("#/oem" + qs({ q: e.target.q.value.trim() })); } },
        h("label", { for: "hero-oem" }, t("oem_search")),
        h("div", { class: "join" }, h("input", { id: "hero-oem", name: "q", dir: "ltr", placeholder: t("oem_ph"), required: true, minLength: 3, maxLength: 40 }), h("button", { class: "btn red" }, t("search"))),
        h("p", { class: "small" }, t("oem_help"))))));
  const secs = h("section", { class: "wrap section" }, h("h2", {}, t("sections_title")), sectionCards());
  const how = h("section", { class: "dark section" }, h("div", { class: "wrap" }, h("h2", {}, t("how_title")),
    h("ol", { class: "steps" }, [1, 2, 3, 4].map((i) => h("li", {}, h("strong", {}, t("how_" + i)), h("span", {}, t("how_" + i + "t")))))));
  const trust = h("section", { class: "wrap section" }, h("h2", {}, t("trust_title")), h("div", { class: "trust" }, [1, 2, 3, 4].map((i) => h("div", {}, h("h3", {}, t("trust_" + i)), h("p", {}, t("trust_" + i + "t"))))));
  const wa = waLink(t("wa_generic"));
  const cta = h("section", { class: "wrap section" }, h("div", { class: "cta" }, h("div", {}, h("h2", {}, t("wa_title")), h("p", {}, t("wa_text"))),
    wa ? h("a", { class: "btn wa", href: wa, target: "_blank", rel: "noopener" }, t("ask_whatsapp")) : h("a", { class: "btn red", href: "#/contact" }, t("contact"))));
  return layout(hero, secs, how, trust, cta);
}

// ---------------------------------------------------------------- catalog / OEM search
export async function catalog(params, oemMode) {
  const q = (params.get("q") || "").trim().slice(0, 80), cat = params.get("category") || "", sort = params.get("sort") || "newest", page = Math.max(1, parseInt(params.get("page") || "1", 10) || 1);
  const auth = params.get("authenticity") || "";
  if (!oemMode && !q && !cat && !auth) return layout(h("section", { class: "wrap section" }, h("h1", {}, t("sections_title")), sectionCards()));
  const cats = await categories();
  let query = sb.from("products").select(LIST, { count: "exact" }).eq("is_active", true).eq("in_stock", true);
  if (cat) { const c = cats.find((x) => x.slug === cat); if (c) query = query.eq("category_id", c.id); }
  if (["genuine_oem", "aftermarket"].includes(auth)) query = query.eq("authenticity", auth);
  if (q) {
    if (oemMode) query = query.like("oem_norm", normOEM(q) + "%");
    else for (const w of fold(q).split(/\s+/).map(safeWord).filter(Boolean).slice(0, 6))
      query = query.or(`search_ar.ilike.%${w}%,name_en.ilike.%${w}%,sku.ilike.%${w}%` + (normOEM(w).length >= 3 ? `,oem_norm.ilike.%${normOEM(w)}%` : ""));
  }
  const order = { newest: ["created_at", false], price_asc: ["price", true], price_desc: ["price", false] }[sort] || ["created_at", false];
  const { data, count, error } = await query.order(order[0], { ascending: order[1] }).range((page - 1) * PAGE, page * PAGE - 1);
  if (error) throw error;
  const base = oemMode ? "#/oem" : "#/catalog";
  const nav = (over) => base + qs({ q, category: cat, sort: sort === "newest" ? "" : sort, authenticity: auth, page: "", ...over });
  const filters = h("form", { class: "filters", onsubmit: (e) => { e.preventDefault(); const f = e.target; go(nav({ q: f.q.value.trim(), category: f.category.value, sort: f.sort.value === "newest" ? "" : f.sort.value, authenticity: f.authenticity.value })); } },
    h("label", { class: "field" }, h("span", {}, t("search")), h("input", { name: "q", value: q, maxLength: 80, dir: oemMode ? "ltr" : false })),
    !oemMode && h("label", { class: "field" }, h("span", {}, t("category")), h("select", { name: "category" }, h("option", { value: "" }, t("all_categories")), cats.map((c) => h("option", { value: c.slug, selected: c.slug === cat }, pick(c, "name"))))),
    h("label", { class: "field" }, h("span", {}, t("authenticity")), h("select", { name: "authenticity" }, h("option", { value: "" }, t("any")), ["genuine_oem", "aftermarket"].map((a) => h("option", { value: a, selected: a === auth }, t(a))))),
    h("label", { class: "field" }, h("span", {}, t("sort")), h("select", { name: "sort" }, [["newest", "sort_newest"], ["price_asc", "sort_price_asc"], ["price_desc", "sort_price_desc"]].map(([v, k]) => h("option", { value: v, selected: v === sort }, t(k))))),
    h("button", { class: "btn" }, t("apply")), h("a", { class: "btn ghost", href: base }, t("clear")));
  const pages = Math.ceil((count || 0) / PAGE);
  const pager = pages > 1 && h("nav", { class: "pager" }, page > 1 && h("a", { href: nav({ page: page - 1 }) }, t("prev")), h("span", {}, `${page} / ${pages}`), page < pages && h("a", { href: nav({ page: page + 1 }) }, t("next")));
  const empty = h("div", { class: "empty" }, h("p", {}, t(oemMode ? "oem_none" : "no_results")), h("a", { class: "btn red", href: "#/request" + qs({ kind: "part", part: q }) }, t("cant_find")));
  const secRow = SECTIONS.find(([a]) => a === auth);
  return layout(h("section", { class: "wrap section" }, !oemMode && h("p", { class: "crumbs" }, h("a", { href: "#/catalog" }, t("all_sections"))),
    h("h1", {}, t(oemMode ? "oem_search" : secRow ? secRow[1] : "catalog")), filters,
    h("p", { class: "muted" }, `${count ?? 0} ${t("results")}`), data.length ? table(data) : empty, pager));
}

// ---------------------------------------------------------------- product page
export async function product(id) {
  const { data: p } = await sb.from("products").select(LIST + ",description_ar,description_en").eq("id", id).eq("is_active", true).eq("in_stock", true).maybeSingle();
  if (!p) return layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404")), h("a", { class: "btn red", href: "#/catalog" }, t("catalog"))));
  document.title = pname(p) + " | " + (setting("store_name") || "");
  const qs_ = stepper(20), qty = qs_.input;
  const main = h("img", { id: "main-image", src: p.images?.[0] || "", alt: pname(p), hidden: !p.images?.length });
  const specs = [["sku", p.sku], ["manufacturer", p.manufacturer], ["authenticity", p.authenticity !== "unverified" && t(p.authenticity)], ["condition", p.condition !== "unverified" && t(p.condition)]].filter(([, v]) => v);
  const wa = waLink(t("wa_product") + " " + pname(p) + " (" + p.sku + ")");
  return layout(h("section", { class: "wrap section" },
    h("p", { class: "crumbs" }, h("a", { href: "#/catalog" }, t("catalog")), " / ", pname(p)),
    h("div", { class: "pdp" },
      h("div", {}, h("div", { class: "gallery-main" }, main, !p.images?.length && h("span", { class: "icon" }, "⚙")),
        p.images?.length > 1 && h("div", { class: "thumbs" }, p.images.map((u) => h("button", { type: "button", onclick: () => (main.src = u) }, h("img", { src: u, alt: "" }))))),
      h("div", { class: "buy" }, badges(p), h("h1", {}, pname(p)), priceEl(p, true),
        pricesPublished() ? h("div", { class: "inline" }, qs_.el, h("button", { class: "btn red", type: "button", onclick: () => { cart.add(p.id, Math.max(1, Math.min(parseInt(qty.value, 10) || 1, 20))); go("#/cart"); } }, t("add_cart"))) : addButton(p),
        wa && h("p", {}, h("a", { class: "btn wa", href: wa, target: "_blank", rel: "noopener" }, t("ask_whatsapp"))),
        h("p", { class: "note" }, t("fitment_note")),
        h("dl", { class: "specs" }, specs.map(([k, v]) => [h("dt", {}, t(k)), h("dd", {}, h("bdi", {}, v))])),
        (lang === "ar" ? p.description_ar : p.description_en || p.description_ar) && h("div", { class: "prose" }, h("h2", {}, t("description")), renderBody(lang === "ar" ? p.description_ar : p.description_en || p.description_ar))))));
}

// ---------------------------------------------------------------- cart + checkout
async function cartLines() {
  const items = cart.get();
  if (!items.length) return [];
  const { data } = await sb.from("products").select("id,sku,name_ar,name_en,price,sale_price,in_stock,images,is_active").in("id", items.map((i) => i.id));
  const by = Object.fromEntries((data || []).map((p) => [p.id, p]));
  const lines = items.map((i) => ({ ...i, p: by[i.id] })).filter((l) => l.p && l.p.is_active && l.p.in_stock);
  // Ask the server whether each quantity is available. It answers yes/no only; real stock numbers are never sent to customers.
  if (lines.length) {
    const { data: chk } = await sb.rpc("check_cart", { p_items: lines.map((l) => ({ product_id: l.id, qty: l.qty })) });
    const ok = Object.fromEntries((chk || []).map((c) => [c.product_id, c.ok]));
    lines.forEach((l) => (l.ok = ok[l.id] !== false));
  }
  return lines;
}
const unitPrice = (p) => p.sale_price ?? p.price;
const defaultFee = () => Number(settings.default_shipping_fee || 0);
export async function cartPage() {
  const lines = await cartLines();
  const keep = lines.map(({ id, qty }) => ({ id, qty }));
  if (JSON.stringify(keep) !== JSON.stringify(cart.get())) cart.set(keep);   // drop products that are no longer available
  if (!lines.length) return layout(h("section", { class: "wrap section empty" }, h("h1", {}, t("cart")), h("p", {}, t("cart_empty")), h("a", { class: "btn red", href: "#/catalog" }, t("catalog"))));
  const sub = lines.reduce((n, l) => n + unitPrice(l.p) * l.qty, 0), units = lines.reduce((n, l) => n + l.qty, 0), fee = defaultFee(), allOk = lines.every((l) => l.ok);
  const setQty = async (l, q) => {
    q = Math.max(1, Math.min(q, 20));
    if (q > l.qty) {
      const { data: chk } = await sb.rpc("check_cart", { p_items: [{ product_id: l.id, qty: q }] });
      if (!chk?.[0]?.ok) { flash(t("qty_unavailable"), "error"); return route(); }
    }
    cart.setQty(l.id, q); route();
  };
  return layout(h("section", { class: "wrap section" }, h("h1", {}, t("cart")),
    h("div", { class: "split" }, h("div", {}, lines.map((l) => h("div", { class: "panel row line" },
      l.p.images?.[0] && h("img", { class: "line-img", src: l.p.images[0], alt: "", width: 64, height: 64 }),
      h("div", {}, h("p", {}, h("a", { href: "#/p/" + l.p.id }, pname(l.p))), h("p", { class: "muted small" }, t("sku") + " ", h("bdi", { dir: "ltr" }, l.p.sku)),
        h("p", { class: "price" }, money(unitPrice(l.p)), " × ", l.qty, " = ", h("strong", {}, money(unitPrice(l.p) * l.qty))),
        !l.ok && h("p", { class: "flash error" }, t("qty_unavailable"))),
      h("div", { class: "qty-ctl" },
        h("button", { class: "btn ghost small-btn", type: "button", "aria-label": "-", onclick: () => setQty(l, l.qty - 1), disabled: l.qty <= 1 }, "−"),
        h("input", { class: "line-qty", type: "number", min: 1, max: 20, value: l.qty, "aria-label": t("quantity"), onchange: (e) => setQty(l, parseInt(e.target.value, 10) || 1) }),
        h("button", { class: "btn ghost small-btn", type: "button", "aria-label": "+", onclick: () => setQty(l, l.qty + 1) }, "+")),
      h("button", { class: "btn ghost small-btn", onclick: () => { cart.remove(l.id); route(); } }, t("remove")))),
      h("p", {}, h("a", { class: "btn ghost", href: "#/catalog" }, t("continue_shopping")), " ", h("button", { class: "btn ghost", onclick: () => { if (confirm(t("clear_cart") + "?")) { cart.clear(); route(); } } }, t("clear_cart")))),
      h("aside", { class: "panel totals" }, h("p", {}, t("total_qty"), ": ", h("strong", {}, units)), h("p", {}, t("subtotal"), ": ", h("strong", {}, money(sub))),
        h("p", {}, t("delivery_fee"), ": ", fee ? h("strong", {}, money(fee)) : h("span", { class: "muted" }, t("shipping_tbc"))),
        h("p", { class: "grand" }, t("total"), ": ", h("strong", {}, money(sub + fee))),
        allOk ? h("a", { class: "btn red block", href: "#/checkout" }, t("checkout")) : h("p", { class: "muted small" }, t("fix_cart"))))));
}
let route = () => {};
export const setRoute = (fn) => (route = fn);

export async function checkout() {
  const lines = await cartLines();
  if (!lines.length || !lines.every((l) => l.ok)) return go("#/cart");
  const { data: govs } = await sb.from("governorates").select("*").eq("enabled", true).order("name_en");
  const sub = lines.reduce((n, l) => n + unitPrice(l.p) * l.qty, 0);
  // One idempotency key per checkout: a double click, refresh or retry can never create a second order.
  let idem = sessionStorage.getItem("idemKey"); if (!idem) { idem = (crypto.randomUUID?.() || String(Date.now()) + Math.random().toString(36).slice(2)); sessionStorage.setItem("idemKey", idem); }
  const shipEl = h("p", {}, t("delivery_fee"), ": ", h("strong", {}, defaultFee() ? money(defaultFee()) : "—")), totalEl = h("p", { class: "grand" }, t("total"), ": ", h("strong", {}, money(sub + defaultFee())));
  const gov = h("select", { name: "governorate_code", onchange: () => { const g = govs.find((x) => x.code === gov.value); const fee = g?.shipping_fee ?? defaultFee(); shipEl.lastChild.textContent = fee ? money(fee) : t("shipping_tbc"); totalEl.lastChild.textContent = money(sub + fee); } },
    h("option", { value: "" }, t("choose")), govs.map((g) => h("option", { value: g.code }, pick(g, "name"))));
  const btn = h("button", { class: "btn red block" }, t("place_order"));
  let busy = false;
  const f = (name, label, attrs = {}) => h("label", { class: "field" }, h("span", {}, label), h("input", { name, maxLength: 200, ...attrs }));
  const phoneRx = "^(\\+?20|0)?1[0125][0-9]{8}$";
  const form = h("form", { class: "form panel", onsubmit: async (e) => {
    e.preventDefault(); if (busy) return; busy = true;
    const d = Object.fromEntries(new FormData(e.target));
    btn.disabled = true; btn.textContent = t("loading");
    const { data, error } = await sb.rpc("place_order", { p: { ...d, idempotency_key: idem, payment_method: "cod", items: lines.map((l) => ({ product_id: l.id, qty: l.qty })) } });
    if (error) { flash(errText(error), "error"); busy = false; btn.disabled = false; btn.textContent = t("place_order"); return; }
    sessionStorage.setItem("lastOrder", JSON.stringify({ ...data, phone: d.phone, subtotal: sub, lines: lines.map((l) => ({ name: pname(l.p), sku: l.p.sku, qty: l.qty, price: unitPrice(l.p) })) }));
    sessionStorage.removeItem("idemKey"); cart.clear(); go("#/done");
  } },
    h("p", { class: "muted" }, t("guest_checkout")),
    f("full_name", t("full_name"), { required: true, minLength: 2, autocomplete: "name" }),
    f("phone", t("phone"), { required: true, type: "tel", inputMode: "tel", dir: "ltr", pattern: phoneRx, title: t("bad_phone"), autocomplete: "tel" }),
    f("whatsapp", t("whatsapp_if_different"), { type: "tel", inputMode: "tel", dir: "ltr", pattern: phoneRx, title: t("bad_phone") }),
    h("label", { class: "field" }, h("span", {}, t("contact_method")), h("select", { name: "contact_method" }, [["phone", "contact_phone"], ["whatsapp", "contact_whatsapp"], ["either", "contact_either"]].map(([v, k]) => h("option", { value: v }, t(k))))),
    f("email", t("email_optional"), { type: "email", autocomplete: "email" }),
    h("label", { class: "field" }, h("span", {}, t("governorate")), gov),
    f("city", t("city")), f("address", t("address"), { maxLength: 400, autocomplete: "street-address" }),
    h("label", { class: "field" }, h("span", {}, t("notes")), h("textarea", { name: "notes", maxLength: 1000, rows: 3 })),
    h("p", { class: "pay" }, h("strong", {}, t("cod_only"))), btn);
  return layout(h("section", { class: "wrap section" }, h("h1", {}, t("checkout")), h("div", { class: "split" }, form,
    h("aside", { class: "panel totals" }, h("h2", {}, t("order_summary")), lines.map((l) => h("p", { class: "sum-line" }, `${l.qty} × `, pname(l.p), " — ", money(unitPrice(l.p) * l.qty))), h("p", {}, t("subtotal"), ": ", h("strong", {}, money(sub))), shipEl, totalEl))));
}
export function done() {
  let o; try { o = JSON.parse(sessionStorage.getItem("lastOrder")); } catch {}
  if (!o) return go("#/");
  return layout(h("section", { class: "wrap section narrow center" }, h("h1", {}, t("order_received")), h("p", {}, t("order_received_text")),
    h("p", { class: "ordernum" }, t("order_number"), ": ", h("strong", { class: "bignum", dir: "ltr" }, o.number)),
    h("div", { class: "panel start" }, h("h2", {}, t("order_summary")), (o.lines || []).map((l) => h("p", { class: "sum-line" }, `${l.qty} × `, l.name, " — ", money(l.price * l.qty))),
      h("p", {}, t("total"), ": ", h("strong", {}, money(o.total))), h("p", { class: "muted small" }, t("payment_status"), ": ", t("unpaid"), " · ", t("status"), ": ", t("pending"))),
    h("p", { class: "note" }, t("save_order_number")), h("a", { class: "btn red", href: "#/track" + qs({ number: o.number }) }, t("track_order"))));
}

// ---------------------------------------------------------------- tracking
export async function track(params) {
  const out = h("div", {});
  const form = h("form", { class: "form panel", onsubmit: async (e) => {
    e.preventDefault(); out.replaceChildren(h("p", {}, t("loading")));
    const { data, error } = await sb.rpc("track_order", { p_number: e.target.number.value, p_phone: e.target.phone.value });
    if (error) return out.replaceChildren(h("p", { class: "flash error" }, errText(error)));
    if (!data) return out.replaceChildren(h("p", { class: "flash error" }, t("not_found_order")));
    out.replaceChildren(h("div", { class: "panel" }, h("h2", {}, t("order_number") + " ", h("bdi", { dir: "ltr" }, data.number)), h("p", {}, t("status"), ": ", h("strong", {}, t(data.status))), h("p", {}, t("payment_status"), ": ", t(data.payment_status)),
      data.items.map((i) => h("p", { class: "sum-line" }, `${i.quantity} × `, lang === "ar" ? i.name_ar : i.name_en || i.name_ar)), h("p", {}, t("total"), ": ", h("strong", {}, money(data.total))), h("p", {}, t("amount_paid"), ": ", money(data.amount_paid), " · ", t("balance"), ": ", h("strong", {}, money(data.balance))),
      h("ol", { class: "timeline" }, data.events.map((ev) => h("li", {}, t(ev.status), " · ", date(ev.at))))));
  } }, h("p", { class: "muted" }, t("track_help")),
    h("label", { class: "field" }, h("span", {}, t("order_number")), h("input", { name: "number", required: true, dir: "ltr", value: params.get("number") || "", maxLength: 20 })),
    h("label", { class: "field" }, h("span", {}, t("phone")), h("input", { name: "phone", required: true, type: "tel", dir: "ltr", maxLength: 20 })), h("button", { class: "btn red" }, t("track_order")));
  return layout(h("section", { class: "wrap section narrow start" }, h("h1", {}, t("track_order")), form, out));
}

// ---------------------------------------------------------------- inquiries: VIN/part request, wholesale, contact
function inquiryPage(kind, titleKey, introKey, opts = {}) {
  return async (params) => {
    const title = t(titleKey), intro = introKey ? t(introKey) : "";
    const btn = h("button", { class: "btn red" }, t("submit"));
    const result = h("div", {});
    const field = (name, label, attrs = {}) => h("label", { class: "field" }, h("span", {}, label), h("input", { name, maxLength: 200, ...attrs }));
    const form = h("form", { class: "form panel", onsubmit: async (e) => {
      e.preventDefault(); const d = Object.fromEntries(new FormData(e.target));
      if (d.website) return; // honeypot
      btn.disabled = true;
      const { data, error } = await sb.rpc("submit_inquiry", { p: { kind: kind === "vin" ? (d.vin ? "vin" : "part") : kind, full_name: d.full_name, phone: d.phone, email: d.email, vin: d.vin, car: d.car || d.business, message: d.message } });
      btn.disabled = false;
      if (error) return flash(errText(error), "error");
      e.target.reset(); result.replaceChildren(h("p", { class: "flash ok" }, t("thanks") + " " + t("ref_number") + ": ", h("bdi", { dir: "ltr" }, data)));
    } },
      intro && h("p", { class: "muted" }, intro),
      field("full_name", t("full_name"), { required: true }), field("phone", t("phone"), { required: true, type: "tel", dir: "ltr", minLength: 6, maxLength: 30 }),
      field("email", t("email_optional"), { type: "email" }),
      opts.vin && field("vin", t("vin_optional"), { dir: "ltr", maxLength: 30 }), opts.car && field("car", opts.carLabelKey ? t(opts.carLabelKey) : t("model")),
      h("label", { class: "field" }, h("span", {}, t("message")), h("textarea", { name: "message", required: true, minLength: 2, maxLength: 3000, rows: 5 }, params?.get("part") || "")),
      h("div", { class: "sr", "aria-hidden": "true" }, h("input", { name: "website", tabIndex: -1, autocomplete: "off" })), btn);
    return layout(h("section", { class: "wrap section narrow start" }, h("h1", {}, title), form, result));
  };
}
export const requestPage = inquiryPage("vin", "inq_vin_title", "vin_disclaimer", { vin: true, car: true });
export const wholesalePage = inquiryPage("wholesale", "ws_title", "ws_text", { car: true, carLabelKey: "business_name" });
export const contactPage = inquiryPage("contact", "contact_title", "", {});

export async function infoPage(slug) {
  const { data: p } = await sb.from("pages").select("*").eq("slug", slug).maybeSingle();
  if (!p) return layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404"))));
  document.title = pick(p, "title") + " | " + (setting("store_name") || "");
  return layout(h("section", { class: "wrap section narrow start prose" }, h("h1", {}, pick(p, "title")), renderBody(pick(p, "body"))));
}
export const notFound = () => layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404")), h("a", { class: "btn red", href: "#/" }, t("home"))));
