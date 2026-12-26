"""
The Next / Previous section keys (Space, Right, Left by default; Keyboard tab).

They aren't Qt shortcuts. An app-wide event filter takes the key first, but
only on the answer side of a card Look below covers. Anki, other add-ons, a
focused answer button or a second shortcut on the same key never see it there,
so Space can't rate the card. Everywhere else the key goes on as if we weren't
here: Space shows the answer or rates, the arrows reach the card (Image
Occlusion's own Left/Right), and typing in the type-answer box works.
"""

from __future__ import annotations

from aqt import mw
from aqt.qt import QApplication, QEvent, QKeyCombination, QKeyEvent, QKeySequence, QObject, Qt

from . import core

# Shift/Ctrl/Alt/Meta count; the keypad flag (set on arrow keys on macOS) doesn't.
MODIFIERS = (Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.ControlModifier
             | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.MetaModifier)


def pressed(evt: QKeyEvent) -> str:
    """The key as Qt's portable text, like the Keyboard tab shows it ("Space", "Right")."""
    combo = QKeyCombination(evt.modifiers() & MODIFIERS, evt.keyCombination().key())
    return QKeySequence(combo).toString(QKeySequence.SequenceFormat.PortableText)


class SectionKeys(QObject):
    def __init__(self) -> None:
        super().__init__()
        self.keys: dict[str, int] = {}  # key -> direction, set by keyboard/remap.py

    def eventFilter(self, obj, evt) -> bool:
        kind = evt.type()
        if kind not in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress) \
                or not isinstance(evt, QKeyEvent) or not self.keys:
            return False
        direction = self.keys.get(pressed(evt))
        if not direction or QApplication.activeWindow() is not mw or not core.covers_answer():
            return False
        # Accepting ShortcutOverride keeps every shortcut on this key from firing;
        # the key press that follows is ours.
        evt.accept()
        if kind == QEvent.Type.KeyPress and not evt.isAutoRepeat():
            core.step(direction)
        return True


section_keys = SectionKeys()


def set_keys(keys: dict[str, int]) -> None:
    section_keys.keys = dict(keys)


def install() -> None:
    QApplication.instance().installEventFilter(section_keys)
