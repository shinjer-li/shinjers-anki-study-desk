"""Write the tinted surfaces of each theme into web/css/tokens.css.

Every theme tints the page, rail, side panel, rules and hovers a little
toward its own hue (the round 4 "Tint" style), in light and dark. The block
sits between the TINT markers in tokens.css; edit THEMES here and rerun:

    python3 tools/tint_themes.py
"""

import colorsys
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKENS = os.path.join(ROOT, "shinjers_study_desk", "web", "css", "tokens.css")
START, END = "/* TINT: start (tools/tint_themes.py) */", "/* TINT: end */"

# theme: (hue in degrees, saturation 0-1)
THEMES = {
    "paper": (40, .10), "slate": (210, .28), "frost": (205, .38), "navy": (218, .40),
    "indigo": (242, .36), "sage": (140, .26), "teal": (175, .34), "sand": (36, .40),
    "rose": (348, .36), "plum": (312, .28), "graphite": (210, .08),
}


def hsl(h, s, lum):
    r, g, b = colorsys.hls_to_rgb(h / 360, lum, min(1, s))
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def surfaces(h, s, dark):
    if dark:
        return dict(page=hsl(h, s * .5, .085), ground=hsl(h, s * .45, .118), soft=hsl(h, s * .4, .17),
                    hover=hsl(h, s * .4, .145), rule=hsl(h, s * .35, .18), rule2=hsl(h, s * .3, .235),
                    shell=hsl(h, s * .5, .09), shellhover=hsl(h, s * .45, .15), side=hsl(h, s * .45, .108))
    return dict(page=hsl(h, s, .955), ground=hsl(h, s * .9, .988), soft=hsl(h, s, .935),
                hover=hsl(h, s, .962), rule=hsl(h, s * .8, .915), rule2=hsl(h, s * .7, .86),
                shell=hsl(h, s, .948), shellhover=hsl(h, s, .915), side=hsl(h, s, .972))


def block():
    out = [START]
    for name, (h, s) in THEMES.items():
        for sel, dark in ((f'[data-theme="{name}"]', False), (f'[data-theme="{name}"][data-dark="1"]', True)):
            t = surfaces(h, s, dark)
            out.append(f"{sel} {{\n  --page: {t['page']}; --ground: {t['ground']}; --sheet: {t['ground']}; "
                       f"--soft: {t['soft']}; --hover: {t['hover']}; --row-sel: {t['soft']};\n"
                       f"  --rule: {t['rule']}; --rule-2: {t['rule2']}; --shell: {t['shell']}; "
                       f"--shell-hover: {t['shellhover']}; --side: {t['side']};\n}}")
    out.append(END)
    return "\n".join(out)


def main():
    with open(TOKENS, encoding="utf-8") as f:
        css = f.read()
    if START in css:
        css = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block(), css, flags=re.S)
    else:
        css = css.rstrip() + "\n\n/* Themes: tinted surfaces. Generated; edit tools/tint_themes.py. */\n" + block() + "\n"
    with open(TOKENS, "w", encoding="utf-8") as f:
        f.write(css)
    print(os.path.relpath(TOKENS, ROOT))


if __name__ == "__main__":
    main()
