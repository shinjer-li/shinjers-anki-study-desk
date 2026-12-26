"""
Round 4 previews for Shinjer's Study Desk: deck picker and date in the top bar,
the New / Reviews / Done bar on Anki's Decks screen, a roomier Trouble Spots
top, and themes that tint the background as well as the buttons.

Each preview is the add-on's real page (web/) with tools/out/sample.json,
plus the variant's CSS and DOM changes, so nothing in the add-on changes yet.
Writes png/*.png and a static index.html (no scripts).

    python3 docs/round4/build.py
"""

import colorsys
import html
import json
import os
import re
import sys

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ADDON = os.path.join(ROOT, "shinjers_study_desk")
PNG = os.path.join(HERE, "png")
SAMPLE = os.path.join(ROOT, "tools", "out", "sample.json")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from screenshots import page_html  # noqa: E402

SIZE = {"width": 1360, "height": 860}

# ── Top bar: deck picker + date ──────────────────────────────────────────────

CHEV_DOWN = ('<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>')

TOP_CSS = """
.topbar { gap: .9rem; }
.v-deck { display: inline-flex; align-items: center; gap: .45rem; height: 2.2rem; padding: 0 .7rem;
  border: 0; border-radius: .6rem; background: transparent; color: var(--ink-2); font: inherit; font-size: .95rem;
  cursor: pointer; max-width: 22rem; }
.v-deck span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.v-deck:hover { background: var(--soft); color: var(--ink); }
.v-deck .ico { flex: none; width: 1.05rem; height: 1.05rem; color: var(--ink-3); }
.v-deck .more { color: var(--ink-3); font-size: .85rem; }
.v-date { color: var(--ink-3); font-size: .95rem; white-space: nowrap; font-variant-numeric: tabular-nums; }
/* The page no longer repeats them. */
#tab-study_day .sd-when, #tab-study_day .sd-decks, #tab-trouble .tr-decks { display: none !important; }
"""

TOP_VARIANT_CSS = {
    # 1: like the mockup. Quiet deck button after the title, date before zoom.
    "a": "",
    # 2: a divider, a filled deck chip, and the date as a pill with a calendar icon.
    "b": """
.v-sep { width: 1px; height: 1.4rem; background: var(--rule-2); }
.v-deck { background: var(--soft); color: var(--ink); font-weight: 500; }
.v-deck:hover { background: var(--rule); }
.v-date { display: inline-flex; align-items: center; gap: .45rem; height: 2.2rem; padding: 0 .8rem;
  border-radius: .6rem; background: var(--soft); color: var(--ink-2); font-weight: 500; }
.v-date .ico { width: 1rem; height: 1rem; color: var(--ink-3); }
""",
    # 3: date stacked under the title; deck chip outlined with an accent dot.
    "c": """
.top-title { display: flex; flex-direction: column; line-height: 1.15; }
.top-title small { font-size: .8rem; font-weight: 500; color: var(--ink-3); letter-spacing: 0; }
.v-deck { margin-left: .6rem; box-shadow: inset 0 0 0 1px var(--rule-2); border-radius: 999px; padding: 0 .85rem 0 .7rem;
  color: var(--ink); font-weight: 500; }
.v-deck:hover { box-shadow: inset 0 0 0 1px var(--ink-3); background: transparent; }
.v-dot { width: .5rem; height: .5rem; border-radius: 50%; background: var(--accent); flex: none; }
.topbar { min-height: 4.2rem; }
""",
}

TOP_JS = """
([v, deck, more, date, longDate, tab]) => {
  const ic = (n) => desk.icon(n);
  const title = document.querySelector('.top-title');
  const r = document.querySelector('.top-r');
  const label = `<span>${deck}</span>${more ? `<span class="more">+${more}</span>` : ''}`;
  const chev = `%s`;
  let chip;
  if (v === 'c') chip = `<button class="v-deck"><i class="v-dot"></i>${label}${chev}</button>`;
  else chip = `<button class="v-deck">${ic('layers')}${label}${chev}</button>`;
  if (v === 'b') chip = `<span class="v-sep"></span>` + chip;
  title.insertAdjacentHTML('afterend', chip);
  if (v === 'c') title.insertAdjacentHTML('beforeend', `<small>${longDate}</small>`);
  else if (v === 'b') r.insertAdjacentHTML('afterbegin', `<span class="v-date">${ic('calendar')}${date}</span>`);
  else r.insertAdjacentHTML('afterbegin', `<span class="v-date">${date}</span>`);
  if (tab === 'trouble') {
    // Refresh and Export move up to the top bar, as in the mockup.
    const acts = document.querySelector('#tab-trouble .tr-actions');
    if (acts) acts.remove();
    r.insertAdjacentHTML('afterbegin',
      `<button class="btn sm">${ic('refresh')}Refresh</button>` +
      `<button class="btn sm">${ic('download')}Export${chev}</button>`);
  }
}
""" % CHEV_DOWN

# ── Trouble: roomier top ─────────────────────────────────────────────────────

TROUBLE_ROOMY_CSS = """
#tab-trouble { padding-top: 1.3rem; }
#tab-trouble .tr-controls { gap: .8rem 2.2rem; }
#tab-trouble .tr-ctl { gap: .7rem; }
#tab-trouble .tr-group { width: 15rem; }
#tab-trouble .tr-sheet { margin-top: 1.8rem; }
#tab-trouble .tr-colhead { padding-bottom: 1rem; }
#tab-trouble .tr-coltitle .tr-meta { margin-top: .15rem; }
/* One line per card, like the mockup: rows stay even and scan faster. */
#tab-trouble .tr-text { white-space: nowrap; padding-top: 0; padding-bottom: 0; }
#tab-trouble .tr-clamp { display: block; -webkit-line-clamp: unset; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
#tab-trouble .tr-card > * { height: 2.75rem; }
#tab-trouble .tr-row > * { height: 3.15rem; }
#tab-trouble .tr-path { font-size: .76rem; margin-bottom: .05rem; }
#tab-trouble td.num { color: var(--ink-2); }
#tab-trouble .tr-miss { display: inline-flex; align-items: center; height: 1.35rem; padding: 0 .5rem; border-radius: .4rem;
  background: var(--c-red-bg); color: var(--c-red); font-size: .8rem; font-weight: 600; margin-right: .55rem; }
"""

# Tiles: the mockup's four numbers, with colour only on the icon chip and a faint tint.
TILES_CSS = """
.v-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: .9rem; margin-top: 1.4rem; }
.v-stat { display: flex; align-items: center; gap: .9rem; padding: .95rem 1.1rem; border-radius: .8rem;
  background: color-mix(in srgb, var(--hue-bg) 45%, var(--ground)); }
.v-stat .chip { flex: none; width: 2.3rem; height: 2.3rem; border-radius: .6rem; display: grid; place-items: center;
  background: var(--ground); color: var(--hue); box-shadow: var(--chip-shadow); }
.v-stat .chip svg { width: 1.15rem; height: 1.15rem; }
.v-stat b { display: block; font-size: 1.55rem; font-weight: 650; letter-spacing: -.02em; line-height: 1.1; color: var(--ink); }
.v-stat small { display: block; font-size: .85rem; color: var(--ink-3); margin-top: .1rem; }
.v-stat small em { font-style: normal; color: var(--ink-2); }
@container (max-width: 74rem) { .v-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
"""

# Strip: the same four numbers without boxes, split by space only.
STRIP_CSS = """
.v-stats { display: flex; gap: 3.2rem; margin-top: 1.5rem; padding: 0 .7rem; }
.v-stat b { display: block; font-size: 1.7rem; font-weight: 650; letter-spacing: -.02em; line-height: 1.1; color: var(--ink); }
.v-stat small { display: flex; align-items: center; gap: .4rem; font-size: .85rem; color: var(--ink-3); margin-top: .2rem; }
.v-stat small i { width: .55rem; height: .55rem; border-radius: 50%; background: var(--hue); }
.v-stat small em { font-style: normal; color: var(--ink-2); }
.v-stat .chip { display: none; }
"""

TROUBLE_JS = """
([s]) => {
  const ic = (n) => desk.icon(n);
  const pct = (v) => (v * 100).toFixed(1) + '%';
  const n = (v) => v.toLocaleString('en-US');
  const stat = (hue, icon, big, small) => `<div class="v-stat" style="--hue:var(--c-${hue});--hue-bg:var(--c-${hue}-bg)">
    <span class="chip">${ic(icon)}</span><div><b class="num">${big}</b><small><i></i>${small}</small></div></div>`;
  const rng = s.range ? ` · <em>your range ${Math.round(s.range[0]*100)}–${Math.round(s.range[1]*100)}%</em>` : '';
  const html = `<div class="v-stats">` +
    stat('blue', 'layers', n(s.reviews), 'reviews') +
    stat('violet', 'calendar', n(s.cards), 'cards') +
    stat('amber', 'undo', n(s.again), 'pressed Again') +
    stat('red', 'target', pct(s.rate), 'miss rate' + rng) + `</div>`;
  document.querySelector('#tab-trouble .tr-bar').insertAdjacentHTML('afterend', html);
  // The Topics head now just names the grouping and period.
  const metas = document.querySelectorAll('#tab-trouble .tr-meta');
  metas[0].innerHTML = 'Ranked by miss rate, last 30 days';
  // The drill head: a red "83 missed" pill, then the hint.
  const m = metas[1].textContent.match(/[\\d,]+/);
  metas[1].innerHTML = `<span class="tr-miss">${m ? m[0] : ''} missed</span>double-click a card to open it`;
}
"""

# ── Themes: accent + background ──────────────────────────────────────────────

# theme: (accent light, accent dark, hue for the background, saturation)
THEMES = {
    "paper": (40, .10), "slate": (210, .28), "frost": (205, .38), "navy": (218, .40),
    "indigo": (242, .36), "sage": (140, .26), "teal": (175, .34), "sand": (36, .40),
    "rose": (348, .36), "plum": (312, .28), "graphite": (210, .08),
}


def hsl(h, s, lum):
    r, g, b = colorsys.hls_to_rgb(h / 360, lum, min(1, s))
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def theme_css(style: str) -> str:
    """Tinted neutrals for every theme, light and dark. "tint" tints every
    surface a little; "frame" tints the rail and side panel more and leaves
    the reading area near white (or near black)."""
    out = []
    for name, (h, s) in THEMES.items():
        if style == "tint":
            light = dict(page=hsl(h, s, .955), ground=hsl(h, s * .9, .988), sheet=hsl(h, s * .9, .988),
                         shell=hsl(h, s, .948), side=hsl(h, s, .972), soft=hsl(h, s, .935),
                         hover=hsl(h, s, .962), rule=hsl(h, s * .8, .915), rule2=hsl(h, s * .7, .86),
                         shellhover=hsl(h, s, .915))
            dark = dict(page=hsl(h, s * .5, .085), ground=hsl(h, s * .45, .118), sheet=hsl(h, s * .45, .118),
                        shell=hsl(h, s * .5, .09), side=hsl(h, s * .45, .108), soft=hsl(h, s * .4, .17),
                        hover=hsl(h, s * .4, .145), rule=hsl(h, s * .35, .18), rule2=hsl(h, s * .3, .235),
                        shellhover=hsl(h, s * .45, .15))
        else:
            light = dict(page=hsl(h, s * 1.2, .93), ground=hsl(h, s * .4, .995), sheet=hsl(h, s * .4, .995),
                         shell=hsl(h, s * 1.3, .925), side=hsl(h, s * 1.1, .962), soft=hsl(h, s * .9, .94),
                         hover=hsl(h, s * .7, .965), rule=hsl(h, s * .6, .92), rule2=hsl(h, s * .6, .86),
                         shellhover=hsl(h, s * 1.3, .885))
            dark = dict(page=hsl(h, s * .7, .1), ground="#1f2022", sheet="#1f2022",
                        shell=hsl(h, s * .7, .115), side=hsl(h, s * .55, .13), soft=hsl(h, s * .3, .175),
                        hover=hsl(h, s * .25, .145), rule=hsl(h, s * .2, .185), rule2=hsl(h, s * .2, .24),
                        shellhover=hsl(h, s * .6, .17))
        for sel, t in ((f'[data-theme="{name}"]', light), (f'[data-theme="{name}"][data-dark="1"]', dark)):
            out.append(f"{sel} {{ --page:{t['page']}; --ground:{t['ground']}; --sheet:{t['sheet']}; "
                       f"--shell:{t['shell']}; --side:{t['side']}; --soft:{t['soft']}; --hover:{t['hover']}; "
                       f"--rule:{t['rule']}; --rule-2:{t['rule2']}; --row-sel:{t['soft']}; "
                       f"--shell-hover:{t['shellhover']}; }}")
    return "\n".join(out)


# ── Banner on Anki's Decks screen ────────────────────────────────────────────

DECKS = """<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="../../shinjers_study_desk/web/css/tokens.css"><style>
body { margin: 0; font: 13px/1.4 system-ui, sans-serif; background: %(bg)s; color: %(fg)s; }
.top { display: flex; justify-content: center; gap: 22px; padding: 9px; background: %(bar)s; border-bottom: 1px solid %(rule)s; }
.top a { color: inherit; text-decoration: none; }
table { margin: 14px auto 0; border-collapse: collapse; min-width: 420px; }
th { text-align: right; font-weight: 600; opacity: .7; padding: 4px 14px; }
th:first-child, td:first-child { text-align: left; }
td { padding: 5px 14px; text-align: right; }
.due { color: #2e9e5b; } .new { color: #3b82f6; }
%(css)s
</style></head><body>
<div class="top"><a>Decks</a><a>Add</a><a>Browse</a><a>Stats</a><a>Sync</a></div>
%(bars)s
<table><tr><th>Deck</th><th>New</th><th>Due</th></tr>
<tr><td>AnKing Step 1</td><td class="new">20</td><td class="due">186</td></tr>
<tr><td>Default</td><td>0</td><td>0</td></tr></table>
</body></html>"""

BANNER_CSS = """
.sdk { font: 13px/1.45 var(--ui); color: var(--ink); max-width: 760px; margin: 12px auto 8px; text-align: left;
  font-variant-numeric: tabular-nums; }
.sdk + .sdk { margin-top: 26px; }
.cap { max-width: 760px; margin: 22px auto -4px; font: 600 11px/1 var(--ui); letter-spacing: .06em; text-transform: uppercase;
  color: var(--ink-3); }
.sdk-strip { display: flex; align-items: center; gap: 16px; background: var(--sheet); border-radius: 10px;
  padding: 12px 14px 12px 14px; box-shadow: var(--shadow); border: 1px solid var(--rule); }
.sdk-logo { flex: none; display: block; width: 34px; height: 34px; border-radius: 9px; object-fit: cover; }
.sdk-t { flex: 1; min-width: 0; }
.sdk-head { display: flex; align-items: baseline; gap: 8px; font-size: 13px; color: var(--ink-2); }
.sdk-head b { font-size: 15px; font-weight: 650; color: var(--ink); }
.sdk-head .t { margin-left: auto; color: var(--ink-3); }
.bar { display: flex; gap: 3px; height: 7px; margin: 7px 0 6px; }
.bar i { min-width: 4px; border-radius: 3px; background: var(--c); }
.key { display: flex; gap: 14px; font-size: 12px; color: var(--ink-3); }
.key span { display: inline-flex; align-items: center; gap: 5px; }
.key b { color: var(--ink); font-weight: 600; }
.sw { width: 8px; height: 8px; border-radius: 2px; background: var(--c); }
.sdk-l { flex: none; display: flex; align-items: center; gap: 12px; font-size: 12px; }
.open { color: var(--accent-ink); background: var(--accent); border-radius: 6px; padding: 5px 12px; font-weight: 600; }
.quiet { color: var(--ink-3); text-decoration: underline; text-underline-offset: 3px; }
.ahead { color: var(--ink-3); font-size: 12px; margin-left: auto; }
/* B: one line */
.b .sdk-strip { padding: 9px 12px; gap: 14px; }
.b .sdk-logo { width: 26px; height: 26px; border-radius: 7px; }
.b .lead { flex: none; font-size: 13px; color: var(--ink-2); white-space: nowrap; }
.b .lead b { font-size: 14px; color: var(--ink); font-weight: 650; }
.b .bar { flex: 1; margin: 0; height: 8px; }
.b .key { flex: none; }
/* C: three numbers over the bar */
.c .nums { display: flex; gap: 26px; align-items: flex-end; }
.c .n b { display: block; font-size: 20px; font-weight: 650; letter-spacing: -.02em; line-height: 1.05; color: var(--ink); }
.c .n small { display: flex; align-items: center; gap: 5px; font-size: 11.5px; color: var(--ink-3); }
.c .tt { margin-left: auto; text-align: right; }
.c .bar { height: 6px; margin: 9px 0 0; }
"""


def banner_variants(base: str, state: str = "due") -> str:
    logo = f'<img class="sdk-logo" src="{base}/img/logo.png" alt="">'
    links = '<div class="sdk-l"><a class="open">Open</a><a class="quiet">Hide</a></div>'

    def bar(new, rev, done):
        parts = [("violet", new), ("blue", rev), ("green", done)]
        return '<div class="bar">' + "".join(
            f'<i style="--c:var(--c-{c});flex:{n}"></i>' for c, n in parts if n) + "</div>"

    def key(new, rev, done):
        parts = [("violet", "New", new), ("blue", "Reviews", rev), ("green", "Done", done)]
        return '<div class="key">' + "".join(
            f'<span><i class="sw" style="--c:var(--c-{c})"></i>{lab} <b>{n}</b></span>'
            for c, lab, n in parts if n) + "</div>"

    if state == "done":
        new, rev, done, head, t = 0, 0, 250, "<b>All caught up</b> · 250 cards today", "41 min studied"
    else:
        new, rev, done, head, t = 20, 186, 64, "<b>206 cards left</b> today", "about 37 min"
    a = (f'<div class="cap">A · headline + bar</div><div class="sdk a"><div class="sdk-strip">{logo}<div class="sdk-t">'
         f'<div class="sdk-head">{head}<span class="t">{t}</span></div>{bar(new, rev, done)}{key(new, rev, done)}'
         f'</div>{links}</div></div>')
    lead = "<b>All caught up</b>" if state == "done" else "<b>206</b> left · 37 min"
    b = (f'<div class="cap">B · one line</div><div class="sdk b"><div class="sdk-strip">{logo}'
         f'<span class="lead">{lead}</span>{bar(new, rev, done)}{key(new, rev, done)}{links}</div></div>')
    nums = "".join(
        f'<div class="n"><b>{n}</b><small><i class="sw" style="--c:var(--c-{c})"></i>{lab}</small></div>'
        for c, lab, n in (("violet", "New", new), ("blue", "Reviews", rev), ("green", "Done", done)))
    c = (f'<div class="cap">C · three numbers</div><div class="sdk c"><div class="sdk-strip">{logo}<div class="sdk-t">'
         f'<div class="nums">{nums}<div class="tt n"><b>{t.replace("about ", "")}</b><small>'
         f'{"studied" if state == "done" else "left"}</small></div></div>{bar(new, rev, done)}</div>{links}</div></div>')
    return a + b + c


# ── shots ────────────────────────────────────────────────────────────────────


def boot(page, sample, tab, mode, theme, css="", js=None, args=None, size=SIZE):
    harness = os.path.join(ADDON, "_round4.html")
    with open(harness, "w", encoding="utf-8") as f:
        f.write(page_html(mode, theme).replace("</head>", f"<style>{css}</style></head>"))
    page.set_viewport_size(size)
    page.goto("file://" + harness)
    b = {"tabs": sample["tabs"], "active": tab, "appearance": {"mode": mode, "theme": theme},
         "night": mode == "dark"}
    page.evaluate("([b, id, data]) => { desk.boot(b); desk.receive(id, data); }", [b, tab, sample["data"][tab]])
    if js:
        page.evaluate(js, args)
    page.wait_for_timeout(250)
    os.remove(harness)


def shoot(page, name, clip=None):
    path = os.path.join(PNG, name + ".png")
    page.screenshot(path=path, clip=clip)
    print(os.path.relpath(path, ROOT))


def top_args(sample, v, tab):
    sd = sample["data"]["study_day"]
    deck = sd["decks"] if tab == "study_day" else sample["data"]["trouble"]["controls"]["decks"]
    return [v, deck, 0, "Fri, Dec 25", "Friday, December 25", tab]


def main():
    with open(SAMPLE, encoding="utf-8") as f:
        sample = json.load(f)
    os.makedirs(PNG, exist_ok=True)
    tr = sample["data"]["trouble"]
    summary = dict(tr["summary"], range=tr.get("range"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport=SIZE, device_scale_factor=2)

        # 1. Top bar versions, on both tabs; close-ups of the bar.
        for v in "abc":
            css = TOP_CSS + TOP_VARIANT_CSS[v]
            for tab in ("study_day", "trouble"):
                extra = TROUBLE_ROOMY_CSS + TILES_CSS if tab == "trouble" else ""
                js = TOP_JS
                boot(page, sample, tab, "light", "paper", css + extra, js, top_args(sample, v, tab))
                if tab == "trouble":
                    page.evaluate(TROUBLE_JS, [summary])
                shoot(page, f"top-{v}-{tab}")
                shoot(page, f"top-{v}-{tab}-bar", clip={"x": 0, "y": 0, "width": 1360, "height": 120})
        boot(page, sample, "study_day", "dark", "paper", TOP_CSS, TOP_JS, top_args(sample, "a", "study_day"))
        shoot(page, "top-a-study_day-dark")

        # 2. Trouble top: before, tiles, strip.
        boot(page, sample, "trouble", "light", "paper")
        shoot(page, "trouble-now")
        for name, sc in (("tiles", TILES_CSS), ("strip", STRIP_CSS)):
            boot(page, sample, "trouble", "light", "paper", TOP_CSS + TROUBLE_ROOMY_CSS + sc, TOP_JS,
                 top_args(sample, "a", "trouble"))
            page.evaluate(TROUBLE_JS, [summary])
            shoot(page, f"trouble-{name}")
        boot(page, sample, "trouble", "dark", "paper", TOP_CSS + TROUBLE_ROOMY_CSS + TILES_CSS, TOP_JS,
             top_args(sample, "a", "trouble"))
        page.evaluate(TROUBLE_JS, [summary])
        shoot(page, "trouble-tiles-dark")

        # 3. Themes: accent + background, two styles, light and dark.
        small = {"width": 1100, "height": 690}
        for style in ("tint", "frame"):
            css = TOP_CSS + theme_css(style)
            for mode in ("light", "dark"):
                for name in THEMES:
                    boot(page, sample, "study_day", mode, name, css, TOP_JS,
                         top_args(sample, "a", "study_day"), size=small)
                    path = os.path.join(PNG, f"theme-{style}-{mode}-{name}.png")
                    page.screenshot(path=path, scale="css")
            print(f"themes: {style}")

        # 4. Banner on the Decks screen.
        for mode in ("light", "dark"):
            for state in ("due", "done"):
                light = mode == "light"
                doc = DECKS % {
                    "bg": "#f5f5f5" if light else "#2c2c2c", "fg": "#222" if light else "#ddd",
                    "bar": "#e9e9e9" if light else "#3a3a3a", "rule": "#d6d6d6" if light else "#444",
                    "css": BANNER_CSS, "bars": banner_variants("../../shinjers_study_desk/web", state)}
                doc = doc.replace("<body>", f'<body class="sd-tokens" data-theme="paper"'
                                            f'{"" if light else " data-dark=1"}>')
                path = os.path.join(HERE, "_banner.html")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(doc)
                page.set_viewport_size({"width": 1000, "height": 560})
                page.goto("file://" + path)
                page.wait_for_timeout(250)
                shoot(page, f"banner-{mode}-{state}")
                os.remove(path)
        browser.close()
    write_index()


SECTIONS = [
    ("1 · Deck picker and date in the top bar",
     "The deck name becomes a button in the top bar (it opens the same deck picker as Change does today), and the "
     "date moves up next to zoom. Study Day no longer repeats the date or the \"Decks: … Change\" line, and Trouble "
     "drops its Decks control. On Trouble, Refresh and Export also move up, as in the mockup.",
     [("A · like the mockup: quiet deck button, date before zoom", ["top-a-study_day-bar", "top-a-trouble-bar",
                                                                     "top-a-study_day", "top-a-trouble",
                                                                     "top-a-study_day-dark"]),
      ("B · divider, filled deck chip, date pill with a calendar icon", ["top-b-study_day-bar", "top-b-trouble-bar",
                                                                          "top-b-study_day", "top-b-trouble"]),
      ("C · date under the title, outlined deck pill", ["top-c-study_day-bar", "top-c-trouble-bar",
                                                         "top-c-study_day", "top-c-trouble"])]),
    ("2 · Trouble Spots: a roomier top",
     "The mockup's layout with calmer colours: more space between the controls, the four numbers back as tiles "
     "with colour only on the icon and a faint tint (or as a plain strip), one line per card so rows stay even, "
     "and a red \"83 missed\" tag on the card list.",
     [("Now (v1.5.0)", ["trouble-now"]),
      ("Tiles: faint tint, coloured icon", ["trouble-tiles", "trouble-tiles-dark"]),
      ("Strip: no boxes", ["trouble-strip"])]),
    ("3 · New / Reviews / Done on Anki's Decks screen",
     "The Today, Done and Tomorrow rows are replaced with the bar. Shown with cards left, and when you're done.",
     [("Light, cards left", ["banner-light-due"]), ("Light, all caught up", ["banner-light-done"]),
      ("Dark, cards left", ["banner-dark-due"]), ("Dark, all caught up", ["banner-dark-done"])]),
]


def write_index():
    e = html.escape
    parts = []
    for title, lede, groups in SECTIONS:
        parts.append(f"<h2>{e(title)}</h2><p class='lede'>{e(lede)}</p>")
        for cap, names in groups:
            imgs = "".join(f"<a href='png/{n}.png'><img src='png/{n}.png' alt='{e(n)}' loading='lazy'></a>"
                           for n in names)
            parts.append(f"<h3>{e(cap)}</h3><div class='shots'>{imgs}</div>")
    parts.append("<h2>4 · Themes: accent and background together</h2><p class='lede'>Each theme now tints the "
                 "surfaces as well as the buttons. <b>Tint</b> colours every surface a little. <b>Frame</b> colours "
                 "the rail, side panel and page edge more, and keeps the reading area near white (or near black in "
                 "dark mode).</p>")
    for style, label in (("tint", "Tint"), ("frame", "Frame")):
        for mode in ("light", "dark"):
            cells = "".join(f"<figure><a href='png/theme-{style}-{mode}-{n}.png'><img src='png/theme-{style}-{mode}-{n}.png' "
                            f"loading='lazy' alt=''></a><figcaption>{n.title()}</figcaption></figure>" for n in THEMES)
            parts.append(f"<h3>{label} · {mode}</h3><div class='grid'>{cells}</div>")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><title>Study Desk round 4</title>
<style>
body {{ margin: 0 auto; max-width: 1400px; padding: 28px 24px 80px; font: 15px/1.5 system-ui, sans-serif;
  color: #2f3437; background: #f6f5f2; }}
h1 {{ font-size: 26px; margin: 0 0 4px; }} h2 {{ font-size: 20px; margin: 44px 0 4px; }}
h3 {{ font-size: 14px; margin: 22px 0 8px; color: #55585a; }}
.lede {{ max-width: 80ch; color: #55585a; margin: 0; }}
.shots {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(560px, 1fr)); gap: 14px; }}
.shots img, .grid img {{ width: 100%; display: block; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,.12); }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 14px; }}
figure {{ margin: 0; }} figcaption {{ font-size: 13px; color: #55585a; margin-top: 4px; }}
</style></head><body><h1>Study Desk · round 4 previews</h1>
<p class="lede">Static previews of the real add-on page with sample data. Nothing here is in the add-on yet. Round 4b, the Decks bar with Tomorrow: <a href="tomorrow.html">tomorrow.html</a>.</p>
{''.join(parts)}</body></html>"""
    with open(os.path.join(HERE, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    print("docs/round4/index.html")


if __name__ == "__main__":
    main()
