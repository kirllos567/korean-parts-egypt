// Works out which car a part is for from its name, so the catalogue can group parts under one header per car.
// A part that names several cars (e.g. "جتس وفيرنا") is listed under the first car in its name.
const fold = (s) => String(s || "").toLowerCase().replace(/[أإآ]/g, "ا").replace(/ى/g, "ي").replace(/ة/g, "ه");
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
  ["كريتا", /كريتا|creta/],
];
export const OTHER_CAR = "قطع عامة / موديل مش محدد";
export function carOf(name) {
  const n = fold(name);
  let best = null, at = Infinity;
  for (const [label, re] of CARS) { const m = re.exec(n); if (m && m.index < at) { at = m.index; best = label; } }
  return best || OTHER_CAR;
}
// Groups products by car: biggest group first, "other" last; the order inside each group is kept as given.
export function groupByCar(items, nameOf) {
  const map = new Map();
  for (const p of items) { const c = carOf(nameOf(p)); (map.get(c) || map.set(c, []).get(c)).push(p); }
  return [...map.entries()].sort((a, b) => (a[0] === OTHER_CAR) - (b[0] === OTHER_CAR) || b[1].length - a[1].length || a[0].localeCompare(b[0], "ar"));
}

// Search: a customer who types a car name, in any common spelling (Arabic or English), gets every part of that car.
// Terms are written in the same folded form the database search column uses.
const CAR_TERMS = [
  ["النتر", "الانتر", "elantra"], ["اكسنت", "اكسينت", "accent"], ["فيرنا", "verna"], ["اتوس", "atos"], ["اكسيل", "excel"],
  ["توسان", "tucson"], ["سوناتا", "sonata"], ["ماتريكس", "matrix"], ["لانوس", "lanos"], ["نوبيرا", "nubira"],
  ["سيراتو", "سوراتو", "cerato"], ["كارينز", "كارنز", "carens"], ["جتس", "جتز", "getz"], ["سبورتاج", "sportage", "sportag"],
  ["بيكانتو", "picanto"], ["افيو", "aveo"], ["اوبترا", "optra"], ["تيفولي", "tivoli"], ["سولاريس", "solaris"], ["كريتا", "creta"],
];
// Returns every spelling to search for when the typed word is a car name (3+ letters), or null for an ordinary word.
export function carSearchTerms(word) {
  const w = fold(word).replace(/^ال(?=\w)/, (m) => m);
  if (w.length < 3) return null;
  const bare = w.replace(/^ال/, "");
  const hit = CAR_TERMS.find((g) => g.some((a) => w.includes(a) || a.includes(w) || bare === a.replace(/^ال/, "") || (bare.length >= 3 && a.replace(/^ال/, "").startsWith(bare))));
  return hit ? [...hit] : null;
}
