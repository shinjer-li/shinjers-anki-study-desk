"""
Look below: a tag (default "look-below") that marks notes with something worth
reading further down the answer, like your own comments. It isn't Anki's
"marked" tag, so the two don't get in each other's way.

- Alt+F (Keyboard tab: "Look below on/off") adds or removes the tag, on the
  review screen and in the Add, Edit and Browse windows. A tooltip says which.
  Browse also has Notes > Look below on/off for every selected note.
- On the answer side of a tagged note (review screen and card preview), a
  signal sits at the bottom of the screen while there's more below. It fades
  once you scroll to the bottom.
- Space (and Enter) on the answer side first scrolls so the next text or image
  that's cut off sits at the top of the screen. At the bottom, it rates as usual.

Settings live in the add-on config under "look_below"; the page side is
web/card/look_below.js and .css, loaded into the reviewer and the previewer.
"""

from __future__ import annotations

import json
import re

from anki.collection import SearchNode
from aqt import dialogs, gui_hooks, mw
from aqt.operations import CollectionOp
from aqt.operations.note import update_note
from aqt.operations.tag import add_tags_to_notes, remove_tags_from_notes
from aqt.utils import tooltip

from .. import prefs

WEB = f"/_addons/{prefs.ADDON}/web/card"

STYLES = [
    ("tab", "Tab"),
    ("bar", "Bar"),
    ("barlabel", "Bar + label"),
    ("glow", "Glow"),
    ("badge", "Badge"),
]
COLORS = ["#e53935", "#fb8c00", "#f9a825", "#43a047", "#00897b",
          "#1e88e5", "#8e24aa", "#d81b60", "#757575"]
DEFAULT_TAG = "look-below"
DEFAULT_LABEL = "↓ notes"
DEFAULT_OFFSET = 8  # px of what you just read left on screen after a Space jump
MAX_OFFSET = 400


# ── settings ──────────────────────────────────────────────────────────────────


def settings() -> dict:
    s = prefs.get()["look_below"]
    return {
        "enabled": bool(s.get("enabled", True)),
        "space": bool(s.get("space", True)),
        "offset": _offset(s.get("offset", DEFAULT_OFFSET)),
        "style": s["style"] if s.get("style") in dict(STYLES) else "tab",
        "color": s["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(s.get("color"))) else COLORS[0],
        "label": str(s.get("label") or DEFAULT_LABEL)[:30],
        "tag": clean_tag(s.get("tag")) or DEFAULT_TAG,
    }


def _offset(value) -> int:
    try:
        return max(0, min(MAX_OFFSET, int(float(value))))
    except (TypeError, ValueError):
        return DEFAULT_OFFSET


def clean_tag(text) -> str:
    """Anki tags can't hold spaces or quotes."""
    return re.sub(r"[\s\"']+", "-", str(text or "").strip()).strip("-")[:60]


def tag() -> str:
    return settings()["tag"]


def search() -> str:
    return mw.col.build_search_string(SearchNode(tag=tag()))


def count() -> int:
    return len(mw.col.find_notes(search()))


def has_tag(note) -> bool:
    return note.has_tag(tag())


def page_config(note) -> dict | None:
    """What the card page needs to draw the signal, or None for no signal."""
    s = settings()
    if not s["enabled"] or not note or not note.has_tag(s["tag"]):
        return None
    return {k: s[k] for k in ("style", "color", "label", "space", "offset")}


def set_setting(key: str, value) -> None:
    s = settings()
    if key in ("enabled", "space"):
        value = bool(value) and value != "0"
    elif key == "style" and value not in dict(STYLES):
        return
    elif key == "color" and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
        return
    elif key == "offset":
        value = _offset(value)
    elif key == "label":
        value = str(value).strip()[:30] or DEFAULT_LABEL
    elif key == "tag":
        value = clean_tag(value)
        if not value or value == s["tag"]:
            return
        _rename_tag(s["tag"], value)
    elif key not in s:
        return
    prefs.set_value(f"look_below.{key}", value)
    refresh_review()


def _rename_tag(old: str, new: str) -> None:
    """Move notes already flagged with the old tag over to the new one."""
    if not mw.col.find_notes(mw.col.build_search_string(SearchNode(tag=old))):
        return
    CollectionOp(mw, lambda col: col.tags.rename(old=old, new=new)).success(
        lambda out: tooltip(f"Renamed the tag on {out.count} note(s) to {new}", period=2500)
    ).run_in_background()


# ── turning the tag on and off ────────────────────────────────────────────────


def _say(on: bool, what: str = "") -> None:
    state = "on" if on else "off"
    tooltip(f"Look below <b>{state}</b>{what}", period=1400)


def toggle_review() -> None:
    """Review screen key: flag or unflag the current card's note."""
    reviewer = mw.reviewer
    if mw.state != "review" or not reviewer.card:
        return
    note = reviewer.card.note()
    t = tag()
    on = not note.has_tag(t)
    op = add_tags_to_notes if on else remove_tags_from_notes

    def done(_) -> None:
        if reviewer.card:
            reviewer.card.load()
        _say(on)
        refresh_review()

    # initiator=reviewer: like Anki's Mark, so the card isn't redrawn (and its
    # audio isn't replayed). The signal is updated in place instead.
    op(parent=mw, note_ids=[note.id], space_separated_tags=t).success(done).run_in_background(
        initiator=reviewer
    )


def toggle_editor(editor) -> None:
    """Add, Edit and Browse key: flag or unflag the note being edited."""
    if not editor.note:
        return

    def go() -> None:
        note = editor.note
        if not note:
            return
        t = tag()
        on = not note.has_tag(t)
        if on:
            note.add_tag(t)
        else:
            note.tags = [x for x in note.tags if x.lower() != t.lower()]
        editor.web.eval(f"setTags({json.dumps(note.tags)})")
        if not editor.addMode and note.id:
            update_note(parent=editor.widget, note=note).run_in_background(initiator=editor)
        _say(on, " for this note" if editor.addMode else "")

    editor.call_after_note_saved(go, keepFocus=True)


def on_note_added(note) -> None:
    """The Add window copies tags to the next note. Don't copy the flag."""
    t = tag()
    if not note.has_tag(t):
        return
    addcards = dialogs._dialogs.get("AddCards", [None, None])[1]
    editor = getattr(addcards, "editor", None)
    if editor and editor.note and editor.note.has_tag(t):
        editor.note.tags = [x for x in editor.note.tags if x.lower() != t.lower()]
        editor.web.eval(f"setTags({json.dumps(editor.note.tags)})")


def on_browser_menus(browser) -> None:
    action = browser.form.menu_Notes.addAction("Look below on/off")
    action.triggered.connect(lambda: toggle_browser(browser))


def toggle_browser(browser) -> None:
    """Flag every selected note, or unflag them all if they're all flagged."""
    nids = list(browser.selected_notes())
    if not nids:
        return
    t = tag()
    flagged = set(mw.col.find_notes(search()))
    on = not all(nid in flagged for nid in nids)
    op = add_tags_to_notes if on else remove_tags_from_notes
    op(parent=browser, note_ids=nids, space_separated_tags=t).success(
        lambda out: _say(on, f" for {len(nids)} note(s)")
    ).run_in_background()


# ── the card page ─────────────────────────────────────────────────────────────


def on_card_will_show(text: str, card, kind: str) -> str:
    if kind not in ("reviewAnswer", "previewAnswer"):
        return text
    cfg = page_config(card.note())
    if not cfg:
        return text
    data = json.dumps(cfg).replace("&", "&amp;").replace("'", "&#39;")
    return text + f"<div id='sd-lookbelow' hidden data-cfg='{data}'></div>"


def refresh_review() -> None:
    """Settings or the tag changed: redraw the signal on the answer showing now."""
    reviewer = mw.reviewer
    if mw.state != "review" or not reviewer.card or reviewer.state != "answer":
        return
    cfg = page_config(reviewer.card.note())
    reviewer.web.eval(f"window.studyDeskLookBelow && studyDeskLookBelow.set({json.dumps(cfg)})")


def space_first(fn):
    """Wrap the review screen's Space/Enter: on a flagged answer with more
    below, scroll down instead. At the bottom, do what the key normally does."""

    def look_below_space() -> None:
        reviewer = mw.reviewer
        if reviewer.state != "answer" or not reviewer.card:
            return fn()
        cfg = page_config(reviewer.card.note())
        if not cfg or not cfg["space"]:
            return fn()
        reviewer.web.evalWithCallback(
            "window.studyDeskLookBelow ? studyDeskLookBelow.space() : false",
            lambda moved: None if moved else fn(),
        )

    return look_below_space


def on_webview_will_set_content(web_content, context) -> None:
    from aqt.browser.previewer import Previewer
    from aqt.reviewer import Reviewer

    if isinstance(context, (Reviewer, Previewer)):
        web_content.css.append(f"{WEB}/look_below.css")
        web_content.js.append(f"{WEB}/look_below.js")


def setup() -> None:
    gui_hooks.card_will_show.append(on_card_will_show)
    gui_hooks.webview_will_set_content.append(on_webview_will_set_content)
    gui_hooks.add_cards_did_add_note.append(on_note_added)
    gui_hooks.browser_menus_did_init.append(on_browser_menus)
