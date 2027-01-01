# What's new

## 1.6.2 (December 2026)

- **Ahead row in the status bar**: the Ahead deck now gets its own row under Today and
  Tomorrow, set out the same way: cards left, a bar, New · Reviews · Done, and time left.
- **Tomorrow goes down as you study ahead**: cards from tomorrow still count in Tomorrow until
  you study them. Before, they all dropped out the moment the Ahead deck was made.
- **Today's Done no longer counts Ahead cards**: they show in the Ahead row instead.
- **Fixed: "due in the Ahead deck" warning** showed up while studying extra new cards ahead.
  It now only appears for cards really left in the deck overnight.
- **Fixed: frozen reviews disappeared** after using Anki on another computer, phone or
  profile. A sync could bring back an older copy of the freeze, so the same cards were
  pushed back twice and nothing was due. Each card now remembers the last day it was
  pushed, so it's never pushed twice for the same day.
- **Next section near the end of a card**: it no longer adds blank space under the card to
  bring the last section to the top. The last sections go as high as the page allows, then
  Next goes to the very end of the card (the pill says **End**), then back to the top.

## 1.6.1 (December 2026)

- **Fixed: Space rated the card** instead of going to the next section, when Anki's Show
  answer (or another add-on) also had Space. Next section now gets its keys first on the
  answer side of the cards it covers, whatever else uses them. Everywhere else the key does
  what it did before, so Space still shows the answer.
- **Arrow keys**: **→** is Next section too, and the new **Previous section** (**←**) goes
  back up. On the question side and on other cards the arrows reach the card as before.
- **Next section reveals first**: on AnKing one-by-one clozes and Image Occlusion cards,
  Next reveals the next cloze or mask, then moves on to the sections below. At the top,
  Previous hides the last mask again.
- **More than one key per action**: the Keyboard tab has an **Add** button on every row, and
  the Look below tab has **Add key…**.
- Study Desk shortcuts now win when another add-on puts its own shortcut on the same key.

## 1.6.0 (December 2026)

- **Next section** (Look below tab): after you flip a card, each **Space** brings the next
  filled section (Extra, First Aid, Sketchy…) to the top of the screen, opening closed AnKing
  tabs on the way. After the last one it goes back to the top. It never rates, and Enter is no
  longer touched. Pick its own decks, every card or flagged notes only, which tabs to open, the
  jump offset (in lines), and a short arrival mark beside the words (Draw by default, blue or
  any color). A small "First Aid · 2/4" label shows in the bottom left.
- **Change the Next section key** on the Look below tab or the Keyboard tab. On the question
  side the key still shows the answer.
- The **Look below** tab now sits above **Keyboard** in the rail.
- **Status bar**: the **Hide** button is now **Settings**. It opens the Study Desk right at
  the status bar's settings, where you can turn it off or drop the Tomorrow row. The small
  pill version is gone. After this update the bar is back on for everyone, including anyone
  who had hidden it or turned it off.
- In **Settings**, the status bar section now comes right after **Window**.
- **Tomorrow's new cards**: the status bar now counts them the way Anki will, and decks you
  haven't studied a single card in yet add nothing until you start them. "This deck" limits,
  buried cards coming back, and the review limit cutting into new cards all count too.
- **Frozen deck bar**: when Study Day is set to one deck and that deck is frozen, the status
  bar shrinks to a single line: the deck name, a blue "Frozen · Day 3" tag, and Unfreeze.
  With more than one deck picked, the bar works as before.
- **What's new**: the first time Anki opens after an update, a small window lists what
  changed. Turn it off with "Don't show again" or in Settings › Window. The **What's new**
  button on the About tab opens it any time.
- **Fixed**: opening a profile that syncs a frozen deck from another computer could show
  "target undo op not found" and freeze Anki. The add-on now waits for the sync to finish
  before it moves any frozen cards.

## 1.5.0 (December 2026)

A redesign. Same tabs, same features, new look.

- **Layout**: tabs moved to a rail on the left. The top bar shows the tab's name, which
  decks it covers (click to change) and the date. Fewer borders, quieter scrollbars, and the
  Inter font, which ships with the add-on.
- **Themes** now tint the background, not just the buttons. Slate is the new default; if you
  already picked a theme, it stays.
- **Any screen size**: the window scales with its width, so it looks the same on a laptop
  and a big monitor. Zoom with the − 100% + buttons, Ctrl +/−/0, or Ctrl + scroll.
- **Study Day**: cards left today in big numbers, a New / Reviews / Done bar, and a side
  panel you can resize by dragging.
- **Trouble Spots**: four summary tiles up top, one line per card, high miss rates in red or
  amber, and a draggable divider. Refresh and Export are in the top bar now.
- **Decks screen bar**: a Today row and a Tomorrow row on the same scale, with Open and Hide
  on the right. It has its own Settings section (Full, Compact or Off, and the Tomorrow row
  on or off). "Study tomorrow's cards now" lives on the Study Day tab only.

## 1.4.0 (December 2026)

- **Look below** tab: press **Alt+F** (review screen, or Add/Edit/Browse) to flag a note with
  the `look-below` tag; press again to unflag. On a flagged answer, a signal (tab, bar, bar +
  label, glow or badge, any color, your own label) shows while there's more below, and Space
  scrolls down to it before rating. Browse › Notes › Look below on/off flags several notes.
  Separate from Anki's Mark.
- **Shuffle occlusion order**: a review key for Image Occlusion (Reveal in Order) cards that
  flips their Shuffle switch. It starts on `v` when Reveal all clozes isn't using `v`
  (Keyboard tab › AnKing & copy).
- Duplicate note (`Ctrl+Shift+G`): once the copy is added, an open Browse window searches
  again and selects the copy.

## 1.2.0 (December 2026)

- **Freeze per deck**: Freeze now freezes the decks picked in the Decks setting, and other
  decks carry on as normal. Pick another deck and press Freeze to add it; unfreeze decks one
  at a time or all at once. Frozen decks show blue with a ❄ on the Decks screen.
- **Making cards keys** for the Add, Edit and Browse windows (Keyboard tab › Making cards):
  new cloze, same cloze number, remove the cloze at the cursor or every cloze in the field
  (Ctrl+Z undoes these), turn AnKing's One by one on or off, duplicate a note, and show the
  deck's cards that aren't suspended.
- **Forecast**: a dashed line for the average cards a day from tomorrow on, written out under
  the chart. Hovering a bar shows how many of its cards can be studied ahead.
- The History list can be cleared (Clear). Your cards don't change.
- Fixed the status bar on the Decks screen saying "frozen" after you switched the Decks
  setting to a deck that isn't frozen. It now shows that deck's numbers.
- Fixed the forecast's "Can be studied ahead" shading: today's cards and days more than 7
  out aren't marked any more, and learning cards that Study ahead would pull are.

## 1.1.0 (October 2026)

- **Review keys for AnKing cards**: `c` reveals the next cloze and `v` reveals them all (the
  green Reveal Next / Toggle All buttons). Anki's "Replay own voice" moves from `v` to a spare
  key. "Open next hint" and "Open all hints" (First Aid, Bootcamp…) are there to bind too.
- **Copy image**: right-click any image on the review screen, or press `p` to copy the image
  under the mouse. With the mouse elsewhere, each press copies the card's next image, even
  from a First Aid or Bootcamp section that's still closed.
- **Copy card text**: `g` copies the card's text with the clozes filled in, without Extra or
  the hints, ready to paste into a search.
- All of these are on the Keyboard tab under Review › AnKing & copy, and can be changed there.
- Copied images are pasted at the size they're shown on the card (at most 1200 px), not
  at full resolution.
- Fixed `c` (Reveal next) also showing the tags on AnKing cards.
- The Keyboard tab no longer lists Anki's Korean-layout duplicate keys (ㄷ, ㅕ…). They now
  follow the key they share, so your changes also work with a Korean keyboard.
- Keyboard: giving a key to one action no longer wipes the other keys of the action that had
  it (e.g. binding Return no longer unbinds Space from Show answer), and Swap no longer
  leaves that action with no key when there was nothing to swap.
- Study Day: learning cards in a Study Ahead or other filtered deck are counted on the day
  they're really due, which also fixes a false "Ahead cards are due today" right after
  building the deck. Day labels follow Anki's day cutoff (4am) instead of midnight.
- Trouble Spots: CSV exports open correctly in Excel ("›" no longer shows as "â€º"), the tab
  no longer sticks on "Reading your reviews…" after an error, and the selected topic stays
  selected after a refresh.
- Fixed the window sometimes opening blank until you scrolled.

## 1.0.0 (October 2026)

First public release.

- **Study Day**: today's reviews and new cards next to your usual range, flagged H or L.
  Study ahead, Freeze, a forecast, your pace, and a history you can undo.
- **Trouble Spots**: the topics you miss most, grouped by First Aid, Pathoma, Boards & Beyond,
  Sketchy, organ system, subdeck or any tag. Drill down to the cards, open them in the
  Browser, or export a study sheet or CSV.
- **Keyboard**: change any shortcut on the review screen, the deck overview or anywhere in
  Anki, with conflict handling and smart undo.
- **Settings**: light, dark or Auto, eleven color themes, and each tab's options.
- **About**: a quick start and links for help.
- A status bar on the Decks screen and a link in Anki's top bar.
- Replaces Study Day Control, Trouble Spots and Keybind Remapper; their settings are copied
  over once.
