/* Shinjer's Study Desk "Look below" signal, for the review screen and the card preview
   (look_below/core.py). Python adds a hidden #sd-lookbelow marker to the answer of a
   flagged note; while it's there and the page goes on below the screen, a signal sits at
   the bottom. space() scrolls the next cut-off text or image to the top of the screen. */
window.studyDeskLookBelow = window.studyDeskLookBelow || (function () {
  "use strict";

  let cfg = null;     // {style, color, label, space, offset} from the marker, or null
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

  function build() {
    if (sig) sig.remove();
    sig = null;
    if (!cfg) return;
    sig = document.createElement("div");
    sig.className = "sd-lb sd-lb-" + cfg.style;
    sig.style.setProperty("--sd-lb", cfg.color);
    sig.style.setProperty("--sd-lb-ink", inkFor(cfg.color));
    const label = document.createElement("span");
    label.className = "sd-lb-label";
    if (cfg.style === "tab" || cfg.style === "barlabel") label.textContent = cfg.label;
    else if (cfg.style === "badge") label.textContent = "↓";
    if (label.textContent) {
      label.title = "Jump down";
      label.addEventListener("click", () => jump());
      sig.appendChild(label);
    }
    document.body.appendChild(sig);
    update();
  }

  function update() {
    if (sig) sig.classList.toggle("on", below() > 4);
  }

  function read() {
    const m = marker();
    const text = m ? m.getAttribute("data-cfg") || "" : "";
    if (text === cfgText && (!!sig === !!text)) return update();
    cfgText = text;
    try { cfg = text ? JSON.parse(text) : null; } catch (e) { cfg = null; }
    build();
  }

  // The top of the first text line or image that's cut off by the bottom of the screen.
  function nextTop() {
    const vh = window.innerHeight;
    const root = document.getElementById("qa") || document.body;
    let best = Infinity;
    const consider = (r) => {
      if (r.height > 0 && r.bottom > vh + 1 && r.top > 1 && r.top < best) best = r.top;
    };
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    const range = document.createRange();
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      if (n.nodeType === 3) {
        if (!n.nodeValue.trim()) continue;
        range.selectNodeContents(n);
        for (const r of range.getClientRects()) consider(r);
      } else if (/^(IMG|SVG|CANVAS|VIDEO|IFRAME|svg)$/.test(n.tagName)) {
        consider(n.getBoundingClientRect());
      }
    }
    return best;
  }

  // Scroll down to what's below. False when already at the bottom.
  function jump() {
    if (below() <= 4) return false;
    const top = nextTop();
    // The offset leaves that much of what you just read above the next line.
    const offset = cfg && cfg.offset != null ? Number(cfg.offset) : 8;
    let target = window.scrollY + (top === Infinity ? window.innerHeight * 0.85 : top - offset);
    if (target <= window.scrollY + 1) target = window.scrollY + window.innerHeight * 0.85;
    window.scrollTo({ top: target, behavior: "smooth" });
    return true;
  }

  // Python's Space/Enter: scroll if there's more below, else let the key rate the card.
  function space() {
    return !!(cfg && cfg.space && jump());
  }

  // From Python after Alt+F or a settings change: show, restyle or remove the signal.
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

  function start() {
    // Our own signal coming and going isn't a reason to look again.
    const mine = (r) => {
      if (sig && sig.contains(r.target)) return true;
      const nodes = [...r.addedNodes, ...r.removedNodes];
      return nodes.length > 0 && nodes.every((n) => n.classList && n.classList.contains("sd-lb"));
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

  if (document.body) start();
  else document.addEventListener("DOMContentLoaded", start);

  return { set, space, jump };
})();
