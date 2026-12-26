"""
Screenshots of Image Occlusion (One Card): the mask editor page (web/) and the card
templates (card/), with docs/io-mockups/sample.jpg. Also checks a few interactions.

Needs Playwright with Chromium:
    python tools/io_screenshots.py         # writes docs/screenshots/io-*.png
"""

from html import escape
import json
import os
import shutil
import tempfile

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ADDON = os.path.join(ROOT, "image_occlusion_one_card")
OUT = os.path.join(ROOT, "docs", "screenshots")
SAMPLE = os.path.join(os.path.dirname(ROOT), "docs", "io-mockups", "sample.jpg")
IMG_W, IMG_H = 700, 946


def col(x, y0, widths, step=21.3, h=21):
    return [(x, round(y0 + i * step, 1), w, h) for i, w in enumerate(widths)]


BOXES = (col(103, 193, [114, 56], 22) + col(235, 193, [127, 76], 22)
         + col(57, 407, [138, 146, 103, 124, 96]) + col(229, 407, [88, 116, 133, 82])
         + col(57, 684, [150, 95, 107, 125, 115, 125, 150]))
MASKS = "; ".join(f"r {x / IMG_W:.4f} {y / IMG_H:.4f} {w / IMG_W:.4f} {h / IMG_H:.4f} 0"
                  for x, y, w, h in BOXES) + f"; e {462 / IMG_W:.4f} {798 / IMG_H:.4f} 0.0629 0.0275 0"

STUB = """<script>
window.__msgs = [];
window.pycmd = function (m) { window.__msgs.push(m); };
</script>"""


def read(*parts):
    with open(os.path.join(ADDON, *parts), encoding="utf-8") as f:
        return f.read()


def editor_page(tmp, masks, theme="light", left=True, right=True, image=True):
    init = json.dumps({"masks": masks, "prefs": {"theme": theme, "left": left, "right": right},
                       "fname": "sample.jpg" if image else ""})
    body = (read("web", "editor.html").replace("IOC_SRC", "sample.jpg" if image else "")
            .replace("IOC_INIT", init))
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{read("web", "editor.css")}</style>'
            f'{STUB}<script>{read("web", "editor.js")}</script></head><body>{body}</body></html>')
    path = os.path.join(tmp, "editor.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return "file://" + path


# Anki's own reviewer rule (24.11 reviewer.css, dark theme colors): it beats .card, so the
# card's white background turns dark in night mode.
NIGHT = "body.nightMode{background-color:#2c2c2c;color:#fcfcfc}"


def card_page(tmp, side, night=False, masks=MASKS, image='<img src="sample.jpg">'):
    js = read("card", "card.js")
    tmpl = read("card", side + ".html").replace("/*CARD_JS*/", js)
    for k, v in {"Header": "Cytochrome P-450 interactions", "Masks": escape(masks, quote=False),
                 "Image": image,
                 "Back Extra": "Inducers widen the drain; inhibitors clog it."}.items():
        tmpl = tmpl.replace("{{#%s}}" % k, "").replace("{{/%s}}" % k, "").replace("{{%s}}" % k, v)
    cls = "card nightMode" if night else "card"
    html = (f'<!doctype html><html class="{"night_mode" if night else ""}"><head><meta charset="utf-8">'
            f'<style>{read("card", "styling.css")}{NIGHT if night else ""}</style></head>'
            f'<body class="{cls}" style="margin:20px">{tmpl}</body></html>')
    path = os.path.join(tmp, f"card-{side}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return "file://" + path


def data(page):
    """The JSON part of the Masks text (items, style)."""
    text = page.evaluate("ioc.serialize()")
    return json.loads(text[text.index("{"):]) if "{" in text else {}


def make_pill(path):
    """A small second picture to put on top."""
    from PIL import ImageDraw
    im = Image.new("RGB", (190, 100), "white")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((14, 34, 106, 66), radius=16, fill="#1a73e8")
    d.rounded_rectangle((60, 34, 106, 66), radius=16, fill="#e8f0fe", outline="#1a73e8", width=2)
    d.rectangle((0, 0, 189, 99), outline="#bbbbbb")
    im.save(path)


def shot(page, name):
    page.screenshot(path=os.path.join(OUT, f"io-{name}.png"))
    print("wrote", f"docs/screenshots/io-{name}.png")


def main():
    os.makedirs(OUT, exist_ok=True)
    tmp = tempfile.mkdtemp()
    shutil.copy(SAMPLE, os.path.join(tmp, "sample.jpg"))
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1200, "height": 780})
        page.on("pageerror", lambda e: errors.append(str(e)))

        # Light, with a mask picked from the list.
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        page.click("#list li:nth-child(10)")
        page.wait_for_timeout(100)
        shot(page, "editor-light")

        # Draw a new mask, check it autosaves, then undo it.
        box = page.locator("#ioc-img").bounding_box()
        page.keyboard.press("r")
        page.mouse.move(box["x"] + box["width"] * 0.55, box["y"] + box["height"] * 0.05)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] * 0.8, box["y"] + box["height"] * 0.09, steps=5)
        page.mouse.up()
        page.wait_for_timeout(1000)
        msgs = page.evaluate("window.__msgs")
        assert any(m.startswith("ioc:autosave:") and m.count(";") == len(BOXES) + 1 for m in msgs), msgs
        assert page.inner_text("#sel-title") == f"Mask {len(BOXES) + 2}"
        page.keyboard.press("Control+z")

        # Pan by dragging outside the image, and zoom with Ctrl+scroll.
        before = page.locator("#stage").bounding_box()
        page.mouse.move(before["x"] - 30, before["y"] + 100)
        page.mouse.down()
        page.mouse.move(before["x"] - 130, before["y"] + 40, steps=4)
        page.mouse.up()
        after = page.locator("#stage").bounding_box()
        assert abs(after["x"] - (before["x"] - 100)) < 2 and abs(after["y"] - (before["y"] - 60)) < 2, (before, after)
        page.mouse.wheel(0, 120)
        assert page.locator("#stage").bounding_box()["y"] < after["y"] - 100
        page.keyboard.down("Control")
        page.mouse.wheel(0, -200)
        page.keyboard.up("Control")
        assert page.inner_text("#zoomval").endswith("%")
        page.keyboard.press("Control+0")
        assert page.inner_text("#zoomval") == "Fit"

        # Drag row 1 below row 3 in the reveal-order list.
        page.keyboard.press("Escape")
        page.evaluate("document.getElementById('list').scrollTop = 0")
        r1 = page.locator("#list li:nth-child(1)").bounding_box()
        r3 = page.locator("#list li:nth-child(3)").bounding_box()
        first = page.evaluate("ioc.serialize()").split("; ")[0]
        page.mouse.move(r1["x"] + 100, r1["y"] + r1["height"] / 2)
        page.mouse.down()
        page.mouse.move(r3["x"] + 100, r3["y"] + r3["height"] * 0.8, steps=6)
        page.mouse.up()
        assert page.evaluate("ioc.serialize()").split("; ")[2] == first

        # Shift+click picks a second mask; Ctrl+D duplicates both; one drag moves both.
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        page.click('.shape[data-i="2"] .body')
        page.click('.shape[data-i="4"] .body', modifiers=["Shift"])
        assert page.inner_text("#sel-title") == "2 masks"
        shot(page, "editor-multi")
        page.keyboard.press("Control+d")
        shapes = page.evaluate("ioc.serialize()").split("; ")
        assert len(shapes) == len(BOXES) + 3
        b = page.locator('.shape[data-i="%d"] .body' % (len(BOXES) + 1)).bounding_box()
        before = page.evaluate("ioc.serialize()").split("; ")[-2:]
        page.mouse.move(b["x"] + 5, b["y"] + 5)
        page.mouse.down()
        page.mouse.move(b["x"] + 45, b["y"] + 25, steps=4)
        page.mouse.up()
        after = page.evaluate("ioc.serialize()").split("; ")[-2:]
        assert all(x != y for x, y in zip(before, after)), (before, after)
        # Shift+click takes one back out; a plain click on a picked mask leaves just it.
        page.click('.shape[data-i="%d"] .body' % (len(BOXES) + 1), modifiers=["Shift"])
        assert page.inner_text("#sel-title") == "Mask %d" % (len(BOXES) + 3)
        page.keyboard.press("Control+a")
        assert page.inner_text("#sel-title") == f"{len(BOXES) + 3} masks"
        page.keyboard.press("Delete")
        assert page.evaluate("ioc.serialize()") == ""
        page.keyboard.press("Control+z")

        # Text: T, click, type, Esc. It's in the JSON part of the field, and the Style tab
        # opens on it.
        make_pill(os.path.join(tmp, "pill.png"))
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        box = page.locator("#ioc-img").bounding_box()
        page.keyboard.press("t")
        page.mouse.click(box["x"] + box["width"] * 0.6, box["y"] + box["height"] * 0.47)
        page.keyboard.type("CYP3A4 <up> & more")
        page.keyboard.press("Escape")
        assert data(page)["items"][0]["v"] == "CYP3A4 <up> & more", data(page)
        assert page.is_visible("#st-items") and page.is_hidden("#st-masks")
        page.click('#style [data-prop="t.c"] [data-c="#d93025"]')
        page.click('#style [data-toggle="t.b"]')
        page.click('#style [data-prop="t.s"] [data-d="1"]')
        t = data(page)["items"][0]
        assert t["c"] == "#d93025" and t["b"] == 1, t
        # Double-click it to type more.
        page.keyboard.press("v")
        tb = page.locator(".it-t").bounding_box()
        page.mouse.dblclick(tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2)
        page.keyboard.type("!")
        page.mouse.click(box["x"] + box["width"] * 0.9, box["y"] + box["height"] * 0.97)
        assert data(page)["items"][0]["v"] == "CYP3A4 <up> & more!"
        # Pasted text and a pasted image (the dialog calls these after reading the clipboard).
        page.evaluate("ioc.addText('↓ clearance')")
        page.evaluate("ioc.addImage('pill.png')")
        page.wait_for_timeout(300)
        items = data(page)["items"]
        assert [it["t"] for it in items] == ["t", "t", "i"], items
        assert items[1]["c"] == "#d93025" and items[1]["b"] == 1     # new text looks like the last
        # The new image is picked: make it bigger, then put it under the text.
        assert page.is_visible("#row-iw") and page.is_hidden("#row-tc")
        w0 = items[2]["w"]
        page.click('#style [data-prop="i.w"] [data-d="1"]')
        assert data(page)["items"][2]["w"] > w0
        page.click('[data-cmd="layer-back"]')
        assert [it["t"] for it in data(page)["items"]] == ["i", "t", "t"]
        page.keyboard.press("Control+]")
        assert [it["t"] for it in data(page)["items"]] == ["t", "i", "t"]
        # Drag the image's corner: it grows and keeps its shape.
        before = data(page)["items"][1]
        hb = page.locator('[data-ih="1,1"]').bounding_box()
        page.mouse.move(hb["x"] + 4, hb["y"] + 4)
        page.mouse.down()
        page.mouse.move(hb["x"] + 44, hb["y"] + 10, steps=4)
        page.mouse.up()
        after = data(page)["items"][1]
        assert after["w"] > before["w"] and abs(after["w"] / after["h"] - before["w"] / before["h"]) < 0.05, (before, after)
        # Select all: the text color goes on every text.
        page.keyboard.press("Control+a")
        assert page.is_visible("#st-items") and page.is_visible("#st-masks")
        page.click('#style [data-prop="t.bg"] [data-c="#ffffff"]')
        assert all(it.get("bg") == "#ffffff" for it in data(page)["items"] if it["t"] == "t")
        # Copy everything, paste it back: the copies land a little down and right.
        page.keyboard.press("Control+c")
        copied = [m for m in page.evaluate("window.__msgs") if m.startswith("ioc:copy:")][-1][len("ioc:copy:"):]
        n = len(page.evaluate("ioc.serialize()").split("{")[0].split(";"))
        page.evaluate("ioc.pasteCopied(%s)" % json.dumps(copied))
        assert len(page.evaluate("ioc.serialize()").split("{")[0].split(";")) == 2 * n
        assert len(data(page)["items"]) == 6
        page.keyboard.press("Control+z")
        # Ctrl+V asks the dialog to paste on top once there's a picture.
        page.keyboard.press("Control+v")
        assert page.evaluate("window.__msgs")[-1] == "ioc:paste-top"
        # Mask colors are the note's: nothing picked shows them in the Style tab.
        page.keyboard.press("Escape")
        page.click('#style [data-prop="m.fill"] [data-c="#c6dafc"]')
        page.click('#style [data-prop="m.dash"] [data-v="dashed"]')
        page.click('#style [data-prop="m.width"] [data-d="1"]')
        assert data(page)["style"] == {"fill": "#c6dafc", "cur": "#ff8e8e", "line": "#212121", "width": 2,
                                       "dash": "dashed", "shown": "outline", "nums": True}, data(page)
        page.click(".shape[data-i='3'] .body")
        shot(page, "editor-style")
        page.click("#save-default")
        prefs = json.loads([m for m in page.evaluate("window.__msgs") if m.startswith("ioc:prefs:")][-1][10:])
        assert prefs["style"]["fill"] == "#c6dafc" and prefs["text"]["bg"] == "#ffffff", prefs
        assert page.is_disabled("#save-default")
        page.keyboard.press("Escape")
        tb = page.locator(".it-t").first.bounding_box()
        page.mouse.click(tb["x"] + tb["width"] / 2, tb["y"] + tb["height"] / 2)
        shot(page, "editor-text")
        styled = page.evaluate("ioc.serialize()")

        # Crop: C, drag a box, Enter. The stub dialog saves a cropped copy and calls back.
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        whole = page.evaluate("ioc.serialize()")
        page.click('[data-tool="c"]')
        # The box starts around the whole image: drag two corner handles in.
        box = page.locator("#ioc-img").bounding_box()
        for (fx, fy), (tx, ty) in (((0, 0), (0.05, 0.18)), ((1, 1), (0.7, 0.62))):
            page.mouse.move(box["x"] + box["width"] * fx, box["y"] + box["height"] * fy)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] * tx, box["y"] + box["height"] * ty, steps=6)
            page.mouse.up()
        assert "px" in page.inner_text("#crop-text")
        shot(page, "editor-crop")
        page.keyboard.press("Enter")
        msg = [m for m in page.evaluate("window.__msgs") if m.startswith("ioc:crop:")][-1]
        r = json.loads(msg[len("ioc:crop:"):])
        Image.open(os.path.join(tmp, "sample.jpg")).crop(
            (r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])).save(os.path.join(tmp, "cropped.png"))
        page.evaluate("ioc.cropped('cropped.png', 'cropped.png')")
        page.wait_for_timeout(1000)
        assert page.evaluate("[document.getElementById('ioc-img').naturalWidth, "
                             "document.getElementById('ioc-img').naturalHeight]") == [r["w"], r["h"]]
        kept = page.evaluate("ioc.serialize()").split("; ")
        assert 0 < len(kept) < len(BOXES) + 1, kept
        assert any(m.startswith("ioc:autosave:") for m in page.evaluate("window.__msgs")[-3:])
        assert page.get_attribute('[data-tool="r"]', "class") == "tl on"
        shot(page, "editor-cropped")
        # Undo brings the whole image and every mask back, and tells the dialog.
        page.keyboard.press("Control+z")
        page.wait_for_timeout(300)
        assert page.evaluate("document.getElementById('ioc-img').naturalWidth") == IMG_W
        assert page.evaluate("ioc.serialize()") == whole
        last = [m for m in page.evaluate("window.__msgs") if m.startswith("ioc:image:")][-1]
        assert json.loads(last[len("ioc:image:"):]) == {"name": "sample.jpg", "orig": None}, last

        # Settings: open full screen or as a window; the window button asks the dialog.
        page.click('[data-cmd="settings"]')
        page.click('[data-cmd="open-max"]')
        assert json.loads([m for m in page.evaluate("window.__msgs")
                           if m.startswith("ioc:prefs:")][-1][10:])["maximized"] is True
        shot(page, "editor-settings")
        page.keyboard.press("Escape")
        page.click('[data-cmd="maximize"]')
        assert page.evaluate("window.__msgs")[-1] == "ioc:maximize"
        page.evaluate("ioc.windowState(true)")
        assert page.get_attribute('[data-cmd="maximize"] use', "href") == "#i-unmax"

        # Dark, nothing selected.
        page.goto(editor_page(tmp, MASKS, theme="dark"))
        page.wait_for_timeout(300)
        shot(page, "editor-dark")
        page.click('[data-cmd="theme"]')
        assert page.get_attribute("html", "data-theme") == "light"
        assert any(m.startswith("ioc:prefs:") for m in page.evaluate("window.__msgs"))

        # Both side panels folded away.
        page.goto(editor_page(tmp, MASKS, left=False, right=False))
        page.wait_for_timeout(300)
        shot(page, "editor-folded")

        # Help.
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        page.click('[data-cmd="help"]')
        shot(page, "editor-help")

        # No image yet.
        page.goto(editor_page(tmp, "", image=False))
        page.wait_for_timeout(200)
        shot(page, "editor-empty")
        page.click("#empty .btn.pri")
        assert "ioc:paste" in page.evaluate("window.__msgs")

        # Shapes, turning and Align.
        page.goto(editor_page(tmp, MASKS))
        page.wait_for_timeout(300)
        box = page.locator("#ioc-img").bounding_box()
        def draw(key, x0, y0, x1, y1):
            page.keyboard.press(key)
            page.mouse.move(box["x"] + box["width"] * x0, box["y"] + box["height"] * y0)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] * x1, box["y"] + box["height"] * y1, steps=5)
            page.mouse.up()
        draw("a", 0.6, 0.3, 0.85, 0.2)
        page.click('[data-tool="d"]')
        page.click('[data-cmd="shape-e"]')
        draw("d", 0.55, 0.03, 0.85, 0.12)
        assert [it["k"] for it in data(page)["items"]] == ["a", "e"], data(page)
        assert page.is_visible("#row-sf") and page.is_visible("#row-xa") and page.is_hidden("#row-tal")
        page.fill("#row-xa input", "30")
        page.click('#st-items [data-cmd="align-c"]')     # also commits the typed angle
        e = data(page)["items"][1]
        assert e["a"] == 30 and abs(e["x"] + e["w"] / 2 - 0.5) < 0.002, e
        page.evaluate("ioc.addText('one\\nline two')")
        page.click('#row-tal [data-v="r"]')
        assert data(page)["items"][2]["al"] == "r"
        shapes_masks = page.evaluate("ioc.serialize()")
        page.goto(card_page(tmp, "front", masks=shapes_masks))
        page.wait_for_timeout(200)
        assert page.locator(".ios-shape > *").count() == 3     # arrow = line + head, circle
        assert "rotate(30deg)" not in page.inner_html("#ios-layer")    # shapes turn inside the svg
        assert page.evaluate("getComputedStyle(document.querySelector('.ios-text')).textAlign") == "right"

        # The card.
        page.set_viewport_size({"width": 760, "height": 1120})
        page.goto(card_page(tmp, "front"))
        page.wait_for_timeout(200)
        shot(page, "card-front")
        page.goto(card_page(tmp, "back"))
        page.wait_for_timeout(200)
        for _ in range(3):
            page.click('[data-act="next"]')
        shot(page, "card-back")
        page.goto(card_page(tmp, "back", night=True))
        page.wait_for_timeout(200)
        page.click('[data-act="all"]')
        shot(page, "card-back-dark")
        # Text, an image on top and the note's mask colors.
        page.goto(card_page(tmp, "back", masks=styled,
                            image='<img src="sample.jpg"><img src="pill.png" data-ioc-layer style="display:none">'))
        page.wait_for_timeout(300)
        page.click('[data-act="next"]')
        assert page.locator(".ios-text").count() == 2
        assert page.inner_text(".ios-text >> nth=0") in ("CYP3A4 <up> & more!", "↓ clearance")
        assert page.evaluate("document.querySelector('.ios-img').naturalWidth") == 190
        assert page.evaluate("getComputedStyle(document.querySelector('.ios-mask:not(.is-current):not(.is-shown)'))"
                             ".backgroundColor") == "rgb(198, 218, 252)"
        shot(page, "card-styled")
        browser.close()
    shutil.rmtree(tmp)
    if errors:
        raise SystemExit("page errors: " + "; ".join(errors))
    print("all checks passed")


if __name__ == "__main__":
    main()
