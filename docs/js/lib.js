import { SUPABASE_URL, SUPABASE_ANON_KEY } from "./config.js";
import { createClient } from "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm";

export const configured = !SUPABASE_URL.includes("YOUR-PROJECT") && !SUPABASE_ANON_KEY.includes("YOUR-PUBLIC");
export const sb = configured ? createClient(SUPABASE_URL, SUPABASE_ANON_KEY, { auth: { persistSession: true, autoRefreshToken: true } }) : null;

// ---------------------------------------------------------------- DOM helper (never uses innerHTML: no XSS from data)
export function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === false || v == null) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "dir" || k === "lang") el.setAttribute(k, v);
    else if (k in el && k !== "list") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  const add = (k) => { if (Array.isArray(k)) k.forEach(add); else if (k != null && k !== false) el.append(k.nodeType ? k : document.createTextNode(String(k))); };
  kids.forEach(add);
  return el;
}

// ---------------------------------------------------------------- language and strings
let STR = {};
export let lang = localStorage.getItem("lang") === "en" ? "en" : "ar";
const EXTRA = {
  err_generic: { ar: "حصل خطأ، حاول تاني.", en: "Something went wrong. Please try again." },
  loading: { ar: "جاري التحميل…", en: "Loading…" },
  need_config: { ar: "الموقع لسه متوصلش بقاعدة البيانات.", en: "The site is not connected to its database yet." },
  rate_limited: { ar: "محاولات كتير، استنى شوية وحاول تاني.", en: "Too many attempts. Please wait a while and try again." },
  out_of_stock_err: { ar: "قطعة من السلة خلصت أو الكمية مش متاحة. راجع السلة.", en: "An item in your cart is out of stock or the quantity is not available. Please review your cart." },
  prices_not_published: { ar: "الأسعار لسه مش معلنة. تواصل معانا.", en: "Prices are not published yet. Please contact us." },
  bad_phone: { ar: "رقم الموبايل لازم يبقى رقم مصري صحيح (مثال 01012345678).", en: "Enter a valid Egyptian mobile number (e.g. 01012345678)." },
  order_total: { ar: "إجمالي الطلب", en: "Order total" },
  save_order_number: { ar: "احتفظ برقم الطلب ورقم موبايلك لتتبع الطلب.", en: "Keep your order number and phone number to track your order." },
  show_more: { ar: "عرض المزيد", en: "Show more" },
  guest_checkout: { ar: "مش محتاج حساب: اكتب بياناتك واطلب.", en: "No account needed: enter your details and order." },
  sign_in_admin: { ar: "دخول الإدارة", en: "Admin sign in" },
  currency_egp: { ar: "ج.م", en: "EGP" },
  sections_title: { ar: "اختار القسم", en: "Choose a section" },
  sec_genuine: { ar: "قطع أصلية موبيس (Mobis)", en: "Genuine Mobis parts" },
  sec_genuine_t: { ar: "قطع أصلية من الشركة المصنّعة، بالجملة.", en: "Original parts from the vehicle maker, wholesale." },
  sec_korean: { ar: "قطع كورية", en: "Korean parts" },
  sec_korean_t: { ar: "قطع كورية تجارية من مصنّعين معتمدين، بالجملة.", en: "Korean aftermarket parts from trusted makers, wholesale." },
  open_section: { ar: "افتح القسم", en: "Open section" },
  all_sections: { ar: "كل الأقسام", en: "All sections" },
  back: { ar: "رجوع", en: "Back" },
  search_name_or_number: { ar: "ابحث باسم القطعة أو العربية (مثال: النترا) أو رقم القطعة", en: "Search by product name or part number" },
  ship_eyebrow: { ar: "التوصيل", en: "Delivery" },
  ship_title: { ar: "نوصّل لأي محافظة في مصر", en: "We deliver to any governorate in Egypt" },
  hero_l1: { ar: "متخصصين في قطع غيار السيارات الكورية الأصلي (هيونداي وكيا)", en: "Specialists in genuine Korean auto parts (Hyundai and Kia)" },
  hero_l2: { ar: "بيع جملة – توصيل لجميع المحافظات.", en: "Wholesale sales, delivery to all governorates." },
  line_total: { ar: "إجمالي المنتج", en: "Line total" },
  grand_total: { ar: "الإجمالي الكلي", en: "Grand total" },
  col_image: { ar: "الصورة", en: "Image" },
  col_product: { ar: "المنتج", en: "Product" },
  col_vendor: { ar: "الشركة", en: "Vendor" },
  no_stock_listing: { ar: "المتاح حاليًا بس هو اللي بيظهر.", en: "Only parts currently in stock are shown." },
  cod_only: { ar: "الدفع عند الاستلام", en: "Cash on delivery" },
  bank_transfer: { ar: "تحويل بنكي", en: "Bank transfer" },
  low_left: { ar: "كمية محدودة", en: "Limited quantity" },
  seo_note: { ar: "", en: "" },
  inq_part_title: { ar: "اسأل عن قطعة", en: "Ask about a part" },
  contact_title: { ar: "اتصل بينا", en: "Contact us" },
  thanks: { ar: "شكرًا! هنرد عليك قريبًا.", en: "Thank you! We will reply soon." },
  partially_paid: { ar: "مدفوع جزئيًا", en: "Partially paid" },
  ready_for_delivery: { ar: "جاهز للتسليم", en: "Ready for delivery" },
  delivery_fee: { ar: "مصاريف التوصيل", en: "Delivery fee" },
  qty_unavailable: { ar: "الكمية المطلوبة مش متاحة حاليًا.", en: "The requested quantity is not available right now." },
  continue_shopping: { ar: "كمّل تسوق", en: "Continue shopping" },
  clear_cart: { ar: "فضّي السلة", en: "Clear cart" },
  total_qty: { ar: "إجمالي القطع", en: "Total items" },
  fix_cart: { ar: "عدّل الكميات المتاحة في السلة عشان تكمّل الطلب.", en: "Adjust the unavailable quantities to continue." },
  whatsapp_if_different: { ar: "رقم واتساب (لو مختلف)", en: "WhatsApp number (if different)" },
  contact_method: { ar: "طريقة التواصل المفضلة", en: "Preferred contact method" },
  contact_phone: { ar: "مكالمة", en: "Phone call" },
  contact_whatsapp: { ar: "واتساب", en: "WhatsApp" },
  contact_either: { ar: "أي وسيلة", en: "Either" },
  amount_paid: { ar: "المدفوع", en: "Paid" },
  balance: { ar: "المتبقي", en: "Balance" },
  bad_name: { ar: "اكتب اسمك بالكامل.", en: "Please enter your full name." },
  err_insufficient: { ar: "المخزون مش كفاية لتأكيد الطلب. كود:", en: "Not enough stock to confirm this order. SKU:" },
  err_closed: { ar: "الطلب ملغي أو مرتجع ومينفعش يتعدل.", en: "This order is cancelled or returned and cannot be changed." },
  err_paid: { ar: "الطلب مدفوع بالكامل.", en: "This order is already fully paid." },
  err_amount: { ar: "المبلغ غير صحيح.", en: "Invalid amount." },
  err_reason: { ar: "اكتب سبب التصحيح.", en: "A reason is required." },
  err_reversed: { ar: "الدفعة دي اتعكست قبل كده.", en: "This payment has already been reversed." },
  err_phone_used: { ar: "الرقم ده مسجل لعميل تاني.", en: "This phone number belongs to another customer." },
  err_nochange: { ar: "الطلب في نفس الحالة دي بالفعل.", en: "The order is already in this status." },
  err_final: { ar: "الطلب الملغي أو المرتجع حالته نهائية. اعمل طلب جديد.", en: "Cancelled or returned orders are final. Create a new order." },
  ref_number: { ar: "رقم الطلب", en: "Reference" },
};
export async function loadStrings() { STR = await (await fetch("js/strings.json")).json(); }
export const t = (k) => (EXTRA[k] || STR[k] || {})[lang] ?? k;
export function setLang(l) { localStorage.setItem("lang", l); location.reload(); }
export function applyLang() { document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr"; }
export const pick = (o, base) => (lang === "ar" ? o[base + "_ar"] : o[base + "_en"]) || o[base + "_ar"] || o[base + "_en"] || "";
export const pname = (p) => (lang === "ar" ? p.name_ar : p.name_en || p.name_ar);

// ---------------------------------------------------------------- settings and formatting
export const settings = {};
export async function loadSettings() {
  const { data } = await sb.from("settings").select("key,value");
  (data || []).forEach((r) => (settings[r.key] = r.value));
}
export const setting = (k) => settings[k + "_" + lang] || settings[k + "_ar"] || settings[k] || "";
export const pricesPublished = () => settings.prices_published === "1";
export const money = (n) => `${Number(n).toLocaleString("en-US", { maximumFractionDigits: 2 })} ${t("currency_egp")}`;
export function ymd(s, withTime) {
  if (!s || isNaN(new Date(s))) return "";
  const o = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "Africa/Cairo", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(new Date(s)).map((x) => [x.type, x.value]));
  return "\u2066" + `${o.year}/${o.month}/${o.day}` + (withTime ? ` ${o.hour}:${o.minute}` : "") + "\u2069";
}
export const date = (s) => ymd(s, true);
export const normOEM = (v) => String(v || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
export function waLink(text) {
  const n = String(settings.whatsapp_number || "").replace(/\D/g, "");
  return n ? `https://wa.me/${n}${text ? "?text=" + encodeURIComponent(text) : ""}` : "";
}

// ---------------------------------------------------------------- errors, toasts
export function errText(e) {
  console.warn("request failed:", e?.message || e);
  const m = String(e?.message || e || "");
  if (m.includes("rate_limited")) return t("rate_limited");
  if (m.includes("out_of_stock")) return t("out_of_stock_err");
  if (m.includes("prices_not_published")) return t("prices_not_published");
  if (m.includes("bad_phone") || m.includes("phone_check") || m.includes("orders_phone")) return t("bad_phone");
  const ins = m.match(/insufficient_stock:(\S+)/); if (ins) return t("err_insufficient") + " " + ins[1];
  if (m.includes("order_already_released")) return t("err_final");
  if (m.includes("order_closed")) return t("err_closed");
  if (m.includes("already_paid")) return t("err_paid");
  if (m.includes("nothing_due")) return t("err_paid");
  if (m.includes("bad_amount") || m.includes("bad_method") || m.includes("bad_date")) return t("err_amount");
  if (m.includes("reason_required")) return t("err_reason");
  if (m.includes("already_reversed")) return t("err_reversed");
  if (m.includes("phone_in_use")) return t("err_phone_used");
  if (m.includes("no_change")) return t("err_nochange");
  if (m.includes("bad_name")) return t("bad_name");
  if (m.includes("bad_quantity")) return t("qty_limited");
  if (m.includes("forbidden") || m.includes("permission denied") || m.includes("row-level")) return t("err_403");
  return t("err_generic");
}
export function flash(msg, kind = "ok") {
  const box = document.getElementById("flashes") || document.body.appendChild(h("div", { id: "flashes", class: "wrap flashes", role: "status" }));
  const p = h("p", { class: "flash " + kind }, msg);
  box.append(p);
  setTimeout(() => p.remove(), 6000);
  box.scrollIntoView?.({ block: "nearest" });
}

// ---------------------------------------------------------------- cart (guest, stored in this browser only)
export const cart = {
  get() { try { return JSON.parse(localStorage.getItem("cart") || "[]").filter((i) => i && Number.isInteger(i.id) && i.qty > 0); } catch { return []; } },
  set(items) { localStorage.setItem("cart", JSON.stringify(items)); window.dispatchEvent(new Event("cartchange")); },
  add(id, qty = 1) {
    const items = this.get(), i = items.find((x) => x.id === id);
    if (i) i.qty = Math.min(i.qty + qty, 99); else items.push({ id, qty });
    this.set(items);
  },
  setQty(id, qty) { this.set(this.get().map((i) => (i.id === id ? { ...i, qty } : i)).filter((i) => i.qty > 0)); },
  remove(id) { this.set(this.get().filter((i) => i.id !== id)); },
  clear() { this.set([]); },
  count() { return this.get().reduce((n, i) => n + i.qty, 0); },
};

// minimal safe markdown for admin-written info pages: "## heading", paragraphs, "- list"
export function renderBody(text) {
  const out = [];
  let list = null;
  for (const raw of String(text || "").split("\n")) {
    const line = raw.trim();
    if (line.startsWith("- ")) { if (!list) out.push((list = h("ul"))); list.append(h("li", {}, line.slice(2))); continue; }
    list = null;
    if (line.startsWith("## ")) out.push(h("h2", {}, line.slice(3)));
    else if (line.startsWith("# ")) out.push(h("h2", {}, line.slice(2)));
    else if (line) out.push(h("p", {}, line));
  }
  return out;
}
