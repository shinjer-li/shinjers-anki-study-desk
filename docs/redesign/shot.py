"""Render the redesign mockups to png/ with Playwright (system python3).

    python3 docs/redesign/shot.py
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SIZES = [(1366, 768), (1440, 900), (1920, 1080), (2560, 1440)]
APP_PAGES = ["study-day", "study-day-dark", "trouble-spots", "trouble-spots-dark"]
DOC_PAGES = ["themes", "fonts"]


def main():
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for w, h in SIZES:
            pg = browser.new_page(viewport={"width": w, "height": h})
            for name in APP_PAGES:
                pg.goto((HERE / f"{name}.html").as_uri())
                pg.evaluate("document.fonts.ready")
                pg.screenshot(path=str(out / f"{name}-{w}.png"))
            pg.close()
        # Interaction states the static previewer can't show: rail hover, a dragged
        # divider, and 125% zoom.
        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        for name in ("trouble-spots", "trouble-spots-dark"):
            pg.goto((HERE / f"{name}.html").as_uri())
            pg.evaluate("localStorage.clear()")
            pg.evaluate("document.fonts.ready")
            box = pg.locator(".split").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            pg.mouse.move(x, y)
            pg.mouse.down()
            pg.mouse.move(x - 260, y, steps=8)
            pg.screenshot(path=str(out / f"{name}-drag.png"))
            pg.mouse.up()
            pg.evaluate("localStorage.clear()")
        pg.goto((HERE / "study-day.html").as_uri())
        pg.evaluate("document.fonts.ready")
        pg.hover(".rail-i:nth-of-type(3)")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(out / "rail-hover.png"), clip={"x": 0, "y": 0, "width": 420, "height": 360})
        pg.click("[data-zoom-step='1']")
        pg.click("[data-zoom-step='1']")
        pg.mouse.move(700, 500)
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(out / "study-day-zoom125.png"))
        pg.evaluate("localStorage.clear()")
        pg.close()

        pg = browser.new_page(viewport={"width": 1440, "height": 900})
        for name in DOC_PAGES:
            pg.goto((HERE / f"{name}.html").as_uri())
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=str(out / f"{name}-1440.png"), full_page=True)
        pg.close()
        browser.close()
    print("wrote", len(list(out.glob("*.png"))), "pngs to", out)


if __name__ == "__main__":
    main()
