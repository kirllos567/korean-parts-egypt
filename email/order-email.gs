/*
 * order-email.gs: emails you every new Site B order, and every change or cancellation a customer makes.
 * It runs for free inside your own Google account (script.google.com). The database calls it when an order is placed.
 *
 * The key: the database makes a random key and sends it once ("pair"). This script remembers the first one and refuses every call
 * without it, so strangers cannot use the link. Nobody types it. To start again with a new key, run forgetKey(), then pair again.
 */
var SEND_TO = "";      // empty = the Gmail that owns this script. Or write one or more emails: "a@x.com, b@y.com"
var ADMIN = "https://kirllos567.github.io/korean-parts-egypt/catalog/admin/#/admin/order/";

function doPost(e) {
  var o;
  try { o = JSON.parse(e.postData.contents); } catch (err) { return answer("bad request"); }
  var props = PropertiesService.getScriptProperties(), key = props.getProperty("KEY");
  if (!o || typeof o.secret !== "string" || o.secret.length < 40) return answer("refused");
  if (!key && o.pair === true) { props.setProperty("KEY", o.secret); return answer("paired"); }
  if (!key || o.secret !== key) return answer("refused");
  if (o.pair === true) return answer("already paired");
  sendOrder(o);
  return answer("sent");
}
function doGet() { return answer("ready"); }
function answer(text) { return ContentService.createTextOutput(text); }

// Customers type these texts, so they are always shown as plain text, never as HTML.
function safe(v) { return String(v == null ? "" : v).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
function egp(n) { return Number(n || 0).toFixed(2).replace(/\.00$/, "").replace(/\B(?=(\d{3})+(?!\d))/g, ",") + " ج.م"; }

function sendOrder(o) {
  var td = 'style="padding:8px 10px;border-bottom:1px solid #dfe2e6;text-align:right"';
  var items = o.items || [];
  var rows = items.map(function (i) {
    return "<tr><td " + td + ">" + safe(i.name_ar) + "</td><td " + td + ">" + safe(i.quantity) + "</td><td " + td + ">" + egp(i.unit_price) + "</td><td " + td + ">" + egp(i.unit_price * i.quantity) + "</td></tr>";
  }).join("");
  var place = [o.governorate, o.city, o.address].filter(String).join(" - ");
  // What happened: a new order, or the customer changed or cancelled his order.
  var kind = o.kind || "placed", COLOR = { added: "#00734f", more: "#00734f", removed: "#b3261e", less: "#b3261e" };
  var title = (kind === "edited" ? "العميل عدّل طلب رقم " : kind === "cancelled" ? "العميل لغى طلب رقم " : "طلب جديد رقم ") + o.number;
  var tell = kind === "cancelled" ? (o.was_confirmed ? "كنت أكدت الطلب ده والعميل لغاه. لو عدّله وبعته تاني هيوصلك إيميل، وهيبقى محتاج تأكيدك من جديد." : "العميل لغى الطلب قبل ما تأكده.")
    : kind === "edited" ? (o.reopened ? "العميل كان لغى الطلب، ورجع عدّله وبعته تاني بنفس الرقم. محتاج تأكيدك من جديد." : "الطلب لسه مستني تأكيدك.") : "";
  var changes = o.changes || [];
  var changed = kind === "edited" ? '<div style="border:2px solid #16181c;border-radius:8px;padding:12px 16px;margin:0 0 16px"><b>اللي العميل غيّره:</b><ul style="margin:6px 0 0;padding:0 20px 0 0">' +
    (changes.length ? changes.map(function (c) { return '<li style="margin:4px 0;font-weight:bold;color:' + (COLOR[c.t] || "#16181c") + '">' + safe(c.s) + "</li>"; }).join("") : "<li>مغيّرش حاجة، رجّع الطلب زي ما كان</li>") + "</ul>" +
    (Number(o.old_total) !== Number(o.total) ? '<p style="margin:8px 0 0">الإجمالي كان <b>' + egp(o.old_total) + "</b> وبقى <b>" + egp(o.total) + "</b></p>" : "") + "</div>" : "";
  var html = '<div dir="rtl" style="font-family:Tahoma,Arial,sans-serif;font-size:16px;line-height:1.7;color:#16181c;max-width:640px">' +
    '<h2 style="margin:0 0 12px">' + safe(title) + "</h2>" + (tell ? '<p style="margin:0 0 14px">' + tell + "</p>" : "") + changed +
    "<p style=\"margin:0 0 14px\"><b>الاسم:</b> " + safe(o.full_name) + '<br><b>الموبايل:</b> <a dir="ltr" href="tel:' + safe(o.phone) + '">' + safe(o.phone) + "</a><br><b>العنوان:</b> " + safe(place) +
    (o.notes ? "<br><b>ملاحظات:</b> " + safe(o.notes) : "") + "</p>" +
    (kind === "edited" ? '<p style="margin:0 0 6px"><b>الطلب كله بعد التعديل:</b></p>' : "") +
    '<table style="border-collapse:collapse;width:100%"><tr style="background:#2b2e34;color:#fff"><th ' + td + ">الصنف</th><th " + td + ">الكمية</th><th " + td + ">السعر</th><th " + td + ">الإجمالي</th></tr>" + rows + "</table>" +
    (Number(o.shipping_fee) ? "<p style=\"margin:12px 0 0\">الشحن: " + egp(o.shipping_fee) + "</p>" : "") +
    '<p style="margin:12px 0;font-size:20px"><b>الإجمالي: ' + egp(o.total) + "</b></p>" +
    '<p><a href="' + ADMIN + encodeURIComponent(o.id) + '" style="background:#00734f;color:#fff;padding:11px 20px;border-radius:8px;text-decoration:none">افتح الطلب في الأدمن</a></p></div>';
  var text = title + (tell ? "\n" + tell : "") + (kind === "edited" ? "\n\nاللي العميل غيّره:\n" + changes.map(function (c) { return "- " + c.s; }).join("\n") + "\n" : "") + "\nالاسم: " + o.full_name + "\nالموبايل: " + o.phone + "\nالعنوان: " + place + (o.notes ? "\nملاحظات: " + o.notes : "") + "\n\n" +
    items.map(function (i) { return "- " + i.name_ar + " × " + i.quantity + " = " + egp(i.unit_price * i.quantity); }).join("\n") + "\n\nالإجمالي: " + egp(o.total);
  MailApp.sendEmail({
    to: SEND_TO || Session.getEffectiveUser().getEmail(),
    subject: (title + " - " + o.full_name + " - " + egp(o.total)).replace(/[\r\n]+/g, " ").slice(0, 200),
    body: text, htmlBody: html, name: "Abanobco Parts"
  });
}

// Press Run on this one once: Google asks for permission, then a sample email arrives.
function testEmail() {
  sendOrder({ id: 0, number: "تجربة", full_name: "تجربة", phone: "01000000000", governorate: "القاهرة", city: "مدينة نصر", address: "عنوان تجربة", notes: "ده إيميل تجربة", shipping_fee: 0, total: 270, items: [{ name_ar: "صنف تجربة", quantity: 2, unit_price: 135 }] });
}

function forgetKey() { PropertiesService.getScriptProperties().deleteProperty("KEY"); }
