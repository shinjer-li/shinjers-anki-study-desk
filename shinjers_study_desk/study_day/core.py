"""
Collection logic for the Study Day tab. No Qt here, so it can be tested
with just the `anki` package.

Two features:

Study ahead -- pulls cards due in the next N days into a filtered deck
    named after your deck ("+ Cardio (Ahead)", so it sorts to the top of the
    deck list). Anki treats them as early reviews, and deleting the deck
    sends any unfinished cards back home untouched. The deck is removed
    automatically once it's empty, or at the start of the next day.

Freeze -- each deck is frozen on its own (freeze Cardio Monday and Renal
    Wednesday). While a deck is frozen, each new day pushes its scheduled
    cards back by a day, so nothing becomes due and nothing piles up. Other
    decks carry on as normal. After unfreezing a deck you pick up exactly
    where you stopped.

Every change is recorded in a small history file so it can be undone later,
even after restarting Anki. Card undo only touches cards that still have the
value we gave them, so cards you've reviewed since are never clobbered.
"""

from __future__ import annotations

import json
import os
import time
from typing import Callable

from anki.collection import Collection, SearchNode
from anki.decks import FilteredDeckConfig
from anki.errors import FilteredDeckError
from anki.utils import ids2str

STATE_KEY = "study_day_control_state"
SETTINGS_KEY = "study_day_control_settings"
AHEAD_DECK_NAME = "Study Ahead"
HISTORY_LIMIT = 50
# Study ahead pulls cards due in the next 1 to this many days.
AHEAD_MAX_DAYS = 7
DEFAULT_SECS_PER_REVIEW = 10.0
# With no history of your own, assume a new card takes about this many reviews
# worth of time to get through its learning steps.
NEW_CARD_STEPS = 3

# Anki stores learning-step due times as epoch seconds and review due dates as
# day numbers. Anything this large is a timestamp.
TIMESTAMP_CUTOFF = 1_000_000_000

# Each pushed card keeps, in its custom data, the last day a freeze pushed it
# back. Anki syncs each card on its own but our state as one block with the
# rest of the settings, so another device can bring back an older copy of the
# state; the card's own mark keeps it from being pushed twice for a day.
SHIFT_MARK = "sdfz"

DEFAULT_STATE = {
    # One per frozen deck: {"deck": deck id, or None for all decks,
    #   "frozen_at": epoch seconds (also ties history entries to it),
    #   "first_paused_day": sched.today the break starts (the day after if
    #       starting tomorrow),
    #   "shift_from": cards count frozen days after this one (their own
    #       SHIFT_MARK wins when it's later),
    #   "last_shift_day": catch-up has run through this day}
    "freezes": [],
    "ahead_deck_id": None,
    # The current Study Ahead build. built_at (ms) ties history entries to it.
    "ahead_built_at": None,
    "ahead_total": 0,  # cards in the deck when it was built
    "ahead_day": None,  # sched.today when it was built
    # Cards in the deck when it was built: today's reviews of them are Ahead
    # work, kept out of Today's Done in the status bar.
    "ahead_cids": [],
}

DEFAULT_SETTINGS = {
    "decks": [],  # deck ids; a checked deck includes its subdecks; empty = all
    "days_ahead": 1,
    "extra_new": 0,
    "banner_on": True,  # the status bar on the Decks screen
    "banner_tomorrow": True,  # add a row with tomorrow's cards and time to it
    "auto_finish": True,  # remove the Study Ahead deck once it's empty
    "new_day_cleanup": True,  # send unfinished Study Ahead cards home overnight
    "stay_on_top": False,
    "forecast_days": 14,
    "pace_days": 30,
}


# ── State and settings (stored in the collection, so they follow the profile) ─


# Freeze fields of versions before per-deck freezes.
OLD_FREEZE_KEYS = ("frozen_at", "frozen_day", "first_paused_day", "last_shift_day", "frozen_decks")


def get_state(col: Collection) -> dict:
    """The saved state, plus "frozen": whether any deck is frozen."""
    stored = col.get_config(STATE_KEY, None) or {}
    state = {**DEFAULT_STATE, **stored}
    state["freezes"] = [
        f for f in _freezes_in(col, stored)
        if f["deck"] is None or existing_roots(col, [f["deck"]])
    ]
    for key in OLD_FREEZE_KEYS:
        state.pop(key, None)
    state["frozen"] = bool(state["freezes"])
    return state


def save_state(col: Collection, state: dict, undoable: bool = False) -> None:
    state = {k: v for k, v in state.items() if k != "frozen"}
    col.set_config(STATE_KEY, state, undoable=undoable)


def _freezes_in(col: Collection, raw: dict) -> list[dict]:
    """The freezes in a saved state, converting one saved by an older version
    (a single freeze of several decks) into one freeze per deck."""
    if "freezes" in raw:
        out = [dict(f) for f in raw["freezes"]]
        for f in out:
            # Saved before 1.6.2: the cards are pushed through last_shift_day.
            f.setdefault("shift_from", f.get("last_shift_day"))
        return out
    if not raw.get("frozen"):
        return []
    decks = raw.get("frozen_decks")
    if decks is None:  # older still: followed the Decks setting
        decks = get_settings(col)["decks"]
    return [
        {
            "deck": did,
            "frozen_at": raw.get("frozen_at"),
            "first_paused_day": raw.get("first_paused_day"),
            "last_shift_day": raw.get("last_shift_day"),
            "shift_from": raw.get("last_shift_day"),
        }
        for did in existing_roots(col, decks) or [None]
    ]


def get_settings(col: Collection) -> dict:
    stored = col.get_config(SETTINGS_KEY, None) or {}
    settings = {**DEFAULT_SETTINGS, **stored}
    # Older status bar settings. 1.6.0 dropped Compact and turned the bar back
    # on for everyone once, so "banner" (full / compact / off) is just dropped.
    for key in ("banner", "show_banner", "banner_style"):
        settings.pop(key, None)
    return settings


def save_settings(col: Collection, settings: dict) -> None:
    col.set_config(SETTINGS_KEY, settings)


# ── Decks ─────────────────────────────────────────────────────────────────────


def existing_roots(col: Collection, deck_ids: list[int]) -> list[int]:
    """Drop ids of decks that were deleted or turned into filtered decks."""
    out = []
    for did in deck_ids:
        deck = col.decks.get(did, default=False)
        if deck and not deck["dyn"]:
            out.append(did)
    return out


def scope_ids(col: Collection, deck_ids: list[int]) -> set[int] | None:
    """All deck ids covered by the selection (with subdecks). None = all decks."""
    roots = existing_roots(col, deck_ids)
    if not roots:
        return None
    ids: set[int] = set()
    for did in roots:
        ids.update(col.decks.deck_and_child_ids(did))
    return ids


def deck_search(col: Collection, deck_ids: list[int]) -> str:
    """Search string matching cards in the selected decks ("" = all decks)."""
    roots = existing_roots(col, deck_ids)
    if not roots:
        return ""
    nodes = [SearchNode(deck=col.decks.name(did)) for did in roots]
    return col.build_search_string(*nodes, joiner="OR")


def describe_decks(col: Collection, deck_ids: list[int]) -> str:
    roots = existing_roots(col, deck_ids)
    if not roots:
        return "All decks"
    return ", ".join(col.decks.name(did) for did in roots)


def _and(*parts: str) -> str:
    return " ".join(f"({p})" for p in parts if p)


# ── Counts ────────────────────────────────────────────────────────────────────


def _scope_sql(col: Collection, deck_ids: list[int], alias: str = "") -> str:
    """SQL condition: the card's home deck is in the selection."""
    ids = scope_ids(col, deck_ids)
    if ids is None:
        return "1"
    p = alias
    joined = ",".join(str(i) for i in sorted(ids))
    return f"(case when {p}odid then {p}odid else {p}did end) in ({joined})"


def due_today_count(col: Collection, deck_ids: list[int]) -> int:
    """Cards due today, not counting ones already pulled into Study Ahead."""
    return forecast(col, deck_ids, 0)["due"][0]


def ahead_search(col: Collection, deck_ids: list[int], days: int) -> str:
    return _and(deck_search(col, deck_ids), f"prop:due>=1 prop:due<={days}")


def ahead_count(col: Collection, deck_ids: list[int], days: int) -> int:
    """Cards a Study Ahead deck would pull in (not suspended/buried/filtered)."""
    search = _and(
        ahead_search(col, deck_ids, days),
        "-is:suspended -is:buried -deck:filtered",
    )
    return len(col.find_cards(search))


def ahead_counts(col: Collection, deck_ids: list[int], days: int) -> list[int]:
    """ahead_count() for 1..`days` days in one search: [tomorrow, next 2 days, ...]."""
    search = _and(
        ahead_search(col, deck_ids, days),
        "-is:suspended -is:buried -deck:filtered",
    )
    ids = col.find_cards(search)
    per_day = [0] * days
    if ids:
        today, cutoff = col.sched.today, col.sched.day_cutoff
        rows = col.db.all(f"select queue, due from cards where id in {ids2str(ids)}")
        for queue, cdue in rows:
            idx = (cdue - cutoff) // 86400 + 1 if queue == 1 else cdue - today
            per_day[max(1, min(days, idx)) - 1] += 1
    out, total = [], 0
    for n in per_day:
        total += n
        out.append(total)
    return out


def new_count(col: Collection, deck_ids: list[int]) -> int:
    """Unseen cards in the selected decks."""
    return col.db.scalar(
        f"select count() from cards where queue = 0 and {_scope_sql(col, deck_ids)}"
    )


def _new_roots(col: Collection, tree, deck_ids: list[int]) -> list:
    """Deck-tree nodes the new-card counts add up: the selected decks (minus
    any inside another selected deck), or every top-level normal deck when
    nothing is selected."""
    roots = existing_roots(col, deck_ids)
    if not roots:
        return [n for n in tree.children if not n.filtered]
    picked = set(roots)
    nodes = []
    for did in roots:
        if any(p["id"] in picked for p in col.decks.parents(did)):
            continue
        node = col.decks.find_deck_in_tree(tree, did)
        if node:
            nodes.append(node)
    return nodes


def _day_limits(col: Collection, did: int) -> tuple[int, int]:
    """A deck's (new, review) per-day limits on a day other than today: its
    own "This deck" limits if set, else its preset's. ("Today only" limits
    end tonight.)"""
    deck = col.decks.get(did)
    conf = col.decks.config_dict_for_deck_id(did)
    new = deck.get("newLimit")
    rev = deck.get("reviewLimit")
    return (
        conf["new"]["perDay"] if new is None else new,
        conf["rev"]["perDay"] if rev is None else rev,
    )


def new_per_day(col: Collection, deck_ids: list[int], started_only: bool = True) -> int:
    """New cards tomorrow brings, worked out the way Anki's scheduler does:
    each deck gives its own unseen cards (buried ones come back overnight)
    plus what its subdecks give, capped by its New cards/day limit and, unless
    "New cards ignore review limit" is on, by what tomorrow's reviews leave of
    its review limit.

    started_only: decks where no card has ever been studied give nothing, so
    a deck only counts once you've started it."""
    today = col.sched.today
    home = "(case when odid then odid else did end)"
    unseen_sql = f"select did, count() from cards where type = 0 and queue in (0, -2, -3) and odid = 0"
    ahead = ahead_deck_id(col)
    if ahead and get_settings(col)["new_day_cleanup"]:
        # Unfinished extra new cards go home overnight.
        unseen_sql = (f"select {home}, count() from cards where type = 0 and queue in (0, -2, -3) "
                      f"and (odid = 0 or did = {ahead})")
    unseen = dict(col.db.all(unseen_sql + " group by 1"))
    reviews = dict(col.db.all(
        "select did, count() from cards where queue in (2, 3) and odid = 0 and due = ? group by did",
        today + 1,
    ))
    started = set(col.db.list(f"select distinct {home} from cards where type != 0"))
    cap_to_reviews = not col.get_config("newCardsIgnoreReviewLimit", False)

    def give(node) -> tuple[int, int, bool]:
        """(reviews, new cards, started) for a deck and its subdecks."""
        if node.filtered:
            return 0, 0, False
        kids = [give(c) for c in node.children]
        did = node.deck_id
        new_limit, rev_limit = _day_limits(col, did)
        rev = min(rev_limit, reviews.get(did, 0) + sum(k[0] for k in kids))
        new = min(new_limit, unseen.get(did, 0) + sum(k[1] for k in kids))
        if cap_to_reviews:
            new = min(new, max(0, rev_limit - rev))
        begun = did in started or any(k[2] for k in kids)
        if started_only and not begun:
            new = 0
        return rev, new, begun

    tree = col.sched.deck_due_tree()
    apply_parents = col.get_config("applyAllParentLimits", False)
    total = 0
    for node in _new_roots(col, tree, deck_ids):
        new = give(node)[1]
        if apply_parents and node.level > 1:
            # Studying a subdeck: its parents' new limits apply too.
            for parent in col.decks.parents(node.deck_id):
                new = min(new, _day_limits(col, parent["id"])[0])
        total += new
    return total


def new_left_today(col: Collection, deck_ids: list[int]) -> int:
    """New cards still to come today, as Anki's Decks screen counts them:
    deck and subdeck limits, the ones already started today, and the
    review limit are all taken into account."""
    tree = col.sched.deck_due_tree()
    return sum(n.new_count for n in _new_roots(col, tree, deck_ids))


def forecast(col: Collection, deck_ids: list[int], days: int) -> dict:
    """Cards due on each of the next `days` days (index 0 = today, overdue
    included). Suspended and buried cards are left out.

    due:      cards in their normal decks
    ahead:    cards sitting in the Study Ahead deck, on the day they're really due
    pullable: of `due`, the cards a Study Ahead deck could take: due
              tomorrow to AHEAD_MAX_DAYS out, not in another filtered deck
              (today's cards are just due, not ahead)
    """
    today = col.sched.today
    cutoff = col.sched.day_cutoff
    ahead = ahead_deck_id(col)
    due = [0] * (days + 1)
    in_ahead = [0] * (days + 1)
    pullable = [0] * (days + 1)
    rows = col.db.all(
        "select queue, due, odue, did, odid from cards "
        f"where queue in (1, 2, 3) and {_scope_sql(col, deck_ids)}"
    )
    for queue, cdue, odue, did, odid in rows:
        # Cards in a filtered deck keep their real due date in odue (due is
        # just their position in the deck).
        real = odue if odid and odue else cdue
        if queue == 1:
            # Learning step due at a timestamp.
            idx = 0 if real < cutoff else (real - cutoff) // 86400 + 1
        else:
            idx = max(0, real - today)
        if idx > days:
            continue
        if ahead and did == ahead:
            in_ahead[idx] += 1
        else:
            due[idx] += 1
            if not odid and 1 <= idx <= AHEAD_MAX_DAYS:
                pullable[idx] += 1
    return {"due": due, "ahead": in_ahead, "pullable": pullable}


def pace(col: Collection, deck_ids: list[int], days: int = 30) -> dict:
    """Reviews and minutes per day over the last `days` days (last = today),
    the average seconds per review, and the average time a new card takes
    through its learning steps (for time estimates)."""
    start = col.sched.day_cutoff - days * 86400
    reviews = [0] * days
    secs = [0.0] * days
    learn_secs, learn_cards = 0.0, set()
    rows = col.db.all(
        "select r.id, r.time, r.type, r.cid from revlog r join cards c on c.id = r.cid "
        f"where r.id > ? and r.type < 4 and r.time > 0 and {_scope_sql(col, deck_ids, 'c.')}",
        start * 1000,
    )
    for rid, ms, kind, cid in rows:
        idx = int((rid // 1000 - start) // 86400)
        if 0 <= idx < days:
            reviews[idx] += 1
            secs[idx] += ms / 1000
            if kind == 0:  # a learning step of a new card
                learn_secs += ms / 1000
                learn_cards.add(cid)
    total = sum(reviews)
    per_review = sum(secs) / total if total >= 20 else DEFAULT_SECS_PER_REVIEW
    if len(learn_cards) >= 10:
        per_new = learn_secs / len(learn_cards)
    else:
        per_new = per_review * NEW_CARD_STEPS
    return {
        "reviews": reviews,
        "minutes": [round(s / 60, 1) for s in secs],
        "secs_per_review": round(per_review, 1),
        "secs_per_new": round(per_new, 1),
    }


# ── Study ahead ───────────────────────────────────────────────────────────────


def ahead_deck_id(col: Collection) -> int | None:
    """Id of our Study Ahead deck if it still exists."""
    did = get_state(col)["ahead_deck_id"]
    if did:
        deck = col.decks.get(did, default=False)
        if deck and deck["dyn"]:
            return did
    return None


def ahead_name(col: Collection, deck_ids: list[int]) -> str:
    """'+ Cardio (Ahead)': named after your deck, and the '+' sorts it to the
    top of the deck list."""
    roots = existing_roots(col, deck_ids)
    if not roots:
        return f"+ {AHEAD_DECK_NAME}"
    leaves = [col.decks.name(did).split("::")[-1] for did in roots]
    if len(leaves) > 2:
        leaves = [leaves[0], f"{len(leaves) - 1} more"]
    return f"+ {' + '.join(leaves)} (Ahead)"


def ahead_info(col: Collection) -> dict | None:
    """Progress of the current Study Ahead deck, or None if there isn't one."""
    did = ahead_deck_id(col)
    if not did:
        return None
    state = get_state(col)
    today = col.sched.today
    left = col.db.scalar("select count() from cards where did = ?", did)
    left_new = col.db.scalar("select count() from cards where did = ? and queue = 0", did)
    total = max(int(state["ahead_total"] or 0), left)
    built_day = state["ahead_day"]
    stale = built_day is not None and today > built_day
    # Cards whose real due date has now arrived (the deck was left overnight).
    # On the day it's built, a learning card in it is one studied there (a new
    # card, or a lapse) on its learning steps, not one left behind.
    due_now = col.db.scalar(
        "select count() from cards where did = ? and ("
        "(queue in (2, 3) and odue <= ?) or (queue = 1 and odue < ? and ?))",
        did,
        today,
        col.sched.day_cutoff,
        int(stale),
    )
    reviews, secs = _reviews_today(col, state["ahead_cids"])
    return {
        "id": did,
        "name": col.decks.name(did),
        "total": total,
        "left": left,
        "left_new": left_new,  # of `left`, extra new cards (timed as new cards)
        "done": total - left,
        "due_now": due_now,
        "built_at": state["ahead_built_at"],
        "stale": stale,
        "reviews_today": reviews,  # reviews of its cards today (counted like pace())
        "secs_today": secs,
    }


def _reviews_today(col: Collection, cids: list[int]) -> tuple[int, float]:
    """Reviews done today on `cids`, and their seconds, filtered like pace()."""
    if not cids:
        return 0, 0.0
    start = (col.sched.day_cutoff - 86400) * 1000
    row = col.db.first(
        "select count(), coalesce(sum(time), 0) from revlog where id > ? and type < 4 and time > 0 "
        f"and cid in ({','.join(str(int(c)) for c in cids)})",
        start,
    )
    return row[0], row[1] / 1000


def create_study_ahead(
    col: Collection, deck_ids: list[int], days: int, extra_new: int
) -> tuple[int | None, int]:
    """Build (or rebuild) the Study Ahead deck. Returns (deck id, card count).

    If nothing matches, no deck is left behind and (None, 0) is returned.
    """
    terms = [
        FilteredDeckConfig.SearchTerm(
            search=ahead_search(col, deck_ids, days),
            limit=99999,
            order=FilteredDeckConfig.SearchTerm.Order.DUE,
        )
    ]
    if extra_new > 0:
        terms.append(
            FilteredDeckConfig.SearchTerm(
                search=_and(deck_search(col, deck_ids), "is:new"),
                limit=extra_new,
                order=FilteredDeckConfig.SearchTerm.Order.DUE,
            )
        )
    return _build_ahead(col, ahead_name(col, deck_ids), terms)


def restore_study_ahead(
    col: Collection, card_ids: list[int], name: str, built_at, total: int
) -> tuple[int | None, int]:
    """Rebuild a Study Ahead deck from a list of cards (undoing a cleanup).

    Keeps the original build stamp, so the original history entry shows as
    in effect again.
    """
    if not card_ids:
        return None, 0
    terms = [
        FilteredDeckConfig.SearchTerm(
            search="cid:" + ",".join(str(c) for c in card_ids),
            limit=len(card_ids),
            order=FilteredDeckConfig.SearchTerm.Order.DUE,
        )
    ]
    did, count = _build_ahead(col, name, terms)
    if did:
        state = get_state(col)
        state.update(ahead_built_at=built_at, ahead_total=max(total, count))
        save_state(col, state, undoable=True)
    return did, count


def _build_ahead(col: Collection, name: str, terms: list) -> tuple[int | None, int]:
    existing = ahead_deck_id(col)
    # Anki makes a freshly built filtered deck the current deck. Put the user's
    # own deck back, so the Ahead deck is only studied when they open it.
    prev_current = col.decks.get_current_id()
    try:
        return _build_ahead_inner(col, name, terms, existing)
    finally:
        if col.decks.get(prev_current, default=False):
            col.decks.select(prev_current)


def _build_ahead_inner(
    col: Collection, name: str, terms: list, existing: int | None
) -> tuple[int | None, int]:
    deck = col.sched.get_or_create_filtered_deck(existing or 0)
    if not existing or deck.name != name:
        deck.name = _unique_name(col, name, existing)
    del deck.config.search_terms[:]
    deck.config.search_terms.extend(terms)
    deck.config.reschedule = True

    try:
        did = col.sched.add_or_update_filtered_deck(deck).id
    except FilteredDeckError:
        # Anki refuses to build a filtered deck that matches no cards.
        if existing:
            col.decks.remove([existing])
        _set_ahead(col, None)
        return None, 0

    cids = list(col.find_cards(f"did:{did}"))
    if not cids:
        col.decks.remove([did])
        _set_ahead(col, None)
        return None, 0
    _set_ahead(col, did, cids)
    return did, len(cids)


def ahead_card_ids(col: Collection) -> list[int]:
    did = ahead_deck_id(col)
    return list(col.find_cards(f"did:{did}")) if did else []


def remove_study_ahead(col: Collection) -> bool:
    """Delete the Study Ahead deck; unfinished cards go back to their decks."""
    did = ahead_deck_id(col)
    if did:
        col.decks.remove([did])
    _set_ahead(col, None)
    return bool(did)


def _set_ahead(col: Collection, did: int | None, cids: list[int] | None = None) -> None:
    state = get_state(col)
    if did:
        state.update(
            ahead_deck_id=did,
            ahead_built_at=int(time.time() * 1000),
            ahead_total=len(cids or []),
            ahead_day=col.sched.today,
            ahead_cids=list(cids or []),
        )
    elif state["ahead_deck_id"] is None and state["ahead_built_at"] is None:
        return
    else:
        state.update(
            ahead_deck_id=None, ahead_built_at=None, ahead_total=0, ahead_day=None, ahead_cids=[]
        )
    save_state(col, state, undoable=True)


def _unique_name(col: Collection, name: str, own_id: int | None = None) -> str:
    def taken(n):
        did = col.decks.id_for_name(n)
        return did and did != own_id

    if not taken(name):
        return name
    n = 2
    while taken(f"{name} {n}"):
        n += 1
    return f"{name} {n}"


# ── Freeze ────────────────────────────────────────────────────────────────────


def freeze_key(f: dict) -> str:
    """Names one freeze for the page: its deck id, or "all"."""
    return "all" if f["deck"] is None else str(f["deck"])


def _freeze_scope(col: Collection, freezes: list[dict]) -> set[int] | None:
    """Deck ids the freezes cover (with subdecks). None = all decks."""
    ids: set[int] = set()
    for f in freezes:
        if f["deck"] is None:
            return None
        ids.update(col.decks.deck_and_child_ids(f["deck"]))
    return ids


def frozen_scope(col: Collection) -> set[int] | None:
    """Every frozen deck id (with subdecks); None = all decks. Empty set when
    nothing is frozen."""
    return _freeze_scope(col, get_state(col)["freezes"])


def frozen_decks(col: Collection) -> list[int]:
    """The frozen decks, as a deck selection ([] = all decks)."""
    out: list[int] = []
    for f in get_state(col)["freezes"]:
        if f["deck"] is None:
            return []
        if f["deck"] not in out:
            out.append(f["deck"])
    return out


def unfrozen_roots(col: Collection, deck_ids: list[int]) -> list[int | None]:
    """The decks in a selection that aren't frozen yet ([None] = all decks)."""
    scope = frozen_scope(col)
    if scope is None:
        return []
    roots = existing_roots(col, deck_ids)
    if not roots:
        return [None]
    return [did for did in roots if did not in scope]


def freeze(col: Collection, start_tomorrow: bool, deck_ids: list[int] | None = None) -> dict:
    """Freeze the decks in `deck_ids` (default: the Decks setting) that aren't
    frozen already. Returns the previous state (for undo).

    start_tomorrow=False: today's remaining cards wait for you.
    start_tomorrow=True: today counts as normal; tomorrow is the first day off.
    """
    if deck_ids is None:
        deck_ids = get_settings(col)["decks"]
    prev = get_state(col)
    new = unfrozen_roots(col, deck_ids)
    if not new:
        return prev
    remove_study_ahead(col)
    today = col.sched.today
    first = today + 1 if start_tomorrow else today
    state = get_state(col)
    # frozen_at ties history entries to this freeze, so keep it unique.
    now = max([int(time.time())] + [(f["frozen_at"] or 0) + 1 for f in state["freezes"]])
    state["freezes"] += [
        {"deck": did, "frozen_at": now, "first_paused_day": first,
         "shift_from": first, "last_shift_day": first}
        for did in new
    ]
    save_state(col, state, undoable=True)
    return prev


def unfreeze(col: Collection, keys: list[str] | None = None) -> dict:
    """Unfreeze the decks named by `keys` (see freeze_key; None = all).
    Returns the previous state (for undo)."""
    prev = get_state(col)
    state = dict(prev)
    state["freezes"] = [
        f for f in prev["freezes"] if keys is not None and freeze_key(f) not in keys
    ]
    save_state(col, state, undoable=True)
    return prev


def thawed(prev: dict, now: dict) -> list[list]:
    """[deck, frozen_at] of each freeze in `prev` that's gone from `now`."""
    left = {freeze_key(f) for f in now["freezes"]}
    return [[f["deck"], f["frozen_at"]] for f in prev["freezes"] if freeze_key(f) not in left]


def deck_label(col: Collection, deck_ids: list[int]) -> tuple[str, str]:
    """(short, full) names for a deck selection, for sentences:
    ("All decks", "all your decks"), ("Cardio", "Cardio"),
    ("Cardio and Renal", ...), ("3 decks", "Cardio, Renal and Pulm")."""
    roots = existing_roots(col, deck_ids)
    if not roots:
        return "All decks", "all your decks"
    names = [col.decks.name(did) for did in roots]
    full = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return (full if len(names) <= 2 else f"{len(names)} decks"), full


def paused_days(col: Collection, f: dict | None = None) -> int:
    """Which day of the break today is for freeze `f` (default: the longest
    running one). 0 = the break hasn't started yet."""
    fs = [f] if f else get_state(col)["freezes"]
    return max(
        (max(0, col.sched.today - x["first_paused_day"] + 1)
         for x in fs if x.get("first_paused_day") is not None),
        default=0,
    )


def days_to_catch_up(col: Collection) -> int:
    shifts = [f["last_shift_day"] for f in get_state(col)["freezes"]
              if f.get("last_shift_day") is not None]
    return max(0, col.sched.today - min(shifts)) if shifts else 0


def catch_up(col: Collection) -> tuple[int, list]:
    """Push each frozen deck's cards back by however many of its frozen days
    have passed since each card was last pushed.

    Returns (most days a card moved, changes). Each change is [card id, field,
    new value, delta], where field 0 = due and 1 = original due (cards in
    filtered decks).
    """
    if days_to_catch_up(col) <= 0:
        return 0, []
    today = col.sched.today
    state = get_state(col)
    froms = [(f["shift_from"], _freeze_scope(col, [f])) for f in state["freezes"]
             if f.get("shift_from") is not None]

    def start_for(home: int) -> int | None:
        # A card under two freezes (a deck and its parent) counts from the
        # earlier one, so it's never pushed twice for a day.
        starts = [s for s, scope in froms if scope is None or home in scope]
        return min(starts) if starts else None

    days, changes = shift_cards(col, start_for, today)
    for f in state["freezes"]:
        if f.get("last_shift_day") is not None:
            f["last_shift_day"] = max(f["last_shift_day"], today)
    save_state(col, state, undoable=True)
    return days, changes


def _custom(data: str) -> dict:
    """A card's custom data, from the cards.data column or card.custom_data."""
    try:
        out = json.loads(data or "{}")
        return out if isinstance(out, dict) else {}
    except ValueError:
        return {}


def _row_mark(data: str) -> int | None:
    mark = _custom(_custom(data).get("cd", "")).get(SHIFT_MARK)
    return mark if isinstance(mark, int) else None


def _set_mark(card, day: int) -> None:
    """Save `day` as the card's SHIFT_MARK, unless its custom data is full
    (Anki allows 100 bytes)."""
    custom = _custom(card.custom_data)
    custom[SHIFT_MARK] = day
    text = json.dumps(custom, separators=(",", ":"))
    if len(text) <= 100:
        card.custom_data = text


def shift_cards(
    col: Collection, start_for: Callable[[int], int | None], today: int
) -> tuple[int, list]:
    """Move every scheduled (non-new) card whose home deck is frozen
    (`start_for(home deck id)` is the day its frozen days count after) one day
    later for each frozen day it hasn't been pushed for yet, and mark it as
    pushed through `today`. Returns (most days moved, changes)."""
    rows = col.db.all(
        "select id, did, odid, due, odue, data from cards where type != 0"
    )
    cards = []
    changes = []
    most = 0
    for cid, did, odid, due, odue, data in rows:
        start = start_for(odid or did)
        if start is None:
            continue
        days = today - max(start, _row_mark(data) or start)
        if days <= 0:
            continue
        if odid:
            # In a filtered deck: move the date it returns home with.
            if not odue:
                continue
            delta = days * 86400 if odue > TIMESTAMP_CUTOFF else days
            card = col.get_card(cid)
            card.odue += delta
            changes.append([cid, 1, card.odue, delta])
        else:
            delta = days * 86400 if due > TIMESTAMP_CUTOFF else days
            card = col.get_card(cid)
            card.due += delta
            changes.append([cid, 0, card.due, delta])
        _set_mark(card, today)
        cards.append(card)
        most = max(most, days)
    if cards:
        col.update_cards(cards)
    return most, changes


def revert_changes(col: Collection, changes: list) -> tuple[int, int]:
    """Undo shift changes. Returns (restored, skipped because card changed)."""
    cards = []
    skipped = 0
    for cid, field, new_value, delta in changes:
        try:
            card = col.get_card(cid)
        except Exception:
            skipped += 1  # card was deleted
            continue
        attr = "odue" if field == 1 else "due"
        if getattr(card, attr) != new_value:
            skipped += 1
            continue
        # Its SHIFT_MARK stays, so the undone days aren't pushed again.
        setattr(card, attr, new_value - delta)
        cards.append(card)
    if cards:
        col.update_cards(cards)
    return len(cards), skipped


# ── History (lives in the add-on's user_files, per profile) ───────────────────


class History:
    """A stack of undoable actions saved to a JSON file.

    Entry: {"id", "time", "kind", "label", "data", "undone", "note"}
    kinds: "ahead" {deck_id, built_at}, "freeze" {prev, frozen_at},
           "unfreeze" {prev, thawed: [[deck, frozen_at], ...]}, "shift" {days, changes},
           "cleanup" {card_ids, name, built_at, total}
    "note" says how an entry was undone or ended ("Undone with Edit > Undo").
    """

    def __init__(self, path: str):
        self.path = path
        self.entries: list[dict] = []
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, encoding="utf-8") as f:
                self.entries = json.load(f)
        except (OSError, ValueError):
            self.entries = []

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.entries, f)
        os.replace(tmp, self.path)

    def add(self, kind: str, label: str, data: dict) -> None:
        self.entries.append(
            {
                "id": int(time.time() * 1000),
                "time": int(time.time()),
                "kind": kind,
                "label": label,
                "data": data,
                "undone": False,
                "note": "",
            }
        )
        self.entries = self.entries[-HISTORY_LIMIT:]
        self.save()

    def last_active(self) -> dict | None:
        for entry in reversed(self.entries):
            if not entry["undone"]:
                return entry
        return None

    def current_ahead(self, built_at) -> dict | None:
        """The entry that built the current Study Ahead deck."""
        for entry in reversed(self.entries):
            if entry["kind"] == "ahead" and entry["data"].get("built_at") == built_at:
                return entry
        return None


def undo_entry(col: Collection, entry: dict) -> str:
    """Reverse one history entry. Returns a message for the user."""
    kind, data = entry["kind"], entry["data"]
    if kind == "ahead":
        if ahead_deck_id(col) and (
            data.get("built_at") is None
            or get_state(col)["ahead_built_at"] == data.get("built_at")
        ):
            remove_study_ahead(col)
            return "Removed the Study Ahead deck. Unfinished cards are back in their decks."
        return "The Study Ahead deck was already gone."
    if kind == "cleanup":
        did, count = restore_study_ahead(
            col, data["card_ids"], data["name"], data.get("built_at"), data.get("total", 0)
        )
        if did:
            return f"Brought back the Study Ahead deck with {count} cards."
        return "Those cards have all been studied or moved since, so there's nothing to bring back."
    if kind == "shift":
        restored, skipped = revert_changes(col, data["changes"])
        msg = f"Moved {restored} cards back to their earlier due dates."
        if skipped:
            msg += f" Left {skipped} alone because they were reviewed or changed since."
        return msg
    if kind == "freeze":
        state = get_state(col)
        fa = data.get("frozen_at")
        if fa is None:  # older entries: put the freezes back as they were
            state["freezes"] = _freezes_in(col, data["prev"])
        else:
            state["freezes"] = [f for f in state["freezes"] if f["frozen_at"] != fa]
        save_state(col, state, undoable=True)
        return "Freeze cancelled."
    if kind == "unfreeze":
        state = get_state(col)
        have = {freeze_key(f) for f in state["freezes"]}
        for f in _thawed_freezes(col, data):
            if freeze_key(f) in have:
                continue
            if f.get("last_shift_day") is not None:
                # Don't retroactively freeze days you may already have studied.
                f["last_shift_day"] = max(f["last_shift_day"], col.sched.today)
                f["shift_from"] = max(f.get("shift_from") or 0, col.sched.today)
            state["freezes"].append(f)
        save_state(col, state, undoable=True)
        return "Frozen again."
    return "Nothing to undo."


def _thawed_freezes(col: Collection, data: dict) -> list[dict]:
    """The freezes an unfreeze entry ended, as they were before it."""
    before = _freezes_in(col, data["prev"])
    if "thawed" not in data:  # older entries ended every freeze
        return before
    pairs = {(d, fa) for d, fa in data["thawed"]}
    return [f for f in before if (f["deck"], f["frozen_at"]) in pairs]

EDIT_UNDO_NOTE = "Undone with Edit > Undo"


def in_effect(col: Collection, entry: dict, state: dict) -> bool | None:
    """Whether an entry's change is still in place. None = can't tell (older
    entries saved before this was tracked)."""
    kind, data = entry["kind"], entry["data"]
    if kind == "ahead":
        built = data.get("built_at")
        if built is None:
            return None
        return bool(ahead_deck_id(col)) and state["ahead_built_at"] == built
    if kind == "cleanup":
        return not (ahead_deck_id(col) and state["ahead_built_at"] == data.get("built_at"))
    if kind == "freeze":
        fa = data.get("frozen_at")
        if fa is None:
            return None
        return any(f["frozen_at"] == fa for f in state["freezes"])
    if kind == "unfreeze":
        gone = _thawed_freezes(col, data)
        if not gone or any(f["frozen_at"] is None for f in gone):
            return None
        pairs = {(f["deck"], f["frozen_at"]) for f in gone}
        return not any((f["deck"], f["frozen_at"]) in pairs for f in state["freezes"])
    if kind == "shift":
        sample = data["changes"][:50]
        if not sample:
            return None
        ids = ",".join(str(int(c[0])) for c in sample)
        now = {cid: (d, od) for cid, d, od in col.db.all(
            f"select id, due, odue from cards where id in ({ids})"
        )}
        return any(
            cid in now and now[cid][field] == value for cid, field, value, _ in sample
        )
    return None


def reconcile(col: Collection, entries: list[dict], edit_undo: bool = False) -> bool:
    """Bring each entry's undone flag in line with the collection, so things
    undone with Edit > Undo, redone, or deleted by hand show correctly.

    edit_undo: the last thing Anki did was Edit > Undo of one of our actions.
    Returns True if anything changed.
    """
    state = get_state(col)
    changed = False
    for i, entry in enumerate(entries):
        entry.setdefault("note", "")
        data = entry["data"]
        live = in_effect(col, entry, state)
        if live is None:
            continue
        if entry["kind"] == "freeze" and not live and _ended_by_unfreeze(col, entry, entries[i + 1:], state):
            # Unfrozen normally: still part of the undo stack, just over.
            live, ended = True, "Ended when you unfroze"
        else:
            ended = ""
        if live:
            if entry["undone"] or entry["note"] != ended:
                entry["undone"] = False
                entry["note"] = ended
                data.pop("ended", None)
                changed = True
        elif not entry["undone"]:
            if entry["kind"] == "shift" and not edit_undo:
                # Cards also change when you review them; only trust Edit > Undo.
                continue
            entry["undone"] = True
            if data.get("ended"):
                entry["note"] = data["ended"]
            elif edit_undo:
                entry["note"] = EDIT_UNDO_NOTE
            elif entry["kind"] == "ahead":
                entry["note"] = "Deck deleted"
            else:
                entry["note"] = "Undone in Anki"
            changed = True
    return changed


def _ended_by_unfreeze(col, entry, later: list[dict], state: dict) -> bool:
    fa = entry["data"].get("frozen_at")
    for other in later:
        if (
            other["kind"] == "unfreeze"
            and any(f["frozen_at"] == fa for f in _thawed_freezes(col, other["data"]))
            and in_effect(col, other, state)
        ):
            return True
    return False
