"""
Keys for making cards, in the Add, Edit and Browse windows. Bound on the
Keyboard tab's "Making cards" section (config section "editor"):

- New cloze / Same cloze: wrap the selection in {{cN::...}} with the next
  number or the highest one already used. Anki's own Ctrl+Shift+C and
  Ctrl+Alt+Shift+C only do this when they're bound here, so moving the key
  really moves it.
- Remove cloze: unwrap the cloze at the cursor (or every cloze touching the
  selection); Remove all clozes does the whole field.
- One by one: fill or empty the AnKing "One by one" field.
- Duplicate: in Browse/Edit, open the Add window with a copy of the note; in
  Add, add the note and keep its fields for the next one. Once the copy is
  added, an open Browse window searches again and selects it.
- Browse: not-suspended cards in the selected card's deck (also a deck
  right-click item).

The editor keys are caught by web/card/editor_tools.js inside the editor page,
before Anki's own shortcuts. The cloze edits go through the page's normal
editing, so Ctrl+Z undoes them like typing.
"""

from __future__ import annotations

import json
import re
import weakref

from aqt import gui_hooks, mw
from aqt.qt import QKeySequence, QShortcut
from aqt.utils import tooltip

from .. import prefs
from ..look_below import core as look_below

JS = f"/_addons/{prefs.ADDON}/web/card/editor_tools.js"
MSG = "studydesk:"

# Anki's own cloze keys. The page swallows these unless one of our actions
# has them, so they can be moved like any other key.
ANKI_CLOZE_KEYS = ["Ctrl+Shift+C", "Ctrl+Alt+Shift+C"]

# Keys Anki's Browser already uses: Qt takes them before the editor page
# sees them, so an editor action on one of these never fires there.
BROWSER_KEYS = {
    "Ctrl+Alt+A", "Ctrl+Z", "Ctrl+Alt+S", "Ctrl+F", "Ctrl+Shift+N", "Ctrl+N", "Ctrl+P",
    "F1", "Ctrl+Shift+M", "Ctrl+Alt+F", "Ctrl+Shift+F", "Ctrl+Shift+L", "Ctrl+Shift+S",
    "Home", "End", "Ctrl+W", "Ctrl+Shift+I", "Ctrl+Shift+A", "Ctrl+Alt+Shift+A", "Ctrl+J",
    "Ctrl+Del", "Ctrl+E", "Ctrl+D", "Ctrl+Shift+R", "Ctrl+K", "Ctrl+Shift+E", "Ctrl+G",
    "Ctrl+Alt+G", "Ctrl+Shift+D", "Ctrl+Alt+N", "Ctrl+Alt+T", "Ctrl+Shift+Z", "Ctrl+Alt+E",
    "Ctrl+0", "Ctrl+Shift+J", "Ctrl+Shift+P", *[f"Ctrl+{i}" for i in range(1, 8)],
}


def _editor_keys() -> dict:
    """{action: [keys]} for every action here, after the user's changes."""
    from .remap import norm, read_section

    wanted, _ = read_section("editor")
    return {name: wanted.get(name, [norm(k) for k in keys]) for name, keys, _ in ACTIONS}


# ── cloze ─────────────────────────────────────────────────────────────────────


def _is_cloze(editor) -> bool:
    from anki.models import MODEL_CLOZE

    return editor.note_type()["type"] == MODEL_CLOZE


def _cloze(editor, same: bool) -> None:
    if not editor.note:
        return
    if not _is_cloze(editor):
        if not editor.addMode:
            tooltip("This note type isn't a Cloze type, so clozes won't make cards")
            return
        tooltip("Pick a Cloze note type, or these clozes won't make cards")

    def wrap() -> None:
        highest = 0
        for value in editor.note.fields:
            for n in re.findall(r"\{\{c(\d+)::", value):
                highest = max(highest, int(n))
        n = max(1, highest if same else highest + 1)
        editor.web.eval(f"wrap('{{{{c{n}::', '}}}}');")

    editor.call_after_note_saved(wrap, keepFocus=True)


def cloze_new(editor) -> None:
    _cloze(editor, same=False)


def cloze_same(editor) -> None:
    _cloze(editor, same=True)


def cloze_remove(editor) -> None:
    editor.web.eval("studyDeskEditor.unwrap(false)")


def cloze_remove_all(editor) -> None:
    editor.web.eval("studyDeskEditor.unwrap(true)")


# ── one by one ────────────────────────────────────────────────────────────────


def one_by_one_field(note) -> int | None:
    """Index of the AnKing "One by one" field, or None."""
    for i, name in enumerate(note.keys()):
        if re.sub(r"[^a-z]", "", name.lower()) == "onebyone":
            return i
    return None


def one_by_one(editor) -> None:
    if not editor.note:
        return
    idx = one_by_one_field(editor.note)
    if idx is None:
        tooltip("This note type has no One by one field")
        return

    def toggle() -> None:
        note = editor.note
        turn_on = not re.sub(r"<[^>]*>|&nbsp;|\s", "", note.fields[idx])
        note.fields[idx] = "y" if turn_on else ""
        editor.loadNoteKeepingFocus()
        if not editor.addMode:
            # Saved like a normal edit, so Edit > Undo can take it back.
            editor._save_current_note()
        tooltip("One by one: on" if turn_on else "One by one: off", period=1200)

    editor.call_after_note_saved(toggle, keepFocus=True)


# ── duplicate ─────────────────────────────────────────────────────────────────

# (AddCards window, field contents) while "add and keep" waits for the add.
_keep: tuple | None = None
# A duplicate is waiting to be added; Browse shows it once it is.
_dup_pending = False


def duplicate(editor) -> None:
    global _dup_pending
    if not editor.note:
        return
    _dup_pending = True
    if editor.addMode:
        _add_and_keep(editor)
    else:
        _copy_to_add(editor)


def _copy_to_add(editor) -> None:
    import aqt

    def go() -> None:
        card = getattr(editor, "card", None)
        deck_id = card.current_deck_id() if card else None
        aqt.dialogs.open("AddCards", mw).set_note(editor.note, deck_id)

    editor.call_after_note_saved(go)


def _add_and_keep(editor) -> None:
    addcards = editor.parentWindow

    def go() -> None:
        global _keep
        _keep = (addcards, list(editor.note.fields))
        addcards.add_current_note()

    editor.call_after_note_saved(go)


def on_note_added(note) -> None:
    """After "add and keep", put the fields back into the fresh note."""
    global _keep, _dup_pending
    if _dup_pending:
        _dup_pending = False
        _show_in_browser(note)
    if not _keep:
        return
    addcards, fields = _keep
    _keep = None
    if list(note.fields) != fields:
        return  # a plain add (the keep-add never happened)
    editor = addcards.editor
    if editor.note and len(editor.note.fields) == len(fields):
        editor.note.fields = fields[:]
        editor.loadNote(focusTo=0)
        tooltip("Added. The fields are kept for the next one.", period=1500)


def _show_in_browser(note) -> None:
    """Run the open Browse window's search again, so the new copy shows up, and select it."""
    import aqt

    browser = aqt.dialogs._dialogs.get("Browser", [None, None])[1]
    if not browser or not note.id:
        return

    def go() -> None:
        cards = note.card_ids()
        if not cards:
            return
        last = getattr(browser, "_lastSearchTxt", "") or ""
        # The copy can fall outside the search (e.g. a single nid:): add it.
        if not last.strip():
            browser.search_for(f"nid:{note.id}")
        elif mw.col.find_cards(f"({last}) nid:{note.id}"):
            browser.search()
        else:
            browser.search_for(f"({last}) OR nid:{note.id}")
        browser.table.select_single_card(cards[0])

    try:
        browser.editor.call_after_note_saved(go)
    except RuntimeError:  # window already closed
        pass


# ── browse ────────────────────────────────────────────────────────────────────


def _search_unsuspended(browser, deck_id) -> None:
    from anki.collection import SearchNode

    name = mw.col.decks.name(deck_id)
    deck = mw.col.build_search_string(SearchNode(deck=name))
    browser.search_for(f"{deck} -is:suspended")


def browse_unsuspended(browser) -> None:
    card = browser.table.get_current_card() if browser.table.has_current() else None
    deck_id = card.current_deck_id() if card else mw.col.decks.get_current_id()
    _search_unsuspended(browser, deck_id)


_browsers: "weakref.WeakSet" = weakref.WeakSet()


def on_browser_will_show(browser) -> None:
    browser._study_desk_shortcuts = []
    _browsers.add(browser)
    _bind_browser(browser)


def _bind_browser(browser) -> None:
    for sc in browser._study_desk_shortcuts:
        sc.setEnabled(False)
        sc.setParent(None)
    browser._study_desk_shortcuts = []
    for key in _editor_keys().get("browse_unsuspended", []):
        sc = QShortcut(QKeySequence(key), browser)
        sc.activated.connect(lambda b=browser: browse_unsuspended(b))
        browser._study_desk_shortcuts.append(sc)


def on_sidebar_menu(sidebar, menu, item, index) -> None:
    from aqt.browser.sidebar.item import SidebarItemType

    if item.item_type != SidebarItemType.DECK:
        return
    menu.addSeparator()
    action = menu.addAction("Find not-suspended cards")
    action.triggered.connect(lambda: _search_unsuspended(sidebar.browser, item.id))


# ── editor page ───────────────────────────────────────────────────────────────

ACTIONS = [
    # (name, default keys, handler(editor))
    ("cloze_new", ["Ctrl+Shift+C"], cloze_new),
    ("cloze_same", ["Ctrl+Alt+Shift+C", "Ctrl+Shift+B"], cloze_same),
    ("cloze_remove", ["Ctrl+Shift+K"], cloze_remove),
    ("cloze_remove_all", [], cloze_remove_all),
    ("one_by_one", ["Ctrl+Shift+O"], one_by_one),
    ("duplicate", ["Ctrl+Shift+G"], duplicate),
    ("look_below", ["Alt+F"], look_below.toggle_editor),
    ("browse_unsuspended", ["Ctrl+Shift+U"], None),  # Browse window, not the editor
]
HANDLERS = {name: fn for name, _, fn in ACTIONS if fn}

_editors: "weakref.WeakSet" = weakref.WeakSet()


def _send_keys(editor) -> None:
    keys = {k: name for name, ks in _editor_keys().items() if name in HANDLERS for k in ks}
    swallow = [k for k in ANKI_CLOZE_KEYS if k not in keys]
    editor.web.eval(
        f"window.studyDeskEditor && studyDeskEditor.setKeys({json.dumps(keys)}, {json.dumps(swallow)})"
    )


def on_webview_will_set_content(web_content, context) -> None:
    from aqt.editor import Editor

    if isinstance(context, Editor):
        web_content.js.append(JS)


def on_editor_did_init(editor) -> None:
    _editors.add(editor)


def on_editor_did_load_note(editor) -> None:
    _send_keys(editor)


def on_js_message(handled, message, context):
    from aqt.editor import Editor

    if not isinstance(context, Editor) or not message.startswith(MSG):
        return handled
    cmd, _, arg = message[len(MSG):].partition(":")
    if cmd == "key" and arg in HANDLERS:
        HANDLERS[arg](context)
    elif cmd == "tip":
        tooltip(arg, period=1500)
    return (True, None)


def apply() -> None:
    """The keys changed: tell every open editor and Browse window."""
    for editor in list(_editors):
        try:
            if editor.web:
                _send_keys(editor)
        except RuntimeError:  # window already closed
            pass
    for browser in list(_browsers):
        try:
            _bind_browser(browser)
        except RuntimeError:
            pass


def setup() -> None:
    gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
    gui_hooks.editor_did_init.append(on_editor_did_init)
    gui_hooks.editor_did_load_note.append(on_editor_did_load_note)
    gui_hooks.webview_did_receive_js_message.append(on_js_message)
    gui_hooks.add_cards_did_add_note.append(on_note_added)
    gui_hooks.browser_will_show.append(on_browser_will_show)
    gui_hooks.browser_sidebar_will_show_context_menu.append(on_sidebar_menu)
