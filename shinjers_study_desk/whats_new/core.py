"""
What's new: reads CHANGELOG.md and decides which versions to show after an
update. No Qt here, so it can be tested; dialog.py draws the popup.

The popup shows the first sentence of each bullet, with the feature name
(a bullet's leading **bold** words) in its own column. "Full notes" opens the
whole changelog.
"""

from __future__ import annotations

import html
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
# The built add-on ships CHANGELOG.md in its own folder (build.py adds it);
# a checkout of the repo has it one folder up.
CHANGELOG_PATHS = [os.path.join(HERE, "..", "CHANGELOG.md"), os.path.join(HERE, "..", "..", "CHANGELOG.md")]


def read_changelog() -> str:
    for path in CHANGELOG_PATHS:
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                return f.read()
    return ""


def parse(md: str, current: str) -> list[dict]:
    """Every "## " section, newest first: {"version", "items"}. "Unreleased"
    counts as the current version; "1.5.0 (December 2026)" is "1.5.0"."""
    sections: list[dict] = []
    for block in re.split(r"^## ", md, flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        m = re.match(r"\s*(\d+(?:\.\d+)*)", heading)
        version = m.group(1) if m else current if heading.strip().lower() == "unreleased" else ""
        items: list[str] = []
        for line in body.splitlines():
            if line.startswith("- "):
                items.append(line[2:].strip())
            elif line.startswith("  ") and line.strip() and items:
                items[-1] += " " + line.strip()
        if version and items:
            sections.append({"version": version, "items": items})
    return sections


def vtuple(version: str) -> tuple[int, ...]:
    try:
        return tuple(int(p) for p in version.split("."))
    except ValueError:
        return ()


def to_show(sections: list[dict], seen: str, current: str, upgraded: bool) -> list[dict]:
    """The sections to show at startup.
    seen: the last version shown ("" if none was ever stored).
    upgraded: nothing stored, but the add-on was used before (a version from
    before this popup existed), so show the newest section only."""
    if not seen:
        return sections[:1] if upgraded else []
    if vtuple(current) <= vtuple(seen):
        return []
    return [s for s in sections if vtuple(seen) < vtuple(s["version"]) <= vtuple(current)]


def first_sentence(text: str) -> str:
    """Up to the first ". " outside brackets."""
    depth = 0
    for i, ch in enumerate(text):
        depth += (ch == "(") - (ch == ")")
        if ch == "." and depth == 0 and text[i + 1:i + 2] in (" ", ""):
            return text[:i + 1]
    return text


def split_lead(text: str) -> tuple[str, str]:
    """("Next section", "After you flip…") when a bullet starts with a bold
    name (an "(… tab)" note and a ":" after it are dropped), else ("", text)."""
    m = re.match(r"\*\*(.+?)\*\*\s*(\([^)]*\))?\s*[:.]?\s*", text)
    if not m:
        return "", text
    rest = text[m.end():]
    return m.group(1), rest[:1].upper() + rest[1:]


def inline(text: str) -> str:
    """Escaped HTML with **bold** as <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text, quote=False))


def rows(sections: list[dict]) -> list[dict]:
    """What the popup draws, in order: {"version"} heading rows for every
    section after the first, then {"lead", "text"} rows (HTML)."""
    out: list[dict] = []
    for i, section in enumerate(sections):
        if i:
            out.append({"version": section["version"]})
        for item in section["items"]:
            lead, rest = split_lead(first_sentence(item))
            out.append({"lead": html.escape(lead), "text": inline(rest)})
    return out
