"""
Tests for core.py (pure Python, no Anki needed), including a parse of the real
CHANGELOG.md. Run:
    python test_core.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core as c  # noqa: E402

MD = """# What's new

## Unreleased

- **Next section** (Look below tab): after you flip a card, each **Space** brings the next
  section (Extra, First Aid…) to the top. It never rates.
- The **Look below** tab now sits above **Keyboard**.

## 1.5.0 (December 2026)

A redesign.

- **Layout**: tabs moved to a rail. The top bar shows the tab's name.

## 1.4.0 (December 2026)

- **Look below** flag.
"""


def test_parse():
    s = c.parse(MD, "1.6.0")
    assert [x["version"] for x in s] == ["1.6.0", "1.5.0", "1.4.0"], s
    assert s[0]["items"][0].endswith("to the top. It never rates."), s[0]
    assert len(s[0]["items"]) == 2 and len(s[1]["items"]) == 1, s
    assert c.parse("", "1.0") == []
    print("parse ok")


def test_to_show():
    s = c.parse(MD, "1.6.0")
    assert c.to_show(s, "", "1.6.0", upgraded=False) == []           # first install
    assert c.to_show(s, "", "1.6.0", upgraded=True) == s[:1]         # from before the popup
    assert c.to_show(s, "1.6.0", "1.6.0", upgraded=True) == []       # already shown
    assert c.to_show(s, "1.5.0", "1.6.0", upgraded=True) == s[:1]
    assert c.to_show(s, "1.4.0", "1.6.0", upgraded=True) == s[:2]    # skipped one: both, newest first
    assert c.to_show(s, "1.7.0", "1.6.0", upgraded=True) == []       # went back a version
    assert c.vtuple("1.10.0") > c.vtuple("1.9.2") and c.vtuple("x") == ()
    print("to_show ok")


def test_text():
    assert c.first_sentence("A (b. c) d. E.") == "A (b. c) d."
    assert c.first_sentence("No full stop") == "No full stop"
    assert c.first_sentence("Ends here.") == "Ends here."
    assert c.split_lead("**Next section** (Look below tab): after you flip.") == ("Next section", "After you flip.")
    assert c.split_lead("**Status bar**: the **Hide** button.") == ("Status bar", "The **Hide** button.")
    assert c.split_lead("The **Look below** tab.") == ("", "The **Look below** tab.")
    assert c.inline("a <b> **c**") == "a &lt;b&gt; <b>c</b>"
    rows = c.rows(c.parse(MD, "1.6.0")[:2])
    assert rows[0] == {"lead": "Next section", "text": "After you flip a card, each <b>Space</b> brings the "
                       "next section (Extra, First Aid…) to the top."}, rows[0]
    assert rows[1]["lead"] == "" and rows[2] == {"version": "1.5.0"}, rows
    assert rows[3] == {"lead": "Layout", "text": "Tabs moved to a rail."}, rows[3]
    print("text ok")


def test_real_changelog():
    s = c.parse(c.read_changelog(), "9.9.9")
    assert s and all(x["items"] for x in s), "CHANGELOG.md not found or empty"
    assert all(c.vtuple(x["version"]) for x in s), [x["version"] for x in s]
    assert c.rows(s[:1]), s[0]
    print(f"real changelog ok ({len(s)} sections, newest {s[0]['version']})")


if __name__ == "__main__":
    test_parse()
    test_to_show()
    test_text()
    test_real_changelog()
    print("ALL OK")
