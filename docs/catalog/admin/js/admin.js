import { sb, h, t, lang, pick, pname, settings, money, date, errText, flash, setLang } from "./lib.js";

export const go = (hash) => { location.hash = hash; };
export const qs = (o) => { const p = new URLSearchParams(); Object.entries(o).forEach(([k, v]) => v !== "" && v != null && p.set(k, v)); const s = p.toString(); return s ? "?" + s : ""; };
const AD = {
  ar: { customers: "العملاء", reports: "التقارير", audit: "سجل العمليات", logins: "سجل الدخول والأجهزة", dash: "الرئيسية", orders: "الطلبات", products: "المنتجات", inquiries: "الطلبات الخاصة والرسائل", imp: "استيراد الجرد", count: "جرد الكميات", settings: "الإعدادات", content: "الصفحات", signout: "خروج",
    notstaff: "الحساب ده مش مسجل كموظف. اطلب من المالك يضيفك.", newo: "طلبات جديدة", newi: "رسائل جديدة", lowc: "كمية قليلة (٢ أو أقل)", unc: "منتجات الكمية بتاعتها لسه متعدّتش",
    none: "مفيش بيانات", edit: "تعديل", newp: "منتج جديد", saved: "اتحفظ.", saving: "جاري الحفظ…", delc: "تأكيد", shipping_fees: "مصاريف الشحن حسب المحافظة", cats: "التصنيفات",
    publish: "إعلان الأسعار للعملاء", publish_warn: "الأسعار هتظهر للعملاء ويبقى ممكن الطلب. اتأكد إن الأسعار والكميات صحيحة.", hide_prices: "إخفاء الأسعار", published: "الأسعار معلنة", hidden: "الأسعار مخفية",
    pick_file: "اختار ملف الجرد (Excel)", preview: "معاينة", commit: "تنفيذ الاستيراد", img_upload: "رفع صور", set_stock: "الكمية المعدودة", save_counts: "حفظ الكميات", notes: "ملاحظات داخلية",
    cur_status: "الحالة الحالية", pay: "حالة الدفع", cust: "العميل", staff_only: "للمالك فقط", needs_review: "محتاج مراجعة", price_orig: "السعر", sku: "الكود" },
  en: { customers: "Customers", reports: "Reports", audit: "Audit log", logins: "Logins & devices", dash: "Dashboard", orders: "Orders", products: "Products", inquiries: "Requests & messages", imp: "Import inventory", count: "Stock count", settings: "Settings", content: "Pages", signout: "Sign out",
    notstaff: "This account is not registered as staff. Ask the owner to add you.", newo: "New orders", newi: "New messages", lowc: "Low stock (2 or fewer)", unc: "Products with no stock count yet",
    none: "No data", edit: "Edit", newp: "New product", saved: "Saved.", saving: "Saving…", delc: "Confirm", shipping_fees: "Shipping fee by governorate", cats: "Categories",
    publish: "Publish prices to customers", publish_warn: "Prices become visible to customers and ordering opens. Make sure prices and stock counts are correct.", hide_prices: "Hide prices", published: "Prices are published", hidden: "Prices are hidden",
    pick_file: "Choose the inventory file (Excel)", preview: "Preview", commit: "Run import", img_upload: "Upload images", set_stock: "Counted quantity", save_counts: "Save counts", notes: "Internal notes",
    cur_status: "Current status", pay: "Payment", cust: "Customer", staff_only: "Owner only", needs_review: "Needs review", price_orig: "Price", sku: "Code" },
};
export const a = (k) => AD[lang][k] ?? k;
let me = null; // { user, role }
export const STATUSES = ["pending", "confirmed", "processing", "ready_for_delivery", "shipped", "delivered", "cancelled", "returned"];
export const isOwner = () => me?.role === "owner";

// Once each time the admin is opened: the database notes who, when, and from which browser and address (supabase/16). Never blocks the page.
let visit = null;
const recordVisit = () => (visit ??= (async () => {
  try {
    const info = await navigator.userAgentData?.getHighEntropyValues?.(["model", "platformVersion"]);
    const device = [info?.model, info?.platform === "Windows" && parseInt(info.platformVersion) >= 13 ? "Windows 11" : ""].filter(Boolean).join(" ");
    await sb.rpc("record_admin_visit", { p_device: device || null });
  } catch (e) { console.warn(e); }
})());

export async function session() {
  const { data } = await sb.auth.getSession();
  if (!data.session) return (me = null);
  const { data: row } = await sb.from("staff").select("role,full_name").eq("user_id", data.session.user.id).maybeSingle();
  if (row) await recordVisit();
  return (me = row ? { user: data.session.user, role: row.role } : { user: data.session.user, role: null });
}

export function shell(active, ...body) {
  document.title = "Admin";
  const tabs = [["dash", "#/admin"], ["orders", "#/admin/orders"], ["customers", "#/admin/customers"], ["reports", "#/admin/reports"], ["products", "#/admin/products"], ["inquiries", "#/admin/inquiries"], ["count", "#/admin/count"], ["imp", "#/admin/import"], ["content", "#/admin/pages"], ["audit", "#/admin/audit"], ...(me?.role === "owner" ? [["logins", "#/admin/logins"], ["settings", "#/admin/settings"]] : [])];
  return h("div", { class: "admin-grid wrap section" },
    h("aside", { class: "admin-nav" }, h("p", { class: "muted small" }, me?.user?.email), h("nav", {}, tabs.map(([k, href]) => h("a", { href, "aria-current": k === active ? "page" : false }, a(k)))),
      h("p", {}, h("a", { href: "#", onclick: (e) => { e.preventDefault(); setLang(lang === "ar" ? "en" : "ar"); } }, lang === "ar" ? "English" : "عربي"), " · ", h("a", { href: "../" }, t("home")), " · ",
        h("a", { href: "#", onclick: async (e) => { e.preventDefault(); await sb.auth.signOut(); go("#/admin/login"); location.reload(); } }, a("signout")))),
    h("div", { class: "admin-body" }, ...body));
}
export const table = (heads, rows) => h("div", { class: "table" }, h("table", {}, h("thead", {}, h("tr", {}, heads.map((x) => h("th", {}, x)))), h("tbody", {}, rows)));
export const field = (label, input) => h("label", { class: "field" }, h("span", {}, label), input);

// ---------------------------------------------------------------- login
export function login() {
  document.title = "Admin";
  const msg = h("p", { class: "flash error", hidden: true });
  const form = h("form", { class: "form panel auth", onsubmit: async (e) => {
    e.preventDefault(); msg.hidden = true;
    const { error } = await sb.auth.signInWithPassword({ email: e.target.email.value.trim(), password: e.target.password.value });
    if (error) { msg.textContent = t("bad_login"); msg.hidden = false; return; }
    location.hash = "#/admin"; location.reload();
  } }, h("h1", {}, t("sign_in_admin")), msg, field(t("email"), h("input", { name: "email", type: "email", required: true, autocomplete: "username" })),
    field(t("password"), h("input", { name: "password", type: "password", required: true, autocomplete: "current-password" })), h("button", { class: "btn red" }, t("login")));
  return h("div", { class: "wrap section narrow" }, form);
}
export const guard = (fn) => async (...args) => {
  if (!me) return go("#/admin/login");
  if (!me.role) return h("div", { class: "wrap section" }, h("p", { class: "flash error" }, a("notstaff")), h("button", { class: "btn", onclick: async () => { await sb.auth.signOut(); location.reload(); } }, a("signout")));
  try { return await fn(...args); } catch (e) { return shell("", h("p", { class: "flash error" }, errText(e))); }
};

// ---------------------------------------------------------------- products
// Availability cell: shows the current state and one button to switch it. Saved at once, success or failure is shown.
const availCell = (p) => {
  const tag = h("span", { class: "tag " + (p.in_stock ? "avail" : "oos") }), btn = h("button", { type: "button", class: "btn ghost small-btn" });
  const draw = () => { tag.className = "tag " + (p.in_stock ? "avail" : "oos"); tag.textContent = t(p.in_stock ? "avail_in" : "avail_out"); btn.textContent = t(p.in_stock ? "avail_make_out" : "avail_make_in"); };
  btn.onclick = async () => {
    btn.disabled = true;
    const next = !p.in_stock, { error } = await sb.from("products").update({ in_stock: next }).eq("id", p.id);
    btn.disabled = false;
    if (error) return flash(errText(error), "error");
    p.in_stock = next; draw(); flash(t("saved_ok"));
  };
  p._draw = draw; draw();
  return h("span", { class: "avail-cell" }, tag, " ", btn);
};
// Quantity editor: set_stock saves the count and marks the product Available (qty > 0) or Out of stock (qty = 0). Visibility is not touched.
const qtyCell = (p) => {
  const i = h("input", { type: "number", min: 0, step: 1, value: p.stock ?? "", dir: "ltr", class: "qty-in", "aria-label": a("set_stock") });
  i.onchange = async () => {
    if (i.value === "") { i.value = p.stock ?? ""; return; }
    const n = Number(i.value); i.disabled = true;
    const { error } = await sb.rpc("set_stock", { p_product: p.id, p_qty: n, p_reason: "list edit" });
    i.disabled = false;
    if (error) { i.value = p.stock ?? ""; return flash(errText(error), "error"); }
    p.stock = n; p.in_stock = n > 0; p._draw && p._draw(); flash(t("saved_ok"));
  };
  return i;
};
// One-click switch for a product: visibility (is_active) or availability (in_stock). Saves at once; nothing is deleted.
const flip = (p, field, onKey, offKey) => {
  const btn = h("button", { type: "button", class: "btn small-btn " + (p[field] ? "" : "ghost") }, t(p[field] ? onKey : offKey));
  btn.onclick = async () => {
    btn.disabled = true;
    const { error } = await sb.from("products").update({ [field]: !p[field] }).eq("id", p.id);
    btn.disabled = false;
    if (error) return flash(errText(error), "error");
    p[field] = !p[field]; btn.textContent = t(p[field] ? onKey : offKey); btn.className = "btn small-btn " + (p[field] ? "" : "ghost");
  };
  return btn;
};
// Bulk switch for every product in the current filter (all products when no filter is set). Asks first; nothing is deleted.
const bulkBtn = (field, scope, total, onKey, offKey, askOn, askOff) => {
  const btn = h("button", { type: "button", class: "btn ghost" });
  let allOn = false;
  const draw = () => { btn.textContent = t(allOn ? offKey : onKey); };
  scope(sb.from("products").select("id", { count: "exact", head: true }).eq(field, false)).then(({ count }) => { allOn = count === 0; draw(); });
  btn.onclick = async () => {
    const next = !allOn;
    if (!confirm(`${t(next ? askOn : askOff)} (${total})`)) return;
    btn.disabled = true;
    const { error } = await scope(sb.from("products").update({ [field]: next }).gte("id", 0));
    btn.disabled = false;
    if (error) return flash(errText(error), "error");
    flash(t("saved_ok")); route();
  };
  draw();
  return btn;
};
export const products = guard(async (params) => {
  const q = (params.get("q") || "").trim().replace(/[,()%*\\"'`;]/g, ""), stock = params.get("stock") || "", cat = params.get("category") || "";
  const cats = (await sb.from("categories").select("*").order("sort")).data;
  let query = sb.from("products").select("id,sku,name_ar,name_en,manufacturer,price,stock,is_active,in_stock,category_id,needs_review", { count: "exact" }).order("id", { ascending: false }).limit(100);
  if (q) query = query.or(`name_ar.ilike.%${q}%,name_en.ilike.%${q}%,sku.ilike.%${q}%,oem_norm.ilike.%${q.replace(/[^A-Za-z0-9]/g, "").toUpperCase() || "~"}%`);
  if (stock === "low") query = query.gte("stock", 1).lte("stock", lowLimit()); else if (stock === "none") query = query.is("stock", null); else if (stock === "hidden") query = query.eq("is_active", false); else if (stock === "out") query = query.eq("in_stock", false);
  if (cat) query = query.eq("category_id", Number(cat));
  const { data, count } = await query;
  const scope = (qb) => {
    if (q) qb = qb.or(`name_ar.ilike.%${q}%,name_en.ilike.%${q}%,sku.ilike.%${q}%,oem_norm.ilike.%${q.replace(/[^A-Za-z0-9]/g, "").toUpperCase() || "~"}%`);
    if (stock === "low") qb = qb.gte("stock", 1).lte("stock", lowLimit()); else if (stock === "none") qb = qb.is("stock", null); else if (stock === "hidden") qb = qb.eq("is_active", false); else if (stock === "out") qb = qb.eq("in_stock", false);
    if (cat) qb = qb.eq("category_id", Number(cat));
    return qb;
  };
  const bulk = h("div", { class: "bulk-bar" }, bulkBtn("is_active", scope, count, "show_all", "hide_all", "ask_show_all", "ask_hide_all"), bulkBtn("in_stock", scope, count, "avail_all", "unavail_all", "ask_avail_all", "ask_unavail_all"));
  const filt = h("form", { class: "filters", onsubmit: (e) => { e.preventDefault(); const f = e.target; go("#/admin/products" + qs({ q: f.q.value, stock: f.stock.value, category: f.category.value })); } },
    field(t("search"), h("input", { name: "q", value: q })), field(t("availability"), h("select", { name: "stock" }, [["", t("all_categories")], ["low", a("lowc")], ["none", a("unc")], ["hidden", t("hidden")], ["out", t("avail_out")]].map(([v, l]) => h("option", { value: v, selected: v === stock }, l)))),
    field(t("category"), h("select", { name: "category" }, h("option", { value: "" }, t("all_categories")), cats.map((c) => h("option", { value: c.id, selected: String(c.id) === cat }, pick(c, "name"))))), h("button", { class: "btn" }, t("apply")));
  return shell("products", h("div", { class: "head" }, h("h1", {}, a("products") + ` (${count})`), h("a", { class: "btn red", href: "#/admin/product/new" }, a("newp"))), filt, bulk,
    table([a("sku"), t("name_ar"), t("brand_col"), t("category"), t("price"), t("stock"), ""], data.map((p) => h("tr", {}, h("td", {}, h("bdi", { dir: "ltr" }, p.sku)), h("td", {}, p.name_ar, p.needs_review && h("span", { class: "tag sample" }, a("needs_review"))), h("td", {}, p.manufacturer || "—"), h("td", {}, pick(cats.find((c) => c.id === p.category_id) || {}, "name") || "—"), h("td", {}, money(p.price)), h("td", {}, qtyCell(p)),
      h("td", {}, h("div", { class: "row-actions" }, flip(p, "is_active", "vis_on", "vis_off"), availCell(p), h("a", { href: "#/admin/product/" + p.id }, a("edit"))))))));
});

export const productForm = guard(async (id) => {
  const cats = (await sb.from("categories").select("*").order("sort")).data;
  const isNew = id === "new";
  const p = isNew ? { sku: "", name_ar: "", name_en: "", price: "", sale_price: null, stock: null, in_stock: true, category_id: cats[0]?.id, manufacturer: "", oem_number: "", condition: "unverified", authenticity: "unverified", description_ar: "", description_en: "", images: [], is_active: true, is_featured: false } : (await sb.from("products").select("*").eq("id", id).single()).data;
  let images = [...p.images];
  const imgBox = h("div", { class: "image-admin" });
  const drawImgs = () => imgBox.replaceChildren(...images.map((u, i) => h("div", {}, h("img", { src: u, alt: "", width: 90 }), h("button", { type: "button", class: "btn ghost small-btn", onclick: () => { images.splice(i, 1); drawImgs(); } }, t("remove")), i > 0 && h("button", { type: "button", class: "btn ghost small-btn", onclick: () => { images.unshift(images.splice(i, 1)[0]); drawImgs(); } }, t("make_main")))));
  drawImgs();
  const up = h("input", { type: "file", accept: "image/jpeg,image/png,image/webp", multiple: true, onchange: async (e) => {
    for (const f of [...e.target.files].slice(0, 8 - images.length)) {
      if (f.size > 5 * 1024 * 1024) { flash(t("err_413"), "error"); continue; }
      const blob = await toWebp(f); const name = crypto.randomUUID() + ".webp";
      const { error } = await sb.storage.from("product-images").upload(name, blob, { contentType: "image/webp", cacheControl: "31536000" });
      if (error) { flash(errText(error), "error"); continue; }
      images.push(sb.storage.from("product-images").getPublicUrl(name).data.publicUrl);
    }
    e.target.value = ""; drawImgs();
  } });
  const I = (name, type = "text", extra = {}) => h("input", { name, type, value: p[name] ?? "", ...extra });
  const sel = (name, opts) => h("select", { name }, opts.map((o) => h("option", { value: o, selected: p[name] === o }, t(o))));
  const form = h("form", { class: "form panel", onsubmit: async (e) => {
    e.preventDefault(); const f = e.target, n = (v) => (v === "" ? null : Number(v));
    const row = { sku: f.sku.value.trim(), name_ar: f.name_ar.value.trim(), name_en: f.name_en.value.trim(), manufacturer: f.manufacturer.value.trim(), oem_number: f.oem_number.value.trim() || null, category_id: Number(f.category_id.value),
      price: Number(f.price.value), sale_price: n(f.sale_price.value), condition: f.condition.value, authenticity: f.authenticity.value, description_ar: f.description_ar.value, description_en: f.description_en.value, is_active: f.is_active.checked, in_stock: f.in_stock.checked, is_featured: f.is_featured.checked, images, needs_review: false };
    const res = isNew ? await sb.from("products").insert(row).select("id").single() : await sb.from("products").update(row).eq("id", id).select("id").single();
    if (res.error) return flash(res.error.message.includes("duplicate") ? "SKU already exists." : errText(res.error), "error");
    const stockVal = f.stock.value;
    if (stockVal !== "" && Number(stockVal) !== p.stock) { const r = await sb.rpc("set_stock", { p_product: res.data.id, p_qty: Number(stockVal), p_reason: "product form" }); if (r.error) return flash(errText(r.error), "error"); }
    flash(a("saved")); go("#/admin/products");
  } },
    field(a("sku"), I("sku", "text", { required: true, maxLength: 60 })), field(t("name_ar"), I("name_ar", "text", { required: true, maxLength: 300 })), field(t("name_en"), I("name_en", "text", { maxLength: 300 })),
    field(t("manufacturer"), I("manufacturer")), field(t("oem_number"), I("oem_number", "text", { dir: "ltr" })), field(t("category"), h("select", { name: "category_id" }, cats.map((c) => h("option", { value: c.id, selected: c.id === p.category_id }, pick(c, "name"))))),
    field(t("price"), I("price", "number", { required: true, min: 0, step: "0.01" })), field(t("sale_price"), I("sale_price", "number", { min: 0, step: "0.01" })), field(a("set_stock"), I("stock", "number", { min: 0, step: 1 })),
    field(t("condition"), sel("condition", ["unverified", "new", "used", "refurbished"])), field(t("authenticity"), sel("authenticity", ["unverified", "genuine_oem", "aftermarket"])),
    field(t("desc_ar"), h("textarea", { name: "description_ar", rows: 4, maxLength: 4000 }, p.description_ar)), field(t("desc_en"), h("textarea", { name: "description_en", rows: 4, maxLength: 4000 }, p.description_en)),
    h("label", { class: "check" }, h("input", { type: "checkbox", name: "is_active", checked: p.is_active }), " " + t("vis_on")), h("label", { class: "check" }, h("input", { type: "checkbox", name: "in_stock", checked: p.in_stock !== false }), " " + t("avail_in")), h("label", { class: "check" }, h("input", { type: "checkbox", name: "is_featured", checked: p.is_featured }), " " + t("featured")),
    h("fieldset", {}, h("legend", {}, t("images")), imgBox, field(a("img_upload"), up)), h("button", { class: "btn red" }, t("save")),
    !isNew && h("button", { type: "button", class: "btn ghost", onclick: async () => { if (!confirm(t("confirm_delete"))) return; const { error } = await sb.from("products").delete().eq("id", id); if (error) return flash(errText(error), "error"); go("#/admin/products"); } }, t("delete")));
  return shell("products", h("h1", {}, isNew ? a("newp") : p.name_ar), form);
});
async function toWebp(file) {
  const bmp = await createImageBitmap(file); const s = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas"); c.width = Math.round(bmp.width * s); c.height = Math.round(bmp.height * s); c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
  return await new Promise((r) => c.toBlob(r, "image/webp", 0.84));
}

// ---------------------------------------------------------------- stock count
export const count = guard(async (params) => {
  const q = (params.get("q") || "").replace(/[,()%*\\"'`;]/g, ""), only = params.get("only") || "none";
  let query = sb.from("products").select("id,sku,name_ar,stock").order("sku").limit(300);
  if (only === "none") query = query.is("stock", null); if (q) query = query.or(`name_ar.ilike.%${q}%,sku.ilike.%${q}%`);
  const { data } = await query; const inputs = new Map();
  const save = async () => { let n = 0; for (const [id, el] of inputs) { if (el.value === "" || Number(el.value) === el.defaultValue * 1 && el.defaultValue !== "") continue; const { error } = await sb.rpc("set_stock", { p_product: id, p_qty: Number(el.value), p_reason: "count" }); if (error) return flash(errText(error), "error"); n++; } flash(a("saved") + ` (${n})`); route(); };
  return shell("count", h("h1", {}, a("count")), h("form", { class: "filters", onsubmit: (e) => { e.preventDefault(); go("#/admin/count" + qs({ q: e.target.q.value, only: e.target.only.checked ? "none" : "all" })); } }, field(t("search"), h("input", { name: "q", value: q })), h("label", { class: "check" }, h("input", { type: "checkbox", name: "only", checked: only === "none" }), " " + a("unc")), h("button", { class: "btn" }, t("apply"))),
    table([a("sku"), t("name_ar"), a("set_stock")], data.map((p) => { const i = h("input", { type: "number", min: 0, step: 1, value: p.stock ?? "", dir: "ltr" }); inputs.set(p.id, i); return h("tr", {}, h("td", {}, h("bdi", { dir: "ltr" }, p.sku)), h("td", {}, p.name_ar), h("td", {}, i)); })), h("button", { class: "btn red", onclick: save }, a("save_counts")));
});
let route = () => {};
export const setRoute = (fn) => (route = fn);

// ---------------------------------------------------------------- inquiries
export const inquiries = guard(async (params) => {
  const status = params.get("status") || "";
  let q = sb.from("inquiries").select("*").order("created_at", { ascending: false }).limit(200); if (status) q = q.eq("status", status);
  const { data } = await q;
  return shell("inquiries", h("h1", {}, a("inquiries")), h("p", {}, ["", "new", "checking", "quoted", "closed"].map((s) => h("a", { class: "btn ghost small-btn", href: "#/admin/inquiries" + qs({ status: s }) }, s ? t("request_status_" + s) : t("all_categories")), " ")),
    data.length ? data.map((i) => { const notes = h("input", { value: i.admin_notes || "", placeholder: a("notes"), maxLength: 500 }); const st = h("select", {}, ["new", "checking", "quoted", "closed"].map((s) => h("option", { value: s, selected: s === i.status }, t("request_status_" + s))));
      return h("div", { class: "panel" }, h("p", {}, h("strong", {}, i.number), " · ", i.kind, " · ", date(i.created_at)), h("p", {}, i.full_name, " · ", h("bdi", { dir: "ltr" }, i.phone), i.email && " · " + i.email), i.car && h("p", {}, i.car), h("p", {}, i.message),
        h("div", { class: "inline" }, st, notes, h("button", { class: "btn small-btn", onclick: async () => { const { error } = await sb.from("inquiries").update({ status: st.value, admin_notes: notes.value || null }).eq("id", i.id); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); } }, t("save")))); }) : h("p", { class: "empty" }, a("none")));
});

// ---------------------------------------------------------------- import from the supplier's Excel sheet
const RULES = [[["فلتر"], "filters"], [["زيت فتيس 6", "زيت فتيس اربع", "زيت فتيس اتوماتيك", "زيت موتور"], "maintenance"], [["حساس"], "sensors"], [["تكيف", "تكييف", "سربنتين", "اكسبنشن"], "ac"], [["فرامل", " تيل ", "طنبور", "ماستر عجل"], "brakes"], [["دبرياج"], "transmission"], [["كوبلن"], "transmission", 1], [["دركسيون", "دريكسيون", "باور"], "steering"], [["ردياتير", "رياداتير", "ثرموستات", "مياه", "مياة"], "cooling"], [["خرطوم", "ماسورة سخن"], "cooling", 1], [["مساعد شنطه", "كالون", "اكرة", "برابريز"], "body"], [["استبليزر", "ميزان", "مقص", "مساعد", "شداد خلفي", "بليه عجل", "اكس عجل"], "suspension"], [["بطاح"], "suspension", 1], [["دينامو", "سير مجموعه"], "engine", 1], [["قاعدة محرك", "قاعده محرك", "قاعدة موتور"], "engine"], [["قاعدة فتيس"], "transmission"], [["فتيس"], "transmission", 1], [["قاعدة"], "engine", 1], [["موبينه", "اسبراتير"], "electrical"], [["صباع حراره", "عوامة", "ماكينة استوب", "سلونيد"], "electrical", 1], [["طلمبة بنزين"], "engine", 1], [["جوان", "اويل سيل", "كاتينة", "كتينه", "تاكيهات", "طلمبه زيت", "وش تقسيمه"], "engine"], [["بلف"], "engine", 1]];
const foldAr = (s) => String(s || "").toLowerCase().replace(/[ً-ٰٟـ]/g, "").replace(/[أإآٱ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه").replace(/ؤ/g, "و").replace(/ئ/g, "ي").replace(/[٠-٩]/g, (d) => d.charCodeAt(0) - 1632).replace(/\s+/g, " ").trim();
const suggest = (name) => { const n = " " + foldAr(name) + " "; for (const [ps, slug, review] of RULES) if (ps.some((p) => n.includes((p.startsWith(" ") ? " " : "") + foldAr(p) + (p.endsWith(" ") ? " " : "")))) return [slug, !!review]; return ["uncategorized", true]; };
const collapse = (v) => String(v ?? "").split(/\s+/).filter(Boolean).join(" ");
function loadSheetJS() { return window.XLSX ? Promise.resolve() : new Promise((res, rej) => { const s = document.createElement("script"); s.src = "https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js"; s.onload = res; s.onerror = rej; document.head.append(s); }); }

export const importPage = guard(async () => {
  const out = h("div", {}); let rows = [];
  const file = h("input", { type: "file", accept: ".xlsx,.xls", onchange: async (e) => {
    const f = e.target.files[0]; if (!f) return; if (f.size > 5 * 1024 * 1024) return flash(t("err_413"), "error");
    out.replaceChildren(h("p", {}, t("loading")));
    try {
      await loadSheetJS(); const wb = window.XLSX.read(await f.arrayBuffer(), { type: "array" });
      const ws = wb.Sheets["ورقة1"] || wb.Sheets[wb.SheetNames[0]]; const raw = window.XLSX.utils.sheet_to_json(ws, { header: 1, raw: true, defval: "" });
      const head = raw[0].slice(0, 4).map(collapse);
      if (!(head[0] === "" || head[0] === "الكود") || head[1] !== "النوعية" || head[2] !== "الصنف" || head[3] !== "سعر البيع") return out.replaceChildren(h("p", { class: "flash error" }, t("imp_bad_headers") + ": " + head.join(" | ")));
      const tsv = await (await fetch("data/translations_en.tsv")).text(); const known = new Map();
      tsv.split("\n").forEach((l) => { if (l && !l.startsWith("#")) { const [code, en, rev, ar] = l.split("\t"); if (ar) known.set(code + "|" + collapse(ar), [en, rev === "1"]); } });
      const { data: have } = await sb.from("products").select("sku").limit(5000); const haveSet = new Set((have || []).map((x) => x.sku)); const seen = new Set();
      rows = []; const problems = [];
      raw.slice(1).forEach((r, i) => {
        if (r.slice(0, 4).every((c) => c === "")) return; const code = String(typeof r[0] === "number" ? Math.trunc(r[0]) : r[0]).trim(), man = collapse(r[1]), name = collapse(r[2]), price = Number(String(r[3]).replace(/,/g, ""));
        const key = code + "|" + man.toUpperCase();
        if (!code || !name || !(price > 0) || !isFinite(price)) return problems.push(`Row ${i + 2}: ${code || "?"} invalid`);
        if (seen.has(key)) return problems.push(`Row ${i + 2}: ${code} duplicate (skipped)`); seen.add(key);
        const [en, rev] = known.get(code + "|" + name) || ["", true]; const [category, crev] = suggest(name);
        rows.push({ sku: code, manufacturer: man, name_ar: name, name_en: en, price: Math.round(price * 100) / 100, category, needs_review: rev || crev, exists: haveSet.has(code) });
      });
      const nNew = rows.filter((r) => !r.exists).length;
      out.replaceChildren(h("div", { class: "panel" }, h("p", {}, `${rows.length} ${t("rows_total")}: ${nNew} ${t("created")}, ${rows.length - nNew} ${t("updated")}`), problems.length > 0 && h("p", { class: "note warn" }, problems.join(" · ")), h("p", { class: "muted small" }, a("price_orig") + ": " + t("preview_note")),
        h("button", { class: "btn red", onclick: async (ev) => { ev.target.disabled = true; let c = 0, u = 0; for (let i = 0; i < rows.length; i += 200) { const chunk = rows.slice(i, i + 200).map(({ exists, ...r }) => r); const { data, error } = await sb.rpc("import_products", { rows: chunk }); if (error) { flash(errText(error), "error"); ev.target.disabled = false; return; } c += data.created; u += data.updated; } flash(`${t("imp_committed")}: ${c} ${t("created")}, ${u} ${t("updated")}`); out.replaceChildren(h("a", { class: "btn red", href: "#/admin/count" }, a("count"))); } }, a("commit"))));
    } catch (err) { console.error(err); out.replaceChildren(h("p", { class: "flash error" }, t("imp_bad_file"))); }
  } });
  return shell("imp", h("h1", {}, a("imp")), h("p", { class: "muted" }, t("inventory_import_help")), field(a("pick_file"), file), out);
});

// ---------------------------------------------------------------- content pages
export const pagesAdmin = guard(async () => {
  const { data } = await sb.from("pages").select("*").order("id");
  return shell("content", h("h1", {}, a("content")), data.map((p) => { const f = (n, rows) => h(rows ? "textarea" : "input", { name: n, rows, maxLength: 20000, dir: n.endsWith("_en") ? "ltr" : false, value: rows ? false : p[n] }, rows ? p[n] : ""); const els = { title_ar: f("title_ar"), title_en: f("title_en"), body_ar: f("body_ar", 8), body_en: f("body_en", 8) };
    return h("form", { class: "form panel", onsubmit: async (e) => { e.preventDefault(); const { error } = await sb.from("pages").update(Object.fromEntries(Object.entries(els).map(([k, v]) => [k, v.value]))).eq("id", p.id); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); } },
      h("h2", {}, p.slug), field(t("name_ar"), els.title_ar), field(t("name_en"), els.title_en), field(t("desc_ar"), els.body_ar), field(t("desc_en"), els.body_en), h("button", { class: "btn small-btn" }, t("save"))); }));
});

// ---------------------------------------------------------------- settings (owner only)
export const lowLimit = () => Math.max(1, parseInt(settings.low_stock_threshold, 10) || 2);
export const settingsPage = guard(async () => {
  if (me.role !== "owner") return shell("settings", h("p", { class: "flash error" }, a("staff_only")));
  const keys = ["store_name_ar", "store_name_en", "announcement_ar", "announcement_en", "whatsapp_number", "phone", "email", "address_ar", "address_en", "hero_title_ar", "hero_title_en", "hero_text_ar", "hero_text_en", "default_shipping_fee", "max_order_qty", "low_stock_threshold"];
  const { data: s } = await sb.from("settings").select("*"); const cur = Object.fromEntries(s.map((r) => [r.key, r.value]));
  const inputs = Object.fromEntries(keys.map((k) => [k, h("input", { value: cur[k] ?? "", maxLength: 500 })]));
  const form = h("form", { class: "form panel", onsubmit: async (e) => { e.preventDefault(); const { error } = await sb.from("settings").upsert(keys.map((k) => ({ key: k, value: inputs[k].value }))); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); } },
    keys.map((k) => field(t("set_" + k) === "set_" + k ? k : t("set_" + k), inputs[k])), h("button", { class: "btn red" }, t("save")));
  const pubOn = cur.prices_published === "1";
  const pub = h("div", { class: "panel" }, h("p", {}, h("strong", {}, pubOn ? a("published") : a("hidden"))), h("p", { class: "muted" }, a("publish_warn")), h("button", { class: "btn " + (pubOn ? "ghost" : "red"), onclick: async () => { if (!pubOn && !confirm(a("publish_warn"))) return; const { error } = await sb.from("settings").upsert({ key: "prices_published", value: pubOn ? "" : "1" }); if (error) return flash(errText(error), "error"); location.reload(); } }, pubOn ? a("hide_prices") : a("publish")));
  const { data: govs } = await sb.from("governorates").select("*").order("name_en");
  const fees = govs.map((g) => ({ g, i: h("input", { type: "number", min: 0, step: "0.01", value: g.shipping_fee ?? "", dir: "ltr" }) }));
  const feeBox = h("div", { class: "panel" }, h("h2", {}, a("shipping_fees")), table([t("governorate"), t("shipping_fee")], fees.map(({ g, i }) => h("tr", {}, h("td", {}, pick(g, "name")), h("td", {}, i)))),
    h("button", { class: "btn", onclick: async () => { for (const { g, i } of fees) { const v = i.value === "" ? null : Number(i.value); if (v !== g.shipping_fee) { const { error } = await sb.from("governorates").update({ shipping_fee: v }).eq("id", g.id); if (error) return flash(errText(error), "error"); } } flash(a("saved")); } }, t("save")));
  const { data: cats } = await sb.from("categories").select("*").order("sort");
  const catBox = h("div", { class: "panel" }, h("h2", {}, a("cats")), cats.map((c) => { const ar = h("input", { value: c.name_ar }), en = h("input", { value: c.name_en }); return h("div", { class: "inline" }, ar, en, h("button", { class: "btn ghost small-btn", onclick: async () => { const { error } = await sb.from("categories").update({ name_ar: ar.value, name_en: en.value }).eq("id", c.id); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); } }, t("save"))); }));
  return shell("settings", h("h1", {}, a("settings")), pub, form, feeBox, catBox);
});
