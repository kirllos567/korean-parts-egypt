import { configured, loadStrings, loadSettings, applyLang, h, t } from "./lib.js";

// Site B admin: same admin screens as the main shop, on Site B's own database.
const app = document.getElementById("app");
async function render() {
  app.replaceChildren(h("p", { class: "wrap section center muted", role: "status" }, t("loading")));
  const [path, query] = (location.hash.slice(1) || "/admin").split("?");
  const params = new URLSearchParams(query || "");
  const seg = path.split("/").filter(Boolean);
  const admin = await import("./admin.js"), biz = await import("./admin_biz.js");
  admin.setRoute(render); biz.setRoute(render);
  await admin.session();
  const [, page, id] = seg;
  const view = !page ? biz.dashboard(params) : page === "login" ? admin.login() : page === "orders" ? biz.orders(params) : page === "order" ? biz.orderDetail(id, params)
    : page === "customers" ? biz.customers(params) : page === "customer" ? biz.customerDetail(id) : page === "reports" ? biz.reports(params) : page === "invoice" ? biz.invoice(id, params) : page === "audit" ? biz.auditPage() : page === "logins" ? biz.loginsPage()
    : page === "products" ? admin.products(params) : page === "product" ? admin.productForm(id || "new") : page === "inquiries" ? admin.inquiries(params)
    : page === "count" ? admin.count(params) : page === "import" ? admin.importPage() : page === "pages" ? admin.pagesAdmin() : page === "settings" ? admin.settingsPage() : null;
  const el = await view;
  if (el) { app.replaceChildren(el); window.scrollTo(0, 0); }
}
(async () => {
  try {
    await loadStrings(); applyLang();
    if (!configured) return;
    await loadSettings();
    window.addEventListener("hashchange", () => render().catch(console.error));
    await render();
  } catch (e) { console.error(e); app.replaceChildren(h("div", { class: "wrap section empty" }, h("h1", {}, t("err_500")), h("p", {}, t("err_generic")))); }
})();
