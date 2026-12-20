# How Switcheroo should behave

The details behind the README, for whoever changes the code. Update it when behavior changes.

## Changes and undo

- Every change saves a snapshot of the desktop first, in `~/.local/share/switcheroo/snapshots`.
- The first snapshot is the original desktop and is never deleted. Of the others, the newest 20 are kept.
- Only one change runs at a time, across the window, the commands and the background watcher.
- Undo puts back the newest snapshot and removes it.

## History

- The page lists every snapshot, newest first. Each one is named after the looks that were applied, with the time it
  was *replaced*, because that is when its snapshot was made.
- "Your own desktop" means the colors were not Switcheroo's at that moment. The original is always last.
- Picking one only previews it. The adjustments are turned off, and the main button becomes "Go back to this desktop".
  Leaving the page, or changing desktop tab, lets go of it.
- Going back saves the current desktop first, so it can be undone. The one picked is never tidied away while this runs.
- Damaged snapshots are left out of the list.

## Own wallpaper picture

- A picture belongs to a desktop's look, like its accent color. Picking another system keeps it.
- It is copied to `~/.local/share/switcheroo/pictures` under a name made from its contents.
- A copy is deleted at the next apply once no desktop, saved look or snapshot uses it and it is over a day old.
- If the copy is gone, the look's own wallpaper is used.
- Files to share never contain it, and one found in an opened file is ignored.
- Looks without a picture keep the same theme names as in 1.4.4, so updating does not reapply anything.

## Tray icon

- It is on while `autostart/switcheroo-tray.desktop` exists. The file is not in the snapshots, so undo and restore
  leave the icon as it is. Deleting the file closes the icon.
- It is its own program and works while the window is closed. Only one runs at a time.
- The whole menu is off while a change runs. Light, Dark and Auto are off if the desktop is not Switcheroo's.
- A window that is open takes over changes made elsewhere when it becomes active, unless something was picked in it and
  not applied yet.

## Taskbar or dock

- Position, icon placement, hiding and thickness are shared by all looks and are not part of a saved look, except the
  thickness. "As in the look" is the default, so nothing moves until the user asks.
- Looks with a thin top bar ignore Top. The choice is kept for the looks that can use it.
- Hiding applies to the taskbar or dock, never to the thin top bar. Turning it off shows only a panel that Switcheroo hid.
- A taskbar on the left or right is at least 48 pixels wide, so the clock fits.
- The start menu opens next to the taskbar, on whichever side it is, in the preview and for real.

## Looks for each desktop

- Desktop 1 always has a look. Desktops 2 to 10 have their own or follow Desktop 1, and only Desktop 1 decides the
  taskbar, dock and app drawer.
- There is a tab for each desktop Plasma has, and at least two. With four or more, the tabs show only numbers.
- Desktops that do not exist yet are made when the look is applied. Switcheroo never removes a desktop.
- Settings saved by older versions, which knew two desktops, work as they are.

## The window

- It wears the selected look: colors, font, corners, and how the picked tab is marked. Windows 11 and 10 use a line,
  Windows XP a paper tab with an orange edge, macOS and iPad a raised piece in a groove, Pixel a tinted pill, Ubuntu a
  grey fill, and Pop!_OS a fill with accent-colored words. See `tabs.py`.
- Only the main button, Apply look or Go back to this desktop, is filled with the accent color.
- The settings have three pages: Color, Taskbar and Also change. Light, Dark and Auto stay above them.
- At the normal window size no page scrolls, except Color when Auto has set times and a picture is in use.
- Text on a picked tab has a contrast of about 4.5 or more in every look, mode and accent color.
- The keyboard focus ring appears only once a key is used.
