# Shinjer's Study Desk

An Anki add-on that puts your study day, the topics you miss most, your keyboard shortcuts
and a Look below flag in one window. Built for Step 1 students using AnKing-style decks, and it works with any deck.

![Study Day tab](docs/screenshots/study-day.png)

## Install

You need **Anki 24.11 or newer** on Windows, macOS or Linux.

**From AnkiWeb (easiest):** in Anki, go to **Tools › Add-ons › Get Add-ons…**, enter the code
**`1516024775`** and restart Anki.

**From GitHub:** download `shinjers_study_desk.ankiaddon` from the
[latest release](https://github.com/shinjer-li/shinjers-anki-study-desk/releases/latest) and
double-click it, or use **Tools › Add-ons › Install from file…**. Then restart Anki.

Updates come through **Tools › Add-ons › Check for Updates** if you installed from AnkiWeb.

> Using **Study Day Control**, **Trouble Spots** or **Keybind Remapper**? Disable them (don't
> delete them yet) before installing. Your settings are copied over once. See
> [Moving over from the old add-ons](shinjers_study_desk/README.md#moving-over-from-the-old-add-ons).

## Opening it

- The **Shinjer's Study Desk** link in Anki's top bar, next to Decks, Add and Browse.
- The status bar on the **Decks** screen. Click the logo or **Open**.
- **Tools › Shinjer's Study Desk…**

![The status bar on the Decks screen](docs/screenshots/status-bar.png)

## What's inside

### Study Day

Today's reviews and new cards next to your usual range, flagged **H** or **L** when they're
outside it. **Study ahead** pulls upcoming reviews into a temporary deck when you have time to
spare. **Freeze** pauses reviews for a break so they don't pile up. There's also a forecast,
your pace, and a history where every action can be undone. It stays in step with Anki's own
Edit › Undo.

![Study Day in dark mode](docs/screenshots/study-day-dark.png)

### Trouble Spots

Topics ranked by how often you miss them, grouped by First Aid section, Pathoma chapter,
Boards & Beyond or Sketchy video, organ system, subdeck or any tag you type. Click a topic to
see its cards, open them in the Browser, or export a study sheet or CSV. It only reads your
collection and never changes your cards.

![Trouble Spots](docs/screenshots/trouble-spots.png)

### Keyboard

Every shortcut on the review screen, the deck overview and everywhere else in Anki. Click an
action and press a key. If the key is taken, swap it, give the old action a spare key, or
unbind it. **Smart undo** flips back to the question instead of undoing a review.

It also adds review keys for AnKing cards: `c` reveals the next cloze and `v` reveals them all,
`p` copies the image under the mouse (or right-click › Copy image), and `g` copies the card's
text with the clozes filled in. Open next hint and Open all hints (First Aid, Bootcamp…) can be
bound too, and so can Shuffle occlusion order for Image Occlusion (Reveal in Order) cards.

**Making cards** covers the Add, Edit and Browse windows. `Ctrl+Shift+C` adds a new cloze,
`Ctrl+Shift+B` reuses the same cloze number, `Ctrl+Shift+K` removes the cloze at the cursor
(`Ctrl+Z` undoes any of these). `Ctrl+Shift+O` turns AnKing's One by one on or off,
`Ctrl+Shift+G` duplicates the note (Browse then shows the copy), and `Ctrl+Shift+U` in the Browser shows the deck's cards
that aren't suspended.

![Keyboard](docs/screenshots/keyboard.png)

### Look below

For notes with something worth reading further down the answer, like your own comments.
Press **Alt+F** on the review screen (or in Add, Edit and Browse) to flag the note; press it
again to unflag. On a flagged answer, a signal sits at the bottom of the screen while there's
more below. Pick the signal's style (tab, bar, bar + label, glow or badge), color and label.
Flags are a normal tag (`look-below`), separate from Anki's Mark. Browse › Notes › Look
below on/off flags several notes at once.

**Next section**: after you flip a card, each **Space** (or **→**) first reveals what's still
hidden (one-by-one clozes, Image Occlusion masks), then brings the next filled section
(Extra, First Aid, Sketchy…) to the top of the screen, opening closed AnKing tabs on the
way, then goes back to the top. **←** goes back. Neither rates; 1–4 rate as usual and Enter
is left alone. On the question side and on cards outside its decks, the keys do what they
did before. Choose its decks (separate from the other tabs), every card or flagged notes
only, which tabs to open, the jump offset, and a short arrival mark (Draw by default, any
color). Change or add keys on the Look below tab or the Keyboard tab.

![Look below](docs/screenshots/look-below.png)

### Settings and About

Light, dark or Auto (follows Anki's night mode), eleven color themes, zoom, the window, the top-bar
link, and each tab's own options. **Tools › Add-ons › Shinjer's Study Desk › Config** opens
this tab. The About tab has a quick start and links back here.

![Settings in dark mode with the Navy theme](docs/screenshots/settings-dark.png)

## Quick start

1. **Choose your decks** in Settings. Study Day counts only the decks you pick.
2. **Check Study Day before you review.** See what's left and how long it should take.
3. **Look at Trouble Spots once a week.** First Aid sections over the last 30 days is a good
   start. The topics at the top are the ones to reread or rewatch.

## Good to know

- **Your data stays on your computer.** The add-on never connects to the internet.
- **Study Day and Trouble Spots settings** are saved in your collection, so they sync.
  Look, window and keyboard settings apply to every profile on this computer.
- **Trouble Spots works best with AnKing-style tags** (`#AK_Step1_v12::#FirstAid::…`), but can
  group by subdeck or any tag.

## Problems and ideas

[Open an issue](https://github.com/shinjer-li/shinjers-anki-study-desk/issues/new/choose).
Include your Anki version (Help › About) and, if there was an error window, its text.

## For developers

The add-on lives in [`shinjers_study_desk/`](shinjers_study_desk). Its
[README](shinjers_study_desk/README.md) explains how the code is laid out, how to add a tab,
and how to run the tests.

```
python build.py                 # dist/shinjers_study_desk.ankiaddon
```

The screenshots are drawn from the add-on's real page with made-up data:

```
python tools/sample_data.py     # needs the `anki` package; writes tools/out/sample.json
python tools/screenshots.py     # needs Playwright + Chromium; writes docs/screenshots/
```

To try local changes, link or copy `shinjers_study_desk/` into Anki's add-ons folder
(**Tools › Add-ons › View Files**) and restart Anki.

## License

[MIT](LICENSE) © 2026 Shinjer Li
