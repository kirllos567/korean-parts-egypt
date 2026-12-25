/*
 * motion.js — the car buttons grow as the mouse comes close, and light follows it (B2).
 * It only sets three numbers on each button (--near, --mx, --my); style.css decides how that looks.
 */
(function () {
    var box = document.getElementById("makerStrip");
    if (!box || !window.matchMedia("(hover: hover)").matches || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    var REACH = 190, waiting = false, x = 0, y = 0, inside = false;

    function update() {
        waiting = false;
        var origin = box.getBoundingClientRect();
        Array.from(box.children).map(function (b) {      // read all positions first, then write: no stutter
            // offsetLeft/Top ignore the growing itself, so a button never runs away from the mouse
            return { b: b, l: x - origin.left - b.offsetLeft, t: y - origin.top - b.offsetTop, w: b.offsetWidth, h: b.offsetHeight };
        }).forEach(function (k) {
            var d = Math.hypot(k.l - k.w / 2, (k.t - k.h / 2) * 1.5), n = inside ? Math.max(0, 1 - d / REACH) : 0;
            k.b.style.setProperty("--near", (n * n * (3 - 2 * n)).toFixed(3));
            k.b.style.setProperty("--mx", k.l + "px"); k.b.style.setProperty("--my", k.t + "px");
        });
    }
    function ask() { if (!waiting) { waiting = true; requestAnimationFrame(update); } }
    box.addEventListener("pointermove", function (e) { x = e.clientX; y = e.clientY; inside = true; ask(); });
    box.addEventListener("pointerleave", function () { inside = false; ask(); });
})();
