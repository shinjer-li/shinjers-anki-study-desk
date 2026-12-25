/* Look below tab: the signal on flagged answers, its style, color and label. */
(function () {
  function send(cmd, arg) { desk.send("look_below", cmd, arg); }
  function set(key, value) { send("set", { key, value }); }

  function row(label, hint, control) {
    return `<div class="lb-row"><div class="lb-text"><div class="lb-label">${desk.esc(label)}</div>` +
      (hint ? `<div class="hint">${hint}</div>` : "") +
      `</div><div class="lb-ctl">${control}</div></div>`;
  }

  function sw(key, on, label) {
    return `<button type="button" class="sw-t" role="switch" data-sw="${key}" data-focus="lb-${key}" ` +
      `aria-checked="${!!on}" aria-label="${desk.esc(label)}"></button>`;
  }

  function keys(list) {
    return list && list.length
      ? list.map((k) => `<kbd>${desk.esc(k)}</kbd>`).join(" ")
      : `<span class="hint">no key</span>`;
  }

  // Dark text on light colors, white on the rest (same rule as the card page).
  function inkFor(hex) {
    const n = parseInt(hex.slice(1), 16);
    const lum = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
    return lum > 0.62 ? "#1a1a1a" : "#fff";
  }

  function signal(style, label) {
    if (style === "tab" || style === "barlabel") return `<span class="sd-lb-label">${desk.esc(label)}</span>`;
    if (style === "badge") return `<span class="sd-lb-label">↓</span>`;
    return "";
  }

  // A tiny answer with the signal at the bottom, in the picked color.
  function tile(id, name, d) {
    return `<button type="button" class="lb-tile" data-style="${id}" aria-pressed="${id === d.style}">` +
      `<span class="lb-mini" aria-hidden="true"><i class="lb-l w1"></i><i class="lb-l w2"></i><i class="lb-hr"></i><i class="lb-l w3"></i>` +
      `<span class="sd-lb sd-lb-${id}">${signal(id, d.label)}</span></span>` +
      `<span class="lb-name">${desk.esc(name)}</span></button>`;
  }

  function render(el, d) {
    if (!d) return;
    const custom = !d.colors.includes(d.color.toLowerCase());
    const swatches = d.colors.map((c) =>
      `<button type="button" class="lb-sw" data-color="${c}" style="--c:${c}" aria-label="${c}" ` +
      `aria-pressed="${c === d.color.toLowerCase()}"></button>`).join("") +
      `<label class="lb-sw lb-custom" aria-pressed="${custom}" style="--c:${custom ? d.color : "transparent"}" title="Any color">` +
      `<input type="color" value="${desk.esc(d.color)}" data-input="color" aria-label="Any color">+</label>`;
    const labelUsed = d.style === "tab" || d.style === "barlabel";

    el.innerHTML = `<div class="lb-wrap" style="--sd-lb:${d.color};--sd-lb-ink:${inkFor(d.color)}">` +
      `<p class="lede">Flag a note and its answer shows a signal while there's more further down.</p>` +

      `<section class="lb-section"><div class="lb-card">` +
      row("Show the signal", "On the answer side of flagged notes. It fades once you scroll to the bottom.",
        sw("enabled", d.enabled, "Show the signal")) +
      row("Space jumps down first", "On a flagged answer, Space (or Enter) scrolls the next cut-off text or image " +
        "to the top of the screen. At the bottom it rates the card as usual.",
        sw("space", d.space, "Space jumps down first")) +
      row("Jump offset", "How much of what you just read stays on screen above the next line after a jump. " +
        "Raise it to keep more context, or set 0 to put the next line right at the top.",
        `<input class="lb-in lb-num num" type="number" data-input="offset" min="0" max="400" step="10" ` +
        `value="${desk.esc(d.offset)}"${d.space ? "" : " disabled"} aria-label="Jump offset in pixels"><span class="hint">px</span>`) +
      row("Flag or unflag a note", `Review: ${keys(d.keys.review)} &nbsp; Add, Edit and Browse: ${keys(d.keys.editor)}. ` +
        "Press again to unflag. Browse also has Notes › Look below on/off for several notes.",
        `<button type="button" class="btn sm" data-cmd="keyboard">Change keys…</button>`) +
      row("Tag", `${desk.num(d.count)} note${d.count === 1 ? "" : "s"} flagged. Renaming moves them to the new tag.`,
        `<input class="lb-in" type="text" data-input="tag" value="${desk.esc(d.tag)}" spellcheck="false" aria-label="Tag">` +
        `<button type="button" class="btn sm" data-cmd="browse"${d.count ? "" : " disabled"}>Browse</button>`) +
      `</div></section>` +

      `<section class="lb-section"><h2>Style</h2><div class="lb-card">` +
      `<div class="lb-row lb-tiles">${d.styles.map(([id, name]) => tile(id, name, d)).join("")}</div>` +
      row("Color", "", `<div class="lb-swatches">${swatches}</div>`) +
      row("Label", labelUsed ? "" : "Shown by Tab and Bar + label.",
        `<input class="lb-in" type="text" data-input="label" maxlength="30" value="${desk.esc(d.label)}"` +
        `${labelUsed ? "" : " disabled"} aria-label="Label">`) +
      `</div></section></div>`;
    bind(el);
  }

  function bind(el) {
    if (el.dataset.bound) return;
    el.dataset.bound = "1";
    el.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b || !el.contains(b)) return;
      if (b.dataset.sw) {
        const on = b.getAttribute("aria-checked") !== "true";
        b.setAttribute("aria-checked", String(on));
        set(b.dataset.sw, on);
      } else if (b.dataset.style) set("style", b.dataset.style);
      else if (b.dataset.color) set("color", b.dataset.color);
      else if (b.dataset.cmd) send(b.dataset.cmd, "");
    });
    // Text fields save when you press Enter or leave them.
    el.addEventListener("change", (e) => {
      const i = e.target.closest("[data-input]");
      if (i) set(i.dataset.input, i.value);
    });
    el.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && e.target.matches("input.lb-in")) e.target.blur();
    });
    // The style tiles follow the label as you type.
    el.addEventListener("input", (e) => {
      if (e.target.dataset.input !== "label") return;
      el.querySelectorAll(".sd-lb-tab .sd-lb-label, .sd-lb-barlabel .sd-lb-label")
        .forEach((s) => { s.textContent = e.target.value; });
    });
  }

  desk.register("look_below", { render });
})();
