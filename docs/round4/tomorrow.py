"""
Round 4b: the Decks-screen bar with Tomorrow. A, B and C (as in round 4) each
with Tomorrow off and on, plus two new layouts built around Tomorrow (D, E),
and a mock of the Settings row that picks the style and toggles Tomorrow.

Writes png/tomorrow-*.png and a static tomorrow.html (no scripts).

    python3 docs/round4/tomorrow.py
"""

import html
import os
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build import BANNER_CSS, DECKS, PNG  # noqa: E402

WEB = "../../shinjers_study_desk/web"

# Sample numbers (tools/out/sample.json): today 20 new + 186 reviews left, 64
# done; tomorrow 163 reviews + 20 new, about 24 min.
DAY = {
    "due": dict(new=20, rev=186, done=64, left=206, mins="37 min"),
    "done": dict(new=0, rev=0, done=250, left=0, mins="41 min"),
}
TMR = dict(rev=163, new=20, total=183, mins="24 min")

CSS = BANNER_CSS + """
.sdk { margin-top: 6px; }
.cap { margin-top: 26px; }
.cap span { font-weight: 500; letter-spacing: 0; text-transform: none; color: var(--ink-3); opacity: .8; margin-left: 6px; }
/* Tomorrow, everywhere: the same colours, faded, so it reads as later. */
.fut { opacity: .5; }
.tm { color: var(--ink-3); }
.tm b { color: var(--ink-2); font-weight: 600; }
.vr { flex: none; width: 1px; align-self: stretch; background: var(--rule); margin: 2px 2px; }

/* A + bar on the same scale */
.a .row { display: grid; grid-template-columns: 74px 1fr auto; align-items: center; gap: 12px; }
.a .row + .row { margin-top: 4px; }
.a .row .lab { font-size: 12px; color: var(--ink-3); }
.a .row .bar { margin: 0; }
.a .row .tm { font-size: 12px; white-space: nowrap; min-width: 92px; text-align: right; }
.a .track { display: flex; }
/* A + line */
.a .tline { margin-left: auto; }
/* B + chip */
.b .tchip { flex: none; display: inline-flex; align-items: center; gap: 6px; font-size: 12.5px; white-space: nowrap; }
.b .bar { min-width: 150px; }
/* With Tomorrow on, B's key drops its words (swatch + number) to keep room for the bar. */
.b .key.compact { gap: 10px; }
/* C + column */
.c .n.t b { color: var(--ink-3); }
.c .n.t small { color: var(--ink-3); }
.c .nums .vr { align-self: center; height: 34px; margin: 0 2px; }
/* D: Today | Tomorrow side by side */
.d .sdk-strip { align-items: stretch; }
.d .sdk-logo { align-self: center; }
.d .half { flex: 1; min-width: 0; }
.d .half.t { flex: .72; }
.d .hh { display: flex; align-items: baseline; gap: 8px; font-size: 12px; color: var(--ink-3); }
.d .hh b { font-size: 18px; font-weight: 650; color: var(--ink); letter-spacing: -.01em; }
.d .half.t .hh b { color: var(--ink-2); }
.d .hh .t { margin-left: auto; }
.d .bar { margin: 7px 0 6px; }
.d .sdk-l { align-self: center; }
/* E: two tidy rows */
.e .rows { flex: 1; min-width: 0; display: grid; grid-template-columns: auto auto 1fr auto auto; align-items: center;
  column-gap: 14px; row-gap: 7px; }
.e .lab { font-size: 12px; font-weight: 600; color: var(--ink-2); }
.e .lab.t { color: var(--ink-3); font-weight: 500; }
.e .cnt { font-size: 13px; color: var(--ink-2); white-space: nowrap; }
.e .cnt b { color: var(--ink); font-weight: 650; }
.e .cnt.t b { color: var(--ink-2); }
.e .bar { margin: 0; height: 6px; }
.e .key { font-size: 11.5px; gap: 10px; }
.e .tt { font-size: 12px; color: var(--ink-3); text-align: right; white-space: nowrap; }

/* Settings mock */
.set { box-sizing: border-box; max-width: 760px; margin: 18px auto 0; background: var(--sheet); border-radius: 12px; border: 1px solid var(--rule);
  box-shadow: var(--shadow); padding: 6px 20px; font: 13px/1.45 var(--ui); color: var(--ink); }
.set-row { display: flex; align-items: center; gap: 24px; padding: 14px 0; }
.set-row + .set-row { border-top: 1px solid var(--rule); }
.set-text { flex: 1; min-width: 0; }
.set-label { font-weight: 600; font-size: 14px; }
.set-hint { color: var(--ink-3); font-size: 12.5px; margin-top: 2px; }
.seg { display: inline-flex; gap: 2px; padding: 3px; background: var(--soft); border-radius: 9px; }
.seg span { padding: 5px 12px; border-radius: 7px; color: var(--ink-3); font-weight: 500; white-space: nowrap; }
.seg span.on { background: var(--sheet); color: var(--ink); box-shadow: var(--chip-shadow); }
.sw2 { width: 36px; height: 21px; border-radius: 11px; background: var(--accent); position: relative; flex: none; }
.sw2::after { content: ""; position: absolute; top: 2.5px; right: 2.5px; width: 16px; height: 16px; border-radius: 50%;
  background: var(--accent-ink); }
.sw2.off { background: var(--rule-2); }
.sw2.off::after { right: auto; left: 2.5px; background: var(--sheet); }
"""


def bar(new, rev, done, fade=False, scale=None):
    """Segments in order New, Reviews, Done. With `scale`, the bar takes
    (its total / scale) of the width so two bars compare."""
    parts = [("violet", new), ("blue", rev), ("green", done)]
    segs = "".join(f'<i style="--c:var(--c-{c});flex:{n}"></i>' for c, n in parts if n)
    style = ""
    if scale:
        style = f' style="width:{(new + rev + done) / scale * 100:.1f}%"'
    return f'<div class="bar{" fut" if fade else ""}"{style}>{segs}</div>'


def key(new, rev, done):
    parts = [("violet", "New", new), ("blue", "Reviews", rev), ("green", "Done", done)]
    return '<div class="key">' + "".join(
        f'<span><i class="sw" style="--c:var(--c-{c})"></i>{lab} <b>{n}</b></span>' for c, lab, n in parts if n) + "</div>"


def logo(size=""):
    return f'<img class="sdk-logo" src="{WEB}/img/logo.png" alt="">'


LINKS = '<div class="sdk-l"><a class="open">Open</a><a class="quiet">Hide</a></div>'


def box(cls, cap, sub, inner):
    return (f'<div class="cap">{cap}<span>{sub}</span></div>'
            f'<div class="sdk {cls}"><div class="sdk-strip">{inner}</div></div>')


def head(d):
    if d["left"]:
        return f'<b>{d["left"]} cards left</b> today', f'about {d["mins"]}'
    return f'<b>All caught up</b> · {d["done"]} cards today', f'{d["mins"]} studied'


def a_off(d):
    h, t = head(d)
    return box("a", "A · headline + bar", "Tomorrow off", f'{logo()}<div class="sdk-t"><div class="sdk-head">{h}<span class="t">{t}</span></div>'
               f'{bar(d["new"], d["rev"], d["done"])}{key(d["new"], d["rev"], d["done"])}</div>{LINKS}')


def a_line(d):
    h, t = head(d)
    tl = f'<span class="tm tline">Tomorrow <b>{TMR["total"]}</b> · {TMR["mins"]}</span>'
    return box("a", "A · headline + bar", "Tomorrow on: one quiet line on the right of the key",
               f'{logo()}<div class="sdk-t"><div class="sdk-head">{h}<span class="t">{t}</span></div>'
               f'{bar(d["new"], d["rev"], d["done"])}<div class="key">{key(d["new"], d["rev"], d["done"])[17:-6]}{tl}</div></div>{LINKS}')


def a_bars(d):
    h, t = head(d)
    today = d["new"] + d["rev"] + d["done"]
    scale = max(today, TMR["total"])
    rows = (f'<div class="row"><span class="lab">Today</span><div class="track">{bar(d["new"], d["rev"], d["done"], scale=scale)}</div>'
            f'<span class="tm"><b>{d["left"] or d["done"]}</b> {"left" if d["left"] else "done"} · {d["mins"]}</span></div>'
            f'<div class="row"><span class="lab">Tomorrow</span><div class="track">{bar(TMR["new"], TMR["rev"], 0, True, scale)}</div>'
            f'<span class="tm"><b>{TMR["total"]}</b> due · {TMR["mins"]}</span></div>')
    return box("a", "A · headline + bar", "Tomorrow on: a second, faded bar on the same scale",
               f'{logo()}<div class="sdk-t"><div class="sdk-head">{h}</div><div style="margin-top:8px">{rows}</div>'
               f'<div style="margin-top:7px">{key(d["new"], d["rev"], d["done"])}</div></div>{LINKS}')


def b_lead(d):
    return f'<b>{d["left"]}</b> left · {d["mins"].replace(" min", " min")}' if d["left"] else "<b>All caught up</b>"


def b_off(d):
    return box("b", "B · one line", "Tomorrow off", f'{logo()}<span class="lead">{b_lead(d)}</span>'
               f'{bar(d["new"], d["rev"], d["done"])}{key(d["new"], d["rev"], d["done"])}{LINKS}')


def b_on(d):
    chip = (f'<span class="vr"></span><span class="tchip tm">Tomorrow <b>{TMR["total"]}</b> · {TMR["mins"]}</span>')
    parts = [("violet", "New", d["new"]), ("blue", "Reviews", d["rev"]), ("green", "Done", d["done"])]
    short = '<div class="key compact">' + "".join(
        f'<span title="{lab}"><i class="sw" style="--c:var(--c-{c})"></i><b>{n}</b></span>' for c, lab, n in parts if n) + "</div>"
    return box("b", "B · one line", "Tomorrow on: after a thin divider; the key keeps just the numbers",
               f'{logo()}<span class="lead">{b_lead(d)}</span>{bar(d["new"], d["rev"], d["done"])}{short}{chip}{LINKS}')


def c_nums(d, tmr):
    nums = "".join(f'<div class="n"><b>{n}</b><small><i class="sw" style="--c:var(--c-{c})"></i>{lab}</small></div>'
                   for c, lab, n in (("violet", "New", d["new"]), ("blue", "Reviews", d["rev"]), ("green", "Done", d["done"])))
    t = d["mins"]
    right = f'<div class="tt n"><b>{t}</b><small>{"left" if d["left"] else "studied"}</small></div>'
    if tmr:
        right = (f'<div class="tt n" style="display:flex;gap:22px;align-items:flex-end"><div><b>{t}</b><small>{"left" if d["left"] else "studied"}</small></div>'
                 f'<span class="vr"></span><div class="t"><b style="color:var(--ink-3)">{TMR["total"]}</b>'
                 f'<small>tomorrow · {TMR["mins"]}</small></div></div>')
    return nums + right


def c_off(d):
    return box("c", "C · three numbers", "Tomorrow off", f'{logo()}<div class="sdk-t"><div class="nums">{c_nums(d, False)}</div>'
               f'{bar(d["new"], d["rev"], d["done"])}</div>{LINKS}')


def c_on(d):
    return box("c", "C · three numbers", "Tomorrow on: a fourth, greyed number on the right",
               f'{logo()}<div class="sdk-t"><div class="nums">{c_nums(d, True)}</div>'
               f'{bar(d["new"], d["rev"], d["done"])}</div>{LINKS}')


def d_split(d):
    h = f'<b>{d["left"]}</b> left today' if d["left"] else f'<b>Done</b> · {d["done"]} today'
    today = (f'<div class="half"><div class="hh">{h}<span class="t">{d["mins"]}</span></div>'
             f'{bar(d["new"], d["rev"], d["done"])}{key(d["new"], d["rev"], d["done"])}</div>')
    tmr = (f'<div class="half t"><div class="hh"><b>{TMR["total"]}</b> tomorrow<span class="t">{TMR["mins"]}</span></div>'
           f'{bar(TMR["new"], TMR["rev"], 0, True)}{key(TMR["new"], TMR["rev"], 0)}</div>')
    return box("d", "D · today | tomorrow", "new: two halves, Tomorrow faded",
               f'{logo()}{today}<span class="vr"></span>{tmr}{LINKS}')


def e_rows(d):
    scale = max(d["new"] + d["rev"] + d["done"], TMR["total"])
    cnt = f'<b>{d["left"]}</b> left' if d["left"] else f'<b>{d["done"]}</b> done'
    rows = (f'<span class="lab">Today</span><span class="cnt">{cnt}</span>'
            f'<div>{bar(d["new"], d["rev"], d["done"], scale=scale)}</div>{key(d["new"], d["rev"], d["done"])}'
            f'<span class="tt">{d["mins"]}</span>'
            f'<span class="lab t">Tomorrow</span><span class="cnt t"><b>{TMR["total"]}</b> due</span>'
            f'<div>{bar(TMR["new"], TMR["rev"], 0, True, scale)}</div>{key(TMR["new"], TMR["rev"], 0)}'
            f'<span class="tt">{TMR["mins"]}</span>')
    return box("e", "E · two rows", "new: Today and Tomorrow as matching rows, bars on one scale",
               f'{logo()}<div class="rows">{rows}</div>{LINKS}')


def settings_mock(style="A", tomorrow=True):
    seg = "".join(f'<span class="{"on" if s == style else ""}">{s} · {n}</span>'
                  for s, n in (("A", "Headline"), ("B", "One line"), ("C", "Numbers")))
    return (f'<div class="cap">Settings<span>how you\'d pick it (Study Desk › Settings › Decks screen)</span></div>'
            f'<div class="set"><div class="set-row"><div class="set-text"><div class="set-label">Decks screen bar</div>'
            f'<div class="set-hint">How the bar above your decks looks.</div></div><div class="seg">{seg}</div></div>'
            f'<div class="set-row"><div class="set-text"><div class="set-label">Show tomorrow</div>'
            f'<div class="set-hint">Add tomorrow\'s cards and time to the bar.</div></div>'
            f'<span class="sw2{"" if tomorrow else " off"}"></span></div></div>')


PAGES = {
    "abc": lambda d: a_off(d) + a_line(d) + a_bars(d) + b_off(d) + b_on(d) + c_off(d) + c_on(d),
    "new": lambda d: d_split(d) + e_rows(d) + settings_mock(),
}


def render(page, name, body, light, height):
    doc = DECKS % {
        "bg": "#f5f5f5" if light else "#2c2c2c", "fg": "#222" if light else "#ddd",
        "bar": "#e9e9e9" if light else "#3a3a3a", "rule": "#d6d6d6" if light else "#444",
        "css": CSS, "bars": body}
    doc = doc.replace("<body>", f'<body class="sd-tokens" data-theme="slate"{"" if light else " data-dark=1"}>')
    path = os.path.join(HERE, "_tomorrow.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)
    page.set_viewport_size({"width": 1000, "height": height})
    page.goto("file://" + path)
    page.wait_for_timeout(250)
    out = os.path.join(PNG, f"tomorrow-{name}.png")
    page.screenshot(path=out, full_page=True)
    os.remove(path)
    print(os.path.relpath(out, os.path.dirname(os.path.dirname(HERE))))


def main():
    names = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(device_scale_factor=2)
        for group, fn in PAGES.items():
            for mode in ("light", "dark"):
                for state in ("due", "done"):
                    name = f"{group}-{mode}-{state}"
                    render(page, name, fn(DAY[state]), mode == "light", 600)
                    names.append(name)
        browser.close()
    write_page()


def write_page():
    e = html.escape
    secs = [
        ("A, B and C with Tomorrow", "Each style as it is now (Tomorrow off), then with Tomorrow on. A has two "
         "ways to show it: a quiet line, or a second faded bar on the same scale so you can see whether tomorrow "
         "is heavier than today.", "abc"),
        ("Two new layouts, and the Settings row", "D puts Today and Tomorrow side by side. E stacks them as two "
         "matching rows. Below them is how you'd pick the style and turn Tomorrow on or off in Settings. Any style "
         "you like can be added to that picker.", "new"),
    ]
    parts = []
    for title, lede, group in secs:
        parts.append(f"<h2>{e(title)}</h2><p class='lede'>{e(lede)}</p>")
        for mode in ("light", "dark"):
            for state, lab in (("due", "cards left"), ("done", "all caught up")):
                n = f"tomorrow-{group}-{mode}-{state}"
                parts.append(f"<h3>{mode.title()}, {lab}</h3><a href='png/{n}.png'><img src='png/{n}.png' alt=''></a>")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Decks bar with Tomorrow</title>
<style>
body {{ margin: 0 auto; max-width: 1060px; padding: 28px 24px 80px; font: 15px/1.5 system-ui, sans-serif;
  color: #2f3437; background: #f6f5f2; }}
h1 {{ font-size: 26px; margin: 0 0 4px; }} h2 {{ font-size: 20px; margin: 44px 0 4px; }}
h3 {{ font-size: 14px; margin: 22px 0 8px; color: #55585a; }}
.lede {{ max-width: 80ch; color: #55585a; margin: 0; }}
img {{ width: 100%; display: block; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
</style></head><body><h1>Study Desk · Decks bar with Tomorrow</h1>
<p class="lede">Round 4b previews, shown in Slate (the new default). Sample day: 206 cards left (20 new, 186
reviews), 64 done, about 37 min. Tomorrow: 163 reviews and 20 new, about 24 min.</p>
{''.join(parts)}</body></html>"""
    with open(os.path.join(HERE, "tomorrow.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    print("docs/round4/tomorrow.html")


if __name__ == "__main__":
    main()
