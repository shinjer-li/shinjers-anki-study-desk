/* Look below tab: Next section on the answer side (key, decks, cards, tabs, offset, arrival
   mark), and the flag's signal (style, color, label, tag). */
(function () {
  const esc = (s) => desk.esc(s);
  function send(cmd, arg) { desk.send("look_below", cmd, arg); }
  function set(key, value) { send("set", { key, value }); }

  let capturing = false;  // waiting for a key for Next section: "change" or "add"

  function row(label, hint, control, cls) {
    return `<div class="lb-row${cls ? " " + cls : ""}"><div class="lb-text"><div class="lb-label">${esc(label)}</div>` +
      (hint ? `<div class="hint">${hint}</div>` : "") +
      `</div>${control ? `<div class="lb-ctl">${control}</div>` : ""}</div>`;
  }
  const sw = (key, on, label) =>
    `<button type="button" class="sw-t" role="switch" data-sw="${key}" data-focus="lb-${key}" ` +
    `aria-checked="${!!on}" aria-label="${esc(label)}"></button>`;
  const seg = (key, opts, cur) => `<div class="seg sm" role="radiogroup">` +
    opts.map(([v, n]) => `<button type="button" role="radio" data-seg="${key}" data-v="${v}" ` +
      `aria-checked="${v === cur}">${esc(n)}</button>`).join("") + `</div>`;
  function keys(list) {
    return list && list.length
      ? list.map((k) => `<kbd>${esc(k)}</kbd>`).join(" ")
      : `<span class="hint">no key</span>`;
  }

  // Dark text on light colors, white on the rest (same rule as the card page).
  function inkFor(hex) {
    const n = parseInt(hex.slice(1), 16);
    const lum = (0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255)) / 255;
    return lum > 0.62 ? "#1a1a1a" : "#fff";
  }

  function lines(v) {
    if (v === 0) return "0 lines";
    const a = Math.abs(v);
    return `${v > 0 ? "+" : "−"}${a} line${a === 1 ? "" : "s"}`;
  }
  function offsetHint(v) {
    if (v === 0) return "The section's first line sits at the top of the screen.";
    if (v > 0) return `Keeps the last ${lines(v).slice(1)} of what you just read above the next section.`;
    return `Scrolls ${lines(v).slice(1)} past the start, so a tab's button goes off the top.`;
  }

  // Color dots plus "any color"; `key` is the setting they change.
  function swatches(key, colors, cur) {
    const c = cur.toLowerCase();
    const custom = !colors.includes(c);
    return `<div class="lb-swatches">` + colors.map((x) =>
      `<button type="button" class="lb-sw" data-color="${x}" data-ckey="${key}" style="--c:${x}" aria-label="${x}" ` +
      `aria-pressed="${x === c}"></button>`).join("") +
      `<label class="lb-sw lb-custom" aria-pressed="${custom}" style="--c:${custom ? cur : "transparent"};` +
      `--sw-ink:${inkFor(cur)}" title="Any color">` +
      `<input type="color" value="${esc(cur)}" data-input="${key}" aria-label="Any color">+</label></div>`;
  }

  // A tiny answer with the arrival mark on its first line(s).
  function markTile(id, name, cur) {
    return `<button type="button" class="lb-tile" data-mark="${id}" aria-pressed="${id === cur}">` +
      `<span class="lb-mini lb-mark-mini" aria-hidden="true">` +
      `<span class="lbm-text"><i class="lb-l w1"></i><i class="lb-l w2"></i><i class="lb-l w3"></i>` +
      (id === "off" ? "" : `<span class="lbm lbm-${id}"></span>`) + `</span></span>` +
      `<span class="lb-name">${esc(name)}</span></button>`;
  }

  function signal(style, label) {
    if (style === "tab" || style === "barlabel") return `<span class="sd-lb-label">${esc(label)}</span>`;
    if (style === "badge") return `<span class="sd-lb-label">↓</span>`;
    return "";
  }

  // A tiny answer with the signal at the bottom, in the picked color.
  function signalTile(id, name, d) {
    return `<button type="button" class="lb-tile" data-style="${id}" aria-pressed="${id === d.style}">` +
      `<span class="lb-mini" aria-hidden="true"><i class="lb-l w1"></i><i class="lb-l w2"></i><i class="lb-hr"></i><i class="lb-l w3"></i>` +
      `<span class="sd-lb sd-lb-${id}">${signal(id, d.label)}</span></span>` +
      `<span class="lb-name">${esc(name)}</span></button>`;
  }

  function keyControl(k) {
    if (capturing) {
      return `<span class="lb-capture" aria-live="polite">Press a key…</span>` +
        `<button type="button" class="btn sm" data-act="key-cancel">Cancel</button>`;
    }
    return `<span class="lb-keys">Next ${keys(k.next)} &nbsp; Back ${keys(k.prev)}</span>` +
      `<button type="button" class="btn sm" data-act="key-change" data-focus="lb-key">Change…</button>` +
      (k.next.length ? `<button type="button" class="btn sm" data-act="key-add">Add key…</button>` : "") +
      (k.next_changed ? `<button type="button" class="btn sm" data-act="key-reset">Default keys</button>` : "");
  }

  function render(el, d) {
    if (!d) return;
    desk.setTop("look_below", desk.deckButton(d.deck, "look_below:decks:"), "");
    const tabs = d.tabs.length
      ? `<div class="lb-chips">` + d.tabs.map((t) =>
          `<button type="button" class="lb-chip" data-tab="${esc(t.name)}" aria-pressed="${t.on}">` +
          `<span class="lb-check" aria-hidden="true"></span>${esc(t.label)}</button>`).join("") + `</div>`
      : `<p class="hint">These note types have no tabs. Next section goes through the blocks under the answer line.</p>`;
    const dis = d.space ? "" : " lb-off";
    const nextKey = d.keys.next.length ? `<kbd>${esc(d.keys.next[0])}</kbd>` : "the Next section key";
    const labelUsed = d.style === "tab" || d.style === "barlabel";

    el.innerHTML = `<div class="lb-wrap" style="--sd-lb:${d.color};--sd-lb-ink:${inkFor(d.color)};--m:${d.mark_color}">` +
      `<p class="lede">Read everything under the answer with one key, and flag notes that have more below.</p>` +

      `<section class="lb-section"><h2>Next section</h2><div class="lb-card">` +
      row("Step through sections", `After you flip a card, each press of ${nextKey} first reveals what's still ` +
        "hidden (one-by-one clozes, image occlusion masks), then brings the next filled section " +
        "(Extra, First Aid, Sketchy…) to the top of the screen. After the last one it goes back to the top. " +
        "The Back key goes the other way. Neither rates: <kbd>1</kbd>–<kbd>4</kbd> rate as usual and Enter is left to Anki.",
        sw("space", d.space, "Step through sections")) +
      `<div class="lb-sub${dis}">` +
      row("Keys", "Only used on the answer side of these cards. Anywhere else a key does what it did before " +
        "(Space shows the answer, arrows go to the card). Change Back on the Keyboard tab.",
        keyControl(d.keys), "lb-row-key") +
      row("Which cards", `Cards in <b>${esc(d.deck)}</b>. Change the decks with the button at the top; ` +
        "this tab keeps its own choice.", seg("scope", [["all", "Every card"], ["tagged", "Flagged notes"]], d.scope)) +
      row("Tabs to open", `Found in the note types of ${esc(d.deck)}. A ticked tab is opened when it's reached; ` +
        "unticked ones stay closed. Tabs you open yourself always count.",
        d.tabs.length ? `<button type="button" class="btn sm" data-cmd="look_below:tabs_all:1">All</button>` +
          `<button type="button" class="btn sm" data-cmd="look_below:tabs_all:0">None</button>` : "", "lb-row-top") +
      `<div class="lb-row lb-row-chips">${tabs}</div>` +
      row("Jump offset", `${offsetHint(d.lines)} Measured in lines of the card's text, so it looks the same at any size or zoom.`,
        `<div class="lb-step"><button type="button" class="btn sm" data-off="-0.5" aria-label="Less"` +
        `${d.lines <= d.lines_range[0] ? " disabled" : ""}>−</button>` +
        `<span class="lb-step-v num">${lines(d.lines)}</span>` +
        `<button type="button" class="btn sm" data-off="0.5" aria-label="More"` +
        `${d.lines >= d.lines_range[1] ? " disabled" : ""}>+</button></div>`) +
      row("Start at the content of tabs", "Lines up what's inside First Aid, Sketchy… instead of the tab's button.",
        sw("skip_title", d.skip_title, "Start at the content of tabs")) +
      row("Arrival mark", "A short mark beside the words once the scroll stops, so your eyes land on the right line.",
        seg("mark_when", [["first", "First jump"], ["every", "Every jump"]], d.mark_when)) +
      `<div class="lb-row lb-tiles lb-tiles-7">${d.marks.map(([id, n]) => markTile(id, n, d.mark)).join("")}</div>` +
      row("Mark color", "", swatches("mark_color", d.colors, d.mark_color)) +
      row("Show which section you're on", "A small label in the bottom left corner: First Aid · 2/5.",
        sw("show_where", d.show_where, "Show which section you're on")) +
      row("Close the tabs it opened", "When it goes back to the top. Off: they stay open for the next round.",
        sw("close_on_return", d.close_on_return, "Close the tabs it opened")) +
      `</div></div></section>` +

      `<section class="lb-section"><h2>Flag and signal</h2><div class="lb-card">` +
      row("Show the signal", "On the answer side of flagged notes, while there's more further down.",
        sw("enabled", d.enabled, "Show the signal")) +
      row("Flag or unflag a note", `Review: ${keys(d.keys.review)} &nbsp; Add, Edit and Browse: ${keys(d.keys.editor)}. ` +
        "Press again to unflag. Browse also has Notes › Look below on/off for several notes.",
        `<button type="button" class="btn sm" data-cmd="look_below:keyboard:">Change keys…</button>`) +
      row("Tag", `${desk.num(d.count)} note${d.count === 1 ? "" : "s"} flagged. Renaming moves them to the new tag.`,
        `<input class="lb-in" type="text" data-input="tag" value="${esc(d.tag)}" spellcheck="false" aria-label="Tag">` +
        `<button type="button" class="btn sm" data-cmd="look_below:browse:"${d.count ? "" : " disabled"}>Browse</button>`) +
      `<div class="lb-row lb-tiles">${d.styles.map(([id, n]) => signalTile(id, n, d)).join("")}</div>` +
      row("Color", "", swatches("color", d.colors, d.color)) +
      row("Label", labelUsed ? "" : "Shown by Tab and Bar + label.",
        `<input class="lb-in" type="text" data-input="label" maxlength="30" value="${esc(d.label)}"` +
        `${labelUsed ? "" : " disabled"} aria-label="Label">`) +
      `</div></section></div>`;
    bind(el);
  }

  function rerender() {
    const el = document.getElementById("tab-look_below");
    if (el && desk.state.look_below) render(el, desk.state.look_below);
  }

  // The Next section key: the same key names as the Keyboard tab.
  function onKey(e) {
    if (!capturing) return;
    const el = document.getElementById("tab-look_below");
    if (!el || el.offsetParent === null) { capturing = false; return; }
    e.preventDefault();
    e.stopPropagation();
    if (e.key === "Escape") { capturing = false; rerender(); return; }
    const key = desk.qtKey ? desk.qtKey(e) : null;
    if (!key) return;
    const add = capturing === "add";
    capturing = false;
    rerender();
    send("key", { key, add });
  }

  function bind(el) {
    if (el.dataset.bound) return;
    el.dataset.bound = "1";
    document.addEventListener("keydown", onKey, true);
    el.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b || !el.contains(b) || b.dataset.cmd) return;
      if (b.dataset.sw) {
        const on = b.getAttribute("aria-checked") !== "true";
        b.setAttribute("aria-checked", String(on));
        set(b.dataset.sw, on);
      } else if (b.dataset.seg) set(b.dataset.seg, b.dataset.v);
      else if (b.dataset.tab) {
        const on = b.getAttribute("aria-pressed") !== "true";
        b.setAttribute("aria-pressed", String(on));
        set("tab", { name: b.dataset.tab, on });
      } else if (b.dataset.off) {
        const d = desk.state.look_below;
        set("lines", (d ? d.lines : 0) + Number(b.dataset.off));
      } else if (b.dataset.mark) set("mark", b.dataset.mark);
      else if (b.dataset.style) set("style", b.dataset.style);
      else if (b.dataset.color) set(b.dataset.ckey, b.dataset.color);
      else if (b.dataset.act === "key-change" || b.dataset.act === "key-add") {
        capturing = b.dataset.act === "key-add" ? "add" : "change";
        rerender();
      } else if (b.dataset.act === "key-cancel") {
        capturing = false;
        rerender();
      } else if (b.dataset.act === "key-reset") send("key", { key: "" });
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
