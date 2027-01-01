"""
The status bar at the top of Anki's Decks screen: Today (and, if Settings
says so, Tomorrow) as rows with a New / Reviews / Done bar on one scale, the
Ahead deck as a third row in the same form, quick links, a button to open Shinjer's Study Desk and a
Settings link that opens the desk on the status bar's settings (where it can
be turned off). When the Decks setting is one deck and it's frozen, the bar
is a single line instead (_one_frozen).

It uses the same color tokens as the window (web/css/tokens.css), in the
theme picked in Settings, and follows Anki's light/dark mode.
"""

from __future__ import annotations

import html

from aqt import mw

from .. import prefs
from . import core, status

CMD = "shinjerdesk:"


def _logo(size: int) -> str:
    src = f"/_addons/{prefs.ADDON}/web/img/logo.png"
    return f'<img class="sdk-logo" src="{src}" width="{size}" height="{size}" alt="">'


CSS = """
<style>
.sdk{font:13px/1.45 var(--ui,system-ui,sans-serif);color:var(--ink,#2f3437);max-width:760px;
  margin:12px auto 8px;text-align:left;font-variant-numeric:tabular-nums}
.sdk-strip{display:flex;align-items:center;gap:16px;background:var(--sheet,#fff);border-radius:10px;
  padding:12px 14px;border:1px solid var(--rule,#e1e6e5);box-shadow:var(--shadow,none)}
.sdk-cap{flex:none;display:flex;background:none;border:0;padding:0;cursor:pointer}
.sdk-logo{display:block;border-radius:9px;object-fit:cover}
.sdk-cap:hover .sdk-logo{filter:brightness(1.1)}
.sdk-t{flex:1;min-width:0}
.sdk-head{display:flex;align-items:baseline;gap:8px;font-size:13px;color:var(--ink-2,#55585a)}
.sdk-head b{font-size:15px;font-weight:650;color:var(--ink,#2f3437)}
.sdk-head .t{margin-left:auto;color:var(--ink-3,#73726f);white-space:nowrap}
.sdk-bar{display:flex;gap:3px;height:7px;margin:7px 0 6px;border-radius:3px}
.sdk-bar:empty{background:var(--rule,#e1e6e5)}
.sdk-bar i{min-width:4px;border-radius:3px;background:var(--c)}
.sdk-key{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:12px;color:var(--ink-3,#73726f)}
.sdk-key span{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
.sdk-key b{color:var(--ink,#2f3437);font-weight:600}
.sdk-sw{width:8px;height:8px;border-radius:2px;background:var(--c)}
.sdk-fut{opacity:.5}
.sdk-tm{color:var(--ink-3,#73726f);white-space:nowrap}
.sdk-tm b{color:var(--ink-2,#55585a);font-weight:600}
.sdk-vr{flex:none;width:1px;align-self:stretch;background:var(--rule,#e1e6e5)}
.sdk-acts{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:8px;font-size:12px}
.sdk-l{flex:none;display:flex;flex-direction:column;align-items:stretch;justify-content:center;gap:6px;
  min-width:78px;font-size:12px;text-align:center}
.sdk a{color:var(--accent-text,#3b5b7a);font-weight:600;text-decoration:underline;
  text-underline-offset:3px;text-decoration-thickness:1px;cursor:pointer;white-space:nowrap}
.sdk a:hover{text-decoration-thickness:2px}
.sdk a.sdk-open{color:var(--accent-ink,#fff);background:var(--accent,#3b5b7a);text-decoration:none;
  padding:6px 14px;border-radius:6px}
.sdk a.sdk-open:hover{background:var(--accent-hover,#334e69)}
.sdk a.sdk-quiet{color:var(--ink-3,#73726f);font-weight:500;text-decoration:none;padding:2px 0;border-radius:6px}
.sdk a.sdk-quiet:hover{color:var(--ink,#2f3437);background:var(--rule,#e1e6e5)}
/* The day rows */
.sdk-grid{display:grid;grid-template-columns:auto auto 1fr auto auto;align-items:center;gap:7px 14px}
.sdk-lab{font-size:12px;color:var(--ink-3,#73726f)}
.sdk-grid .sdk-lab{font-weight:600;color:var(--ink-2,#55585a);min-width:0}
.sdk-grid .sdk-lab.dim{font-weight:500;color:var(--ink-3,#73726f)}
.sdk-cnt{white-space:nowrap;color:var(--ink-2,#55585a)}
.sdk-cnt b{color:var(--ink,#2f3437);font-weight:650}
.sdk-cnt.dim b{color:var(--ink-2,#55585a)}
.sdk-grid .sdk-bar{margin:0;height:6px}
.sdk-grid .sdk-key{flex-wrap:nowrap;gap:10px;font-size:11.5px}
.sdk-grid .sdk-tm{font-size:12px;text-align:right}
.sdk-t > .sdk-head{margin-bottom:7px}
.sdk.frozen .sdk-strip{border-color:var(--frozen);box-shadow:inset 3px 0 0 var(--frozen),var(--shadow,none)}
.sdk.frozen .sdk-head,.sdk.frozen .sdk-head b{color:var(--frozen)}
.sdk-snow{flex:none;align-self:center}
/* One frozen deck picked: a single line with a Frozen chip */
.sdk-one .sdk-strip{padding:9px 12px 9px 14px;gap:12px}
.sdk-one .sdk-logo{border-radius:7px}
.sdk-nm{font-size:14.5px;font-weight:650;color:var(--ink,#2f3437);min-width:0;overflow:hidden;
  text-overflow:ellipsis;white-space:nowrap}
.sdk-chip{flex:none;display:inline-flex;align-items:center;gap:5px;padding:2px 9px 2px 7px;border-radius:999px;
  font-size:12px;font-weight:600;color:var(--frozen);background:var(--frozen-bg);white-space:nowrap;
  box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--frozen) 22%,transparent)}
.sdk-chip .sdk-snow{width:12px;height:12px}
.sdk-end{flex:none;margin-left:auto;display:flex;align-items:center;gap:14px;font-size:12.5px}
.sdk-one a.unf{color:var(--frozen)}
.sdk-one a.sdk-open{padding:5px 12px}
.sdk a.sdk-open{transition:transform .16s ease-out}
.sdk a.sdk-open:active,.sdk-one a.unf:active{transform:scale(.97)}
</style>
"""


SNOW = (
    '<svg class="sdk-snow" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 2v20M4.2 6.5l15.6 11M4.2 17.5l15.6-11"/>'
    '<path d="m9.5 3.5 2.5 2 2.5-2M9.5 20.5l2.5-2 2.5 2"/></svg>'
)


def frozen_rows_css() -> str:
    """Frozen decks in Anki's deck list: blue name with a snowflake. Shown
    whatever the status bar setting is."""
    ids = core.frozen_scope(mw.col)
    if ids is not None and not ids:
        return ""
    link = "td.decktd>a.deck:not(.filtered)"
    if ids is None:
        sel = [f"tr.deck>{link}"]
    else:
        sel = [f'tr.deck[id="{did}"]>{link}' for did in sorted(ids)]
    names = ",".join(sel)
    after = ",".join(f"{x}::after" for x in sel)
    night = ",".join(f"html.night-mode {x}" for x in sel)
    return (
        f"<style>{names}{{color:#1f6fd6}}"
        f"{night}{{color:#6aa8ff}}"
        f'{after}{{content:"\\2744";margin-left:6px;font-size:.85em}}</style>'
    )


def _link(cmd: str, text: str, cls: str = "") -> str:
    c = f' class="{cls}"' if cls else ""
    return f"<a{c} href=# onclick=\"return pycmd('{CMD}{cmd}')\">{html.escape(text)}</a>"


def banner_html() -> str:
    col = mw.col
    settings = core.get_settings(col)
    if not settings["banner_on"]:
        return ""
    look = prefs.appearance()
    dark = look["mode"] == "dark" or (look["mode"] == "auto" and _night())
    css_url = f"/_addons/{prefs.ADDON}/web/css/tokens.css"
    scope = f'data-theme="{look["theme"]}" data-dark="{1 if dark else 0}"'

    snap = status.snapshot(col)
    head = status.headline(col, snap)
    head_html = f'<link rel="stylesheet" href="{css_url}">{CSS}'
    one = _one_frozen(col, settings, snap, head)
    if one:
        return f'{head_html}<div class="sdk sd-tokens sdk-one" {scope} role="status">{one}</div>'
    frozen = head["state"] == "frozen"
    cls = "sdk sd-tokens" + (" frozen" if frozen else "")

    day = _numbers(col, snap, settings["banner_tomorrow"])
    # Study ahead is offered on the Study Day tab; the bar keeps just the
    # links that fix something (unfreeze, the Ahead deck).
    acts = [_link(a["cmd"], a["label"]) for a in head["actions"] if a["cmd"] != "ahead"]
    acts_html = f'<div class="sdk-acts">{"".join(acts)}</div>' if acts else ""
    links = _link("open", "Open", "sdk-open") + _link("settings", "Settings", "sdk-quiet")
    return (
        f'{head_html}<div class="{cls}" {scope} role="status"><div class="sdk-strip">'
        f"<button class=\"sdk-cap\" title=\"Open Shinjer's Study Desk\" onclick=\"return pycmd('{CMD}open')\">"
        f"{_logo(34)}</button>{_body(day, head, snap, acts_html)}"
        f'<span class="sdk-vr"></span><div class="sdk-l">{links}</div></div></div>'
    )


def _one_frozen(col, settings: dict, snap: dict, head: dict) -> str:
    """The bar as one line when the Decks setting is a single deck and it's
    frozen: deck name, a "Frozen · Day 3" chip, Unfreeze. Empty otherwise
    (several decks or all decks picked keep the full bar)."""
    roots = core.existing_roots(col, settings["decks"])
    if not snap["frozen"] or len(roots) != 1:
        return ""
    did = roots[0]
    # The day of the freeze that covers this deck, not of other frozen decks.
    mine = [f for f in snap["state"]["freezes"]
            if f["deck"] is None or did in col.decks.deck_and_child_ids(f["deck"])]
    day = max((core.paused_days(col, f) for f in mine), default=0)
    chip = "Frozen from tomorrow" if day == 0 else f"Frozen · Day {day}"
    acts = "".join(_link(a["cmd"], a["label"], "unf") for a in head["actions"] if a["cmd"] == "unfreeze")
    links = acts + _link("settings", "Settings", "sdk-quiet") + _link("open", "Open", "sdk-open")
    return (
        f'<div class="sdk-strip">'
        f"<button class=\"sdk-cap\" title=\"Open Shinjer's Study Desk\" onclick=\"return pycmd('{CMD}open')\">"
        f'{_logo(28)}</button><span class="sdk-nm">{html.escape(col.decks.name(did))}</span>'
        f'<span class="sdk-chip">{SNOW}{chip}</span><div class="sdk-end">{links}</div></div>'
    )


# ── The numbers, and the pieces the rows are built from ──────────────────────


def _numbers(col, snap: dict, with_tomorrow: bool) -> dict:
    """Today's new / reviews left and cards done, with times; tomorrow's
    reviews and new cards (None when it's off or the decks are frozen).
    Reviews done in the Ahead deck show on its own row, not in Today's Done."""
    pace, fc, ahead = snap["pace"], snap["forecast"], snap["ahead"]
    new, rev = snap["new_left"], fc["due"][0]
    done, done_secs = pace["reviews"][-1], pace["minutes"][-1] * 60
    if ahead:
        done = max(0, done - ahead["reviews_today"])
        done_secs = max(0.0, done_secs - ahead["secs_today"])
    day = {
        "new": new, "rev": rev, "left": new + rev, "left_min": status.study_minutes(pace, rev, new),
        "done": done, "done_min": round(done_secs / 60), "tomorrow": None,
    }
    if with_tomorrow and not snap["frozen"]:
        # Tomorrow's reviews still waiting in the Ahead deck count until
        # they're studied. (Extra new cards don't use up tomorrow's limit.)
        t_rev = fc["due"][1] + fc["ahead"][1]
        t_new = core.new_per_day(col, snap["settings"]["decks"])
        day["tomorrow"] = {"new": t_new, "rev": t_rev, "total": t_new + t_rev,
                           "mins": status.study_minutes(pace, t_rev, t_new)}
    return day


def _bar(new: int, rev: int, done: int = 0, fade: bool = False, scale: int = 0) -> str:
    """New, Reviews and Done as one bar. With `scale`, it takes its share of
    the width so today's and tomorrow's bars compare."""
    parts = [("violet", new), ("blue", rev), ("green", done)]
    segs = "".join(f'<i style="--c:var(--c-{c});flex:{n}"></i>' for c, n in parts if n)
    width = f' style="width:{(new + rev + done) / scale * 100:.1f}%"' if scale else ""
    return f'<div class="sdk-bar{" sdk-fut" if fade else ""}"{width}>{segs}</div>'


def _key(new: int, rev: int, done: int = 0, words: bool = True) -> str:
    parts = [("violet", "New", new), ("blue", "Reviews", rev), ("green", "Done", done)]
    return '<div class="sdk-key">' + "".join(
        f'<span title="{label}"><i class="sdk-sw" style="--c:var(--c-{c})"></i>{label + " " if words else ""}<b>{n:,}</b></span>'
        for c, label, n in parts if n
    ) + "</div>"


def _head_line(day: dict, head: dict) -> str:
    """A line over the rows when the day isn't simply due or done (frozen,
    studying ahead): what's going on, and what was done today."""
    snow = SNOW if head["state"] == "frozen" else ""
    done = day["done"]
    right = f'<span class=t>{done:,} done · {status.minutes_text(day["done_min"])}</span>' if done else ""
    return f'<div class="sdk-head">{snow}<b>{html.escape(head["short"])}</b>{right}</div>'


def _ahead_row(snap: dict, scale: int) -> str:
    """The Ahead deck as a row like Today's: left (or done), its New /
    Reviews / Done bar, time left (or spent)."""
    info = snap["ahead"]
    new, done = info["left_new"], info["done"]
    rev = info["left"] - new
    mt = status.minutes_text
    if info["left"]:
        cnt, time = f"<b>{info['left']:,}</b> left", mt(status.study_minutes(snap["pace"], rev, new))
    else:
        secs = info["secs_today"]
        cnt, time = f"<b>{done:,}</b> done", (mt(max(1, round(secs / 60))) if secs else "")
    return (f'<span class="sdk-lab" title="{html.escape(info["name"])}">Ahead</span><span class="sdk-cnt">{cnt}</span>'
            f"<div>{_bar(new, rev, done, scale=scale)}</div>{_key(new, rev, done)}"
            f'<span class="sdk-tm">{time}</span>')


# ── The rows ──────────────────────────────────────────────────────────────────


def _body(day: dict, head: dict, snap: dict, acts: str) -> str:
    """Today, Tomorrow and the Ahead deck as matching rows, bars on one scale."""
    new, rev, done, t, ahead = day["new"], day["rev"], day["done"], day["tomorrow"], snap["ahead"]
    mt = status.minutes_text
    scale = max(new + rev + done, t["total"] if t else 0, ahead["total"] if ahead else 0, 1)
    if day["left"]:
        cnt, time = f"<b>{day['left']:,}</b> left", mt(day["left_min"])
    else:
        cnt, time = f"<b>{done:,}</b> done", (mt(day["done_min"]) if done else "")
    rows = (f'<span class="sdk-lab">Today</span><span class="sdk-cnt">{cnt}</span>'
            f"<div>{_bar(new, rev, done, scale=scale)}</div>{_key(new, rev, done)}"
            f'<span class="sdk-tm">{time}</span>')
    if t:
        rows += (f'<span class="sdk-lab dim">Tomorrow</span><span class="sdk-cnt dim"><b>{t["total"]:,}</b> due</span>'
                 f'<div>{_bar(t["new"], t["rev"], fade=True, scale=scale)}</div>{_key(t["new"], t["rev"])}'
                 f'<span class="sdk-tm">{mt(t["mins"]) if t["mins"] else ""}</span>')
    if ahead:
        rows += _ahead_row(snap, scale)
    # Studying ahead needs no line over the rows: its row says it.
    top = _head_line(day, head) if head["state"] not in ("due", "done", "ahead") else ""
    return f'<div class="sdk-t">{top}<div class="sdk-grid">{rows}</div>{acts}</div>'


def _night() -> bool:
    from aqt.theme import theme_manager

    return theme_manager.night_mode


# The Study Day state the Decks screen was last drawn with.
_drawn_state = None


def on_deck_browser_render(deck_browser, content) -> None:
    global _drawn_state
    try:
        _drawn_state = core.get_state(mw.col)
        content.tree = banner_html() + frozen_rows_css() + content.tree
    except Exception:
        # The status bar is a convenience; never break the Decks screen.
        pass


def refresh_if_stale() -> None:
    """Redraw the Decks screen if a freeze or the Ahead deck changed since it
    was drawn. Anki doesn't redraw it for a change to add-on settings alone."""
    if mw.col and mw.state == "deckBrowser" and core.get_state(mw.col) != _drawn_state:
        mw.deckBrowser.refresh()
