"""
The What's new popup: a small fixed-size window that opens once, the first
time Anki opens after the add-on updates (core.py picks the versions). It can
also be opened from the About tab. Drawn by web/css/whats_new.css; the HTML is
built here, there's no script.
"""

from __future__ import annotations

import html
import json

from aqt import mw
from aqt.qt import QColor, QDialog, QIcon, QTimer, QVBoxLayout
from aqt.utils import openLink
from aqt.webview import AnkiWebView

from .. import prefs, window
from ..about.tab import LINKS, VERSION
from . import core

_dialog: WhatsNewDialog | None = None
# Whether the add-on was used before this run (its config was saved at some
# point). Read when the add-on loads, before migrate() saves the config, so
# a first install can be told apart from an update from a version that
# didn't store the last version shown yet.
_old = mw.addonManager.getConfig(prefs.ADDON) or {}
_had_config = bool(_old.get("migrated") or _old.get("migrated_study_desk"))


def page(sections: list[dict]) -> str:
    rows = []
    for row in core.rows(sections):
        if "version" in row:
            rows.append(f'<div class="wn-ver">{html.escape(row["version"])}</div>')
        elif row["lead"]:
            rows.append(f'<div class="wn-t">{row["lead"]}</div><div class="wn-d">{row["text"]}</div>')
        else:
            rows.append(f'<div class="wn-d wn-wide">{row["text"]}</div>')
    base = f"/_addons/{prefs.ADDON}/web"
    return (
        f'<div class="wn"><div class="wn-head"><img src="{base}/img/logo.png" alt="">'
        f"<b>Updated to {html.escape(sections[0]['version'])}</b></div>"
        f'<div class="wn-body"><div class="wn-grid">{"".join(rows)}'
        f'<div class="wn-wide"><button type="button" class="wn-more" onclick="pycmd(\'wn:notes\')">'
        f"Full notes</button></div></div></div>"
        f'<div class="wn-foot"><button type="button" class="wn-quiet" onclick="pycmd(\'wn:off\')">'
        f"Don't show again</button><span class=\"wn-sp\"></span>"
        f'<button type="button" class="wn-btn" onclick="pycmd(\'wn:close\')">Close</button>'
        f'<button type="button" class="wn-btn wn-pri" onclick="pycmd(\'wn:open\')">'
        f"Open Study Desk</button></div></div>"
    )


class WhatsNewDialog(QDialog):
    def __init__(self, sections: list[dict]):
        super().__init__(mw)
        self.setWindowTitle("Shinjer's Study Desk")
        self.setWindowIcon(QIcon(window.LOGO))
        self.setFixedSize(460, 500)
        self.web = AnkiWebView(parent=self, title="whats new")
        self.web.set_bridge_command(self._on_cmd, self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web)

        look = prefs.appearance()
        color = window.theme_color(look, "--sheet")
        if color:
            self.web.page().setBackgroundColor(QColor(color))
        base = f"/_addons/{prefs.ADDON}/web"
        head = (
            "<script>document.documentElement.setAttribute('data-theme', "
            f"{json.dumps(look['theme'])});document.documentElement.setAttribute("
            f"'data-dark', '{1 if window.is_dark(look) else 0}');</script>"
        )
        self.web.stdHtml(
            page(sections),
            css=[f"{base}/css/tokens.css", f"{base}/css/whats_new.css"],
            js=[],
            head=head,
            context=self,
            default_css=False,
        )

    def _on_cmd(self, message: str) -> None:
        cmd = message.partition(":")[2]
        if cmd == "notes":
            openLink(LINKS["changes"])
            return
        if cmd == "off":
            prefs.set_value("whats_new.on", False)
            window.rerender("settings")
        self.close()
        if cmd == "open":
            window.open_desk()

    def done(self, result: int) -> None:  # Close, Esc and the title bar's ×
        global _dialog
        self.web.cleanup()
        _dialog = None
        super().done(result)


def show(sections: list[dict]) -> None:
    global _dialog
    if not sections:
        return
    if _dialog is not None:
        _dialog.close()
    _dialog = WhatsNewDialog(sections)
    _dialog.show()


def show_latest() -> None:
    """The About tab's What's new: the newest section, any time."""
    show(core.parse(core.read_changelog(), VERSION)[:1])


def on_profile_open() -> None:
    """After an update, show what changed once (unless turned off)."""
    cfg = prefs.get()["whats_new"]
    if cfg["seen"] == VERSION:
        return
    sections = core.to_show(core.parse(core.read_changelog(), VERSION), cfg["seen"], VERSION, _had_config)
    prefs.set_value("whats_new.seen", VERSION)
    if sections and cfg["on"]:
        # Let the main window finish drawing the Decks screen first.
        QTimer.singleShot(800, lambda: mw.col and show(sections))
