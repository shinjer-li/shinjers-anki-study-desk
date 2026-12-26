/* Shinjer's Study Desk "Look below", for the review screen and the card preview
   (look_below/core.py). Python adds a hidden #sd-lookbelow marker to the answer with
   {signal, space}:
   - signal (flagged notes): a mark at the bottom of the screen while the page goes on below.
   - space (cards Look below covers): step(1) first reveals what's still hidden (AnKing
     one-by-one clozes, Image Occlusion masks), then brings the next filled section (Extra,
     AnKing tabs, {{hint:}} fields, <details>, or the blocks after the answer line) to the
     top of the screen, opening closed tabs that are ticked. A section taller than the screen
     is paged through first. After the last one it goes back to the top. step(-1) goes back
     a section, and at the top hides the last revealed IO mask. Python calls step() for the
     Next / Previous section keys (look_below/keys.py); it never rates.
   A card too short to scroll a section to the top gets blank room at the bottom while
   stepping. Where you are comes from the scroll position, so mouse scrolling in between
   is fine. */
window.studyDeskLookBelow = window.studyDeskLookBelow || (function () {
  "use strict";

  let cfg = null;     // {signal, space} from the marker, or null
  let cfgText = "";
  let sig = null;

  function marker() { return document.getElementById("sd-lookbelow"); }

  function below() {
    const root = document.scrollingElement || document.documentElement;
    return root.scrollHeight - (window.scrollY + window.innerHeight);
  }

  // Dark text on light colors (amber), white on the rest.
  function inkFor(hex) {
    const n = parseInt(hex.slice(1), 16);
    const lum = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
    return lum > 0.62 ? "#1a1a1a" : "#fff";
  }

  // ── the signal ───────────────────────────────────────────────────────────

  function build() {
    if (sig) sig.remove();
    sig = null;
    const s = cfg && cfg.signal;
    if (!s) return;
    sig = document.createElement("div");
    sig.className = "sd-lb sd-lb-" + s.style;
    sig.style.setProperty("--sd-lb", s.color);
    sig.style.setProperty("--sd-lb-ink", inkFor(s.color));
    const label = document.createElement("span");
    label.className = "sd-lb-label";
    if (s.style === "tab" || s.style === "barlabel") label.textContent = s.label;
    else if (s.style === "badge") label.textContent = "↓";
    if (label.textContent) {
      label.title = "Jump down";
      label.addEventListener("click", () => {
        if (cfg && cfg.space) step();
        else window.scrollBy({ top: window.innerHeight * 0.85, behavior: "smooth" });
      });
      sig.appendChild(label);
    }
    document.body.appendChild(sig);
    update();
  }

  function update() {
    if (sig) sig.classList.toggle("on", below() > 4);
  }

  let lastMarker = null;
  function read() {
    const m = marker();
    // A new card (Anki keeps the page and swaps the card in): start a new round.
    if (m !== lastMarker) {
      lastMarker = m;
      reset();
    }
    const text = m ? m.getAttribute("data-cfg") || "" : "";
    if (text === cfgText && (!!sig === !!(cfg && cfg.signal))) return update();
    cfgText = text;
    try { cfg = text ? JSON.parse(text) : null; } catch (e) { cfg = null; }
    build();
  }

  // ── stepping through sections ────────────────────────────────────────────

  const GAP = 10;  // px kept above a section at offset 0, so it never touches the edge
  let jumps = 0;
  let openedByUs = new Set();

  function sp() { return (cfg && cfg.space) || {}; }

  const isShown = (el) => !!(el && el.isConnected && el.getClientRects().length);
  const hasContent = (el) => !!(el.textContent.trim() || el.querySelector("img,svg,video,canvas,iframe"));

  function lineHeight() {
    const el = document.querySelector("#text, .card, #qa") || document.body;
    const st = getComputedStyle(el);
    const lh = parseFloat(st.lineHeight);
    return isNaN(lh) ? parseFloat(st.fontSize) * 1.3 : lh;
  }

  function wanted(name) { return !(sp().tabsOff || []).includes(name); }

  // {el, body, name, kind, closed, open(), close()} in page order.
  function sections() {
    const root = document.getElementById("qa") || document.body;
    const list = [];
    root.querySelectorAll(".hintBtn[data-name]").forEach((b) => {
      const body = b.querySelector("div");
      if (!isShown(b) || !body || !hasContent(body)) return;
      list.push({
        el: b, body, name: b.dataset.name, kind: "tab",
        closed: body.style.display === "none",
        // toggleHintBtn(id, true) opens without AnKing's own scroll.
        open: () => window.toggleHintBtn ? window.toggleHintBtn(b.id, true) : b.querySelector("button").click(),
        close: () => window.toggleHintBtn && body.style.display !== "none" && window.toggleHintBtn(b.id, true),
      });
    });
    root.querySelectorAll("#extra, .extra, #ios-extra").forEach((el) => {
      if (isShown(el) && hasContent(el)) list.push({ el, name: "Extra", kind: "field", closed: false });
    });
    root.querySelectorAll("a.hint").forEach((a) => {
      if (a.closest(".hintBtn")) return;
      const body = a.nextElementSibling;
      if (!body || body.tagName !== "DIV") return;
      const closed = isShown(a);
      list.push({ el: closed ? a : body, body, name: a.textContent.trim() || "Hint", kind: "hint", closed,
        open: () => a.click() });
    });
    root.querySelectorAll("details").forEach((d) => {
      if (!isShown(d)) return;
      const name = (d.querySelector("summary") || d).textContent.trim().slice(0, 40);
      list.push({ el: d, name, kind: "details", closed: !d.open,
        open: () => { d.open = true; }, close: () => { d.open = false; } });
    });
    if (!list.length) {
      // Any other note type: the blocks after the answer line.
      const hr = root.querySelector("hr#answer") || root.querySelector("hr");
      for (let n = hr && hr.nextElementSibling; n; n = n.nextElementSibling) {
        if (/^(SCRIPT|STYLE|BR|HR)$/.test(n.tagName) || !isShown(n) || !hasContent(n)) continue;
        list.push({ el: n, name: "", kind: "block", closed: false });
      }
    }
    list.sort((a, b) => (a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
    return list;
  }

  const docTop = (el) => el.getBoundingClientRect().top + window.scrollY;
  const docBottom = (el) => el.getBoundingClientRect().bottom + window.scrollY;
  // Where a section counts as starting: its title, or with skipTitle an open tab's content.
  const start = (s) => docTop(sp().skipTitle && !s.closed && s.body ? s.body : s.el);
  const maxScroll = () => (document.scrollingElement || document.documentElement).scrollHeight - window.innerHeight;

  // Blank room at the bottom so a section near the end can still come to the top.
  function room(need) {
    let r = document.getElementById("sd-sec-room");
    if (!need) { if (r) r.remove(); return false; }
    if (maxScroll() >= need && !r) return false;
    if (!r) {
      r = document.createElement("div");
      r.id = "sd-sec-room";
      r.setAttribute("aria-hidden", "true");
      document.body.appendChild(r);
    }
    // Tall enough that the page can scroll to `need`; never shrinks while stepping.
    const h = Math.ceil(need + window.innerHeight - docTop(r));
    if (h <= r.offsetHeight) return false;
    r.style.height = h + "px";
    return true;
  }

  function go(y) {
    window.scrollTo({ top: Math.max(0, Math.min(maxScroll(), y)), behavior: "smooth" });
  }

  // ── hidden clozes and masks ──────────────────────────────────────────────
  // AnKing's one-by-one clozes and Image Occlusion masks are both .cloze-hidden until revealed.

  const ioCount = () => {
    const el = document.getElementById("ios-count");
    const m = el && el.textContent.match(/(\d+)\s*\/\s*(\d+)/);
    return m ? { open: +m[1], total: +m[2] } : null;
  };

  function revealNext() {
    const hidden = document.querySelector(".cloze-hidden");
    if (!hidden || !window.studyDeskCard) return false;
    const r = hidden.getBoundingClientRect();
    if (r.bottom < 0 || r.top > window.innerHeight) hidden.scrollIntoView({ block: "center", behavior: "smooth" });
    if (!studyDeskCard.revealNext()) return false;
    const io = ioCount();
    if (sp().showWhere) pill(io ? `Mask · ${io.open}/${io.total}` : "Reveal");
    return true;
  }

  function hideLastMask() {
    const btn = document.querySelector('#ios-bar [data-act="prev"]');
    const io = ioCount();
    if (!btn || btn.hidden || !io || !io.open) return false;
    btn.click();
    if (sp().showWhere) pill(`Mask · ${io.open - 1}/${io.total}`);
    return true;
  }

  function step(dir) {
    if (!cfg || !cfg.space) return null;
    if (dir === -1) return back();
    if (revealNext()) return { what: "reveal" };
    const c = sp();
    const lh = lineHeight();
    const off = (Number(c.offset) || 0) * lh + GAP;
    const y = window.scrollY, vh = window.innerHeight;
    // Closed tabs that aren't ticked are left alone.
    const list = sections().filter((s) => !s.closed || wanted(s.kind === "hint" ? "hint" : s.name));
    const reading = y + off + 2;  // where a section's top lands after a jump

    // Still inside a section that goes on below the screen: page through it first.
    const cur = list.filter((s) => !s.closed && start(s) <= reading).pop();
    if (cur && docBottom(cur.el) > y + vh + 2 && y < maxScroll() - 2) {
      const next = list[list.indexOf(cur) + 1];
      let t = y + vh - 2 * lh;
      if (next && !next.closed) t = Math.min(t, start(next) - off);
      go(t);
      return report(cur, list, "more");
    }

    for (const s of list) {
      if (docTop(s.el) <= reading) continue;
      if (s.closed) {
        s.open();
        openedByUs.add(s.el);
        s.closed = false;
        if (s.kind === "hint") s.el = s.body;  // the link hides itself once clicked
      }
      const t = Math.max(0, start(s) - off);
      jumps++;
      const marked = c.mark && c.mark !== "off" && (c.markWhen === "every" || jumps === 1);
      const move = () => { go(t); if (marked) afterScroll(() => mark(s.el)); };
      // A smooth scroll started in the same frame still stops at the old page end.
      if (room(t)) requestAnimationFrame(() => requestAnimationFrame(move)); else move();
      return report(s, list, "section");
    }

    // Past the last section: back to the top for another round.
    if (c.closeOnReturn) {
      sections().forEach((s) => { if (openedByUs.has(s.el) && s.close) s.close(); });
      openedByUs.clear();
    }
    go(0);
    afterScroll(() => room(0));
    return report(null, list, "top");
  }

  // Back a section: to the start of the one you're in, or the one before; at the top,
  // hide the last revealed mask.
  function back() {
    const off = (Number(sp().offset) || 0) * lineHeight() + GAP;
    const y = window.scrollY;
    if (y <= 2) return hideLastMask() ? { what: "hide" } : report(null, [], "top");
    const list = sections().filter((s) => !s.closed);
    const before = list.filter((s) => Math.max(0, start(s) - off) < y - 2).pop();
    go(before ? start(before) - off : 0);
    return report(before || null, list, before ? "section" : "top");
  }

  function report(s, list, what) {
    const r = { what, name: s ? s.name : "", index: s ? list.indexOf(s) + 1 : 0, total: list.length };
    if (sp().showWhere) pill(what === "top" ? "Top" : `${r.name || "Section"} · ${r.index}/${r.total}` + (what === "more" ? " ↓" : ""));
    return r;
  }

  let pillEl = null, pillTimer = 0;
  function pill(text) {
    if (!pillEl || !pillEl.isConnected) {
      pillEl = document.createElement("div");
      pillEl.className = "sd-sec-pill";
      pillEl.setAttribute("aria-hidden", "true");
      document.body.appendChild(pillEl);
    }
    pillEl.textContent = text;
    pillEl.classList.add("on");
    clearTimeout(pillTimer);
    pillTimer = setTimeout(() => pillEl.classList.remove("on"), 1100);
  }

  // Runs cb once the smooth scroll has settled (scrollend isn't in older Anki builds).
  function afterScroll(cb) {
    let last = -1, still = 0, n = 0;
    (function tick() {
      const y = window.scrollY;
      still = y === last ? still + 1 : 0;
      last = y;
      if (still >= 3 || ++n > 60) cb(); else requestAnimationFrame(tick);
    })();
  }

  // Where the text actually is: AnKing centers it, so the box edge can be far from the words.
  function textBox(el) {
    const r = document.createRange();
    r.selectNodeContents(el);
    const rects = [...r.getClientRects()].filter((x) => x.width > 1 && x.height > 1);
    const all = rects.length ? rects : [el.getBoundingClientRect()];
    const top = Math.min(...all.map((x) => x.top));
    const first = all.filter((x) => x.top < top + lineHeight() * 0.6);
    const box = (xs) => ({
      left: Math.min(...xs.map((x) => x.left)), right: Math.max(...xs.map((x) => x.right)),
      top: Math.min(...xs.map((x) => x.top)), bottom: Math.max(...xs.map((x) => x.bottom)),
    });
    return { all: box(all), first: box(first) };
  }

  let markEl = null;
  function mark(el) {
    if (markEl) markEl.remove();
    const c = sp();
    const b = textBox(el), sy = window.scrollY, vh = window.innerHeight;
    const m = markEl = document.createElement("div");
    m.className = "sd-arrive sd-arrive-" + c.mark;
    m.setAttribute("aria-hidden", "true");
    if (c.markColor) m.style.setProperty("--sd-arrive", c.markColor);
    const line = c.mark === "draw" || c.mark === "glow";
    const f = line ? b.all : b.first;
    const bottom = line ? Math.min(f.bottom, vh - 8) : f.bottom;  // only what's on screen
    Object.assign(m.style, {
      left: f.left + "px", top: f.top + sy + "px",
      width: f.right - f.left + "px", height: Math.max(bottom - f.top, lineHeight()) + "px",
    });
    document.body.appendChild(m);
    m.addEventListener("animationend", (e) => { if (e.target === m) m.remove(); });
  }

  function reset() {
    jumps = 0;
    openedByUs = new Set();
    room(0);
  }

  // ── from Python ──────────────────────────────────────────────────────────

  // After Alt+F or a settings change: show, restyle or remove the signal and stepping.
  function set(next) {
    let m = marker();
    if (next) {
      if (!m) {
        m = document.createElement("div");
        m.id = "sd-lookbelow";
        m.hidden = true;
        (document.getElementById("qa") || document.body).appendChild(m);
      }
      m.setAttribute("data-cfg", JSON.stringify(next));
    } else if (m) {
      m.remove();
    }
    read();
  }

  function start_() {
    // Our own elements coming and going aren't a reason to look again.
    const ours = (n) => n.classList && (n.classList.contains("sd-lb") || n.classList.contains("sd-arrive")
      || n.classList.contains("sd-sec-pill") || n.id === "sd-sec-room");
    const mine = (r) => {
      if (sig && sig.contains(r.target)) return true;
      if (r.type === "childList" && r.target.closest && r.target.closest(".sd-sec-pill")) return true;
      const nodes = [...r.addedNodes, ...r.removedNodes];
      return nodes.length > 0 && nodes.every(ours);
    };
    new MutationObserver((records) => {
      if (records.some((r) => !mine(r))) read();
    }).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-cfg"] });
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    // Images and fonts loading late change how much is below.
    document.addEventListener("load", update, true);
    if (window.ResizeObserver) new ResizeObserver(update).observe(document.body);
    read();
  }

  if (document.body) start_();
  else document.addEventListener("DOMContentLoaded", start_);

  return { set, step, sections };
})();
