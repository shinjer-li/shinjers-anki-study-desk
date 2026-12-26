# Study Desk redesign: plan

Status (2026-12-25): **round 2 mockups built** (round 1 PNGs kept in `png/v1/`). Waiting on the user's feedback. This file is the handoff: read it first when resuming.

## Decisions so far

- Navigation: **slim left icon rail** (icon + small label; active item = filled accent square, like IO's tools).
- Fonts: compare Inter / IBM Plex (+ Plex Mono numbers) / Geist on `fonts.html`. Mockups default to Inter.
- Arc UI: skipped (user said no).
- There are **11** themes, not 5: paper, slate, teal, navy, plum, graphite, frost, indigo, sage, sand, rose.
  All kept as accent presets; proposed new default is **Paper** (#111, like IO's black Save button).

## Round 2 (user's answers and requests)

- Answers: **Inter**. **Paper** is the default (dark chart highlight is fine). Keep the two-line topics.
- Done in round 2:
  - Trouble Spots columns: **draggable divider** (`.split`, `--split` %, 25–75%, double-click or Home resets,
    arrow keys move it, saved in localStorage). Narrow columns drop the range-bar and Ease columns first (container queries).
  - **Quiet scrollbars**: thin thumb, no track, shown only while hovering the scroll area.
  - **Fewer lines**: only the top-bar rule is left. No rail border, row rules, toolbar or stats rules, pane
    borders or history rules. Buttons and inputs are soft-filled, not outlined. Charts keep only a baseline.
  - **More colour**: a hue family (`--blue/green/amber/red/violet/teal` + `-bg` tints). Each rail section has a hue,
    Trouble stats are tinted tiles, red/amber heat pills, a green "your range" zone, blue Pace bars, a progress bar
    on Study Day, coloured pane icons. The primary button stays the theme accent.
  - **Rail hover**: the pill widens 2.5 → 3.5rem and the label scales 1.1×. Base label is .75rem.
  - **Zoom**: − 100% + in the top bar, Ctrl +/−/0, Ctrl + wheel. It sets `--zoom` (0.8–1.5), which multiplies
    the root size. Note: Anki's webview may have its own Ctrl + wheel zoom, so check this during implementation.
- `assets/desk.js` is the only script (divider + zoom). The pages still render fully without it.
- Open ideas: the same divider for the Study Day side panel? Should rail hues follow the theme?

## Files (docs/redesign/)

- `build.py`: generates `assets/tokens.css` and every `*.html` from data. **Edit build.py, not the HTML.**
- `assets/desk.css`: hand-written component sheet (tokens only, all sizes in rem).
- `fonts/`: woff2 files from @fontsource 5.1.0 (all OFL), latin subset.
- `shot.py`: Playwright renders into `png/` (`<page>-<width>.png`, 4 app pages x 4 sizes, plus themes/fonts,
  plus interaction states: `*-drag.png`, `study-day-zoom125.png`, `rail-hover.png`).
- `assets/desk.js`: divider drag + zoom (round 2).
- `index.html`: links everything.

## How the fit works

`html { font-size: clamp(13px, 8.5px + .35vw, 18px) }`, and everything else is in rem, so the layout is
the same at every width. Chart bars are SVG with `preserveAspectRatio="none"`, but all chart text is HTML
in rem (SVG text scaled with width and looked huge at 2560). The side panel is `clamp(19rem, 24vw, 25rem)`,
and it moves below the content under 1100px.

## What the user asked for

- Redesign Shinjer's Study Desk. **First pass is static HTML mockups only**: no changes to the add-on.
- **Clean look, like the Image Occlusion One Card editor** (see `docs/screenshots/io-editor-light.png`,
  `io-editor-style.png`).
- **Keep it customizable**: users keep their theme choice and dark mode.
- **Same fit on any desktop or laptop screen.**
- **Better font and typography.**
- Keep the files organized and clean.

## Constraints

- Runs in Anki's Qt WebEngine: plain HTML/CSS/JS, **no React, no CDN, no network**. Fonts must be
  bundled with the add-on (woff2, OFL license).
- The user's HTML viewer **doesn't run JS**: mockups must be fully static HTML, plus PNG screenshots
  (headless Firefox, or the Playwright pipeline in `addons/tools/`).
- Existing design docs: `addons/DESIGN.md` and `addons/PRODUCT.md` (impeccable format). Colors live in
  `shinjers_study_desk/web/css/tokens.css`, and components use only these tokens.
- Themes today: Slate (default), Teal, Navy, Plum, Graphite, each with light and dark.

## Tools reviewed and verdicts

| Tool | Verdict |
|---|---|
| transitions.dev | Useful for motion ideas (tabs, toasts, accordions, table re-sort). It can output plain CSS. Some patterns are paid, and I found no license. Use for ideas only. |
| affect UI | React, agent-focused. Ideas only (KPI boards, tables, settings screens). |
| evil charts | React with Recharts/ECharts. Ideas only for the chart look. Keep our own `charts.js`. |
| libraries.dev | Decorative React effects. Skip. |
| horizon (UI) | React admin template, and the site wouldn't load. Skip. |
| kobra | kobra.dev is a parked domain. Not found. |
| bencho.dev/mcp | Pastes paid pre-built blocks into a project. License and stack unclear. Skip. |
| beui.dev | React, Framer Motion, Tailwind, very motion-heavy, $249 Pro. Skip, since it's the wrong style. |
| boardui.com (article) | A good roundup of 15 skills. BoardUI itself needs React, Tailwind and Next, and has contrast failures. Skip BoardUI. The article recommends the *Interface Design* skill (Dammyjay93) for dashboards. It isn't installed, so it's optional. |
| Arc UI (mcpmarket) | The page rate-limited me (429) and I never read it. Unknown. Ask the user for the GitHub link. |

**Skills to use (already installed):**
- `impeccable`: main guide, matching the existing DESIGN.md and PRODUCT.md. Use its written guidance
  only, not its installer or hooks, because skills.sh flagged it.
- `dataviz`: Forecast and Pace charts and the range bars.
- `emil-design-eng`: polish details (hover and press states, tab switches, focus rings).
- Not using: design-taste-frontend and high-end-visual-design (both are aimed at marketing sites).

## Design direction (proposed to the user)

**The IO look to carry over:** white and light-grey surfaces, thin grey lines, **one black primary
button** with outline buttons for the rest, grey pill switches (like Rectangle / Ellipse), thin line icons,
small labels, and color only where it carries meaning (flags, chart series).

- Replace the dark sidebar with a light top tab bar **or** a slim IO-style icon rail (the user hasn't
  chosen yet).
- Remove the boxed card frames around tables, and use lines and spacing instead.
- Make the headline numbers stronger ("206 cards left today"), and use one set of text sizes.

**Theming:** an IO-neutral base. The user can change the accent (primary button, selected tab, chart
highlight) and light/dark mode. Keep Slate, Teal, Navy, Plum and Graphite as accent presets, with all
values in tokens.

**Fit on every screen:**
- Text and spacing scale with CSS `clamp()` between a min and max.
- A maximum content width.
- The right column (Study ahead / Freeze / History) moves below the main content on narrow windows.
- Check at 1366×768, 1440×900, 1920×1080 and 2560×1440.

**Font:** bundle Inter (closest to IO). Alternatives are IBM Plex Sans with Plex Mono for numbers, or
Geist. Use tabular numbers for all figures.

## Next steps (original list; 1-3 done)

1. ~~Get answers to the open questions below.~~
2. Read the current code for real content and structure: `shinjers_study_desk/web/index.html`,
   `css/*.css`, `js/study_day.js`, `js/trouble.js`, `js/charts.js`, and the `docs/screenshots/*`.
3. Build the files in `docs/redesign/`:
   - `tokens.css`: new neutral base plus accent presets, light and dark
   - `study-day.html` and `study-day-dark.html`
   - `trouble-spots.html` and `trouble-spots-dark.html`
   - `themes.html`: accent swatches (Slate, Teal, Navy, Plum, Graphite) in both modes
   - if asked: `nav-options.html` (top tabs vs icon rail) and `fonts.html` (Inter / Plex / Geist)
   - `png/`: screenshots of each page at the four widths
   - an `index.html` that links everything
4. Show the PNGs to the user and iterate. Only after approval: Keyboard, Look below, Settings and About,
   then the real implementation in the add-on.

## Open questions for the user (round 2)

1. Which font: Inter, Plex, or Geist?
2. Is Paper (black) OK as the new default accent?
3. Paper's chart highlight is dark grey. Keep it, or use a colour for the "can be studied ahead" bars?
4. Trouble Spots topics now show two lines (parent path + name) instead of truncating. Keep that?

## Round 3: implemented in the add-on (DONE, uncommitted, 2026-12-25)

The user approved the mockups and said "go ahead and make it". Their answers: add the drag divider to the Study Day side
panel too; rail colours stay **fixed**; the progress bar order is **New, Review, Done**; the Trouble icon must not be a
target (now `flame`). They said the **Trouble page looks AI-made** and asked for a rework: text placement, the top stat
row (remove it, or redo it), and the red bar on the left of the selected topic. It must fit every screen size, and
**Freeze must still work**.

Design decisions for Trouble (impeccable craft-floor): **remove the 4 stat tiles** (that's the hero-metric template) and
fold the summary into one sentence on the controls row. The selected row gets a **full tint** (no side bar). Pane
headers are aligned, with no filler text ("Click a topic…"). The Trouble h1 is gone (the shell top bar shows the title).
Refresh/Export go on the controls row.

### Done (uncommitted, in shinjers_study_desk/)
- `web/fonts/` Inter 400–700 + OFL.txt. `__init__.py` web exports now include woff2.
- `config.json` theme → paper and `zoom: 1`. `prefs.py`: DEFAULT_THEME paper, `appearance()["zoom"]`,
  `set_appearance("zoom", v)` (0.8–1.5).
- `window.py`: theme_color falls back to the :root / [data-dark] block. The head script sets `--zoom` before first paint.
- `web/css/tokens.css` rewritten: shared IO neutrals, accent-only themes (11), fixed `--c-*` hues, green `--band`,
  `--side`, `--soft`, `--chip`, `--scroll`. Old token names kept for the other tabs and banner.py.
- `web/css/base.css` rewritten in rem: root = clamp(13px, 8.5px+.35vw, 17px) × --zoom; rail with hues and hover widen;
  `.topbar` + `.zoom`; soft buttons; chip seg; no table rules; quiet scrollbars; `.pill`; `.chip-ic`; `.split`;
  container query collapse at 62rem.
- `web/index.html`: `.main > .topbar(.top-title, .top-r) + .content`.
- `web/js/desk.js`: TAB_HUES, the rail label "Trouble", the top-bar title, the zoom control (desk.setZoom/zoomStep,
  Ctrl+/−/0/wheel, saved via `desk:pref:zoom:<z>`), `desk.split(box, key, def, min, max)`.
- `web/js/icons.js`: flame, minus, layers, clock. `trouble/tab.py` icon = flame.
- `web/js/charts.js`: scales by root font size (u = rootpx/13); `charts.redraw()`.
- Study Day: `tab.py` adds `today {new, review, done}`. `study_day.js` has a big-number headline, a New/Reviews/Done bar
  (state "due" only), pane heads with coloured icons, history dots, and a divider (`desk.split(.sd, "study_day", 70, 45, 80)`).
  `study_day.css` rewritten in rem. Freeze buttons and data-cmd are unchanged.
- tools/out/sample.json regenerated (with /tmp/ankienv2).

- Trouble (done): stat tiles removed; summary is the Topics pane meta line; controls row = fold chevron + controls +
  Refresh/Export; aligned 3-line pane heads; two-line topic names; heat pills (miss rate, card Again); blue full-tint
  selected row; `.tr-split` divider (53%); Deck/ratio columns drop at 112/80rem; stacks at 74rem. Fold + patch checked.

### Finished (all uncommitted)
- Trouble rework (above). Duplicate h1s removed (keyboard, look_below, settings; About keeps its hero title).
  keyboard/settings/about/look_below CSS in rem, media queries → container queries, soft-fill inputs, no row rules
  in Keyboard. kbd labels centred (base.css).
- Renders checked: 900/1100/1366/1440/1920/2560, dark, zoom 1.25, frozen state, Trouble folded + patch.
- Tests: test_smoke (expectation updated to paper + zoom), study_day/test_core, test_ranges, trouble/test_analysis,
  keyboard/test_kbr all pass. Playwright click test: Freeze sends study_day:freeze:now|tomorrow, Unfreeze
  study_day:unfreeze:<key> / empty for all; Trouble select/refresh/export/browse/card unchanged.
- Version 1.5.0 (manifest, about/tab.py), CHANGELOG, READMEs, config.md, ankiweb.html; screenshots use Paper;
  dist/shinjers_study_desk.ankiaddon rebuilt.
- Next: the user tests in real Anki, then decides on the commit. 1.4.0 (commit 16ee551) was never pushed.

## Round 4 (2026-12-25): previews in `docs/round4/` (build.py → png/ + static index.html)

User asked: deck picker + date in the top bar (Study Day and Trouble, like the mockup); the New/Reviews/Done bar on
Anki's Decks screen instead of the Today/Done/Tomorrow rows; a roomier Trouble top in the mockup's style but calmer
colours; themes that change accent AND background. Previews only, waiting on picks:
top bar A/B/C, Trouble tiles vs strip, banner A/B/C, themes Tint vs Frame.
Already implemented (uncommitted): Keyboard "Everywhere" scope moved last (keyboard/tab.py SCOPES); Look below
`offset` (px kept above the next line after a Space jump, 0–400, default 8) in core.py, card look_below.js, the tab,
config.json/md, test_smoke. Tests pass.

### Round 4 picks (2026-12-25), implemented (uncommitted)
1A top bar (desk.setTop / desk.deckButton / desk.topDate; .top-l and .top-x slots; Export is a
desk.js menu; Trouble sends `today`), Trouble tiles + roomier spacing + one-line cards (tiles hide
when the controls fold), Tint themes (generated into tokens.css by tools/tint_themes.py), default
Slate + light, grey rail icons, grey side-pane chips except Freeze (blue; history freeze dots blue,
others grey). Tests pass; screenshots regenerated.
Banner (item 3): previews only, `docs/round4/tomorrow.html` (tomorrow.py): A/B/C with Tomorrow off
and on (A two ways), new D (today | tomorrow) and E (two rows), and a Settings mock (style picker +
Show tomorrow switch). Waiting on picks; then build the picker and toggle into Settings and banner.py.

### Round 4b (2026-12-25): Decks bar built (uncommitted)
The user picked A/B/C/E (D dropped), A default, A's tomorrow = second faded bar. Built in study_day/banner.py
(STYLES a/b/c/e, _numbers, _bar, _key), settings `banner_style` (default "a") and `banner_tomorrow` (default
on) in core.DEFAULT_SETTINGS, rows in study_day/tab.py settings(); settings.js shows choices of up to 4 as a
segmented control. sample_data.py writes every style into sample.json "banners". Tests pass. Next: the user
tries it in real Anki; then commit when asked.
