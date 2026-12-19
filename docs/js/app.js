import { configured, loadStrings, loadSettings, applyLang, h, t, flash } from "./lib.js";
import * as shop from "./shop.js";

const app = document.getElementById("app");
async function render() {
  app.replaceChildren(h("p", { class: "wrap section center muted", role: "status" }, t("loading")));
  const [path, query] = (location.hash.slice(1) || "/").split("?");
  const params = new URLSearchParams(query || "");
  const seg = path.split("/").filter(Boolean);
  let view;
  if (seg[0] === "admin") {
    const admin = await import("./admin.js"), biz = await import("./admin_biz.js");
    admin.setRoute(render); biz.setRoute(render);
    await admin.session();
    const [, page, id] = seg;
    view = !page ? biz.dashboard(params) : page === "login" ? admin.login() : page === "orders" ? biz.orders(params) : page === "order" ? biz.orderDetail(id, params)
      : page === "customers" ? biz.customers(params) : page === "customer" ? biz.customerDetail(id) : page === "reports" ? biz.reports(params) : page === "invoice" ? biz.invoice(id, params) : page === "audit" ? biz.auditPage()
      : page === "products" ? admin.products(params) : page === "product" ? admin.productForm(id || "new") : page === "inquiries" ? admin.inquiries(params)
      : page === "count" ? admin.count(params) : page === "import" ? admin.importPage() : page === "pages" ? admin.pagesAdmin() : page === "settings" ? admin.settingsPage() : shop.notFound();
  } else {
    shop.setRoute(render);
    const [a, b] = seg;
    view = !a ? shop.home() : a === "catalog" ? shop.catalog(params) : a === "oem" ? shop.catalog(params, true) : a === "p" ? shop.product(Number(b)) : a === "cart" ? shop.cartPage()
      : a === "checkout" ? shop.checkout() : a === "done" ? shop.done() : a === "track" ? shop.track(params) : a === "request" ? shop.requestPage(params)
      : a === "wholesale" ? shop.wholesalePage(params) : a === "contact" ? shop.contactPage(params) : a === "page" ? shop.infoPage(b) : shop.notFound();
  }
  const el = await view;
  if (el) { app.replaceChildren(el); window.scrollTo(0, 0); }
}

(async () => {
  try {
    await loadStrings(); applyLang();
    if (!configured) { app.replaceChildren(h("div", { class: "wrap section empty" }, h("h1", {}, "Abanobco Auto Parts"), h("p", {}, t("need_config")))); return; }
    await loadSettings();
    window.addEventListener("hashchange", () => render().catch(fail));
    await render();
  } catch (e) { fail(e); }
})();
function fail(e) {
  console.error(e);
  app.replaceChildren(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_500")), h("p", {}, t("err_generic")), h("a", { class: "btn red", href: "#/" }, t("home"))));
}
