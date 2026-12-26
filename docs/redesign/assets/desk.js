/* Study Desk redesign: the only two behaviours the mockups need.
   The pages are complete without this file; it adds the draggable column
   divider and the zoom control. Both remember their value per browser. */
(function () {
  "use strict";
  const root = document.documentElement;
  const store = {
    get(k) { try { return localStorage.getItem("sd." + k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem("sd." + k, v); } catch (e) { /* private window */ } },
  };

  // ── Zoom: scales --root, so every rem-sized thing grows together ──────────
  const STEPS = [0.8, 0.9, 1, 1.1, 1.25, 1.4, 1.5];
  let zoom = parseFloat(store.get("zoom")) || 1;

  function setZoom(z) {
    zoom = Math.min(1.5, Math.max(0.8, Math.round(z * 100) / 100));
    root.style.setProperty("--zoom", zoom);
    document.querySelectorAll("[data-zoom-reset]").forEach((b) => { b.textContent = Math.round(zoom * 100) + "%"; });
    store.set("zoom", zoom);
  }
  function step(dir) {
    const next = dir > 0 ? STEPS.find((s) => s > zoom + 0.001) : [...STEPS].reverse().find((s) => s < zoom - 0.001);
    if (next) setZoom(next);
  }

  // ── Column divider ────────────────────────────────────────────────────────
  function initSplit(panes) {
    const bar = panes.querySelector(".split");
    if (!bar) return;
    const key = "split." + panes.dataset.split;
    const MIN = 25, MAX = 75, DEFAULT = 53;
    const apply = (pct) => {
      pct = Math.min(MAX, Math.max(MIN, pct));
      panes.style.setProperty("--split", pct.toFixed(1) + "%");
      bar.setAttribute("aria-valuenow", Math.round(pct));
      return pct;
    };
    let pct = apply(parseFloat(store.get(key)) || DEFAULT);

    bar.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      bar.setPointerCapture(e.pointerId);
      bar.classList.add("drag");
      document.body.classList.add("resizing");
      const box = panes.getBoundingClientRect();
      const move = (ev) => { pct = apply(((ev.clientX - box.left) / box.width) * 100); };
      const up = () => {
        bar.classList.remove("drag");
        document.body.classList.remove("resizing");
        bar.removeEventListener("pointermove", move);
        store.set(key, pct);
      };
      bar.addEventListener("pointermove", move);
      bar.addEventListener("pointerup", up, { once: true });
      bar.addEventListener("pointercancel", up, { once: true });
    });
    bar.addEventListener("dblclick", () => { pct = apply(DEFAULT); store.set(key, pct); });
    bar.addEventListener("keydown", (e) => {
      const d = { ArrowLeft: -2, ArrowRight: 2 }[e.key];
      if (d) { e.preventDefault(); pct = apply(pct + d); store.set(key, pct); }
      if (e.key === "Home" || e.key === "Enter") { pct = apply(DEFAULT); store.set(key, pct); }
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    setZoom(zoom);
    document.querySelectorAll("[data-zoom-step]").forEach((b) =>
      b.addEventListener("click", () => step(+b.dataset.zoomStep)));
    document.querySelectorAll("[data-zoom-reset]").forEach((b) => b.addEventListener("click", () => setZoom(1)));
    document.addEventListener("keydown", (e) => {
      if (!(e.ctrlKey || e.metaKey)) return;
      if (e.key === "=" || e.key === "+") { e.preventDefault(); step(1); }
      else if (e.key === "-") { e.preventDefault(); step(-1); }
      else if (e.key === "0") { e.preventDefault(); setZoom(1); }
    });
    document.addEventListener("wheel", (e) => {
      if (!e.ctrlKey) return;
      e.preventDefault();
      step(e.deltaY < 0 ? 1 : -1);
    }, { passive: false });
    document.querySelectorAll("[data-split]").forEach(initSplit);
  });
})();
