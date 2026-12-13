/* Shinjer's Study Desk keys for Anki's note editor (Add, Edit, Browse), set up by
   keyboard/card_editor.py. Catches the "Making cards" keys before Anki's own
   shortcuts and sends them to Python, and removes clozes in the focused field.
   Every change goes through execCommand, so Ctrl+Z undoes it like typing. */
window.studyDeskEditor = window.studyDeskEditor || (function () {
  "use strict";

  let keys = {};        // "Ctrl+Shift+B" -> action name
  let swallow = [];     // Anki keys that were moved away, so they do nothing

  const MAC = /Mac/.test(navigator.platform);
  const NAMES = {
    ArrowLeft: "Left", ArrowRight: "Right", ArrowUp: "Up", ArrowDown: "Down",
    Enter: "Return", " ": "Space", PageUp: "PgUp", PageDown: "PgDown",
    Insert: "Ins", Delete: "Del", Backspace: "Backspace", Tab: "Tab", Home: "Home", End: "End",
  };

  // KeyboardEvent -> Qt key text, as the Keyboard tab writes it ("Ctrl+Shift+C").
  // Qt's "Ctrl" is Cmd on a Mac.
  function qtKey(e) {
    const ctrl = MAC ? e.metaKey : e.ctrlKey;
    const meta = MAC ? e.ctrlKey : e.metaKey;
    const strong = ctrl || e.altKey || meta;
    let base = null;
    let printable = false;
    if (NAMES[e.key]) base = NAMES[e.key];
    else if (/^F([1-9]|1[0-2])$/.test(e.key)) base = e.key;
    else if (strong && /^Key[A-Z]$/.test(e.code)) base = e.code.slice(3);
    else if (strong && /^(Digit|Numpad)\d$/.test(e.code)) base = e.code.slice(-1);
    else if (/^[a-z]$/i.test(e.key)) base = e.key.toUpperCase();
    else if (e.key.length === 1) { base = e.key; printable = true; }
    if (!base) return null;
    const mods = [];
    if (ctrl) mods.push("Ctrl");
    if (e.altKey) mods.push("Alt");
    if (e.shiftKey && !(printable && !strong)) mods.push("Shift");
    if (meta) mods.push("Meta");
    return [...mods, base].join("+");
  }

  function send(msg) {
    if (typeof pycmd === "function") pycmd("studydesk:" + msg);
  }

  // Capture phase on window: runs before Anki's shortcuts, which listen on document.
  window.addEventListener("keydown", (e) => {
    if (e.repeat || e.isComposing) return;
    const key = qtKey(e);
    if (!key) return;
    const action = keys[key];
    if (!action && !swallow.includes(key)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (action) send("key:" + action);
  }, true);

  // ── removing clozes ─────────────────────────────────────────────────────────

  // The contenteditable that has focus; Anki's fields sit in shadow roots.
  function editable() {
    let el = document.activeElement;
    while (el && el.shadowRoot && el.shadowRoot.activeElement) el = el.shadowRoot.activeElement;
    return el && el.isContentEditable ? el : null;
  }

  function selectionOf(el) {
    const root = el.getRootNode();
    return root.getSelection ? root.getSelection() : document.getSelection();
  }

  function pathTo(el, node) {
    const path = [];
    for (let n = node; n !== el; n = n.parentNode) {
      if (!n || !n.parentNode) return null;
      path.unshift(Array.prototype.indexOf.call(n.parentNode.childNodes, n));
    }
    return path;
  }

  const START = "", END = "";

  // The field's HTML with START/END where the selection begins and ends,
  // worked out on a copy so the field itself isn't touched.
  function markedHtml(el, range) {
    const copy = el.cloneNode(true);
    const put = (container, offset, mark) => {
      const path = pathTo(el, container);
      if (!path) return;
      let n = copy;
      for (const i of path) n = n.childNodes[i];
      if (n.nodeType === Node.TEXT_NODE) n.insertData(offset, mark);
      else n.insertBefore(document.createTextNode(mark), n.childNodes[offset] || null);
    };
    // End first: it comes later in the field, so it can't shift the start's path.
    put(range.endContainer, range.endOffset, END);
    put(range.startContainer, range.startOffset, START);
    return copy.innerHTML;
  }

  // Every {{cN::...}} in html, nested ones too: {start, open, hint, close, end}.
  // `hint` is where "::hint" begins, or `close` when there's no hint.
  function findClozes(html) {
    const out = [];
    const stack = [];
    const re = /\{\{c\d+::|::|\}\}/g;
    let m;
    while ((m = re.exec(html))) {
      const top = stack[stack.length - 1];
      if (m[0] === "::") {
        if (top && top.hint == null) top.hint = m.index;
      } else if (m[0] === "}}") {
        if (!top) continue;
        stack.pop();
        top.close = m.index;
        top.end = m.index + 2;
        if (top.hint == null) top.hint = top.close;
        out.push(top);
      } else {
        stack.push({ start: m.index, open: m.index + m[0].length, hint: null });
      }
    }
    return out;
  }

  // Unwrap the cloze at the cursor, every cloze the selection touches, or (all)
  // every cloze in the field. Keeps the text and drops the cloze marks and hints.
  function unwrap(all) {
    const el = editable();
    if (!el) { send("tip:Click in a field first"); return false; }
    const sel = selectionOf(el);
    const range = sel && sel.rangeCount ? sel.getRangeAt(0) : null;
    if (!range || !el.contains(range.startContainer)) { send("tip:Click in a field first"); return false; }

    const marked = markedHtml(el, range);
    let a = marked.indexOf(START);
    let b = marked.indexOf(END);
    const html = marked.replace(START, "").replace(END, "");
    if (a < 0 || b < 0) { a = 0; b = 0; } else if (b > a) b -= 1;

    const clozes = findClozes(html);
    let pick;
    if (all) pick = clozes;
    else if (a === b) {
      const around = clozes.filter((c) => c.start <= a && a <= c.end);
      around.sort((x, y) => (x.end - x.start) - (y.end - y.start));
      pick = around.slice(0, 1);
    } else pick = clozes.filter((c) => c.start < b && c.end > a);
    if (!pick.length) { send(all ? "tip:No clozes in this field" : "tip:No cloze at the cursor"); return false; }

    // Cut each cloze's "{{cN::" and "::hint}}", last first so earlier offsets hold.
    const cuts = pick.flatMap((c) => [[c.start, c.open], [c.hint, c.end]]).sort((x, y) => y[0] - x[0]);
    let out = html;
    let caret = a;
    for (const [from, to] of cuts) {
      out = out.slice(0, from) + out.slice(to);
      if (caret >= to) caret -= to - from;
      else if (caret > from) caret = from;
    }

    // Replace the field's contents in one undoable step, then put the caret back.
    const all_ = document.createRange();
    all_.selectNodeContents(el);
    sel.removeAllRanges();
    sel.addRange(all_);
    document.execCommand("insertHTML", false, out);
    placeCaret(el, sel, out.slice(0, caret));
    return true;
  }

  // Put the caret after the text that `htmlBefore` holds.
  function placeCaret(el, sel, htmlBefore) {
    const tmp = document.createElement("div");
    tmp.innerHTML = htmlBefore;
    let left = tmp.textContent.length;
    const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    let node = null;
    while ((node = walk.nextNode())) {
      if (left <= node.length) break;
      left -= node.length;
    }
    if (!node) return;
    const r = document.createRange();
    r.setStart(node, left);
    r.collapse(true);
    sel.removeAllRanges();
    sel.addRange(r);
  }

  return {
    setKeys(map, moved) { keys = map || {}; swallow = moved || []; },
    unwrap,
    // For tests.
    _findClozes: findClozes, _qtKey: qtKey,
  };
})();
