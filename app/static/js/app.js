// Progressive enhancement only: every feature also works as a plain form submit.
(() => {
  "use strict";
  const desktop = window.matchMedia("(min-width: 981px)").matches;
  if (desktop) document.querySelectorAll("details[data-open-desktop]").forEach(d => d.open = true);

  document.querySelectorAll("[data-autosubmit]").forEach(el => el.addEventListener("change", () => {
    (el.dataset.reset || "").split(",").forEach(n => { const f = el.form.elements[n]; if (f) f.disabled = true; });
    el.form.submit();
  }));

  document.querySelectorAll("[data-filter-models]").forEach(brand => {
    const model = document.getElementById(brand.dataset.filterModels);
    const all = [...model.options].map(o => o.cloneNode(true));
    const apply = () => {
      const current = model.value;
      model.replaceChildren(...all.filter(o => !o.dataset.brand || !brand.value || o.dataset.brand === brand.value).map(o => o.cloneNode(true)));
      model.value = [...model.options].some(o => o.value === current) ? current : "";
    };
    brand.addEventListener("change", apply);
    apply();
  });

  document.querySelectorAll("[data-recalculate]").forEach(el => el.addEventListener("change", () => {
    const flag = Object.assign(document.createElement("input"), { type: "hidden", name: "recalculate", value: "1" });
    el.form.append(flag);
    el.form.submit();
  }));

  document.querySelectorAll("[data-confirm]").forEach(el => el.addEventListener("click", e => {
    if (!window.confirm(el.dataset.confirm)) e.preventDefault();
  }));

  document.querySelectorAll("[data-select-all]").forEach(all => all.addEventListener("change", () =>
    all.closest("table").querySelectorAll('input[name="ids"]').forEach(box => box.checked = all.checked)));

  document.querySelectorAll("[data-image]").forEach(btn => btn.addEventListener("click", () => {
    document.getElementById("main-image").src = btn.dataset.image;
  }));

  document.querySelectorAll("input[data-suggest]").forEach(input => {
    const list = input.form.querySelector(".suggest");
    let timer, seq = 0;
    const hide = () => { list.hidden = true; list.replaceChildren(); };
    input.addEventListener("input", () => {
      clearTimeout(timer);
      const q = input.value.trim();
      if (q.length < 2) return hide();
      timer = setTimeout(async () => {
        const mine = ++seq;
        try {
          const rows = await (await fetch(input.dataset.suggest + "?q=" + encodeURIComponent(q))).json();
          if (mine !== seq) return;
          list.replaceChildren(...rows.map(r => {
            const li = document.createElement("li"), a = document.createElement("a"), name = document.createElement("span"), num = document.createElement("bdi");
            a.href = r.url; name.textContent = r.name; num.textContent = r.oem; num.dir = "ltr";
            a.append(name, num); li.append(a); return li;
          }));
          list.hidden = rows.length === 0;
        } catch { hide(); }
      }, 220);
    });
    document.addEventListener("click", e => { if (!input.form.contains(e.target)) hide(); });
    input.addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
  });
})();
