/* Trouble Spots: topics ranked by how often you miss them, and the cards
   behind the selected topic. Data shape: trouble/tab.py _payload(). */
(function () {
  "use strict";

  const esc = (s) => desk.esc(s == null ? "" : String(s));
  const pct = (f, d = 0) => desk.num((f || 0) * 100, d) + "%";

  // Topic names are paths ("Endocrine › Physiology › Diabetes drugs"): the
  // parents go on a small line above the name instead of being cut off.
  function splitName(name) {
    const parts = String(name || "").split(" › ");
    const last = parts.pop();
    return [parts.join(" › "), last];
  }
  function topicName(name) {
    const [path, last] = splitName(name);
    return `${path ? `<span class="tr-path">${esc(path)}</span>` : ""}<span class="tr-name">${esc(last)}</span>`;
  }

  // Heat pill: red above your range, amber in its top third.
  function heatClass(v, range) {
    if (!range) return "";
    const [lo, hi] = range;
    if (v > hi) return " hot";
    return v >= lo + (hi - lo) * 0.6 ? " warm" : "";
  }

  function controls(c) {
    const periods = (c.periods || []).map(([d, label]) =>
      `<button type="button" role="radio" aria-checked="${d === c.days}" data-days="${d}">${esc(label)}</button>`
    ).join("");
    const groups = (c.groups || []).map(([k, label]) =>
      `<option value="${esc(k)}"${k === c.group ? " selected" : ""}>${esc(label)}</option>`
    ).join("");
    const custom = c.group === "custom"
      ? `<label class="tr-ctl"><span>Tag</span><input type="text" class="tr-custom" value="${esc(c.custom)}" placeholder="e.g. #AK_Step1" spellcheck="false"></label>`
      : "";
    return `
      <div class="tr-controls">
        <span class="tr-ctl"><span id="tr-per">Period</span>
          <span class="seg" role="radiogroup" aria-labelledby="tr-per">${periods}</span></span>
        <label class="tr-ctl"><span>Group by</span><select class="sel tr-group">${groups}</select></label>
        <label class="tr-ctl"><span>Depth</span><input type="number" class="numin num tr-depth" min="1" max="6" step="1" value="${esc(c.depth)}"></label>
        ${custom}
      </div>`;
  }

  // Top bar: the deck button after the title; Refresh, Export and the date
  // before zoom.
  function topBar(d, c) {
    const ic = desk.icon;
    const right = `<button type="button" class="btn sm" data-cmd="trouble:refresh:">${ic("refresh")}Refresh</button>
      <span class="menu-wrap"><button type="button" class="btn sm" data-menu aria-haspopup="menu" aria-expanded="false">${ic("download")}Export${ic("chevdown")}</button>
        <div class="menu" role="menu" hidden>
          <button type="button" role="menuitem" data-cmd="trouble:export:html">Web page</button>
          <button type="button" role="menuitem" data-cmd="trouble:export:csv">CSV</button></div></span>
      ${desk.topDate(d.today)}`;
    desk.setTop("trouble", desk.deckButton(c.decks || "All decks", "trouble:decks:"), right);
  }

  // The four numbers as tiles: colour only on the icon and a faint tint.
  function stats(d) {
    const s = d.summary;
    if (!s || d.error) return "";
    const tile = (hue, iconName, big, small) =>
      `<div class="tr-stat" style="--hue:var(--c-${hue});--hue-bg:var(--c-${hue}-bg)">
        <span class="tr-stat-ic">${desk.icon(iconName)}</span>
        <div><b class="num">${big}</b><small>${small}</small></div></div>`;
    const rng = d.range ? ` · <em>your range <span class="num">${pct(d.range[0])}–${pct(d.range[1])}</span></em>` : "";
    return `<div class="tr-stats"${folded ? " hidden" : ""}>
      ${tile("blue", "layers", desk.num(s.reviews), "reviews")}
      ${tile("violet", "calendar", desk.num(s.cards), "cards")}
      ${tile("amber", "undo", desk.num(s.again), "pressed Again")}
      ${tile("red", "target", pct(s.rate, 1), "miss rate" + rng)}
    </div>`;
  }

  function topicsTable(d) {
    const topics = d.topics;
    if (!topics.length) {
      return topicsCol(d, `<p class="tr-empty">No reviews in this period for these decks.</p>`);
    }
    const hi = d.range ? d.range[1] : 0;
    const max = Math.max(hi, ...topics.map((t) => t.trouble)) * 1.08 || 1;
    const rows = topics.map((t, i) => {
      const sel = i === d.selected;
      const high = t.flag === "H";
      return `<tr class="tr-row${sel ? " is-sel" : ""}${high ? " is-h" : ""}" data-i="${i}" tabindex="0" aria-selected="${sel}"${high ? ' title="Above your range"' : ""}>
        <th scope="row" class="tr-topic">${topicName(t.name)}</th>
        <td class="r num">${desk.num(t.cards)}</td>
        <td class="r num">${desk.num(t.missed)}</td>
        <td class="r num tr-ratio">${desk.num(t.again)}<span class="tr-of">/${desk.num(t.reviews)}</span></td>
        <td class="r num tr-res"><span class="pill${heatClass(t.trouble, d.range)}">${pct(t.trouble)}</span></td>
        <td class="tr-rb">${desk.rangeBar(t.trouble, d.range, max)}</td>
      </tr>`;
    }).join("");
    const more = d.topic_count > topics.length
      ? `Showing the top <span class="num">${desk.num(topics.length)}</span> of <span class="num">${desk.num(d.topic_count)}</span> topics. ` : "";
    const rangeNote = d.range
      ? `Each bar is a topic's miss rate against your range (green): the middle 80% of topics with enough reviews. <span class="pill hot">Red</span> is above it, <span class="pill warm">amber</span> near its top.` : "";
    return topicsCol(d, `
      <table class="tr-topics" aria-label="Topics ranked by miss rate">
        <colgroup><col><col class="w-cards"><col class="w-missed"><col class="w-ratio"><col class="w-rate"><col class="w-rb"></colgroup>
        <thead><tr>
          <th scope="col">Topic</th><th scope="col" class="r">Cards</th><th scope="col" class="r">Missed</th>
          <th scope="col" class="r tr-ratio">Again / reviews</th><th scope="col" class="r">Miss rate</th>
          <th scope="col" class="tr-rb">vs. range</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>${more || rangeNote ? `<p class="tr-foot">${more}${rangeNote}</p>` : ""}`);
  }

  // Both pane heads have the same three lines (small line, title, meta) so
  // the two tables start level.
  function colHead(over, title, meta, btn) {
    return `<div class="tr-colhead"><div class="tr-coltitle">
        <span class="tr-over">${over || "&nbsp;"}</span><h2>${title}</h2><span class="tr-meta">${meta || "&nbsp;"}</span></div>
      ${btn || ""}</div>`;
  }

  function topicsCol(d, inner) {
    const s = d.summary || {};
    const c = d.controls || {};
    const period = ((c.periods || []).find(([n]) => n === c.days) || [])[1] || "";
    const span = !period ? "" : period === "All" ? ", all time" : `, last ${desk.num(parseInt(period, 10))} days`;
    const meta = `Ranked by miss rate${span}`;
    return `<section class="tr-col">${colHead(esc(s.label), "Topics", meta)}<div class="tr-pane">${inner}</div></section>`;
  }

  // Red for a card's Again count near the worst in the list, amber for about half.
  function againClass(n, top) {
    if (n < 3 || !top) return "";
    return n >= top * 0.75 ? " hot" : n >= top * 0.4 ? " warm" : "";
  }

  function drill(d) {
    const topic = d.selected != null ? d.topics[d.selected] : null;
    const [path, last] = topic ? splitName(topic.name) : ["", "All topics"];
    const cards = d.cards || [];
    const n = d.card_total || 0;
    const meta = `<span class="tr-miss num">${desk.num(n)} missed</span>` +
      (cards.length ? "double-click a card to open it" : "");
    const btn = cards.length ? `<button type="button" class="btn sm" data-cmd="trouble:browse:">${desk.icon("list")}Open in Browser</button>` : "";
    const head = colHead(esc(path), esc(last), meta, btn);
    if (!cards.length) {
      return `<section class="tr-col tr-drill">${head}<div class="tr-pane"><p class="tr-empty">No missed cards${topic ? " in this topic" : ""}.</p></div></section>`;
    }
    const top = Math.max(...cards.map((c) => c.again || 0));
    const rows = cards.map((c) => `<tr class="tr-card" data-cid="${esc(c.cid)}" tabindex="0" title="Double-click to open">
        <td class="tr-text"><span class="tr-clamp" title="${esc(c.text)}">${esc(c.text)}</span></td>
        <td class="r num"><span class="pill${againClass(c.again, top)}">${desk.num(c.again)}</span></td>
        <td class="r num">${desk.num(c.reviews)}</td>
        <td class="r num">${desk.num(c.lapses)}</td>
        <td class="r num tr-dim">${esc(c.strength)}</td>
        <td class="tr-deck" title="${esc(c.deck)}">${esc(c.deck)}</td>
      </tr>`).join("");
    const foot = n > cards.length
      ? `<p class="tr-foot">Showing <span class="num">${desk.num(cards.length)}</span> of <span class="num">${desk.num(n)}</span>. Open in Browser shows them all.</p>` : "";
    return `<section class="tr-col tr-drill">${head}<div class="tr-pane">
      <table class="tr-cards" aria-label="Missed cards">
        <colgroup><col><col class="w-again"><col class="w-revs"><col class="w-lapses"><col class="w-ease"><col class="w-deck"></colgroup>
        <thead><tr><th scope="col">Card</th><th scope="col" class="r">Again</th><th scope="col" class="r">Reviews</th>
          <th scope="col" class="r">Lapses</th><th scope="col" class="r">${d.fsrs ? "Difficulty" : "Ease"}</th><th scope="col" class="tr-deck">Deck</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>${foot}</div></section>`;
  }

  function body(d) {
    const hasData = Array.isArray(d.topics);
    if (d.error) {
      return `<div class="error tr-error" role="alert">${desk.icon("alert")}<h2>Nothing to show</h2><p>${esc(d.error)}</p></div>`;
    }
    if (!hasData) {
      return d.loading ? `<div class="loading" role="status">Reading your reviews…</div>` : "";
    }
    const updating = d.loading ? `<p class="tr-updating" role="status">Updating…</p>` : "";
    return `${stats(d)}<div class="tr-sheet${d.loading ? " is-stale" : ""}">${updating}
      <div class="tr-split">${topicsTable(d)}
        <div class="split" aria-label="Resize the columns"><span class="grip"></span></div>
        ${drill(d)}</div></div>`;
  }

  // The controls can be folded down to one line to make room for the tables.
  // Remembered in this browser only.
  const FOLD_KEY = "trouble.folded";
  let folded = false;
  try { folded = localStorage.getItem(FOLD_KEY) === "1"; } catch (e) { /* no storage */ }

  function brief(d, c) {
    const period = ((c.periods || []).find(([n]) => n === c.days) || [])[1] || "";
    const group = ((c.groups || []).find(([k]) => k === c.group) || [])[1] || "";
    const bits = [c.decks, period === "All" ? "all time" : period, group];
    if (d.summary) bits.push(`miss rate ${pct(d.summary.rate, 1)}`);
    return bits.filter(Boolean).map(esc).join(" · ");
  }

  function render(el, d) {
    d = d || {};
    const c = d.controls || {};
    const scroll = Array.from(el.querySelectorAll(".tr-pane"), (p) => p.scrollTop);
    el.innerHTML = `
      <div class="tr-bar">
        <button type="button" class="tr-fold" aria-expanded="${!folded}" aria-controls="tr-top"
          title="${folded ? "Show the controls" : "Fold the controls"}"><span class="sr">Controls</span>${desk.icon("chevron")}</button>
        <div id="tr-top" class="tr-top"${folded ? " hidden" : ""}>${controls(c)}</div>
        <span class="tr-brief"${folded ? "" : " hidden"}>${brief(d, c)}</span>
      </div>
      ${body(d)}`;
    el.querySelectorAll(".tr-pane").forEach((p, i) => { if (scroll[i]) p.scrollTop = scroll[i]; });
    desk.split(el.querySelector(".tr-split"), "trouble", 53);
    topBar(d, c);
    bind(el);
  }
  function setFolded(el, on) {
    folded = on;
    try { localStorage.setItem(FOLD_KEY, on ? "1" : "0"); } catch (e) { /* no storage */ }
    const top = el.querySelector(".tr-top"), b = el.querySelector(".tr-brief");
    const tiles = el.querySelector(".tr-stats");
    if (tiles) tiles.hidden = on;
    const btn = el.querySelector(".tr-fold");
    if (top) top.hidden = on;
    if (b) b.hidden = !on;
    if (btn) {
      btn.setAttribute("aria-expanded", String(!on));
      btn.title = on ? "Show the controls" : "Fold the controls";
    }
  }

  function setDepth(input) {
    const v = Math.max(1, Math.min(6, parseInt(input.value, 10) || 1));
    const cur = (desk.state.trouble && desk.state.trouble.controls || {}).depth;
    if (v !== cur) desk.send("trouble", "set", { depth: v });
    else input.value = v;
  }

  let lastCustom = null;
  function sendCustom(input) {
    const cur = ((desk.state.trouble && desk.state.trouble.controls || {}).custom || "").trim();
    const v = input.value.trim();
    if (v === cur || v === lastCustom) return;
    lastCustom = v;
    desk.send("trouble", "set", { custom: v });
  }

  function bind(el) {
    if (el._trBound) return;
    el._trBound = true;
    el.addEventListener("click", (e) => {
      if (e.target.closest(".tr-fold")) {
        setFolded(el, !folded);
        return;
      }
      const day = e.target.closest("[data-days]");
      if (day && el.contains(day)) {
        if (day.getAttribute("aria-checked") !== "true") {
          desk.send("trouble", "set", { days: Number(day.dataset.days) });
        }
        return;
      }
      const row = e.target.closest(".tr-row");
      // The second click of a double-click would undo the selection.
      if (row && el.contains(row) && e.detail < 2) {
        markSelected(el, row.classList.contains("is-sel") ? null : row.dataset.i);
        desk.send("trouble", "select", row.dataset.i);
      }
    });
    el.addEventListener("dblclick", (e) => {
      const card = e.target.closest(".tr-card");
      if (card && el.contains(card)) {
        window.getSelection().removeAllRanges();
        desk.send("trouble", "card", card.dataset.cid);
      }
    });
    el.addEventListener("keydown", (e) => {
      const t = e.target;
      if (t.classList.contains("tr-row") && (e.key === "Enter" || e.key === " ")) {
        e.preventDefault();
        desk.send("trouble", "select", t.dataset.i);
      } else if (t.classList.contains("tr-card") && e.key === "Enter") {
        e.preventDefault();
        desk.send("trouble", "card", t.dataset.cid);
      } else if (t.classList.contains("tr-custom") && e.key === "Enter") {
        e.preventDefault();
        sendCustom(t);
      }
    });
    el.addEventListener("change", (e) => {
      const t = e.target;
      if (t.classList.contains("tr-group")) desk.send("trouble", "set", { group: t.value });
      else if (t.classList.contains("tr-depth")) setDepth(t);
    });
    el.addEventListener("focusout", (e) => {
      if (e.target.classList.contains("tr-custom")) sendCustom(e.target);
    });
  }

  // Picking a topic only changes the card list and the highlight, so redraw
  // just those instead of the whole table.
  function patch(el, d, part) {
    if (!("cards" in part) || d.loading || d.error || !Array.isArray(d.topics)) return false;
    const old = el.querySelector(".tr-drill");
    if (!old) return false;
    markSelected(el, d.selected);
    old.outerHTML = drill(d);
    return true;
  }

  function markSelected(el, i) {
    el.querySelectorAll(".tr-row").forEach((r) => {
      const sel = String(i) === r.dataset.i;
      r.classList.toggle("is-sel", sel);
      r.setAttribute("aria-selected", sel);
    });
  }

  desk.register("trouble", { render, patch });
})();
