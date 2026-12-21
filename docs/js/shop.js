import { groupByCar, carSearchTerms, carOf, OTHER_CAR } from "./cars.js";
import { sb, h, t, lang, pick, pname, setting, settings, money, date, errText, flash, cart, normOEM, waLink, pricesPublished, renderBody, setLang } from "./lib.js";

const PAGE = 24;
const fold = (s) => String(s || "").toLowerCase().replace(/[ً-ٰٟـ]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي");
const safeWord = (w) => w.replace(/[,()%*\\"'`;]/g, "");
export const go = (hash) => { location.hash = hash; };
const qs = (o) => { const p = new URLSearchParams(); Object.entries(o).forEach(([k, v]) => v !== "" && v != null && p.set(k, v)); const s = p.toString(); return s ? "?" + s : ""; };

// ---------------------------------------------------------------- layout
const trail = [location.hash || "#/"];
window.addEventListener("hashchange", () => {
  const cur = location.hash || "#/";
  if (cur === trail[trail.length - 1]) return;
  if (cur === trail[trail.length - 2]) trail.pop(); else trail.push(cur);
});
function goBack() { if (trail.length > 1) { trail.pop(); location.hash = trail[trail.length - 1]; } else go("#/"); }
export function layout(...main) {
  const store = setting("store_name") || "Abanobco Parts";
  document.title = store;
  const nav = [["#/catalog", t("catalog")], ["#/oem", t("oem_search")], ["#/request", t("ask_part")], ["#/wholesale", t("wholesale")], ["#/contact", t("contact")]];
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
    h("header", { class: "top" },
      h("div", { class: "wrap top-row" },
        h("a", { class: "logo", href: "#/" }, h("span", { class: "logo-mark", "aria-hidden": "true" }), h("span", {}, store)),
        h("nav", { class: "actions" },
          h("a", { class: "lang", href: "#", onclick: (e) => { e.preventDefault(); setLang(lang === "ar" ? "en" : "ar"); } }, lang === "ar" ? "English" : "عربي"),
          h("a", { href: "#/cart" }, "🛒 ", h("span", {}, t("cart")), badge),
          here !== "" && here !== "#/" && here !== "#" && h("button", { class: "back", type: "button", onclick: goBack }, lang === "ar" ? "→ " : "← ", t("back"))))),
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
  return h("p", { class: "tags" }, h("span", { class: "tag " + (p.in_stock === false ? "oos" : "avail") }, t(p.in_stock === false ? "avail_out" : "avail_in")), p.manufacturer && h("span", { class: "tag " + (p.authenticity === "genuine_oem" ? "oem" : "") }, p.manufacturer),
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

// Horizontally scrollable category strip. The selected category is highlighted; "All products" returns to the full list.
async function categoryBar(selected = "", allOn = false) {
  // only categories that actually hold visible products get a chip (an empty one just leads to "no results")
  const { data: used } = await sb.from("products").select("category_id").eq("is_active", true).range(0, 4999);
  const have = new Set((used || []).map((r) => r.category_id));
  const cats = (await categories()).filter((c) => have.has(c.id));
  if (!cats.length) return null;
  const chip = (href, label, on) => h("a", { class: "catchip" + (on ? " on" : ""), href, "aria-current": on ? "true" : false }, label);
  return h("nav", { class: "catstrip", "aria-label": t("categories") }, h("div", { class: "wrap catstrip-row" },
    chip("#/catalog" + qs({ all: "1" }), t("all_products"), allOn && !selected),
    cats.filter((c) => c.slug !== "uncategorized").map((c) => chip("#/catalog" + qs({ category: c.slug }), pick(c, "name"), selected === c.slug))));   // the "not yet sorted" holding category is never shown as a chip
}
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
// Clean price: Western digits with thousands separators, small muted currency.
const tag = (n) => h("span", { class: "money" + (Number(n) ? "" : " zero") }, h("b", {}, Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 })), h("small", {}, t("currency_egp")));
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
  const oos = p.in_stock === false, start = oos ? 0 : Math.min(99, cart.get().find((i) => i.id === p.id)?.qty || 0);
  const total = h("td", { class: "pt-total", "data-l": t("line_total") }, ask ? "" : tag(unit * start));
  const st = stepper(99, start, 0, () => { const n = row.qty(); total.replaceChildren(tag(unit * n)); cartSet(p.id, n); onChange?.(); });
  const row = h("tr", {},
    h("td", { class: "pt-img" }, h("a", { href: "#/p/" + p.id, tabIndex: -1, "aria-hidden": "true" }, img ? h("img", { src: img, alt: "", loading: "lazy", decoding: "async" }) : h("span", { class: "icon" }, "⚙"))),
    h("td", { class: "pt-name" }, h("a", { href: "#/p/" + p.id }, pname(p)), h("span", { class: "tag " + (oos ? "oos" : "avail") }, t(oos ? "avail_out" : "avail_in")), p.manufacturer && h("span", { class: "tag maker-tag" }, p.manufacturer)),
    h("td", { class: "pt-vendor" }, p.manufacturer || "—"),
    h("td", { class: "pt-price", "data-l": t("price") }, ask ? t("price_on_request") : [tag(unit), p.sale_price != null && h("s", { class: "was" }, Number(p.price).toLocaleString("en-US"))]),
    h("td", { class: "pt-qty" }, oos ? h("span", { class: "oos-note" }, t("unavailable_now")) : ask ? h("a", { class: "btn small-btn", href: "#/request" + qs({ kind: "part", part: p.sku }) }, t("ask_us")) : st.el), total);
  row.qty = () => (oos ? 0 : Math.max(0, Math.min(99, parseInt(st.input.value, 10) || 0)));
  row.sum = () => (ask ? 0 : unit * row.qty());
  return row;
}
function table(items, byCar) {
  const grand = h("strong", { class: "grand" }, tag(0));
  const rows = [], body = [];
  const update = () => { grand.replaceChildren(tag(rows.reduce((n, r) => n + r.sum(), 0))); };
  const add = (p) => { const r = rowEl(p, update); rows.push(r); body.push(r); };
  if (byCar) for (const [car, list] of groupByCar(items, (p) => `${p.name_ar || ""} ${p.name_en || ""}`)) { body.push(h("tr", { class: "car-head" }, h("th", { colSpan: 6 }, car, h("span", {}, ` (${list.length})`)))); list.forEach(add); }
  else items.forEach(add);
  update();
  return h("div", { class: "ptable-wrap" }, h("table", { class: "ptable" },
    h("thead", {}, h("tr", {}, [t("col_image"), t("col_product"), t("col_vendor"), t("price"), t("quantity"), t("line_total")].map((x) => h("th", {}, x)))),
    h("tbody", {}, body),
    pricesPublished() && h("tfoot", {}, h("tr", {}, h("td", { colSpan: 5 }, t("grand_total")), h("td", {}, grand)))));
}

// ---------------------------------------------------------------- home
export async function home() {
  const hero = h("section", { class: "hero", style: settings.hero_image ? `--photo:url('${encodeURI(settings.hero_image)}')` : false },
    h("div", { class: "wrap hero-grid" },
      h("div", { class: "hero-copy" }, h("h1", {}, t("hero_l1"), h("span", { class: "hero-sub" }, t("hero_l2"))),
        h("p", {}, h("a", { class: "btn red", href: "#/catalog?all=1" }, t("all_products")), " ", h("a", { class: "btn outline", href: "#/request" }, t("cant_find")))),
      h("div", { class: "finder" }, h("form", { onsubmit: (e) => { e.preventDefault(); go("#/catalog" + qs({ q: e.target.q.value.trim() })); } },
        h("label", { for: "hero-oem" }, t("search_name_or_number")),
        h("div", { class: "join" }, h("input", { id: "hero-oem", name: "q", placeholder: t("search_name_or_number"), required: true, minLength: 2, maxLength: 80, enterKeyHint: "search" }), h("button", { class: "btn red" }, t("search")))))));
  const { data: names } = await sb.from("products").select("name_ar,name_en").eq("is_active", true).range(0, 4999);
  const cars = groupByCar(names || [], (p) => `${p.name_ar || ""} ${p.name_en || ""}`);
  const carBtns = cars.length > 0 && h("section", { class: "wrap section makers" }, h("h2", {}, t("shop_by_car")),
    h("div", { class: "maker-row" }, cars.map(([c, list]) => h("a", { class: "maker-btn", href: "#/catalog" + qs({ car: c }) }, c === OTHER_CAR ? t("car_other") : c, " (", list.length, ")"))));
  const secs = h("section", { class: "wrap section" }, h("h2", {}, t("sections_title")), sectionCards());
  const ship = h("section", { class: "ship" }, h("div", { class: "wrap ship-inner" },
    h("p", { class: "eyebrow" }, t("ship_eyebrow")),
    h("h2", {}, t("ship_title")),
    h("a", { class: "btn outline", href: "#/track" }, t("track_order"))));
  const wa = waLink(t("wa_generic"));
  const cta = h("section", { class: "wrap section" }, h("div", { class: "cta" }, h("div", {}, h("h2", {}, t("wa_title")), h("p", {}, t("wa_text"))),
    wa ? h("a", { class: "btn wa", href: wa, target: "_blank", rel: "noopener" }, t("ask_whatsapp")) : h("a", { class: "btn red", href: "#/contact" }, t("contact"))));
  const recent = await productsTable("recent_title", recentIds());
  return layout(await categoryBar(), hero, carBtns, secs, recent, ship, cta);
}

// ---------------------------------------------------------------- catalog / OEM search
export async function catalog(params, oemMode) {
  const q = (params.get("q") || "").trim().slice(0, 80), cat = params.get("category") || "", sort = params.get("sort") || "name", page = Math.max(1, parseInt(params.get("page") || "1", 10) || 1);
  const auth = params.get("authenticity") || "", maker = (params.get("maker") || "").slice(0, 60), car = oemMode ? "" : (params.get("car") || "").slice(0, 60), all = !oemMode && !q && !cat && !auth && !car ? true : params.get("all") === "1";
  const cats = await categories();
  let query = sb.from("products").select(LIST, { count: "exact" }).eq("is_active", true);
  if (cat) { const c = cats.find((x) => x.slug === cat); if (c) query = query.eq("category_id", c.id); }
  if (["genuine_oem", "aftermarket"].includes(auth)) query = query.eq("authenticity", auth);
  if (maker) query = query.eq("manufacturer", maker);
  if (q) {
    if (oemMode) query = query.like("oem_norm", normOEM(q) + "%");
    else for (const w of fold(q).split(/\s+/).map(safeWord).filter(Boolean).slice(0, 6))
    { const car = carSearchTerms(w);
      query = query.or((car ? car.flatMap((c) => [`search_ar.ilike.%${c}%`, `name_en.ilike.%${c}%`]).join(",") : `search_ar.ilike.%${w}%,name_en.ilike.%${w}%`) + (normOEM(w).length >= 3 ? `,oem_norm.ilike.%${normOEM(w)}%` : "")); }
  }
  const order = { newest: ["created_at", false], name: [lang === "ar" ? "name_ar" : "name_en", true], price_asc: ["price", true], price_desc: ["price", false] }[sort] || ["created_at", false];
  const grouped = !oemMode;   // browsing the catalogue groups parts under one header per car, so the whole result is loaded (up to 1000)
  let { data, count, error } = await query.order(order[0], { ascending: order[1] }).range(grouped ? 0 : (page - 1) * PAGE, grouped ? 999 : page * PAGE - 1);
  if (error) throw error;
  if (car) { data = data.filter((p) => carOf(`${p.name_ar || ""} ${p.name_en || ""}`) === car); count = data.length; }   // every part that carries this car's name
  const base = oemMode ? "#/oem" : "#/catalog";
  const nav = (over) => base + qs({ q, category: cat, all: all && (q || cat || auth || maker || car) ? "1" : "", sort: sort === "name" ? "" : sort, authenticity: auth, maker, car, page: "", ...over });
  // manufacturer counts for the chips and the maker filter (only visible products)
  const { data: mk } = oemMode ? { data: [] } : await sb.from("products").select("manufacturer").eq("is_active", true).range(0, 4999);
  const makers = Object.entries((mk || []).reduce((m, r) => (r.manufacturer ? (m[r.manufacturer] = (m[r.manufacturer] || 0) + 1, m) : m), {})).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const totalAll = (mk || []).length;
  const sel = (name, opts, cur) => h("select", { name, onchange: (e) => go(nav({ [name]: e.target.value })) }, opts.map(([v, l]) => h("option", { value: v, selected: v === cur }, l)));
  const filters = h("div", { class: "pfilters" },
    h("form", { class: "pf-search", onsubmit: (e) => { e.preventDefault(); go(nav({ q: e.target.q.value.trim() })); } },
      h("label", {}, t("search")), h("input", { name: "q", value: q, maxLength: 80, placeholder: t("search_name_or_number"), "aria-label": t("search"), enterKeyHint: "search" })),
    !oemMode && h("label", { class: "pf-sel" }, h("span", {}, t("maker")), sel("maker", [["", `${t("all_makers")} (${totalAll})`], ...makers.map(([m, n]) => [m, `${m} (${n})`])], maker)),
    h("label", { class: "pf-sel" }, h("span", {}, t("sort")), sel("sort", [["name", t("sort_name")], ["newest", t("sort_newest")], ["price_asc", t("sort_price_asc")], ["price_desc", t("sort_price_desc")]], sort)));
  const pages = grouped ? 1 : Math.ceil((count || 0) / PAGE);
  const pager = pages > 1 && h("nav", { class: "pager" }, page > 1 && h("a", { href: nav({ page: page - 1 }) }, t("prev")), h("span", {}, `${page} / ${pages}`), page < pages && h("a", { href: nav({ page: page + 1 }) }, t("next")));
  const empty = h("div", { class: "empty" }, h("p", {}, t(oemMode ? "oem_none" : "no_results")), h("a", { class: "btn red", href: "#/request" + qs({ kind: "part", part: q }) }, t("cant_find")));
  const secRow = SECTIONS.find(([a]) => a === auth);
  return layout(!oemMode && await categoryBar(cat, all), h("section", { class: "wrap section" }, !oemMode && h("p", { class: "crumbs" }, h("a", { href: "#/catalog" }, t("all_sections"))),
    h("h1", {}, car ? (car === OTHER_CAR ? t("car_other") : car) : t(oemMode ? "oem_search" : secRow ? secRow[1] : "products_title")), !oemMode && h("p", { class: "muted" }, `${totalAll} ${t("items_in_list")}`), filters,
    h("p", { class: "muted small" }, `${count ?? 0} ${t("results")}`), data.length ? table(data, grouped) : empty, pager));
}

// ---------------------------------------------------------------- product page
// Recently viewed: only product ids are kept in this browser (no account needed).
const RECENT_KEY = "recent";
const recentIds = () => { try { return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]").filter(Number.isInteger).slice(0, 8); } catch { return []; } };
const rememberViewed = (id) => { try { localStorage.setItem(RECENT_KEY, JSON.stringify([id, ...recentIds().filter((x) => x !== id)].slice(0, 8))); } catch { /* storage blocked: skip */ } };
async function productsTable(titleKey, ids, exclude) {
  if (!ids.length) return null;
  const { data } = await sb.from("products").select(LIST).in("id", ids).eq("is_active", true);
  const by = Object.fromEntries((data || []).map((p) => [p.id, p]));
  const items = ids.map((i) => by[i]).filter((p) => p && p.id !== exclude);
  return items.length ? h("section", { class: "wrap section" }, h("h2", {}, t(titleKey)), table(items)) : null;
}
export async function product(id) {
  const { data: p } = await sb.from("products").select(LIST + ",description_ar,description_en").eq("id", id).eq("is_active", true).maybeSingle();
  if (!p) return layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404")), h("a", { class: "btn red", href: "#/catalog" }, t("catalog"))));
  document.title = pname(p) + " | " + (setting("store_name") || "");
  rememberViewed(p.id);
  const { data: rel } = await sb.from("products").select("id").eq("is_active", true).eq("authenticity", p.authenticity).neq("id", p.id).limit(6);
  const relBox = await productsTable("related", (rel || []).map((r) => r.id), p.id);
  const qs_ = stepper(20), qty = qs_.input;
  const main = h("img", { id: "main-image", src: p.images?.[0] || "", alt: pname(p), hidden: !p.images?.length });
  const specs = [["authenticity", p.manufacturer], ["condition", p.condition !== "unverified" && t(p.condition)]].filter(([, v]) => v);
  const wa = waLink(t("wa_product") + " " + pname(p));
  return layout(h("section", { class: "wrap section" },
    h("p", { class: "crumbs" }, h("a", { href: "#/catalog" }, t("catalog")), " / ", pname(p)),
    h("div", { class: "pdp" },
      h("div", {}, h("div", { class: "gallery-main" }, main, !p.images?.length && h("span", { class: "icon" }, "⚙")),
        p.images?.length > 1 && h("div", { class: "thumbs" }, p.images.map((u) => h("button", { type: "button", onclick: () => (main.src = u) }, h("img", { src: u, alt: "" }))))),
      h("div", { class: "buy" }, badges(p), h("h1", {}, pname(p)), priceEl(p, true),
        p.in_stock === false ? h("div", { class: "oos-box" }, h("p", {}, h("strong", {}, t("avail_out")), " — ", t("unavailable_now")), h("button", { class: "btn red", type: "button", disabled: true }, t("add_cart"))) : pricesPublished() ? h("div", { class: "inline" }, qs_.el, h("button", { class: "btn red", type: "button", onclick: () => { cart.add(p.id, Math.max(1, Math.min(parseInt(qty.value, 10) || 1, 20))); go("#/cart"); } }, t("add_cart"))) : addButton(p),
        wa && h("p", {}, h("a", { class: "btn wa", href: wa, target: "_blank", rel: "noopener" }, t("ask_whatsapp"))),
        h("dl", { class: "specs" }, specs.map(([k, v]) => [h("dt", {}, t(k)), h("dd", {}, h("bdi", {}, v))])),
        (lang === "ar" ? p.description_ar : p.description_en || p.description_ar) && h("div", { class: "prose" }, h("h2", {}, t("description")), renderBody(lang === "ar" ? p.description_ar : p.description_en || p.description_ar))))),
    relBox);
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
      h("div", {}, h("p", {}, h("a", { href: "#/p/" + l.p.id }, pname(l.p))), h("p", { class: "price" }, money(unitPrice(l.p)), " × ", l.qty, " = ", h("strong", {}, money(unitPrice(l.p) * l.qty))),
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

// ---------------------------------------------------------------- inquiries: part request, wholesale, contact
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
      const { data, error } = await sb.rpc("submit_inquiry", { p: { kind, full_name: d.full_name, phone: d.phone, email: d.email, car: d.car || d.business, message: d.message } });
      btn.disabled = false;
      if (error) return flash(errText(error), "error");
      e.target.reset(); result.replaceChildren(h("p", { class: "flash ok" }, t("thanks") + " " + t("ref_number") + ": ", h("bdi", { dir: "ltr" }, data)));
    } },
      intro && h("p", { class: "muted" }, intro),
      field("full_name", t("full_name"), { required: true }), field("phone", t("phone"), { required: true, type: "tel", dir: "ltr", minLength: 6, maxLength: 30 }),
      field("email", t("email_optional"), { type: "email" }),
      opts.car && field("car", opts.carLabelKey ? t(opts.carLabelKey) : t("model")),
      h("label", { class: "field" }, h("span", {}, t("message")), h("textarea", { name: "message", required: true, minLength: 2, maxLength: 3000, rows: 5 }, params?.get("part") || "")),
      h("div", { class: "sr", "aria-hidden": "true" }, h("input", { name: "website", tabIndex: -1, autocomplete: "off" })), btn);
    return layout(h("section", { class: "wrap section narrow start" }, h("h1", {}, title), form, result));
  };
}
export const requestPage = inquiryPage("part", "inq_part_title", "", { car: true });
export const wholesalePage = inquiryPage("wholesale", "ws_title", "ws_text", { car: true, carLabelKey: "business_name" });
export const contactPage = inquiryPage("contact", "contact_title", "", {});

export async function infoPage(slug) {
  const { data: p } = await sb.from("pages").select("*").eq("slug", slug).maybeSingle();
  if (!p) return layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404"))));
  document.title = pick(p, "title") + " | " + (setting("store_name") || "");
  return layout(h("section", { class: "wrap section narrow start prose" }, h("h1", {}, pick(p, "title")), renderBody(pick(p, "body"))));
}
export const notFound = () => layout(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_404")), h("a", { class: "btn red", href: "#/" }, t("home"))));
