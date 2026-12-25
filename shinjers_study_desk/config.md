Everything here can be changed in the Shinjer's Study Desk window (Tools > Shinjer's Study Desk…), on the
**Settings**, **Keyboard** and **Look below** tabs. You don't need to edit this by hand. (The Config button
opens the Settings tab.)

- `appearance.mode`: `light` (default), `dark` or `auto` (follow Anki's night mode).
- `appearance.theme`: `slate` (default), `frost`, `navy`, `indigo`, `sage`, `teal`, `sand`,
  `rose`, `plum`, `graphite` or `paper`. Each tints the background as well as the buttons.
- `appearance.zoom`: how much larger the window's contents are, from `0.8` to `1.5` (default `1`).
- `window.on_top`: keep the Shinjer's Study Desk window above other windows.
- `toolbar_link`: show "Shinjer's Study Desk" in Anki's top bar.
- `keyboard`: your shortcuts.
  - `review`, `overview`, `global`: each maps an action to a key (`"j"`), a list of keys
    (`["j", "Left"]`) or `""` for no key. List only what you changed; anything left out
    keeps Anki's key. Other menu items can be used as `"menu:<name>"`, e.g.
    `"menu:actionEmptyCards"`.
  - `editor`: the Making cards keys in the Add, Edit and Browse windows, same format:
    `cloze_new`, `cloze_same`, `cloze_remove`, `cloze_remove_all`, `one_by_one`,
    `duplicate`, `look_below`, `browse_unsuspended`. Anki's own Ctrl+Shift+C and Ctrl+Alt+Shift+C only
    work while one of these actions has them.
  - `on_conflict`: what happens to the action that already had a key: `swap` (it takes
    the key you freed), `spare` (it takes the first free key from `spare_keys`) or
    `delete` (it loses its key).
  - `smart_undo`: `true` makes the review screen's undo flip back to the question when
    the answer is showing, and never undo past the start of the session. `false` gives
    Anki's normal undo.
  - `spare_keys`: keys handed out by `spare`, in order.
- `look_below`: the Look below signal.
  - `enabled`: show the signal on the answer of flagged notes.
  - `space`: Space (and Enter) on a flagged answer scrolls down first, and rates once
    you're at the bottom.
  - `offset`: after a Space jump, how many pixels of what you just read stay on screen
    above the next line (0 to 400, default 8).
  - `style`: `tab`, `bar`, `barlabel` (bar + label), `glow` or `badge`.
  - `color`: the signal's color, as `#rrggbb`.
  - `label`: the text on the tab and bar + label styles (30 characters at most).
  - `tag`: the tag that flags a note (default `look-below`). Change it on the Look below
    tab, which also moves notes already flagged to the new tag.
- `migrated`, `migrated_study_desk`: set after your settings have been copied from the old
  add-ons (or from Study Desk, this add-on's old name) once. Leave them alone.

Study Day and Trouble Spots settings (decks, status bar, and so on) are stored in your
collection, not here, so they follow your profile.
