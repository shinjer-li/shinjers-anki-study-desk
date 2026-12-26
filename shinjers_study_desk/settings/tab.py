"""
The Settings tab. It owns the add-on-wide settings (look, window, toolbar
link) and also shows every other tab's settings() sections, so a new tab's
options appear here without touching this file. Drawn by web/js/settings.js.
"""

from __future__ import annotations

from aqt import mw

from .. import prefs, window
from ..tab import Tab


class SettingsTab(Tab):
    id = "settings"
    title = "Settings"
    icon = "gear"
    # A section "id" to scroll to on the next draw (window.open_settings).
    reveal: str | None = None

    def data(self, desk) -> dict:
        others = [{**section, "tab": t.id}
                  for t in window.tabs() if t is not self for section in t.settings()]
        # Sections marked "top" go right under Window, the rest follow in tab order.
        sections = (self.settings() + [s for s in others if s.get("top")]
                    + [s for s in others if not s.get("top")])
        reveal, self.reveal = self.reveal, None
        return {
            "appearance": prefs.appearance(),
            "themes": [[k, v] for k, v in prefs.THEMES.items()],
            "sections": sections,
            "reveal": reveal,
        }

    def handle(self, desk, cmd, arg) -> None:
        # {"tab": owner id, "key": row key, "value": new value}
        if cmd != "set" or not isinstance(arg, dict):
            return
        owner = window.tab(arg.get("tab") or self.id)
        if owner is not None:
            owner.set_setting(desk, str(arg.get("key", "")), arg.get("value"))

    def settings(self) -> list[dict]:
        cfg = prefs.get()
        return [
            {
                "tab": self.id,
                "title": "Window",
                "rows": [
                    {"key": "on_top", "type": "switch", "value": bool(cfg["window"]["on_top"]),
                     "label": "Keep Shinjer's Study Desk above other windows"},
                    {"key": "toolbar_link", "type": "switch", "value": bool(cfg["toolbar_link"]),
                     "label": "Shinjer's Study Desk link in Anki's top bar",
                     "hint": "Next to Decks, Add and Browse. It's also in the Tools menu, "
                     "and on the Decks screen status bar."},
                    {"key": "whats_new", "type": "switch", "value": bool(cfg["whats_new"]["on"]),
                     "label": "Show what's new after an update",
                     "hint": "Once, the first time Anki opens after Shinjer's Study Desk updates. "
                     "It's also on the About tab."},
                ],
            }
        ]

    def set_setting(self, desk, key, value) -> None:
        on = bool(value) and value != "0"
        if key == "on_top":
            prefs.set_value("window.on_top", on)
            desk.update_on_top()
        elif key == "toolbar_link":
            prefs.set_value("toolbar_link", on)
            mw.toolbar.draw()
        elif key == "whats_new":
            prefs.set_value("whats_new.on", on)
        elif key in ("mode", "theme"):
            if prefs.set_appearance(key, str(value)):
                window.appearance_changed()
        else:
            return
        window.rerender(self.id)
