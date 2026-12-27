// Business screens for staff: dashboard, orders, payments, customers, reports, invoices, audit log.
// Security note: every query and function below is enforced by Postgres (RLS + staff checks). Hiding a button here is only convenience.
import { sb, h, t, lang, pick, pname, settings, errText, flash, ymd } from "./lib.js";
import { shell, guard, table, field, go, qs, a, STATUSES, isOwner, lowLimit } from "./admin.js";

let route = () => {};
export const setRoute = (fn) => (route = fn);

const Z = {
  ar: { st_no: "رقم الفاتورة", st_value: "قيمة الفاتورة", changed_meanwhile: "الطلب اتغيّر وإنت فاتح الصفحة. راجعه وبعدين أكّد.", ev_placed: "العميل بعت الطلب", ev_edited: "إنت عدّلت الطلب", ev_cust_edit: "العميل عدّل الطلب", ev_cust_cancel: "العميل لغى الطلب", accept: "اقبل الطلب وابلغ العميل", accept_note: "القبول بيفتح الواتساب برسالة جاهزة للعميل، وإنت بتدوس إرسال. وحالة الطلب بتتغير عنده في الموقع لوحدها.", wa_accept: "ابعت للعميل إن الطلب اتقبل", wa_edit: "ابعت للعميل التعديلات", wa_cancel: "ابلغ العميل بالإلغاء", wa_open: "كلم العميل واتساب", acct_pay: "تسجيل دفعة على الحساب", acct_note: "الدفعة بتتخصم من إجمالي حساب العميل وبتتوزع على أقدم الفواتير الأول.", statement: "كشف الحساب", st_order: "فاتورة", st_payment: "دفعة", st_debit: "عليه", st_credit: "له", st_balance: "الرصيد", acct_due: "المتبقي على العميل", acct_applied: "اتخصم من الحساب:", nothing_due: "مفيش مبلغ مستحق على العميل ده.", sales: "إجمالي المبيعات", collected: "المدفوعات المحصّلة", outstanding: "أرصدة العملاء المتبقية", unpaid_v: "قيمة الطلبات غير المدفوعة", partial_v: "قيمة الطلبات المدفوعة جزئيًا", partial_rem: "المتبقي على المدفوعة جزئيًا",
    fin: "الملخص المالي", ord: "الطلبات", inv: "المخزون", cus: "العملاء", total_orders: "إجمالي الطلبات", active_p: "المنتجات النشطة", low: "كمية قليلة (١–٢)", out: "نفدت (٠)", notcounted: "الكمية لم تُجرد",
    best: "الأكثر مبيعًا", tot_c: "إجمالي العملاء", new_c: "عملاء جدد", ret_c: "عملاء عائدون", bal_c: "عملاء عليهم رصيد", today: "اليوم", week: "الأسبوع", month: "الشهر", year: "السنة", custom: "فترة مخصصة", from: "من", to: "إلى", show: "عرض",
    qty: "الكمية", revenue: "الإيراد", search: "بحث", order_no: "رقم الطلب", customer: "العميل", all: "الكل", pay_status: "حالة الدفع", ord_status: "حالة الطلب", export: "تصدير CSV", none: "لا توجد بيانات",
    paid: "المدفوع", balance: "المتبقي", total: "الإجمالي", sub: "المجموع الفرعي", fee: "مصاريف التوصيل", disc: "الخصم", items: "الأصناف", unit: "سعر الوحدة", line: "الإجمالي", contact: "بيانات العميل",
    status_hist: "سجل الحالات", pay_hist: "سجل المدفوعات", record: "تسجيل دفعة", amount: "المبلغ المستلم", pay_date: "تاريخ الدفع", method: "طريقة الدفع", ref: "رقم العملية / المرجع (اختياري)", pnotes: "ملاحظات (اختياري)",
    cash: "نقدي", bank_transfer: "تحويل بنكي", mobile_wallet: "محفظة موبايل", other: "أخرى", payment: "دفعة", reversal: "عكس دفعة", reverse: "عكس", reverse_why: "سبب عكس الدفعة (إلزامي):", cancel: "إلغاء", save: "حفظ",
    edit_order: "تعديل الطلب", edit_note: "تقدر تعدّل بيانات العميل والأصناف والكميات والأسعار. لو الطلب اتأكد، المخزون بيتعدّل مع الكميات. المدفوعات المسجّلة ما بتتغيرش والمتبقي بيتحسب تاني.", add_item: "إضافة صنف", find_item: "ابحث باسم المنتج أو الكود", rm: "مسح", save_edit: "احفظ التعديلات", cust_data: "بيانات العميل", items_edit: "الأصناف", not_found_p: "مفيش منتج بالاسم ده", no_items: "الطلب لازم يكون فيه صنف واحد على الأقل", invoice: "طباعة الفاتورة", over_title: "المبلغ أكبر من المتبقي", over_body: "الزيادة:", over_cap: "سجّل المتبقي فقط (هتتعامل مع الزيادة بره النظام)",
    over_credit: "سجّل المتبقي وسجّل الزيادة كرصيد للعميل", confirm_stock: "تأكيد الطلب هيخصم الكمية من المخزون.", confirm_cancel: "تأكيد: ", id: "الكود", cust_profile: "ملف العميل", name: "الاسم", phone: "الموبايل", wa: "واتساب", addr: "العنوان",
    registered: "تاريخ التسجيل", orders_n: "عدد الطلبات", t_sales: "إجمالي الطلبات", t_paid: "إجمالي المدفوع", t_out: "إجمالي المتبقي", credit: "رصيد دائن للعميل", cnotes: "ملاحظات الإدارة", order_hist: "سجل الطلبات",
    sales_by_date: "المبيعات حسب التاريخ", payments_by_date: "المدفوعات حسب التاريخ", orders_by_status: "الطلبات حسب الحالة", best_sellers: "الأكثر مبيعًا", outstanding_by_customer: "المتبقي حسب العميل",
    date: "التاريخ", orders: "الطلبات", payments: "الدفعات", exports: "تصدير بيانات", pick_order: "اختر الطلب", no_open: "لا توجد طلبات عليها رصيد.", action: "العملية", when: "الوقت", who: "المستخدم", entity: "العنصر", details: "التفاصيل",
    cancel_warn: "تحذير: الطلب الملغي أو المرتجع حالته نهائية.", paid_note: "تم تسجيل الدفعة.", orig: "الدفعة الأصلية" },
  en: { st_no: "Invoice no.", st_value: "Invoice value", changed_meanwhile: "The order changed while this page was open. Check it, then confirm.", ev_placed: "Sent by the customer", ev_edited: "Edited by the shop", ev_cust_edit: "Edited by the customer", ev_cust_cancel: "Cancelled by the customer", accept: "Accept order and tell the customer", accept_note: "Accepting opens WhatsApp with a ready message for the customer; you press send. The status also changes on the customer's page by itself.", wa_accept: "Tell the customer it is accepted", wa_edit: "Send the changes to the customer", wa_cancel: "Tell the customer it is cancelled", wa_open: "WhatsApp the customer", acct_pay: "Record payment on account", acct_note: "The payment comes off the customer's total tab and is applied to the oldest invoices first.", statement: "Account statement", st_order: "Invoice", st_payment: "Payment", st_debit: "Debit", st_credit: "Credit", st_balance: "Balance", acct_due: "Customer owes", acct_applied: "Taken off the account:", nothing_due: "This customer owes nothing.", sales: "Total sales", collected: "Payments collected", outstanding: "Outstanding customer balances", unpaid_v: "Unpaid order value", partial_v: "Partially paid order value", partial_rem: "Remaining on partially paid",
    fin: "Financial overview", ord: "Orders", inv: "Inventory", cus: "Customers", total_orders: "Total orders", active_p: "Active products", low: "Low stock (1–2)", out: "Out of stock (0)", notcounted: "Stock not counted yet",
    best: "Best-selling products", tot_c: "Total customers", new_c: "New customers", ret_c: "Returning customers", bal_c: "Customers with a balance", today: "Today", week: "This week", month: "This month", year: "This year", custom: "Custom range", from: "From", to: "To", show: "Show",
    qty: "Qty", revenue: "Revenue", search: "Search", order_no: "Order number", customer: "Customer", all: "All", pay_status: "Payment status", ord_status: "Order status", export: "Export CSV", none: "No data",
    paid: "Paid", balance: "Balance", total: "Total", sub: "Subtotal", fee: "Delivery fee", disc: "Discount", items: "Items", unit: "Unit price", line: "Subtotal", contact: "Customer",
    status_hist: "Status history", pay_hist: "Payment history", record: "Record payment", amount: "Amount received", pay_date: "Payment date", method: "Payment method", ref: "Transaction / reference no. (optional)", pnotes: "Notes (optional)",
    cash: "Cash", bank_transfer: "Bank transfer", mobile_wallet: "Mobile wallet", other: "Other", payment: "Payment", reversal: "Reversal", reverse: "Reverse", reverse_why: "Reason for reversing this payment (required):", cancel: "Cancel", save: "Save",
    edit_order: "Edit order", edit_note: "You can change customer details, items, quantities and prices. If the order already took stock, stock follows the quantities. Recorded payments never change; the balance is recalculated.", add_item: "Add item", find_item: "Search by product name or code", rm: "Remove", save_edit: "Save changes", cust_data: "Customer details", items_edit: "Items", not_found_p: "No product with that name", no_items: "An order needs at least one item", invoice: "Print invoice", over_title: "Amount is more than the remaining balance", over_body: "Excess:", over_cap: "Record the remaining balance only (handle the excess outside the system)",
    over_credit: "Record the balance and keep the excess as customer credit", confirm_stock: "Confirming this order deducts the quantities from stock.", confirm_cancel: "Confirm: ", id: "ID", cust_profile: "Customer profile", name: "Name", phone: "Phone", wa: "WhatsApp", addr: "Address",
    registered: "Registered", orders_n: "Orders", t_sales: "Total orders value", t_paid: "Total paid", t_out: "Total outstanding", credit: "Customer credit", cnotes: "Admin notes", order_hist: "Order history",
    sales_by_date: "Sales by date", payments_by_date: "Payments by date", orders_by_status: "Orders by status", best_sellers: "Best-selling products", outstanding_by_customer: "Outstanding by customer",
    date: "Date", orders: "Orders", payments: "Payments", exports: "Export data", pick_order: "Choose order", no_open: "No orders with a balance.", action: "Action", when: "When", who: "User", entity: "Item", details: "Details",
    cancel_warn: "Warning: a cancelled or returned order is final.", paid_note: "Payment recorded.", orig: "Original payment" },
};
const z = (k) => Z[lang][k] ?? k;
const num = (n) => Number(n || 0);
const EGP = (n) => `${num(n).toLocaleString("en-US", { maximumFractionDigits: 2 })} ${t("currency_egp")}`;
const when = (s) => ymd(s, true);
const day = (s) => "\u2066" + String(s).slice(0, 10).replace(/-/g, "/") + "\u2069";
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const bdi = (v) => h("bdi", { dir: "ltr" }, v);
const statusTag = (s) => h("span", { class: "tag st-" + s }, t(s));
const payTag = (s) => h("span", { class: "tag pay-" + s }, t(s));
const uid = () => crypto.randomUUID?.() || String(Date.now()) + Math.random().toString(36).slice(2);

// ---------------------------------------------------------------- date ranges
function range(params) {
  const now = new Date(), p = params.get("range") || "month";
  let from = new Date(now.getFullYear(), now.getMonth(), 1), to = now;
  if (p === "today") from = now;
  else if (p === "week") { from = new Date(now); from.setDate(now.getDate() - ((now.getDay() + 1) % 7)); }   // week starts Saturday (Egypt)
  else if (p === "year") from = new Date(now.getFullYear(), 0, 1);
  else if (p === "custom") { const f = params.get("from"), e = params.get("to"); if (f) from = new Date(f + "T00:00:00"); if (e) to = new Date(e + "T00:00:00"); }
  return { key: p, from: iso(from), to: iso(to) };
}
function rangeBar(base, r, extra = {}) {
  const link = (k, label) => h("a", { class: "btn small-btn " + (r.key === k ? "red" : "ghost"), href: base + qs({ ...extra, range: k }) }, label);
  return h("div", { class: "rangebar" }, h("p", {}, link("today", z("today")), " ", link("week", z("week")), " ", link("month", z("month")), " ", link("year", z("year"))),
    h("form", { class: "inline", onsubmit: (e) => { e.preventDefault(); go(base + qs({ ...extra, range: "custom", from: e.target.from.value, to: e.target.to.value })); } },
      h("label", { class: "field" }, h("span", {}, z("from")), h("input", { type: "date", name: "from", value: r.from, required: true })),
      h("label", { class: "field" }, h("span", {}, z("to")), h("input", { type: "date", name: "to", value: r.to, required: true })),
      h("button", { class: "btn small-btn" + (r.key === "custom" ? " red" : "") }, z("custom"))));
}

// ---------------------------------------------------------------- CSV (Excel-compatible: UTF-8 with BOM; cells that start with = + - @ are neutralised)
function csvCell(v) {
  let s = v == null ? "" : String(v);
  if (/^[=+\-@\t\r]/.test(s) && !/^-?\d+(\.\d+)?$/.test(s)) s = "'" + s;
  return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}
export function downloadCsv(name, cols, rows) {
  const text = "﻿" + [cols.map((c) => csvCell(c[0])).join(","), ...rows.map((r) => cols.map((c) => csvCell(typeof c[1] === "function" ? c[1](r) : r[c[1]])).join(","))].join("\r\n");
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv;charset=utf-8" }));
  const link = h("a", { href: url, download: name + "-" + iso(new Date()) + ".csv" }); document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
}
const exportBtn = (label, fn) => h("button", { class: "btn ghost small-btn", type: "button", onclick: async () => { try { await fn(); } catch (e) { flash(errText(e), "error"); } } }, label);

// ---------------------------------------------------------------- dashboard
export const dashboard = guard(async (params) => {
  const r = range(params);
  const [{ data: d, error }, inq, low] = await Promise.all([sb.rpc("dashboard_stats", { p_from: r.from, p_to: r.to }), sb.from("inquiries").select("id", { count: "exact", head: true }).eq("status", "new"), sb.from("products").select("id", { count: "exact", head: true }).eq("is_active", true).gte("stock", 1).lte("stock", lowLimit())]);
  if (error) throw error;
  const box = (n, label, href, money) => h("div", {}, h("strong", {}, money ? EGP(n) : num(n).toLocaleString("en-US")), h("small", {}, href ? h("a", { href }, label) : label));
  const os = d.orders_by_status || {}, pubs = settings.prices_published === "1";
  return shell("dash", h("h1", {}, a("dash")), rangeBar("#/admin", r), h("p", { class: "muted small" }, `${day(r.from)} → ${day(r.to)}`),
    h("h2", {}, z("fin")), h("div", { class: "stats" }, box(d.total_sales, z("sales"), "#/admin/reports", true), box(d.payments_collected, z("collected"), "#/admin/reports?kind=payments_by_date", true),
      box(d.outstanding_balances, z("outstanding"), "#/admin/reports?kind=outstanding_by_customer", true), box(d.unpaid_value, z("unpaid_v"), "#/admin/orders?pay=unpaid", true),
      box(d.partial_value, z("partial_v"), "#/admin/orders?pay=partially_paid", true), box(d.partial_remaining, z("partial_rem"), "#/admin/orders?pay=partially_paid", true)),
    h("h2", {}, z("ord")), h("div", { class: "stats" }, box(d.orders_total, z("total_orders"), "#/admin/orders"), ...["pending", "confirmed", "processing", "ready_for_delivery", "shipped", "delivered", "cancelled", "returned"].map((s) => box(os[s] || 0, t(s), "#/admin/orders?status=" + s))),
    h("h2", {}, z("inv")), h("div", { class: "stats" }, box(d.active_products, z("active_p"), "#/admin/products"), box(low.count ?? 0, z("low") + " ≤ " + lowLimit(), "#/admin/products?stock=low"), box(d.out_of_stock, z("out"), "#/admin/products"), box(d.stock_not_counted, z("notcounted"), "#/admin/count")),
    h("h3", {}, z("best")), d.best_sellers.length ? table(["SKU", t("name_ar"), z("qty"), z("revenue")], d.best_sellers.map((b) => h("tr", {}, h("td", {}, bdi(b.sku)), h("td", {}, lang === "ar" ? b.name_ar : b.name_en || b.name_ar), h("td", {}, b.qty), h("td", {}, EGP(b.revenue))))) : h("p", { class: "muted" }, z("none")),
    h("h2", {}, z("cus")), h("div", { class: "stats" }, box(d.customers_total, z("tot_c"), "#/admin/customers"), box(d.customers_new, z("new_c"), "#/admin/customers"), box(d.customers_returning, z("ret_c"), "#/admin/customers"), box(d.customers_with_balance, z("bal_c"), "#/admin/customers?sort=outstanding")),
    h("div", { class: "stats" }, box(inq.count ?? 0, a("newi"), "#/admin/inquiries")),
    h("p", { class: "note " + (pubs ? "" : "warn") }, pubs ? a("published") : a("hidden") + " · " + a("publish_warn")));
});

// ---------------------------------------------------------------- orders list
// Attributes for a table row that opens an order wherever it is pressed. Links and buttons inside keep their own job; selecting text (to copy a phone) does not open it.
const orderRow = (id) => ({ class: "row-link", onclick: (e) => {
  if (e.target.closest("a, button") || String(getSelection())) return;
  if (e.metaKey || e.ctrlKey) window.open("#/admin/order/" + id, "_blank"); else go("#/admin/order/" + id);
} });
export const orders = guard(async (params) => {
  const f = { q: params.get("q") || "", c: params.get("c") || "", status: params.get("status") || "", pay: params.get("pay") || "", from: params.get("from") || "", to: params.get("to") || "" };
  const clean = (v) => v.replace(/[,()%*\\"'`;]/g, "");
  let q = sb.from("orders").select("id,number,status,payment_status,full_name,phone,total,amount_paid,balance,created_at,customer_id").order("created_at", { ascending: false }).limit(500);
  if (f.q) q = q.ilike("number", "%" + clean(f.q) + "%");
  if (f.c) q = q.or(`full_name.ilike.%${clean(f.c)}%,phone.ilike.%${clean(f.c)}%`);
  if (f.status) q = q.eq("status", f.status);
  if (f.pay) q = q.eq("payment_status", f.pay);
  if (f.from) q = q.gte("created_at", f.from + "T00:00:00+02:00");
  if (f.to) q = q.lt("created_at", new Date(new Date(f.to + "T00:00:00").getTime() + 86400000).toISOString().slice(0, 10) + "T00:00:00+02:00");
  const { data, error } = await q; if (error) throw error;
  const sel = (name, opts, val, label) => h("label", { class: "field" }, h("span", {}, label), h("select", { name }, h("option", { value: "" }, z("all")), opts.map((o) => h("option", { value: o, selected: o === val }, t(o)))));
  const form = h("form", { class: "filters", onsubmit: (e) => { e.preventDefault(); const d = Object.fromEntries(new FormData(e.target)); go("#/admin/orders" + qs(d)); } },
    h("label", { class: "field" }, h("span", {}, z("order_no")), h("input", { name: "q", value: f.q, maxLength: 30, dir: "ltr" })), h("label", { class: "field" }, h("span", {}, z("customer")), h("input", { name: "c", value: f.c, maxLength: 60 })),
    sel("status", STATUSES, f.status, z("ord_status")), sel("pay", ["unpaid", "partially_paid", "paid"], f.pay, z("pay_status")),
    h("label", { class: "field" }, h("span", {}, z("from")), h("input", { type: "date", name: "from", value: f.from })), h("label", { class: "field" }, h("span", {}, z("to")), h("input", { type: "date", name: "to", value: f.to })),
    h("button", { class: "btn" }, z("show")), h("a", { class: "btn ghost", href: "#/admin/orders" }, t("clear")));
  const cols = [[z("order_no"), "number"], [t("date"), (o) => o.created_at], [z("customer"), "full_name"], [z("phone"), "phone"], [z("total"), "total"], [z("paid"), "amount_paid"], [z("balance"), "balance"], [z("ord_status"), "status"], [z("pay_status"), "payment_status"]];
  return shell("orders", h("h1", {}, a("orders")), form, exportBtn(z("export"), () => downloadCsv("orders", cols, data)),
    data.length ? table([z("order_no"), t("date"), z("customer"), z("phone"), z("total"), z("paid"), z("balance"), z("ord_status"), z("pay_status")], data.map((o) => h("tr", orderRow(o.id),
      h("td", {}, h("a", { href: "#/admin/order/" + o.id }, bdi(o.number))), h("td", {}, when(o.created_at)), h("td", {}, o.full_name), h("td", {}, bdi(o.phone)),
      h("td", {}, EGP(o.total)), h("td", {}, EGP(o.amount_paid)), h("td", {}, EGP(o.balance)), h("td", {}, statusTag(o.status)), h("td", {}, payTag(o.payment_status))))) : h("p", { class: "muted" }, z("none")));
});

// ---------------------------------------------------------------- payment form (shared by the order page and the customer profile)
function paymentForm(order, done, onCancel) {
  const key = uid(); let busy = false;
  const remaining = num(order.total) - num(order.amount_paid);
  const warn = h("div", {});
  const form = h("form", { class: "form panel", onsubmit: (e) => { e.preventDefault(); submit(null); } },
    h("h3", {}, z("record") + " · ", bdi(order.number), " · ", z("balance") + ": " + EGP(remaining)),
    field(z("amount"), h("input", { name: "amount", type: "number", step: "0.01", min: "0.01", required: true, value: remaining > 0 ? remaining.toFixed(2) : "", inputMode: "decimal" })),
    field(z("pay_date"), h("input", { name: "paid_at", type: "date", required: true, value: iso(new Date()), max: iso(new Date(Date.now() + 86400000)) })),
    field(z("method"), h("select", { name: "method" }, ["cash", "bank_transfer", "mobile_wallet", "other"].map((m) => h("option", { value: m }, z(m))))),
    field(z("ref"), h("input", { name: "reference", maxLength: 100 })), field(z("pnotes"), h("input", { name: "notes", maxLength: 500 })), warn,
    h("p", {}, h("button", { class: "btn red", id: "paybtn" }, z("record")), " ", h("button", { class: "btn ghost", type: "button", onclick: onCancel }, z("cancel"))));
  async function submit(overpay) {
    if (busy) return; busy = true;
    const d = Object.fromEntries(new FormData(form)), btn = form.querySelector("#paybtn"); btn.disabled = true;
    const { error } = await sb.rpc("record_payment", { p_order: order.id, p_amount: Number(d.amount), p_method: d.method, p_paid_at: d.paid_at, p_reference: d.reference || null, p_notes: d.notes || null, p_key: key, p_overpay: overpay });
    busy = false; btn.disabled = false;
    if (error) {
      const m = /overpayment:([\d.]+)/.exec(error.message || "");
      if (m) {   // an overpayment never passes silently: the admin must decide
        warn.replaceChildren(h("div", { class: "flash error" }, h("strong", {}, z("over_title")), h("p", {}, z("over_body") + " " + EGP(m[1])),
          h("p", {}, h("button", { class: "btn small-btn", type: "button", onclick: () => submit("cap") }, z("over_cap"))), h("p", {}, h("button", { class: "btn small-btn red", type: "button", onclick: () => submit("credit") }, z("over_credit")))));
        return;
      }
      return flash(errText(error), "error");
    }
    flash(z("paid_note")); done();
  }
  return form;
}

// One payment that comes off the customer's whole tab (oldest invoices first).
function accountPaymentForm(c, done, onCancel) {
  const key = uid(); let busy = false;
  const due = num(c.outstanding);
  const warn = h("div", {});
  const form = h("form", { class: "form panel", onsubmit: (e) => { e.preventDefault(); submit(null); } },
    h("h3", {}, z("acct_pay") + " · ", bdi(c.code), " · ", z("acct_due") + ": " + EGP(due)), h("p", { class: "muted small" }, z("acct_note")),
    field(z("amount"), h("input", { name: "amount", type: "number", step: "0.01", min: "0.01", required: true, value: due > 0 ? due.toFixed(2) : "", inputMode: "decimal" })),
    field(z("pay_date"), h("input", { name: "paid_at", type: "date", required: true, value: iso(new Date()), max: iso(new Date(Date.now() + 86400000)) })),
    field(z("method"), h("select", { name: "method" }, ["cash", "bank_transfer", "mobile_wallet", "other"].map((m) => h("option", { value: m }, z(m))))),
    field(z("ref"), h("input", { name: "reference", maxLength: 100 })), field(z("pnotes"), h("input", { name: "notes", maxLength: 500 })), warn,
    h("p", {}, h("button", { class: "btn red", id: "paybtn" }, z("record")), " ", h("button", { class: "btn ghost", type: "button", onclick: onCancel }, z("cancel"))));
  async function submit(overpay) {
    if (busy) return; busy = true;
    const d = Object.fromEntries(new FormData(form)), btn = form.querySelector("#paybtn"); btn.disabled = true;
    const { data, error } = await sb.rpc("record_customer_payment", { p_customer: c.id, p_amount: Number(d.amount), p_method: d.method, p_paid_at: d.paid_at, p_reference: d.reference || null, p_notes: d.notes || null, p_key: key, p_overpay: overpay });
    busy = false; btn.disabled = false;
    if (error) {
      const m = /overpayment:([\d.]+)/.exec(error.message || "");
      if (m) {
        warn.replaceChildren(h("div", { class: "flash error" }, h("strong", {}, z("over_title")), h("p", {}, z("over_body") + " " + EGP(m[1])),
          h("p", {}, h("button", { class: "btn small-btn", type: "button", onclick: () => submit("cap") }, z("over_cap"))), h("p", {}, h("button", { class: "btn small-btn red", type: "button", onclick: () => submit("credit") }, z("over_credit")))));
        return;
      }
      if ((error.message || "").includes("nothing_due")) return flash(z("nothing_due"), "error");
      return flash(errText(error), "error");
    }
    flash(z("acct_applied") + " " + EGP(data?.applied ?? d.amount)); done();
  }
  return form;
}

// ---- WhatsApp messages to the customer (always in Arabic). The link in them opens the customer's own order page. ----
const plain = (n) => num(n).toLocaleString("en-US", { maximumFractionDigits: 2 }) + " ج.م";
function orderChanges(before, now) {
  if (!before) return [];
  const id = (i) => i.product_id ?? i.sku, old = new Map(before.items.map((i) => [id(i), i])), out = [];
  now.items.forEach((i) => {
    const b = old.get(id(i)); old.delete(id(i));
    if (!b) return out.push(`اتضاف: ${i.name_ar} × ${i.quantity}`);
    if (b.quantity !== i.quantity) out.push(`${i.name_ar}: الكمية من ${b.quantity} إلى ${i.quantity}`);
    if (num(b.unit_price) !== num(i.unit_price)) out.push(`${i.name_ar}: السعر من ${plain(b.unit_price)} إلى ${plain(i.unit_price)}`);
  });
  old.forEach((b) => out.push(`اتشال: ${b.name_ar}`));
  if (num(before.shipping_fee) !== num(now.shipping_fee)) out.push(`التوصيل: ${plain(now.shipping_fee)}`);
  if (num(before.discount) !== num(now.discount)) out.push(`الخصم: ${plain(now.discount)}`);
  return out;
}
function customerWa(o, kind, changes = []) {
  const link = o.idempotency_key && o.idempotency_key.length >= 16 ? "\n\nتابع طلبك من هنا:\n" + new URL("../", location.href.split("#")[0]).href + "#o=" + o.idempotency_key : "";
  const hi = `أهلاً ${o.full_name}،\n`, total = `\nالإجمالي: ${plain(o.total)}`;
  const body = kind === "accept" ? `طلبك رقم ${o.number} من Abanobco Parts اتقبل ✅ وهنبدأ نجهزه.` + total
    : kind === "edit" ? `عدّلنا على طلبك رقم ${o.number} من Abanobco Parts:\n` + changes.slice(0, 15).map((c) => "- " + c).join("\n") + (changes.length > 15 ? "\n..." : "") + "\n" + total
    : kind === "cancel" ? `طلبك رقم ${o.number} من Abanobco Parts اتلغى.` : `بخصوص طلبك رقم ${o.number} من Abanobco Parts:`;
  const to = String(o.whatsapp || o.phone).replace(/\D/g, "").replace(/^0(?=1)/, "20");
  return "https://wa.me/" + to + "?text=" + encodeURIComponent(hi + body + link);
}

// Full edit form for one order: customer details, items (quantity, price, add, remove), discount, delivery, notes.
function editPanel(o, items, govs, route) {
  const rows = items.map((i) => ({ id: i.id, sku: i.sku, name_ar: i.name_ar, name: (lang === "ar" ? i.name_ar : i.name_en) || i.name_ar, qty: i.quantity, price: num(i.unit_price) }));
  const mk = (v, attrs = {}) => h("input", { value: v ?? "", ...attrs });
  const f = { full_name: mk(o.full_name, { maxLength: 120 }), phone: mk(o.phone, { dir: "ltr", maxLength: 20 }), whatsapp: mk(o.whatsapp, { dir: "ltr", maxLength: 20 }), city: mk(o.city, { maxLength: 120 }), address: mk(o.address, { maxLength: 400 }) };
  const gov = h("select", {}, govs.map((g) => h("option", { value: g.code, selected: g.code === o.governorate_code }, pick(g, "name"))));
  const disc = mk(o.discount, { type: "number", step: "0.01", min: "0" }), fee = mk(o.shipping_fee, { type: "number", step: "0.01", min: "0" });
  const notes = h("textarea", { rows: 3, maxLength: 1000 }, o.admin_notes || "");
  const body = h("tbody", {}), sums = h("div", { class: "sums" });
  const calc = () => {
    let sub = 0; rows.forEach((r) => { const l = r.qty * r.price; sub += l; r.cell.textContent = EGP(l); });
    sums.replaceChildren(h("p", {}, z("sub"), ": ", EGP(sub)), h("p", {}, h("strong", {}, z("total"), ": ", EGP(sub + num(fee.value) - num(disc.value)))));
  };
  const draw = () => {
    body.replaceChildren(...rows.map((r) => {
      const q = mk(r.qty, { type: "number", min: "1", max: "9999", class: "w80", oninput: () => { r.qty = parseInt(q.value, 10) || 0; calc(); } });
      const pr = mk(r.price, { type: "number", min: "0", step: "0.01", class: "w100", oninput: () => { r.price = num(pr.value); calc(); } });
      r.cell = h("td", {});
      return h("tr", {}, h("td", {}, bdi(r.sku || "")), h("td", {}, r.name), h("td", {}, q), h("td", {}, pr), r.cell,
        h("td", {}, h("button", { type: "button", class: "btn ghost small-btn", onclick: () => { rows.splice(rows.indexOf(r), 1); draw(); } }, z("rm"))));
    }));
    calc();
  };
  const results = h("div", {}), find = mk("", { maxLength: 60, placeholder: z("find_item") });
  const search = async () => {
    const w = find.value.trim().replace(/[,()%*\\"'`;]/g, "");
    if (w.length < 2) return results.replaceChildren();
    const { data, error } = await sb.from("products").select("id,sku,name_ar,name_en,price,sale_price").or(`name_ar.ilike.%${w}%,name_en.ilike.%${w}%,sku.ilike.%${w}%`).limit(8);
    if (error) return flash(errText(error), "error");
    results.replaceChildren(...(data.length ? data.map((p) => h("p", {}, h("button", { type: "button", class: "btn ghost small-btn", onclick: () => {
      rows.push({ product_id: p.id, sku: p.sku, name_ar: p.name_ar, name: (lang === "ar" ? p.name_ar : p.name_en) || p.name_ar, qty: 1, price: num(p.sale_price ?? p.price) }); results.replaceChildren(); find.value = ""; draw();
    } }, "+ " + z("add_item")), " ", bdi(p.sku), " · ", (lang === "ar" ? p.name_ar : p.name_en) || p.name_ar, " · ", EGP(p.sale_price ?? p.price))) : [h("p", { class: "muted" }, z("not_found_p"))]));
  };
  find.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); search(); } });
  [fee, disc].forEach((x) => x.addEventListener("input", calc));
  draw();
  const save = async (ev) => {
    if (!rows.length) return flash(z("no_items"), "error");
    if (rows.some((r) => !(r.qty >= 1))) return flash(t("qty_limited"), "error");
    ev.target.disabled = true;
    const { error } = await sb.rpc("update_order_full", { p_order: o.id, p: { full_name: f.full_name.value, phone: f.phone.value, whatsapp: f.whatsapp.value, governorate_code: gov.value, city: f.city.value, address: f.address.value,
      discount: Number(disc.value || 0), shipping_fee: Number(fee.value || 0), admin_notes: notes.value, items: rows.map((r) => ({ id: r.id, product_id: r.product_id, quantity: r.qty, unit_price: r.price })) } });
    ev.target.disabled = false;
    if (!error) {
      const now = { items: rows.map((r) => ({ product_id: r.product_id ?? items.find((i) => i.id === r.id)?.product_id, sku: r.sku, name_ar: r.name_ar, quantity: r.qty, unit_price: r.price })), shipping_fee: num(fee.value), discount: num(disc.value) };
      const diff = orderChanges({ items, shipping_fee: o.shipping_fee, discount: o.discount }, now);
      const total = now.items.reduce((s, i) => s + i.quantity * i.unit_price, 0) + now.shipping_fee - now.discount;
      if (diff.length) window.open(customerWa({ ...o, full_name: f.full_name.value, phone: f.phone.value, whatsapp: f.whatsapp.value, total }, "edit", diff), "_blank", "noopener");
    }
    flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); if (!error) route();
  };
  return h("div", { class: "panel" }, h("h3", {}, z("edit_order")), h("p", { class: "muted small" }, z("edit_note")),
    h("h4", {}, z("cust_data")), field(t("full_name"), f.full_name), h("div", { class: "inline" }, field(t("phone"), f.phone), field(t("whatsapp"), f.whatsapp)), field(t("governorate"), gov), field(t("city"), f.city), field(t("address"), f.address),
    h("h4", {}, z("items_edit")), h("div", { class: "table" }, h("table", {}, h("thead", {}, h("tr", {}, ["SKU", t("name_ar"), z("qty"), z("unit"), z("line"), ""].map((x) => h("th", {}, x)))), body)),
    field(z("add_item"), find), h("p", {}, h("button", { type: "button", class: "btn ghost small-btn", onclick: search }, t("search"))), results,
    h("div", { class: "inline" }, field(z("disc"), disc), field(z("fee"), fee)), sums, field(a("notes"), notes),
    h("button", { class: "btn red", onclick: save }, z("save_edit")));
}

// ---------------------------------------------------------------- order detail
const NOTES = { placed: "ev_placed", edited: "ev_edited", "edited by customer": "ev_cust_edit", "cancelled by customer": "ev_cust_cancel" };
export const orderDetail = guard(async (id, params) => {
  const [{ data: o }, { data: items }, { data: events }, { data: pays }, { data: govs }] = await Promise.all([sb.from("orders").select("*").eq("id", id).single(), sb.from("order_items").select("*").eq("order_id", id).order("id"),
    sb.from("order_events").select("*").eq("order_id", id).order("id"), sb.from("payments").select("*").eq("order_id", id).order("id"), sb.from("governorates").select("code,name_ar,name_en")]);
  const { data: cust } = await sb.from("customers").select("id,code,full_name,phone").eq("id", o.customer_id).single();
  const gov = govs.find((g) => g.code === o.governorate_code), remaining = num(o.total) - num(o.amount_paid), closed = ["cancelled", "returned"].includes(o.status);
  const reversed = new Set(pays.filter((p) => p.reverses_id).map((p) => p.reverses_id));
  const note = h("input", { placeholder: a("notes"), maxLength: 300 });
  const setStatus = async (s, tell) => {
    const msg = ["cancelled", "returned"].includes(s) ? z("cancel_warn") : s === "confirmed" && !o.stock_deducted ? z("confirm_stock") : "";
    if ((["cancelled", "returned"].includes(s) || (msg && !tell)) && !confirm(z("confirm_cancel") + t(s) + (msg ? "\n" + msg : "") + "?")) return;
    if (o.status === "pending") {      // the customer may have changed it while this page was open
      const { data: last } = await sb.from("order_events").select("id,note").eq("order_id", o.id).order("id", { ascending: false }).limit(1);
      if (last?.[0] && last[0].id !== events.at(-1)?.id) { flash(z("changed_meanwhile"), "error"); return route(); }
    }
    const { error } = await sb.rpc("set_order_status", { p_order: o.id, p_status: s, p_note: note.value || null });
    if (error) return flash(errText(error), "error");
    if (tell) window.open(customerWa(o, "accept"), "_blank", "noopener");   // if the browser blocks it, the green button on the order does the same
    flash(a("saved")); route();
  };
  const changed = orderChanges(o.before_edit, { items, shipping_fee: o.shipping_fee, discount: o.discount });
  const waKind = o.status === "cancelled" ? "cancel" : o.status === "pending" ? (changed.length ? "edit" : "open") : ["confirmed", "processing"].includes(o.status) ? "accept" : "open";
  const waBtn = h("a", { class: "btn small-btn wa", href: customerWa(o, waKind, changed), target: "_blank", rel: "noopener" }, z("wa_" + waKind));
  const payBox = h("div", {});
  const openPay = () => payBox.replaceChildren(paymentForm(o, () => route(), () => payBox.replaceChildren()));
  const disc = h("input", { type: "number", step: "0.01", min: "0", value: o.discount, name: "discount" }), fee = h("input", { type: "number", step: "0.01", min: "0", value: o.shipping_fee, name: "fee" });
  const notes = h("textarea", { rows: 3, maxLength: 1000 }, o.admin_notes || "");
  const reverse = async (p) => {
    const why = prompt(z("reverse_why")); if (why == null) return;
    const { error } = await sb.rpc("reverse_payment", { p_payment: p.id, p_reason: why, p_key: uid() });
    if (error) return flash(errText(error), "error"); flash(a("saved")); route();
  };
  setTimeout(() => { if (params?.get("pay") && remaining > 0 && !closed) openPay(); }, 0);
  return shell("orders", h("p", {}, h("a", { href: "#/admin/orders" }, "← " + a("orders"))),
    h("h1", {}, t("order_number") + " ", bdi(o.number), " ", statusTag(o.status), " ", payTag(o.payment_status)),
    h("div", { class: "panel" }, h("h3", {}, z("contact")), h("p", {}, h("a", { href: "#/admin/customer/" + cust.id }, cust.code), " · ", h("strong", {}, o.full_name), " · ", bdi(o.phone), o.whatsapp && [" · WA ", bdi(o.whatsapp)], o.email && " · " + o.email),
      h("p", {}, [pick(gov || {}, "name"), o.city, o.address].filter(Boolean).join(" — ")), o.notes && h("p", {}, t("notes") + ": " + o.notes), h("p", { class: "muted small" }, when(o.created_at), " · ", t("contact_method"), ": ", t("contact_" + (o.contact_method === "phone" ? "phone" : o.contact_method))),
      h("p", {}, h("a", { class: "btn ghost small-btn", href: "#/admin/invoice/" + o.id + "?lang=ar" }, z("invoice") + " (AR)"), " ", h("a", { class: "btn ghost small-btn", href: "#/admin/invoice/" + o.id + "?lang=en" }, z("invoice") + " (EN)"))),
    h("div", { class: "panel" }, h("h3", {}, z("items")), table(["SKU", t("name_ar"), z("qty"), z("unit"), z("line")], items.map((i) => h("tr", {}, h("td", {}, bdi(i.sku)), h("td", {}, lang === "ar" ? i.name_ar : i.name_en || i.name_ar), h("td", {}, i.quantity), h("td", {}, EGP(i.unit_price)), h("td", {}, EGP(i.unit_price * i.quantity))))),
      h("div", { class: "sums" }, h("p", {}, z("sub"), ": ", EGP(o.subtotal)), h("p", {}, z("fee"), ": ", EGP(o.shipping_fee)), o.discount > 0 && h("p", {}, z("disc"), ": −", EGP(o.discount)),
        h("p", {}, h("strong", {}, z("total"), ": ", EGP(o.total))), h("p", {}, z("paid"), ": ", EGP(o.amount_paid)), h("p", { class: "grand" }, z("balance"), ": ", h("strong", {}, EGP(remaining))))),
    h("div", { class: "panel" }, h("h3", {}, a("cur_status") + ": " + t(o.status)),
      h("p", {}, o.status === "pending" && h("button", { class: "btn st-confirmed", onclick: (e) => { e.target.disabled = true; setStatus("confirmed", true).finally(() => (e.target.disabled = false)); } }, z("accept")), " ", waBtn),
      o.status === "pending" && h("p", { class: "muted small" }, z("accept_note")), changed.length > 0 && h("ul", { class: "small" }, changed.map((c) => h("li", {}, c))), note,
      h("p", { class: "st-row" }, STATUSES.filter((s) => s !== o.status && !closed).map((s) => h("button", { class: "btn small-btn st-" + s, onclick: () => setStatus(s) }, t(s)), " "), closed && h("span", { class: "muted" }, t("err_final")))),
    h("div", { class: "panel" }, h("h3", {}, z("pay_hist")), !closed && remaining > 0 && h("p", {}, h("button", { class: "btn red", onclick: openPay }, z("record"))), payBox,
      pays.length ? table([t("date"), z("method"), z("amount"), z("ref"), z("pnotes"), z("when"), ""], pays.map((p) => h("tr", { class: p.kind === "reversal" || reversed.has(p.id) ? "struck" : "" },
        h("td", {}, day(p.paid_at)), h("td", {}, z(p.method), " · ", p.kind === "reversal" ? z("reversal") : z("payment")), h("td", {}, EGP(p.amount)), h("td", {}, bdi(p.reference || "—")), h("td", {}, p.notes || ""), h("td", {}, when(p.created_at)),
        h("td", {}, p.kind === "payment" && !reversed.has(p.id) && isOwner() && h("button", { class: "btn ghost small-btn", onclick: () => reverse(p) }, z("reverse")))))) : h("p", { class: "muted" }, z("none"))),
    closed ? h("div", { class: "panel" }, h("h3", {}, z("edit_order")), field(a("notes"), notes),
      h("button", { class: "btn small-btn", onclick: async () => { const { error } = await sb.from("orders").update({ admin_notes: notes.value }).eq("id", o.id); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); if (!error) route(); } }, z("save"))) : editPanel(o, items, govs, route),
    h("h3", {}, z("status_hist")), h("ol", { class: "timeline" }, events.map((e) => h("li", {}, t(e.status), " · ", when(e.created_at), e.note && " · " + (NOTES[e.note] ? z(NOTES[e.note]) : e.note), e.details?.changes?.length > 0 && h("ul", { class: "small" }, e.details.changes.map((c) => h("li", {}, c.s)))))));
});

// ---------------------------------------------------------------- customers
export const customers = guard(async (params) => {
  const q = (params.get("q") || "").trim().replace(/[,()%*\\"'`;]/g, ""), sort = params.get("sort") || "";
  let query = sb.from("customer_summary").select("*").limit(500);
  if (q) query = query.or(`full_name.ilike.%${q}%,phone.ilike.%${q}%,code.ilike.%${q}%`);
  query = sort === "outstanding" ? query.order("outstanding", { ascending: false }) : query.order("created_at", { ascending: false });
  const { data, error } = await query; if (error) throw error;
  const cols = [[z("id"), "code"], [z("name"), "full_name"], [z("phone"), "phone"], [z("wa"), "whatsapp"], [z("addr"), (c) => [c.city, c.address].filter(Boolean).join(" - ")], [z("registered"), "created_at"], [z("orders_n"), "orders_count"], [z("t_sales"), "total_sales"], [z("t_paid"), "total_paid"], [z("t_out"), "outstanding"]];
  return shell("customers", h("h1", {}, a("customers")),
    h("form", { class: "filters", onsubmit: (e) => { e.preventDefault(); go("#/admin/customers" + qs({ q: e.target.q.value.trim(), sort })); } }, h("label", { class: "field" }, h("span", {}, z("search") + " (" + z("name") + " / " + z("phone") + " / " + z("id") + ")"), h("input", { name: "q", value: q, maxLength: 60 })),
      h("button", { class: "btn" }, z("search")), h("a", { class: "btn ghost", href: "#/admin/customers?sort=outstanding" }, z("t_out") + " ↓"), h("a", { class: "btn ghost", href: "#/admin/customers" }, t("clear"))),
    exportBtn(z("export"), () => downloadCsv("customers", cols, data)),
    data.length ? table([z("id"), z("name"), z("phone"), z("orders_n"), z("t_sales"), z("t_paid"), z("t_out")], data.map((c) => h("tr", {}, h("td", {}, h("a", { href: "#/admin/customer/" + c.id }, bdi(c.code))), h("td", {}, c.full_name), h("td", {}, bdi(c.phone)),
      h("td", {}, c.orders_count), h("td", {}, EGP(c.total_sales)), h("td", {}, EGP(c.total_paid)), h("td", {}, num(c.outstanding) > 0 ? h("strong", {}, EGP(c.outstanding)) : EGP(0))))) : h("p", { class: "muted" }, z("none")));
});

// Account statement, laid out like the owner's own sheet: the three totals on top, then one line per invoice with its payments on their own lines right below it.
const statementTable = (orders, pays) => {
  const by = (key) => (x, y) => (x[key] < y[key] ? -1 : x[key] > y[key] ? 1 : x.id - y.id);
  const valid = orders.filter((o) => !["cancelled", "returned"].includes(o.status)).sort(by("created_at"));
  const paid = [...pays].sort(by("paid_at")), ids = new Set(valid.map((o) => o.id));
  if (!valid.length && !paid.length) return h("p", { class: "muted" }, z("none"));
  const sum = (list, key) => list.reduce((n, x) => n + num(x[key]), 0), sales = sum(valid, "total"), got = sum(paid, "amount");
  const invoice = (o) => h("tr", orderRow(o.id), h("td", {}, h("a", { href: "#/admin/order/" + o.id }, bdi(o.number))), h("td", {}, day(o.created_at)), h("td", { class: "st-num" }, EGP(o.total)), h("td", {}));
  const payment = (p) => h("tr", {}, h("td", {}), h("td", {}, day(p.paid_at)), h("td", {}), h("td", { class: "st-num" }, EGP(p.amount), h("small", {}, z(p.method) + (p.kind === "reversal" ? " · " + z("reversal") : ""))));
  const total = (label, value) => h("tr", {}, h("th", { scope: "row" }, label), h("td", {}, EGP(value)));
  return h("div", { class: "statement" },
    h("table", { class: "st-sum" }, h("tbody", {}, total(z("t_sales"), sales), total(z("t_paid"), got), total(z("acct_due"), sales - got))),
    table([z("st_no"), t("date"), z("st_value"), z("st_payment")], [
      ...valid.flatMap((o) => [invoice(o), ...paid.filter((p) => p.order_id === o.id).map(payment)]),
      ...paid.filter((p) => !ids.has(p.order_id)).map(payment)]));      // payments on a cancelled order still count
};

export const customerDetail = guard(async (id) => {
  const [{ data: c }, { data: os }, { data: pays }, { data: govs }] = await Promise.all([sb.from("customer_summary").select("*").eq("id", id).single(), sb.from("orders").select("*").eq("customer_id", id).order("created_at", { ascending: false }),
    sb.from("payments").select("*").eq("customer_id", id).order("id", { ascending: false }), sb.from("governorates").select("code,name_ar,name_en").order("name_en")]);
  const open = os.filter((o) => !["cancelled", "returned"].includes(o.status) && num(o.total) - num(o.amount_paid) > 0);
  const f = (name, label, attrs = {}) => field(label, h("input", { name, maxLength: 200, value: c[name] || "", ...attrs }));
  const payBox = h("div", {}), accBox = h("div", {});
  const pickOrder = h("select", {}, open.map((o) => h("option", { value: o.id }, o.number + " — " + EGP(num(o.total) - num(o.amount_paid)))));
  const form = h("form", { class: "form panel", onsubmit: async (e) => {
    e.preventDefault(); const d = Object.fromEntries(new FormData(e.target));
    const { error } = await sb.rpc("update_customer", { p_id: c.id, p: d }); flash(error ? errText(error) : a("saved"), error ? "error" : "ok"); if (!error) route();
  } }, f("full_name", z("name"), { required: true, minLength: 2 }), f("phone", z("phone"), { required: true, dir: "ltr", type: "tel" }), f("whatsapp", z("wa"), { dir: "ltr", type: "tel" }), f("email", "Email", { type: "email" }), f("city", t("city")), f("address", z("addr"), { maxLength: 400 }),
    field(t("governorate"), h("select", { name: "governorate_code" }, h("option", { value: "" }, "—"), govs.map((g) => h("option", { value: g.code, selected: g.code === c.governorate_code }, pick(g, "name"))))),
    field(z("cnotes"), h("textarea", { name: "admin_notes", rows: 3, maxLength: 2000 }, c.admin_notes || "")), h("button", { class: "btn small-btn" }, z("save")));
  const cols = [[z("order_no"), "number"], [t("date"), "created_at"], [z("total"), "total"], [z("paid"), "amount_paid"], [z("balance"), "balance"], [z("ord_status"), "status"], [z("pay_status"), "payment_status"]];
  return shell("customers", h("p", {}, h("a", { href: "#/admin/customers" }, "← " + a("customers"))), h("h1", {}, z("cust_profile") + " ", bdi(c.code)),
    h("div", { class: "stats" }, h("div", {}, h("strong", {}, c.orders_count), h("small", {}, z("orders_n"))), h("div", {}, h("strong", {}, EGP(c.total_sales)), h("small", {}, z("t_sales"))), h("div", {}, h("strong", {}, EGP(c.total_paid)), h("small", {}, z("t_paid"))),
      h("div", {}, h("strong", {}, EGP(c.outstanding)), h("small", {}, z("t_out"))), num(c.credit) > 0 && h("div", {}, h("strong", {}, EGP(c.credit)), h("small", {}, z("credit")))),
    h("p", { class: "muted small" }, z("registered") + ": " + when(c.created_at)),
    num(c.outstanding) > 0 && h("p", {}, h("button", { class: "btn red", onclick: () => accBox.replaceChildren(accountPaymentForm(c, () => route(), () => accBox.replaceChildren())) }, z("acct_pay") + " (" + EGP(c.outstanding) + ")")), accBox, form,
    h("h2", {}, z("statement")), statementTable(os, pays),
    h("h2", {}, z("order_hist")), exportBtn(z("export"), () => downloadCsv("customer-" + c.code, cols, os)),
    os.length ? table([z("order_no"), t("date"), z("total"), z("paid"), z("balance"), z("ord_status"), z("pay_status"), ""], os.map((o) => h("tr", orderRow(o.id), h("td", {}, h("a", { href: "#/admin/order/" + o.id }, bdi(o.number))), h("td", {}, when(o.created_at)), h("td", {}, EGP(o.total)), h("td", {}, EGP(o.amount_paid)), h("td", {}, EGP(o.balance)),
      h("td", {}, statusTag(o.status)), h("td", {}, payTag(o.payment_status)), h("td", {}, h("a", { class: "btn ghost small-btn", href: "#/admin/invoice/" + o.id + "?lang=" + lang }, z("invoice")))))) : h("p", { class: "muted" }, z("none")),
    h("h2", {}, z("pay_hist")), open.length ? h("div", { class: "inline" }, field(z("pick_order"), pickOrder), h("button", { class: "btn red", onclick: () => { const o = open.find((x) => String(x.id) === pickOrder.value); payBox.replaceChildren(paymentForm(o, () => route(), () => payBox.replaceChildren())); } }, z("record"))) : h("p", { class: "muted" }, z("no_open")), payBox,
    pays.length ? table([t("date"), z("order_no"), z("method"), z("amount"), z("ref")], pays.map((p) => h("tr", {}, h("td", {}, day(p.paid_at)), h("td", {}, h("a", { href: "#/admin/order/" + p.order_id }, bdi((os.find((x) => x.id === p.order_id) || {}).number))), h("td", {}, z(p.method), p.kind === "reversal" && " · " + z("reversal")), h("td", {}, EGP(p.amount)), h("td", {}, bdi(p.reference || "—"))))) : h("p", { class: "muted" }, z("none")));
});

// ---------------------------------------------------------------- reports
const REPORTS = {
  sales_by_date: [[z("date"), "date"], [z("orders"), "orders"], [z("sales"), "sales"]],
  payments_by_date: [[z("date"), "date"], [z("payments"), "payments"], [z("amount"), "amount"]],
  orders_by_status: [[z("ord_status"), (r) => t(r.status)], [z("orders"), "orders"], [z("total"), "total"]],
  best_sellers: [["SKU", "sku"], [t("name_ar"), "name_ar"], [z("qty"), "qty"], [z("revenue"), "revenue"]],
  outstanding_by_customer: [[z("id"), "code"], [z("name"), "full_name"], [z("phone"), "phone"], [z("orders"), "orders"], [z("total"), "total"], [z("paid"), "paid"], [z("balance"), "outstanding"]],
};
const MONEY_COLS = new Set(["sales", "amount", "total", "revenue", "paid", "outstanding"]);
export const reports = guard(async (params) => {
  const kind = REPORTS[params.get("kind")] ? params.get("kind") : "sales_by_date", r = range(params);
  const { data, error } = await sb.rpc("report_data", { p_kind: kind, p_from: r.from, p_to: r.to }); if (error) throw error;
  const cols = REPORTS[kind], cell = (row, c) => { const v = typeof c[1] === "function" ? c[1](row) : row[c[1]]; return c[1] === "date" ? day(v) : MONEY_COLS.has(c[1]) ? EGP(v) : v; };
  const rawExport = (label, name, fn) => exportBtn(label, async () => { const rows = await fn(); downloadCsv(name, rows.cols, rows.data); });
  const fromTs = r.from + "T00:00:00+02:00", toTs = new Date(new Date(r.to + "T00:00:00").getTime() + 86400000).toISOString().slice(0, 10) + "T00:00:00+02:00";
  return shell("reports", h("h1", {}, a("reports")), h("p", {}, Object.keys(REPORTS).map((k) => h("a", { class: "btn small-btn " + (k === kind ? "red" : "ghost"), href: "#/admin/reports" + qs({ kind: k, range: r.key, from: params.get("from"), to: params.get("to") }) }, z(k)), " ")),
    rangeBar("#/admin/reports", r, { kind }), h("h2", {}, z(kind)),
    data.length ? table(cols.map((c) => c[0]), data.map((row) => h("tr", {}, cols.map((c) => h("td", {}, cell(row, c)))))) : h("p", { class: "muted" }, z("none")),
    h("p", {}, exportBtn(z("export"), () => downloadCsv(kind, cols, data))),
    h("h3", {}, z("exports")), h("p", { class: "inline" },
      rawExport(a("customers") + " CSV", "customers", async () => ({ cols: [[z("id"), "code"], [z("name"), "full_name"], [z("phone"), "phone"], [z("wa"), "whatsapp"], [z("addr"), "address"], [z("registered"), "created_at"], [z("orders_n"), "orders_count"], [z("t_sales"), "total_sales"], [z("t_paid"), "total_paid"], [z("t_out"), "outstanding"]], data: (await sb.from("customer_summary").select("*").order("id").limit(5000)).data })),
      rawExport(a("orders") + " CSV", "orders", async () => ({ cols: [[z("order_no"), "number"], [t("date"), "created_at"], [z("id"), "customer_id"], [z("name"), "full_name"], [z("phone"), "phone"], [z("sub"), "subtotal"], [z("fee"), "shipping_fee"], [z("disc"), "discount"], [z("total"), "total"], [z("paid"), "amount_paid"], [z("balance"), "balance"], [z("ord_status"), "status"], [z("pay_status"), "payment_status"]], data: (await sb.from("orders").select("*").gte("created_at", fromTs).lt("created_at", toTs).order("id").limit(5000)).data })),
      rawExport(z("payments") + " CSV", "payments", async () => { const orderNo = Object.fromEntries(((await sb.from("orders").select("id,number").limit(5000)).data || []).map((x) => [x.id, x.number])); return ({ cols: [[t("date"), "paid_at"], [z("order_no"), (p) => orderNo[p.order_id]], [z("id"), "customer_id"], [z("payment"), "kind"], [z("amount"), "amount"], [z("method"), "method"], [z("ref"), "reference"], [z("pnotes"), "notes"]], data: (await sb.from("payments").select("*").gte("paid_at", r.from).lte("paid_at", r.to).order("id").limit(5000)).data }); })));
});

// ---------------------------------------------------------------- audit log
export const auditPage = guard(async () => {
  const { data, error } = await sb.from("audit_log").select("*").order("id", { ascending: false }).limit(300); if (error) throw error;
  return shell("audit", h("h1", {}, a("audit")), data.length ? table([z("when"), z("action"), z("entity"), z("details")], data.map((l) => h("tr", {}, h("td", {}, when(l.created_at)), h("td", {}, bdi(l.action)), h("td", {}, bdi(l.entity + " " + (l.entity_id || ""))), h("td", {}, h("small", { dir: "ltr" }, JSON.stringify(l.details)))))) : h("p", { class: "muted" }, z("none")));
});

// ---------------------------------------------------------------- admin logins and devices (owner only)
const LG = {
  ar: { devices: "الأجهزة اللي دخلت الأدمن", all: "كل مرات الدخول", device: "الجهاز", email: "الحساب", last: "آخر دخول", first: "أول مرة", n: "عدد المرات", ip: "عنوان الإنترنت (IP)", what: "النوع", login: "سجّل دخول", open: "فتح الأدمن", now: "الجهاز ده", isnew: "جهاز جديد", unknown: "جهاز مش معروف",
    tip: "لو شفت جهاز مش بتاعك، غيّر باسورد الأدمن فورًا. فتح الأدمن من غير تسجيل دخول بيتسجل مرة كل نص ساعة بالكتير، وعنوان الإنترنت ممكن يتغير لنفس الجهاز." },
  en: { devices: "Devices that entered the admin", all: "Every entry", device: "Device", email: "Account", last: "Last entry", first: "First seen", n: "Entries", ip: "Internet address (IP)", what: "Type", login: "Signed in", open: "Opened the admin", now: "This device", isnew: "New device", unknown: "Unknown device",
    tip: "If you see a device that is not yours, change the admin password right away. Opening the admin while signed in is noted at most once every half hour, and the internet address of one device can change." },
};
const deviceName = (r) => {
  const u = r.user_agent || "", on = lang === "ar" ? " على " : " on ";
  const br = /Claude/i.test(u) ? "Claude" : /Edg/.test(u) ? "Edge" : /OPR|Opera/.test(u) ? "Opera" : /SamsungBrowser/.test(u) ? "Samsung Internet" : /Firefox|FxiOS/.test(u) ? "Firefox" : /Chrome|CriOS/.test(u) ? "Chrome" : /Safari/.test(u) ? "Safari" : "";
  const os = /iPhone/.test(u) ? "iPhone" : /iPad/.test(u) ? "iPad" : /Android/.test(u) ? "Android" : /Windows/.test(u) ? "Windows" : /Mac OS/.test(u) ? "Mac" : /CrOS/.test(u) ? "Chromebook" : /Linux/.test(u) ? "Linux" : "";
  return [br, os].filter(Boolean).join(on) || LG[lang].unknown;
};
export const loginsPage = guard(async () => {
  if (!isOwner()) return shell("", h("p", { class: "flash error" }, a("staff_only")));
  const L = LG[lang], { data, error } = await sb.from("admin_logins").select("*").order("id", { ascending: false }).limit(1000); if (error) throw error;
  let mine = null; try { mine = JSON.parse(atob((await sb.auth.getSession()).data.session.access_token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).session_id; } catch { /* no badge */ }
  // One line per account + browser + system + model. The model reaches only some rows, so it is taken from the rest of the same sign-in.
  const model = new Map(); data.forEach((r) => r.device && r.session_id && !model.has(r.session_id) && model.set(r.session_id, r.device));
  const extra = (r) => r.device || model.get(r.session_id) || "", key = (r) => [r.email, deviceName(r), extra(r)].join("|"), devs = new Map();
  data.forEach((r) => { const d = devs.get(key(r)) || devs.set(key(r), { r, n: 0 }).get(key(r)); d.n++; d.first = r; d.now ||= mine && r.session_id === mine; });
  const name = (r) => [deviceName(r), extra(r) && h("small", { class: "muted" }, " · ", bdi(extra(r)))], fresh = (r) => devs.size > 1 && Date.now() - new Date(r.created_at) < 7 * 864e5;
  return shell("logins", h("h1", {}, a("logins")), h("p", { class: "muted small" }, L.tip),
    h("h3", {}, L.devices), table([L.device, L.email, L.last, L.first, L.n, L.ip], [...devs.values()].map((d) => h("tr", {}, h("td", {}, name(d.r), " ", d.now ? h("span", { class: "tag st-delivered" }, L.now) : fresh(d.first) && h("span", { class: "tag st-pending" }, L.isnew)),
      h("td", {}, bdi(d.r.email)), h("td", {}, when(d.r.created_at)), h("td", {}, when(d.first.created_at)), h("td", {}, d.n), h("td", {}, bdi(d.r.ip || "—"))))),
    h("h3", {}, L.all), data.length ? table([z("when"), L.what, L.device, L.email, L.ip], data.map((r) => h("tr", {}, h("td", {}, when(r.created_at)), h("td", {}, L[r.kind]), h("td", {}, name(r)), h("td", {}, bdi(r.email)), h("td", {}, bdi(r.ip || "—"))))) : h("p", { class: "muted" }, z("none")));
});

// ---------------------------------------------------------------- printable invoice (Arabic or English, with correct text direction)
const INV = {
  ar: { title: "فاتورة", no: "رقم الفاتورة / الطلب", date: "التاريخ", cust: "بيانات العميل", item: "الصنف", sku: "الكود", qty: "الكمية", unit: "سعر الوحدة", sub: "الإجمالي", subtotal: "المجموع الفرعي", fee: "مصاريف التوصيل", disc: "الخصم", total: "الإجمالي النهائي", paid: "المدفوع", balance: "المتبقي", ps: "حالة الدفع", os: "حالة الطلب", print: "طباعة", back: "رجوع", pays: "المدفوعات المستلمة", thanks: "شكرًا لتعاملكم معنا" },
  en: { title: "INVOICE", no: "Invoice / order no.", date: "Date", cust: "Customer", item: "Item", sku: "SKU", qty: "Qty", unit: "Unit price", sub: "Subtotal", subtotal: "Subtotal", fee: "Delivery fee", disc: "Discount", total: "Grand total", paid: "Paid", balance: "Balance due", ps: "Payment status", os: "Order status", print: "Print", back: "Back", pays: "Payments received", thanks: "Thank you for your business" },
};
export const invoice = guard(async (id, params) => {
  const L = params.get("lang") === "en" ? "en" : "ar", I = INV[L], rtl = L === "ar";
  const [{ data: o }, { data: items }, { data: pays }, { data: govs }] = await Promise.all([sb.from("orders").select("*").eq("id", id).single(), sb.from("order_items").select("*").eq("order_id", id).order("id"),
    sb.from("payments").select("*").eq("order_id", id).order("id"), sb.from("governorates").select("code,name_ar,name_en")]);
  const gov = govs.find((g) => g.code === o.governorate_code), loc = "en-GB";
  const m = (n) => `${num(n).toLocaleString("en-US", { maximumFractionDigits: 2 })} ${rtl ? "ج.م" : "EGP"}`;
  const nm = (x) => (rtl ? x.name_ar : x.name_en || x.name_ar), D = (s) => ymd(s);
  const store = (rtl ? settings.store_name_ar : settings.store_name_en) || settings.store_name_en || settings.store_name_ar || "Abanobco Parts";
  const labelStatus = (s) => (Z[L] ? "" : "") + ({ ar: { pending: "قيد الانتظار", confirmed: "مؤكد", processing: "قيد التجهيز", ready_for_delivery: "جاهز للتسليم", shipped: "خرج للتوصيل", delivered: "تم التسليم", cancelled: "ملغي", returned: "مرتجع", unpaid: "غير مدفوع", partially_paid: "مدفوع جزئيًا", paid: "مدفوع" },
    en: { pending: "Pending", confirmed: "Confirmed", processing: "Preparing", ready_for_delivery: "Ready for delivery", shipped: "Out for delivery", delivered: "Delivered", cancelled: "Cancelled", returned: "Returned", unpaid: "Unpaid", partially_paid: "Partially paid", paid: "Paid" } }[L][s] || s);
  const methodName = { ar: { cash: "نقدي", bank_transfer: "تحويل بنكي", mobile_wallet: "محفظة موبايل", other: "أخرى" }, en: { cash: "Cash", bank_transfer: "Bank transfer", mobile_wallet: "Mobile wallet", other: "Other" } }[L];
  document.title = (rtl ? "فاتورة " : "Invoice ") + o.number;
  return h("div", { class: "invoice-page", dir: rtl ? "rtl" : "ltr", lang: L },
    h("div", { class: "no-print inv-bar" }, h("a", { class: "btn ghost", href: "#/admin/order/" + o.id }, "← " + I.back), " ", h("button", { class: "btn red", onclick: () => window.print() }, I.print), " ",
      h("a", { class: "btn ghost small-btn", href: "#/admin/invoice/" + o.id + "?lang=" + (rtl ? "en" : "ar") }, rtl ? "English" : "عربي")),
    h("article", { class: "invoice" },
      h("header", { class: "inv-head" }, h("div", {}, h("h1", { class: "inv-brand" }, store), settings.address && h("p", {}, settings.address), settings.phone && h("p", {}, bdi(settings.phone))), h("div", { class: "inv-meta" }, h("h2", {}, I.title),
        h("p", {}, I.no + ": ", h("strong", {}, bdi(o.number))), h("p", {}, I.date + ": " + D(o.created_at)), h("p", {}, I.ps + ": ", h("strong", {}, labelStatus(o.payment_status))), h("p", {}, I.os + ": " + labelStatus(o.status)))),
      h("section", { class: "inv-cust" }, h("h3", {}, I.cust), h("p", {}, h("strong", {}, o.full_name)), h("p", {}, bdi(o.phone), o.whatsapp && [" · WhatsApp ", bdi(o.whatsapp)]), h("p", {}, [rtl ? gov?.name_ar : gov?.name_en, o.city, o.address].filter(Boolean).join(" — "))),
      h("table", { class: "inv-table" }, h("thead", {}, h("tr", {}, ["#", I.item, I.qty, I.unit, I.sub].map((x) => h("th", {}, x)))),
        h("tbody", {}, items.map((i, n) => h("tr", {}, h("td", {}, n + 1), h("td", {}, nm(i)), h("td", {}, i.quantity), h("td", {}, m(i.unit_price)), h("td", {}, m(i.unit_price * i.quantity)))))),
      h("div", { class: "inv-sums" }, num(o.discount) > 0 && h("p", {}, I.disc, ": −", m(o.discount)),
        h("p", { class: "inv-total" }, I.total, ": ", m(o.total))),
      h("p", { class: "inv-thanks" }, I.thanks)));
});
