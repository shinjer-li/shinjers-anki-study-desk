"""
Smoke test: import the whole add-on with stubbed aqt/Qt and ask every tab for
its settings (plus the Keyboard and Settings tabs for their data), against a
real temporary collection. Catches import errors and typos.

Needs the `anki` package. Run:
    python test_smoke.py
"""

import os
import sys
import tempfile
import types

from anki.collection import Collection


class StubMeta(type):
    def __getattr__(cls, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return Stub()


class Stub(metaclass=StubMeta):
    """Anything: callable, subclassable, every attribute is another Stub."""

    def __init__(self, *a, **k): pass
    def __call__(self, *a, **k): return Stub()
    def __getattr__(self, name): return Stub()
    def __or__(self, other): return self


class StubModule(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return type(name, (Stub,), {})


class Hooks:
    def __getattr__(self, name):
        setattr(self, name, [])
        return getattr(self, name)


class QKeySequence(Stub):
    class SequenceFormat: PortableText = 0
    def __init__(self, k=""): self.s = getattr(k, "s", k)
    def toString(self, fmt=0): return self.s


class QAction(Stub):
    def shortcuts(self): return []
    def setShortcuts(self, keys): pass


class QShortcut(Stub):
    pass


class Reviewer:
    def onEnterKey(self): pass
    def _shortcutKeys(self): return [("Space", self.onEnterKey), ("Ctrl+1", lambda: None)]


class Overview:
    def _shortcutKeys(self): return [("o", lambda: None)]


CONFIG = {}
col = Collection(tempfile.mktemp(suffix=".anki2"))
mw = types.SimpleNamespace(
    col=col, state="deckBrowser", stateShortcuts=[], children=lambda: [],
    form=types.SimpleNamespace(menuTools=Stub(), actionUndo=QAction()),
    reviewer=Reviewer(), overview=Overview(), pm=types.SimpleNamespace(name="test"),
    addonManager=types.SimpleNamespace(
        getConfig=lambda name: CONFIG if name == "shinjers_study_desk" else None,
        writeConfig=lambda name, cfg: (CONFIG.clear(), CONFIG.update(cfg)),
        setWebExports=lambda *a: None, setConfigAction=lambda *a: None,
        addonsFolder=lambda: tempfile.gettempdir()),
)

for name in ["aqt", "aqt.qt", "aqt.utils", "aqt.operations", "aqt.operations.note",
             "aqt.operations.tag", "aqt.theme", "aqt.webview"]:
    sys.modules[name] = StubModule(name)
sys.modules["aqt"].mw = mw
sys.modules["aqt"].gui_hooks = Hooks()
qt = sys.modules["aqt.qt"]
qt.QKeySequence, qt.QAction, qt.QShortcut = QKeySequence, QAction, QShortcut

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import shinjers_study_desk  # noqa: E402

shinjers_study_desk.prefs.migrate()
shinjers_study_desk.keyboard.remap.on_profile_open()
for tab in shinjers_study_desk.TABS:
    sections = tab.settings()
    assert isinstance(sections, list) and all("rows" in s for s in sections), tab.id
    print(f"{tab.id}: settings ok ({len(sections)} section(s))")

kb = next(t for t in shinjers_study_desk.TABS if t.id == "keyboard").data(None)
assert [s["id"] for s in kb["scopes"]] == ["review", "overview", "global", "editor"], kb
review = next(s for s in kb["scopes"] if s["id"] == "review")
anking = next(g for g in review["groups"] if g["title"] == "AnKing & copy")
assert [r["name"] for r in anking["rows"]] == [
    "reveal_next", "reveal_all", "hint_next", "hint_all", "shuffle_occlusion", "copy_text",
    "copy_image"], anking
assert next(r for r in anking["rows"] if r["name"] == "reveal_next")["keys"] == ["c"], anking
editor = next(s for s in kb["scopes"] if s["id"] == "editor")
rows = {r["name"]: r for g in editor["groups"] for r in g["rows"]}
assert [g["title"] for g in editor["groups"]] == ["Cloze", "Note", "Browse"], editor
assert rows["cloze_new"]["keys"] == ["Ctrl+Shift+C"] and not rows["cloze_new"]["changed"], rows
assert rows["cloze_remove_all"]["keys"] == [] and not editor["errors"], editor
print("keyboard: data ok")

# Moving New cloze off Ctrl+Shift+C: Anki's key is then swallowed by the page.
ce = shinjers_study_desk.keyboard.card_editor
CONFIG.setdefault("keyboard", {})["editor"] = {"cloze_new": "Ctrl+Shift+Y", "duplicate": "Ctrl+Shift+N"}
sent = []
ce._send_keys(types.SimpleNamespace(web=types.SimpleNamespace(eval=sent.append)))
assert '"Ctrl+Shift+Y": "cloze_new"' in sent[0] and '["Ctrl+Shift+C"]' in sent[0], sent
st = shinjers_study_desk.keyboard.tab._editor_state()
assert "Browse window's own Ctrl+Shift+N" in st[2]["duplicate"], st[2]
CONFIG["keyboard"]["editor"] = {}
cloze = col.new_note(col.models.by_name("Cloze"))
assert ce.one_by_one_field(cloze) is None
print("making cards: ok")

# Taking a key from an action only takes that key; its other keys stay.
kbtab = next(t for t in shinjers_study_desk.TABS if t.id == "keyboard")
kbtab._states = lambda: {"review": ({}, {"show_answer": ["Space", "Return"], "again": ["1"],
                                         "hint_next": [], "reveal_next": ["C"]}, [], [])}
for how, name, key, holder, want in [
    ("swap", "again", "Return", "show_answer", ["Space", "1"]),
    ("delete", "again", "Return", "show_answer", ["Space"]),
    ("spare", "again", "Return", "show_answer", ["Space"]),
    ("delete", "hint_next", "C", "reveal_next", []),
    ("swap", "hint_next", "C", "reveal_next", ["F6"]),  # no old key to swap: spare
]:
    cfg = {}
    assert kbtab._bind(cfg, {"scope": "review", "name": name, "key": key, "resolve": how})
    assert cfg["review"][holder] == want and cfg["review"][name] == [key], (how, cfg)
print("keyboard: bind ok")
st = next(t for t in shinjers_study_desk.TABS if t.id == "settings").data(None)
assert st["appearance"] == {"mode": "auto", "theme": "slate"} and len(st["sections"]) == 4, st
print("settings: data ok")
ab = next(t for t in shinjers_study_desk.TABS if t.id == "about").data(None)
assert ab["version"] and "github" in ab["links"] and "ankiweb" not in ab["links"], ab
print("about: data ok")
assert CONFIG.get("migrated") is True

# Look below: Alt+F on both screens, the tab's data, settings, and the card marker.
lb = shinjers_study_desk.look_below.core
review_rows = {r["name"]: r for g in review["groups"] for r in g["rows"]}
assert review_rows["look_below"]["keys"] == ["Alt+F"], review_rows["look_below"]
assert rows["look_below"]["keys"] == ["Alt+F"], rows["look_below"]
lbtab = next(t for t in shinjers_study_desk.TABS if t.id == "look_below")
d = lbtab.data(None)
assert d["tag"] == "look-below" and d["style"] == "tab" and d["count"] == 0, d
assert d["keys"]["editor"] == ["Alt+F"], d["keys"]
lb.set_setting("color", "#00ff00")
lb.set_setting("color", "red")  # not a hex color: ignored
lb.set_setting("label", "  ")   # empty: back to the default
lb.set_setting("style", "nope")
assert (lb.settings()["color"], lb.settings()["label"], lb.settings()["style"]) == ("#00ff00", "↓ notes", "tab")
assert lb.clean_tag(' my "notes" ') == "my-notes"
flagged = col.new_note(col.models.by_name("Basic"))
flagged["Front"], flagged["Back"] = "q", "it's <b>a</b>"
flagged.add_tag("look-below")
col.add_note(flagged, col.decks.id("Default"))
card = flagged.cards()[0]
assert lb.count() == 1
html = lb.on_card_will_show("A", card, "reviewAnswer")
assert "id='sd-lookbelow'" in html and '"style": "tab"' in html, html
assert lb.on_card_will_show("Q", card, "reviewQuestion") == "Q"
lb.set_setting("enabled", False)
assert lb.on_card_will_show("A", card, "reviewAnswer") == "A"
lb.set_setting("enabled", True)
CONFIG["look_below"]["color"] = "#e53935"
col.remove_notes([flagged.id])
print("look below: ok")

note = col.new_note(col.models.by_name("Basic"))
note["Front"], note["Back"] = "q", "a"
col.add_note(note, col.decks.id("Default"))
bar = shinjers_study_desk.study_day.banner.banner_html()
assert "sdk-logo" in bar and ">Today<" in bar and ">Done<" in bar and "Tomorrow" in bar, bar
assert "<b>1</b> new" in bar and "~" not in bar, bar
assert "Next 7 days" not in bar and "sdk-flag" not in bar, bar
print("status bar: render ok")

# Freezing one deck: the bar, the tab and the deck list all name just that deck.
sd = shinjers_study_desk.study_day
cardio = col.decks.id("Cardio")
settings = sd.core.get_settings(col)
settings["decks"] = [cardio]
sd.core.save_settings(col, settings)
sd.core.freeze(col, start_tomorrow=False)
bar = sd.banner.banner_html()
assert "sdk sd-tokens frozen" in bar and "Cardio frozen, day 1" in bar and "Tomorrow" not in bar, bar
rows = sd.banner.frozen_rows_css()
assert f'tr.deck[id="{cardio}"]' in rows and f'id="{col.decks.id("Default")}"' not in rows, rows
day = next(t for t in shinjers_study_desk.TABS if t.id == "study_day").data(None)
assert day["head"]["title"] == "Cardio is frozen", day["head"]
assert [f["name"] for f in day["frozen"]] == ["Cardio"] and day["freeze_decks"] is None, day
assert "Other decks carry on" in day["head"]["lede"], day["head"]

# The Decks setting can change while frozen; Freeze then adds the new deck.
renal = col.decks.id("Renal")
settings["decks"] = [renal]
sd.core.save_settings(col, settings)
day = next(t for t in shinjers_study_desk.TABS if t.id == "study_day").data(None)
assert day["freeze_decks"] == "Renal", day["freeze_decks"]
assert day["head"]["state"] != "frozen", day["head"]
bar = sd.banner.banner_html()
assert "frozen" not in bar.split("</style>")[-1] and "Tomorrow" in bar, bar
sd.core.freeze(col, start_tomorrow=True)
day = next(t for t in shinjers_study_desk.TABS if t.id == "study_day").data(None)
assert [(f["name"], f["day"]) for f in day["frozen"]] == [("Cardio", 1), ("Renal", 0)], day["frozen"]
assert day["head"]["actions"][0]["label"] == "Unfreeze all", day["head"]
rows = sd.banner.frozen_rows_css()
assert f'id="{renal}"' in rows and f'id="{cardio}"' in rows, rows
sd.core.unfreeze(col)
assert sd.banner.frozen_rows_css() == ""
print("status bar: frozen deck ok")
col.close()
print("ALL OK")
