"""
The Look below tab: Next section on the answer side (its key, decks, which
cards, the tabs to open, offset, arrival mark), and the flag's signal (style,
color, label, tag). The keys can also be changed on the Keyboard tab; a key
picked here goes through the same conflict rules. Drawn by web/js/look_below.js.
"""

from __future__ import annotations

from aqt import dialogs, mw

from .. import prefs
from ..common.deck_picker import choose_decks
from ..tab import Tab
from . import core


def _keys() -> dict:
    """The current keys for "Look below on/off" and Next / Previous section, per place."""
    from ..keyboard import card_editor, remap

    try:
        review = remap.preview_reports()["review"][0]
    except Exception:
        review = {}
    return {
        "review": review.get("look_below", []),
        "editor": card_editor._editor_keys().get("look_below", []),
        "next": review.get("look_next", []),
        "prev": review.get("look_prev", []),
        "next_changed": "look_next" in (prefs.keyboard().get("review") or {}),
    }


def _bind_next(key: str | None, add: bool = False) -> None:
    """Give Next section `key`, or one more key with `add` (None: back to its
    default keys, Space and Right)."""
    from ..keyboard.tab import KeyboardTab, changed

    cfg = prefs.keyboard()
    if key is None:
        (cfg.get("review") or {}).pop("look_next", None)
    elif not KeyboardTab()._bind(cfg, {"scope": "review", "name": "look_next", "key": key, "add": add}):
        return
    prefs.save_keyboard(cfg)
    changed()


class LookBelowTab(Tab):
    id = "look_below"
    title = "Look below"
    icon = "below"
    live = True  # the flagged count changes as you flag notes

    def data(self, desk) -> dict:
        s = core.settings()
        off = set(s["tabs_off"])
        tabs = [{"name": n, "label": "Anki hint fields" if n == core.HINT else n, "on": n not in off}
                for n in core.tabs_in_decks()]
        return {
            **s,
            "deck": core.describe_decks(),
            "tabs": tabs,
            "count": core.count(),
            "keys": _keys(),
            "styles": core.STYLES,
            "colors": core.COLORS,
            "marks": core.MARKS,
            "lines_range": [core.MIN_LINES, core.MAX_LINES],
        }

    def handle(self, desk, cmd, arg) -> None:
        if cmd == "set" and isinstance(arg, dict):
            core.set_setting(str(arg.get("key", "")), arg.get("value"))
            desk.render()
        elif cmd == "tabs_all":
            # Tick or untick every tab in the list (others keep their state).
            names = core.tabs_in_decks()
            off = [t for t in core.settings()["tabs_off"] if t not in names]
            core.set_setting("tabs_off", off if str(arg) == "1" else off + names)
            desk.render()
        elif cmd == "decks":
            chosen = choose_decks(mw.col, core.decks(), desk, "Look below: choose decks")
            if chosen is not None:
                core.set_decks(chosen)
                desk.render()
        elif cmd == "key" and isinstance(arg, dict):
            _bind_next(str(arg["key"]) if arg.get("key") else None, bool(arg.get("add")))
            desk.render()
        elif cmd == "browse":
            dialogs.open("Browser", mw, search=(core.search(),))
        elif cmd == "keyboard":
            desk.show_tab("keyboard")
