"""
The Look below tab: turn the signal and Space jump on or off, pick its style,
color and label, rename the tag, and see the flagged notes. The keys are
bound on the Keyboard tab like any other. Drawn by web/js/look_below.js.
"""

from __future__ import annotations

from aqt import dialogs, mw

from ..tab import Tab
from . import core


def _keys(name: str) -> dict:
    """The current keys for "Look below on/off", per place."""
    from ..keyboard import card_editor, remap

    try:
        review = remap.preview_reports()["review"][0].get(name, [])
    except Exception:
        review = []
    return {"review": review, "editor": card_editor._editor_keys().get(name, [])}


class LookBelowTab(Tab):
    id = "look_below"
    title = "Look below"
    icon = "below"
    live = True  # the flagged count changes as you flag notes

    def data(self, desk) -> dict:
        return {
            **core.settings(),
            "count": core.count(),
            "keys": _keys("look_below"),
            "styles": core.STYLES,
            "colors": core.COLORS,
        }

    def handle(self, desk, cmd, arg) -> None:
        if cmd == "set" and isinstance(arg, dict):
            core.set_setting(str(arg.get("key", "")), arg.get("value"))
            desk.render()
        elif cmd == "browse":
            dialogs.open("Browser", mw, search=(core.search(),))
        elif cmd == "keyboard":
            desk.show_tab("keyboard")
