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
assert [s["id"] for s in kb["scopes"]] == ["review", "overview", "editor", "global"], kb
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
assert st["appearance"] == {"mode": "light", "theme": "slate", "zoom": 1.0} and len(st["sections"]) == 5, st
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
assert lb.settings()["lines"] == 0 and lb.settings()["mark"] == "draw"
assert lb.settings()["mark_color"] == "#1e88e5"
lb.set_setting("lines", "1.3")   # half-line steps
assert lb.settings()["lines"] == 1.5
lb.set_setting("lines", 99)      # clamped
assert lb.settings()["lines"] == 6
lb.set_setting("lines", "abc")   # not a number: 0
assert lb.settings()["lines"] == 0
lb.set_setting("mark", "nope")
lb.set_setting("mark_color", "#123456")
assert (lb.settings()["mark"], lb.settings()["mark_color"]) == ("draw", "#123456")
lb.set_setting("tab", {"name": "First Aid", "on": False})
lb.set_setting("tab", {"name": "Sketchy", "on": False})
lb.set_setting("tab", {"name": "First Aid", "on": True})
assert lb.settings()["tabs_off"] == ["Sketchy"], lb.settings()["tabs_off"]
assert d["keys"]["next"] == ["Space", "Right"] and d["keys"]["prev"] == ["Left"] and d["keys"]["next_changed"] is False, d["keys"]
assert [m[0] for m in d["marks"]][0] == "draw"
assert lb.clean_tag(' my "notes" ') == "my-notes"
flagged = col.new_note(col.models.by_name("Basic"))
flagged["Front"], flagged["Back"] = "q", "it's <b>a</b>"
flagged.add_tag("look-below")
col.add_note(flagged, col.decks.id("Default"))
card = flagged.cards()[0]
assert lb.count() == 1
html = lb.on_card_will_show("A", card, "reviewAnswer")
assert "id='sd-lookbelow'" in html and '"style": "tab"' in html and '"markColor": "#123456"' in html, html
assert lb.on_card_will_show("Q", card, "reviewQuestion") == "Q"
lb.set_setting("enabled", False)
# No signal, but Next section still covers every card in all decks.
html = lb.on_card_will_show("A", card, "reviewAnswer")
assert '"signal": null' in html and '"tabsOff": ["Sketchy"]' in html, html
lb.set_setting("scope", "tagged")
plain = col.new_note(col.models.by_name("Basic"))
plain["Front"], plain["Back"] = "q2", "a2"
col.add_note(plain, col.decks.id("Default"))
assert lb.on_card_will_show("A", plain.cards()[0], "reviewAnswer") == "A"
lb.set_setting("scope", "all")
assert lb.space_config(plain.cards()[0])
# Look below's own decks: a card outside them is left alone.
other = col.decks.id("Other deck")
lb.set_decks([other])
assert lb.describe_decks() == "Other deck" and lb.space_config(plain.cards()[0]) is None
lb.set_decks([])
lb.set_setting("enabled", True)
col.remove_notes([plain.id])
# The tab list comes from the answer templates of the note types in the decks.
m = col.models.by_name("Basic")
m["tmpls"][0]["afmt"] += ('<span id="hint-fa" class="hintBtn" data-name="First Aid"></span>'
                          '<span id="x" class="hintBtn tagBasedHintBtn hidden" data-name="Links"></span>{{hint:Back}}')
col.models.update_dict(m)
assert lb.tabs_in_decks() == ["First Aid", "hint"], lb.tabs_in_decks()
d = lbtab.data(None)
assert d["tabs"][0] == {"name": "First Aid", "label": "First Aid", "on": True} and d["tabs"][1]["label"] == "Anki hint fields", d["tabs"]
CONFIG["look_below"]["color"] = "#e53935"
col.remove_notes([flagged.id])
print("look below: ok")

note = col.new_note(col.models.by_name("Basic"))
note["Front"], note["Back"] = "q", "a"
col.add_note(note, col.decks.id("Default"))
sd = shinjers_study_desk.study_day
bar = sd.banner.banner_html()
assert "sdk-logo" in bar and "sdk-grid" in bar and ">Today<" in bar and ">Tomorrow<" in bar, bar
assert "<b>1</b> left" in bar and "New <b>1</b>" in bar and "sdk-fut" in bar, bar
assert "sdk-open" in bar and "Study tomorrow" not in bar, bar
assert "shinjerdesk:settings" in bar and ">Hide<" not in bar and "sdk-pill" not in bar, bar
# The Tomorrow row goes with its switch; an old style setting is dropped.
settings = sd.core.get_settings(col)
settings.update(banner_tomorrow=False)
sd.core.save_settings(col, {**settings, "banner_style": "a"})
bar = sd.banner.banner_html()
assert ">Today<" in bar and "tomorrow" not in bar.split("</style>")[-1].lower(), bar
assert "banner_style" not in sd.core.get_settings(col)
settings.update(banner_tomorrow=True)
# Compact and Off from before 1.6.0 both come back as the full bar; the switch turns it off.
for old in ({"banner": "compact"}, {"banner": "off"}, {"show_banner": False}):
    sd.core.save_settings(col, {k: v for k, v in {**settings, **old}.items() if k != "banner_on"})
    got = sd.core.get_settings(col)
    assert got["banner_on"] is True and not {"banner", "show_banner"} & set(got), got
    assert "sdk-grid" in sd.banner.banner_html()
sd.core.save_settings(col, {**settings, "banner_on": False})
assert sd.banner.banner_html() == ""
sd.core.save_settings(col, settings)
# Settings: the status bar section sits right under Window.
stab = next(t for t in shinjers_study_desk.TABS if t.id == "settings")
titles = [s["title"] for s in stab.data(None)["sections"]]
assert titles[:3] == ["Window", "Status bar on the Decks screen", "Study Day"], titles
stab.reveal = "status_bar"
assert stab.data(None)["reveal"] == "status_bar" and stab.data(None)["reveal"] is None
# Study ahead: its own row, like Today's; Tomorrow counts its cards until they're studied.
ahead_cids = []
for i in range(3):
    n = col.new_note(col.models.by_name("Basic"))
    n["Front"], n["Back"] = f"ahead {i}", "a"
    col.add_note(n, col.decks.id("Default"))
    c = n.cards()[0]
    c.type, c.queue, c.ivl, c.due = 2, 2, 10, col.sched.today + 1
    col.update_card(c)
    ahead_cids.append(c.id)
def rows_of(html):
    return html.split('<div class="sdk-grid">')[1]
assert "<b>4</b> due" in rows_of(sd.banner.banner_html())  # 1 new + 3 reviews tomorrow
sd.core.create_study_ahead(col, [], days=1, extra_new=0)
bar = rows_of(sd.banner.banner_html())
assert 'Ahead</span><span class="sdk-cnt"><b>3</b> left' in bar and "<b>4</b> due" in bar, bar
assert "sdk-track" not in bar and "sdk-head" not in bar, bar
c = col.get_card(ahead_cids[0])
c.start_timer()
c.timer_started -= 8
col.sched.answerCard(c, 3)
bar = rows_of(sd.banner.banner_html())
assert "<b>2</b> left" in bar and "Done <b>1</b>" in bar and "<b>3</b> due" in bar, bar
assert ">Today</span><span class=\"sdk-cnt\"><b>1</b> left" in bar, bar  # the Ahead review isn't in Today's Done
assert bar.split("Tomorrow")[0].count("Done <b>") == 0, bar
# Extra new cards studied ahead: New in its row; Tomorrow's new cards stay put.
sd.core.create_study_ahead(col, [], days=1, extra_new=1)
bar = rows_of(sd.banner.banner_html())
assert "<b>3</b> left" in bar.split("Ahead</span>")[1] and "New <b>1</b>" in bar.split("Ahead</span>")[1], bar
assert "<b>3</b> due" in bar, bar
sd.core.remove_study_ahead(col)
col.remove_cards_and_orphaned_notes(ahead_cids)
print("status bar: render ok")

# Freezing one deck: the bar, the tab and the deck list all name just that deck.
cardio = col.decks.id("Cardio")
settings = sd.core.get_settings(col)
settings["decks"] = [cardio]
sd.core.save_settings(col, settings)
sd.core.freeze(col, start_tomorrow=False)
bar = sd.banner.banner_html()
# One deck picked and frozen: the bar is a single line with a Frozen chip.
assert "sdk-one" in bar and ">Cardio</span>" in bar and "Frozen · Day 1" in bar, bar
assert "sdk-grid" not in bar.split("</style>")[-1] and ">Unfreeze</a>" in bar, bar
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
# Two decks picked: the full bar, never the one-line version.
settings["decks"] = [cardio, renal]
sd.core.save_settings(col, settings)
bar = sd.banner.banner_html().split("</style>")[-1]
assert "sdk sd-tokens frozen" in bar and "sdk-one" not in bar and "sdk-grid" in bar, bar
settings["decks"] = [cardio, col.decks.id("Default")]  # one of them still running
sd.core.save_settings(col, settings)
bar = sd.banner.banner_html().split("</style>")[-1]
assert "sdk-one" not in bar and "frozen" not in bar, bar
settings["decks"] = [renal]  # alone, and its freeze starts tomorrow
sd.core.save_settings(col, settings)
assert "Frozen from tomorrow" in sd.banner.banner_html()
rows = sd.banner.frozen_rows_css()
assert f'id="{renal}"' in rows and f'id="{cardio}"' in rows, rows
sd.core.unfreeze(col)
assert sd.banner.frozen_rows_css() == ""
print("status bar: frozen deck ok")
# What's new: a first install remembers the version and shows nothing; the page
# draws the newest changelog section; the switch sits in Settings > Window.
wn = shinjers_study_desk.whats_new
assert not wn._had_config and CONFIG["whats_new"]["seen"] == "", CONFIG["whats_new"]
shown = []
wn.show = shown.append
wn.on_profile_open()
assert CONFIG["whats_new"]["seen"] == wn.VERSION and not shown, CONFIG["whats_new"]
latest = wn.core.parse(wn.core.read_changelog(), wn.VERSION)[:1]
html = wn.page(latest)
assert f"Updated to {latest[0]['version']}" in html and "wn:notes" in html and "wn-t" in html, html
window_rows = next(t for t in shinjers_study_desk.TABS if t.id == "settings").settings()[0]["rows"]
assert window_rows[-1]["key"] == "whats_new" and window_rows[-1]["value"] is True, window_rows
print("whats new: ok")

# Upkeep waits for the startup sync and pauses during every sync, so a sync
# never rewrites the collection under a running Frozen Day action.
up = sd.upkeep
timers, ran = [], []
mw.progress = types.SimpleNamespace(single_shot=lambda ms, fn: timers.append(fn),
                                    timer=lambda *a, **k: object())
mw.can_auto_sync = lambda: True
redraws = []
mw.deckBrowser = types.SimpleNamespace(refresh=lambda: redraws.append(1))
sd.banner.on_deck_browser_render(None, types.SimpleNamespace(tree=""))
real_catch_up, sd.actions.catch_up_if_needed = sd.actions.catch_up_if_needed, lambda: ran.append(1)
up.on_profile_open()
up.check_day()
assert not ran, "upkeep ran before the startup sync"
up.on_sync_start()
timers.pop(0)()  # the 30 s fallback: a sync is running, so keep waiting
up.check_day()
assert not ran, "upkeep ran during a sync"
sd.core.freeze(col, start_tomorrow=False)  # the sync brings a freeze from another computer
up.on_sync_finish()
timers.pop(0)()
assert ran, "upkeep didn't resume after the sync"
assert redraws, "the Decks screen wasn't redrawn after a sync brought a freeze"
sd.core.unfreeze(col)
mw.can_auto_sync = lambda: False
up.on_profile_open()
timers.pop(0)()
assert len(ran) == 2, "upkeep didn't start without auto sync"
sd.actions.catch_up_if_needed = real_catch_up
print("upkeep: waits for sync ok")

col.close()
print("ALL OK")
