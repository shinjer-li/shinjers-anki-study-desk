/* Shinjer's Study Desk page core: boot, tab switching, data in, commands out, theme,
   helpers. See web/README.md for the contract. */
window.desk = window.desk || {};

(function () {
  // Fallback only: Python sends each tab's icon in boot.tabs.
  const TAB_ICONS = { study_day: "calendar", trouble: "flame", keyboard: "keyboard", settings: "gear" };
  const ZOOM_STEPS = [0.8, 0.9, 1, 1.1, 1.25, 1.4, 1.5];
  const renderers = {};
  let tabs = [];
  let active = null;
  let appearance = { mode: "light", theme: "slate", zoom: 1 };
  let night = false;
  const tops = {}; // tab id -> its top-bar extras, see desk.setTop

  desk.state = {};

  // ── commands out ──────────────────────────────────────────────────────────
  // Anki defines pycmd only once its Qt web channel connects, which can be
  // after DOMContentLoaded, so hold messages until then. Outside Anki (the
  // preview) there's no `qt` object and messages just go to the console.
  const queue = [];
  function post(msg) {
    if (typeof window.pycmd === "function") window.pycmd(msg);
    else if (window.qt) {
      queue.push(msg);
      if (queue.length === 1) flush();
    } else console.log("[pycmd]", msg);
  }
  function flush() {
    if (typeof window.pycmd !== "function") return setTimeout(flush, 20);
    while (queue.length) window.pycmd(queue.shift());
  }
  desk.send = function (tab, cmd, arg) {
    let a = arg;
    if (a === undefined || a === null) a = "";
    else if (typeof a === "object") a = JSON.stringify(a);
    post(`${tab}:${cmd}:${a}`);
  };

  // ── helpers ───────────────────────────────────────────────────────────────
  desk.esc = function (s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  };
  desk.num = function (n, digits = 0) {
    if (n == null || n === "" || isNaN(n)) return "";
    return Number(n).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  };
  desk.flag = function (f) {
    if (f === "H" || f === "h") return '<span class="flag h" title="Above your usual range">H</span>';
    if (f === "L" || f === "l") return '<span class="flag l" title="Below your usual range">L</span>';
    return "";
  };
  desk.rangeBar = function (value, range, max) {
    const v = Number(value) || 0;
    let top = Number(max);
    if (!(top > 0)) top = Math.max(v, range ? Number(range[1]) : 0, 1);
    const pct = (x) => (Math.max(0, Math.min(1, x / top)) * 100).toFixed(1) + "%";
    let cls = "rb", band = "";
    if (range && range.length === 2) {
      const lo = Number(range[0]), hi = Number(range[1]);
      band = `<span class="band" style="--lo:${pct(lo)};--hi:${pct(hi)}"></span>`;
      if (v > hi) cls += " h";
      else if (v < lo) cls += " l";
    }
    return `<span class="${cls}" aria-hidden="true">${band}<span class="mk" style="--v:${pct(v)}"></span></span>`;
  };

  // ── tabs ──────────────────────────────────────────────────────────────────
  desk.register = function (id, spec) { renderers[id] = spec; };

  function panel(id) { return document.getElementById("tab-" + id); }

  function stateHtml(kind, title, msg) {
    if (kind === "loading") return `<div class="loading" role="status">${desk.esc(title || "Loading…")}</div>`;
    return `<div class="error" role="alert">${desk.icon("alert")}<h2>${desk.esc(title)}</h2>` +
      (msg ? `<pre>${desk.esc(msg)}</pre>` : "") + "</div>";
  }

  function focusKey(el) {
    const a = document.activeElement;
    if (!a || a === document.body || !el.contains(a)) return null;
    if (a.id) return "#" + CSS.escape(a.id);
    for (const attr of ["data-focus", "data-cmd", "data-key"]) {
      const v = a.getAttribute(attr);
      if (v != null) return `[${attr}="${CSS.escape(v)}"]`;
    }
    return null;
  }

  function draw(id) {
    const el = panel(id);
    if (!el) return;
    const spec = renderers[id];
    const content = document.querySelector(".content");
    const scroll = content ? content.scrollTop : 0;
    const fk = focusKey(el);
    try {
      if (!spec || typeof spec.render !== "function") throw new Error(`No page code is registered for "${id}".`);
      spec.render(el, desk.state[id]);
    } catch (err) {
      console.error(err);
      el.innerHTML = stateHtml("error", "This tab couldn't be drawn.", (err && err.message) || String(err));
    }
    if (id === active && content) content.scrollTop = scroll;
    if (fk) {
      const again = el.querySelector(fk);
      if (again) again.focus({ preventScroll: true });
    }
  }

  function select(id) {
    if (!panel(id)) return false;
    active = id;
    for (const t of tabs) {
      const p = panel(t.id);
      if (p) p.hidden = t.id !== id;
    }
    const title = document.querySelector(".top-title");
    const t = tabs.find((x) => x.id === id);
    if (title && t) title.textContent = t.title;
    drawTop();
    document.querySelectorAll(".rail .tab[data-tab]").forEach((b) => {
      if (b.dataset.tab === id) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    const content = document.querySelector(".content");
    if (content) content.scrollTop = 0;
    if (!(id in desk.state)) panel(id).innerHTML = stateHtml("loading");
    return true;
  }

  desk.show = function (id) { select(id); };

  // ── top bar extras ────────────────────────────────────────────────────────
  // A tab can put things in the top bar: `left` after the title (the deck
  // button), `right` before zoom (the date, its actions). Shown only while
  // that tab is open.
  function drawTop() {
    const t = tops[active] || {};
    const left = document.querySelector(".top-l"), right = document.querySelector(".top-x");
    if (left) left.innerHTML = t.left || "";
    if (right) right.innerHTML = t.right || "";
  }
  desk.setTop = function (id, left, right) {
    tops[id] = { left, right };
    if (id === active) drawTop();
  };
  // The quiet deck button and the date, as Study Day and Trouble use them.
  desk.deckButton = function (name, cmd) {
    return `<button type="button" class="top-deck" data-cmd="${desk.esc(cmd)}" title="Choose decks">` +
      `${desk.icon("layers")}<span>${desk.esc(name)}</span>${desk.icon("chevdown")}</button>`;
  };
  desk.topDate = function (s) {
    return s ? `<span class="top-date">${desk.esc(s)}</span>` : "";
  };

  desk.open = function (id) {
    if (id === active) return;
    if (select(id)) post(`desk:open:${id}`);
  };

  desk.receive = function (id, data) {
    const first = !(id in desk.state);
    desk.state[id] = data;
    draw(id);
    if (first) desk.repaint();
  };

  desk.patch = function (id, part) {
    const cur = desk.state[id];
    desk.state[id] = cur && typeof cur === "object" ? Object.assign({}, cur, part) : part;
    // A tab can redraw just the part that changed; it returns true if it did.
    const spec = renderers[id], el = panel(id);
    if (spec && typeof spec.patch === "function" && el && spec.patch(el, desk.state[id], part)) return;
    draw(id);
  };

  desk.fail = function (id, msg) {
    const el = panel(id);
    if (el) el.innerHTML = stateHtml("error", "Something went wrong loading this tab.", msg);
  };

  // ── appearance ────────────────────────────────────────────────────────────
  function isDark() {
    return appearance.mode === "dark" || (appearance.mode === "auto" && night);
  }

  function applyLook() {
    const root = document.documentElement;
    const dark = isDark();
    if (dark) root.setAttribute("data-dark", "1");
    else root.removeAttribute("data-dark");
    root.setAttribute("data-theme", appearance.theme || "slate");
    root.style.setProperty("--zoom", appearance.zoom || 1);
    const zv = document.querySelector(".zoom .zv");
    if (zv) zv.textContent = Math.round((appearance.zoom || 1) * 100) + "%";
    const btn = document.querySelector(".mode-toggle");
    if (btn) {
      const label = dark ? "Switch to light" : "Switch to dark";
      btn.innerHTML = `<span class="ico">${desk.icon(dark ? "sun" : "moon")}</span><span class="tab-t">${dark ? "Light" : "Dark"}</span>`;
      btn.title = label;
      btn.setAttribute("aria-label", label);
    }
  }

  desk.appearance = function () { return Object.assign({ dark: isDark() }, appearance); };

  desk.setAppearance = function (a) {
    appearance = Object.assign({}, appearance, a || {});
    applyLook();
  };

  desk.setNight = function (on) {
    night = !!on;
    applyLook();
  };

  // ── zoom ──────────────────────────────────────────────────────────────────
  // Scales the root size, so every rem-sized thing grows together. Saved in
  // the add-on config (appearance.zoom), like the theme.
  let zoomTimer = null;
  desk.setZoom = function (z) {
    z = Math.min(1.5, Math.max(0.8, Math.round(Number(z) * 100) / 100 || 1));
    if (z === appearance.zoom) return;
    appearance.zoom = z;
    applyLook();
    if (window.charts) charts.redraw();
    desk.repaint();
    clearTimeout(zoomTimer);
    zoomTimer = setTimeout(() => post(`desk:pref:zoom:${z}`), 300);
  };
  desk.zoomStep = function (dir) {
    const z = appearance.zoom || 1;
    const next = dir > 0 ? ZOOM_STEPS.find((s) => s > z + 0.001)
      : ZOOM_STEPS.slice().reverse().find((s) => s < z - 0.001);
    if (next) desk.setZoom(next);
  };

  // ── draggable column divider ──────────────────────────────────────────────
  // desk.split(box, key, def): `box` is a grid whose middle column is a
  // .split element; this sets --split (the first column's % of the width),
  // remembers it per key in this browser, and resets on double-click or Home.
  // A tab calls it after each render; binding happens once per element.
  const store = {
    get(k) { try { return localStorage.getItem("desk." + k); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem("desk." + k, v); } catch (e) { /* no storage */ } },
  };
  desk.split = function (box, key, def, min = 25, max = 75) {
    const bar = box && box.querySelector(":scope > .split");
    if (!bar) return;
    const apply = (pct) => {
      pct = Math.min(max, Math.max(min, pct));
      box.style.setProperty("--split", pct.toFixed(1) + "%");
      bar.setAttribute("aria-valuenow", Math.round(pct));
      return pct;
    };
    let pct = apply(parseFloat(store.get("split." + key)) || def);
    if (bar._split) return;
    bar._split = true;
    bar.setAttribute("role", "separator");
    bar.setAttribute("aria-orientation", "vertical");
    bar.setAttribute("aria-valuemin", min);
    bar.setAttribute("aria-valuemax", max);
    bar.tabIndex = 0;
    bar.title = "Drag to resize · double-click to reset";
    const save = () => store.set("split." + key, pct.toFixed(1));
    bar.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      bar.setPointerCapture(e.pointerId);
      bar.classList.add("drag");
      document.body.classList.add("resizing");
      const r = box.getBoundingClientRect();
      const move = (ev) => { pct = apply(((ev.clientX - r.left) / r.width) * 100); };
      const up = () => {
        bar.classList.remove("drag");
        document.body.classList.remove("resizing");
        bar.removeEventListener("pointermove", move);
        save();
      };
      bar.addEventListener("pointermove", move);
      bar.addEventListener("pointerup", up, { once: true });
      bar.addEventListener("pointercancel", up, { once: true });
    });
    bar.addEventListener("dblclick", () => { pct = apply(def); save(); });
    bar.addEventListener("keydown", (e) => {
      const d = { ArrowLeft: -2, ArrowRight: 2 }[e.key];
      if (d) pct = apply(pct + d);
      else if (e.key === "Home") pct = apply(def);
      else return;
      e.preventDefault();
      save();
    });
  };

  desk.toggleMode = function () {
    const mode = isDark() ? "light" : "dark";
    desk.setAppearance({ mode });
    post(`desk:pref:mode:${mode}`);
    if (desk.state.settings && desk.state.settings.appearance) {
      desk.state.settings.appearance.mode = mode;
      if (active === "settings") draw("settings");
    }
  };

  // ── repaint ───────────────────────────────────────────────────────────────
  // Qt's web view sometimes misses a frame when the window opens or resizes,
  // leaving the content blank until you scroll. Re-layering the scroll area
  // makes it draw again; do it now and once more after the window settles.
  let repaintTimer = null;
  function nudge() {
    const content = document.querySelector(".content");
    if (!content) return;
    content.style.transform = "translateZ(0)";
    requestAnimationFrame(() => requestAnimationFrame(() => { content.style.transform = ""; }));
  }
  desk.repaint = function () {
    requestAnimationFrame(nudge);
    clearTimeout(repaintTimer);
    repaintTimer = setTimeout(nudge, 350);
  };
  window.addEventListener("resize", desk.repaint);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) desk.repaint(); });

  // ── boot ──────────────────────────────────────────────────────────────────
  function tabButton(t) {
    const icon = desk.icon(t.icon) || desk.icon(TAB_ICONS[t.id]) || desk.icon("list");
    // The rail is narrow: "Trouble Spots" shows as "Trouble".
    const label = t.id === "trouble" ? "Trouble" : t.title;
    return `<button type="button" class="tab" data-tab="${desk.esc(t.id)}" title="${desk.esc(t.title)}">` +
      `<span class="ico">${icon}</span><span class="tab-t">${desk.esc(label)}</span></button>`;
  }

  desk.boot = function (b) {
    tabs = (b && b.tabs) || [];
    appearance = Object.assign({ mode: "light", theme: "slate", zoom: 1 }, (b && b.appearance) || {});
    night = !!(b && b.night);

    const main = tabs.filter((t) => t.id !== "settings");
    const settings = tabs.find((t) => t.id === "settings");
    const railTabs = document.querySelector(".rail-tabs");
    const railFoot = document.querySelector(".rail-foot");
    if (railTabs) railTabs.innerHTML = main.map(tabButton).join("");
    if (railFoot) {
      railFoot.innerHTML = '<button type="button" class="tab mode-toggle"><span class="ico"></span><span class="tab-t"></span></button>' +
        (settings ? tabButton(settings) : "");
    }
    const topR = document.querySelector(".top-r");
    if (topR) {
      topR.innerHTML = `<span class="top-x"></span><span class="zoom" role="group" aria-label="Zoom">` +
        `<button type="button" class="zb" data-zoom="-1" title="Zoom out (Ctrl −)" aria-label="Zoom out">${desk.icon("minus")}</button>` +
        `<button type="button" class="zv" data-zoom="0" title="Reset zoom (Ctrl 0)">100%</button>` +
        `<button type="button" class="zb" data-zoom="1" title="Zoom in (Ctrl +)" aria-label="Zoom in">${desk.icon("plus")}</button></span>`;
    }

    const content = document.querySelector(".content");
    if (content) {
      content.innerHTML = tabs.map((t) =>
        `<section id="tab-${desk.esc(t.id)}" class="tab-panel" aria-label="${desk.esc(t.title)}" hidden></section>`
      ).join("");
    }
    desk.state = {};
    for (const k of Object.keys(tops)) delete tops[k];
    active = null;
    applyLook();
    const start = tabs.some((t) => t.id === b.active) ? b.active : (tabs[0] && tabs[0].id);
    if (start) select(start);
  };

  // ── menus ─────────────────────────────────────────────────────────────────
  // <span class="menu-wrap"><button data-menu>…</button><div class="menu" hidden>
  // items with data-cmd</div></span>: click opens it; a pick, a click
  // elsewhere or Escape closes it.
  function closeMenus(except) {
    document.querySelectorAll(".menu:not([hidden])").forEach((m) => {
      if (m === except) return;
      m.hidden = true;
      const b = m.parentElement.querySelector("[data-menu]");
      if (b) b.setAttribute("aria-expanded", "false");
    });
  }
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeMenus(); });

  // ── events ────────────────────────────────────────────────────────────────
  document.addEventListener("click", (e) => {
    const mb = e.target.closest("[data-menu]");
    const menu = mb && mb.parentElement.querySelector(".menu");
    closeMenus(menu);
    if (menu) {
      menu.hidden = !menu.hidden;
      mb.setAttribute("aria-expanded", String(!menu.hidden));
      return;
    }
    const tabBtn = e.target.closest(".rail .tab");
    if (tabBtn) {
      if (tabBtn.classList.contains("mode-toggle")) desk.toggleMode();
      else if (tabBtn.dataset.tab) desk.open(tabBtn.dataset.tab);
      return;
    }
    const zb = e.target.closest(".zoom [data-zoom]");
    if (zb) {
      const dir = Number(zb.dataset.zoom);
      if (dir) desk.zoomStep(dir);
      else desk.setZoom(1);
      return;
    }
    const c = e.target.closest("[data-cmd]");
    if (c && !c.disabled && c.getAttribute("aria-disabled") !== "true") {
      e.preventDefault();
      post(c.getAttribute("data-cmd"));
    }
  });

  // Up/Down moves between rail tabs.
  document.addEventListener("keydown", (e) => {
    if (!e.target.closest || !e.target.closest(".rail") || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
    const btns = Array.from(document.querySelectorAll(".rail .tab"));
    const i = btns.indexOf(e.target.closest(".tab"));
    if (i < 0) return;
    e.preventDefault();
    btns[(i + (e.key === "ArrowDown" ? 1 : btns.length - 1)) % btns.length].focus();
  });

  // Ctrl +, Ctrl −, Ctrl 0 and Ctrl + wheel zoom the page.
  document.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey) || e.altKey || e.defaultPrevented) return;
    if (e.key === "=" || e.key === "+") desk.zoomStep(1);
    else if (e.key === "-" || e.key === "_") desk.zoomStep(-1);
    else if (e.key === "0") desk.setZoom(1);
    else return;
    e.preventDefault();
  });
  let wheelAt = 0;
  document.addEventListener("wheel", (e) => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    const now = Date.now();
    if (now - wheelAt < 120) return; // one step per notch, not per trackpad event
    wheelAt = now;
    desk.zoomStep(e.deltaY < 0 ? 1 : -1);
  }, { passive: false });

  document.addEventListener("DOMContentLoaded", () => post("desk:ready"));
})();
