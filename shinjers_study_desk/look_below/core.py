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
- Next section (Space and Right by default) on the answer side first reveals
  what's still hidden (AnKing one-by-one clozes, Image Occlusion masks), then
  brings the next filled section (Extra, then the AnKing tabs that are ticked)
  to the top of the screen, opening closed tabs on the way. After the last one
  it goes back to the top. Previous section (Left) goes back the same way. They
  never rate. They sit on top of the keys (keys.py): on the question side, and
  on cards outside Look below's decks, each key does what it did before (Space
  shows the answer / rates Good, arrows reach the card). Enter is never touched.
- Look below has its own deck choice (stored in the collection); "Which cards"
  is every card in those decks or only flagged notes. The tab list comes from
  the templates of the note types in those decks.

Settings live in the add-on config under "look_below"; the page side is
web/card/look_below.js and .css, loaded into the reviewer and the previewer.
"""

from __future__ import annotations

import json
import re

from anki.collection import SearchNode
from anki.utils import ids2str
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
MARKS = [
    ("draw", "Draw"),
    ("sweep", "Sweep"),
    ("pointer", "Pointer"),
    ("glow", "Glow"),
    ("underline", "Underline"),
    ("ring", "Ring"),
    ("off", "Off"),
]
MARK_WHEN = ("first", "every")
SCOPES = ("all", "tagged")
DEFAULT_TAG = "look-below"
DEFAULT_LABEL = "↓ notes"
DEFAULT_MARK_COLOR = "#1e88e5"
# Jump offset in lines of the card's text: + keeps some of what you just read
# on screen, - scrolls past a section's title.
MIN_LINES, MAX_LINES = -3.0, 6.0
DECKS_KEY = "study_desk_look_below_decks"  # collection config: Look below's own deck choice
HINT = "hint"  # stands for Anki's own {{hint:}} fields in the tab list


# ── settings ──────────────────────────────────────────────────────────────────


def settings() -> dict:
    s = prefs.get()["look_below"]
    off = s.get("tabs_off")
    return {
        "enabled": bool(s.get("enabled", True)),
        "space": bool(s.get("space", True)),
        "scope": s["scope"] if s.get("scope") in SCOPES else "all",
        "tabs_off": [str(t) for t in off] if isinstance(off, list) else [],
        "lines": _lines(s.get("lines", 0)),
        "skip_title": bool(s.get("skip_title", False)),
        "mark": s["mark"] if s.get("mark") in dict(MARKS) else "draw",
        "mark_when": s["mark_when"] if s.get("mark_when") in MARK_WHEN else "first",
        "mark_color": _color(s.get("mark_color"), DEFAULT_MARK_COLOR),
        "show_where": bool(s.get("show_where", True)),
        "close_on_return": bool(s.get("close_on_return", False)),
        "style": s["style"] if s.get("style") in dict(STYLES) else "tab",
        "color": _color(s.get("color"), COLORS[0]),
        "label": str(s.get("label") or DEFAULT_LABEL)[:30],
        "tag": clean_tag(s.get("tag")) or DEFAULT_TAG,
    }


def _color(value, default: str) -> str:
    return str(value) if re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)) else default


def _lines(value) -> float:
    """Half-line steps between MIN_LINES and MAX_LINES; anything else is 0."""
    try:
        v = round(float(value) * 2) / 2
    except (TypeError, ValueError):
        return 0.0
    return max(MIN_LINES, min(MAX_LINES, v))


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


def decks() -> list[int]:
    """Look below's own deck choice (empty = all decks)."""
    ids = mw.col.get_config(DECKS_KEY, None) or []
    return [int(d) for d in ids if mw.col.decks.get(int(d), default=False)]


def set_decks(ids: list[int]) -> None:
    mw.col.set_config(DECKS_KEY, [int(d) for d in ids])
    refresh_review()


def deck_scope() -> set[int] | None:
    """Every deck id covered by the choice, with subdecks; None = all decks."""
    ids: set[int] = set()
    for did in decks():
        ids.update(mw.col.decks.deck_and_child_ids(did))
    return ids or None


def describe_decks() -> str:
    names = [mw.col.decks.name(d) for d in decks()]
    return ", ".join(names) if names else "All decks"


def tabs_in_decks() -> list[str]:
    """The AnKing tab names (and HINT for {{hint:}} fields) in the answer
    templates of the note types used in Look below's decks, in template order."""
    ids = deck_scope()
    if ids:
        mids = mw.col.db.list(
            "select distinct n.mid from cards c join notes n on n.id = c.nid "
            f"where (case when c.odid then c.odid else c.did end) in {ids2str(ids)}"
        )
    else:
        mids = mw.col.db.list("select distinct mid from notes")
    names: list[str] = []
    hint = False
    for mid in mids:
        model = mw.col.models.get(mid)
        for tmpl in (model or {}).get("tmpls", []):
            afmt = tmpl.get("afmt", "")
            for name in re.findall(r'<[^>]*class="hintBtn"[^>]*data-name="([^"]+)"', afmt):
                if name not in names:
                    names.append(name)
            hint = hint or "{{hint:" in afmt
    return names + ([HINT] if hint else [])


def _in_decks(card) -> bool:
    ids = deck_scope()
    return ids is None or (card.odid or card.did) in ids


def space_config(card) -> dict | None:
    """What the card page needs to step through sections, or None when Next
    section leaves this card alone."""
    s = settings()
    if not s["space"] or not card:
        return None
    if s["scope"] == "tagged" and not card.note().has_tag(s["tag"]):
        return None
    if not _in_decks(card):
        return None
    return {
        "tabsOff": s["tabs_off"],
        "offset": s["lines"],
        "skipTitle": s["skip_title"],
        "mark": s["mark"],
        "markWhen": s["mark_when"],
        "markColor": s["mark_color"],
        "showWhere": s["show_where"],
        "closeOnReturn": s["close_on_return"],
    }


def page_config(card) -> dict | None:
    """What the card page needs: the signal (flagged notes) and Next section."""
    if not card:
        return None
    s = settings()
    note = card.note()
    signal = None
    if s["enabled"] and note.has_tag(s["tag"]):
        signal = {k: s[k] for k in ("style", "color", "label")}
    space = space_config(card)
    return {"signal": signal, "space": space} if signal or space else None


def set_setting(key: str, value) -> None:
    s = settings()
    if key in ("enabled", "space", "skip_title", "show_where", "close_on_return"):
        value = bool(value) and value != "0"
    elif key == "style" and value not in dict(STYLES):
        return
    elif key == "mark" and value not in dict(MARKS):
        return
    elif key == "mark_when" and value not in MARK_WHEN:
        return
    elif key == "scope" and value not in SCOPES:
        return
    elif key in ("color", "mark_color") and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
        return
    elif key == "lines":
        value = _lines(value)
    elif key == "tab" and isinstance(value, dict):
        # {name, on}: unticked names are stored, so tabs found later start ticked.
        name = str(value.get("name", ""))
        off = [t for t in s["tabs_off"] if t != name]
        key, value = "tabs_off", off if value.get("on") else off + [name]
    elif key == "tabs_off":
        if not isinstance(value, list):
            return
        value = [str(t) for t in value]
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
    cfg = page_config(card)
    if not cfg:
        return text
    data = json.dumps(cfg).replace("&", "&amp;").replace("'", "&#39;")
    return text + f"<div id='sd-lookbelow' hidden data-cfg='{data}'></div>"


def refresh_review() -> None:
    """Settings or the tag changed: update the answer showing now."""
    reviewer = mw.reviewer
    if mw.state != "review" or not reviewer.card or reviewer.state != "answer":
        return
    cfg = page_config(reviewer.card)
    reviewer.web.eval(f"window.studyDeskLookBelow && studyDeskLookBelow.set({json.dumps(cfg)})")


# Next / Previous section: action name -> direction for the page's step().
SECTION_ACTIONS = {"look_next": 1, "look_prev": -1}


def covers_answer() -> bool:
    """The review screen shows an answer that Next section steps through."""
    reviewer = mw.reviewer
    return (mw.state == "review" and reviewer.state == "answer" and bool(reviewer.card)
            and space_config(reviewer.card) is not None)


def step(direction: int) -> None:
    """Reveal or bring up the next (1) or previous (-1) section. Never rates."""
    mw.reviewer.web.eval(f"window.studyDeskLookBelow && studyDeskLookBelow.step({int(direction)})")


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
