# Switcheroo

Makes a KDE Plasma 6 desktop look like Windows 11, Windows 10, Windows XP, macOS, iPad, Pixel Tablet,
Ubuntu or Pop!_OS, in light or dark, with your own accent color, shade and tint.

    ./switcheroo.sh            open the app
    ./switcheroo.sh install    add it to the app menu
    ./switcheroo.sh undo       undo the last change
    ./switcheroo.sh restore    go back to the desktop from before Switcheroo
    ./switcheroo.sh apply macos --dark --accent "#3a7bd5" --shade -20 --tint 30 --dock 70

Needs `python3-pyqt6`.

## How it works

One palette (`looks.py`) is turned into theme files (`generate.py`) for KDE and Qt apps, GTK apps, GNOME apps,
window borders and the taskbar. `engine.py` saves a snapshot before every change, then applies them.
`panel.js` arranges the taskbar: your own panel keeps the tray, clock and other widgets, and the launcher and pinned
apps move to a separate dock for the macOS, iPad, Pixel, Ubuntu and Pop!_OS looks. `drawer/` is the app drawer,
a Plasma widget with one layout per look; it takes the place of your launcher unless "App drawer" is unticked. `watch.py` runs only while Desktop 2 has its own look. Snapshots are in `~/.local/share/switcheroo/snapshots`;
the first one is never deleted.

## Limits

- KDE has one color scheme for all apps, so windows on both desktops change together when you switch.
- The taskbar's position always follows Desktop 1.
- Some open apps, mostly GNOME ones, need reopening to change.
- Apps with their own themes (terminal color profiles, some Electron apps) at most follow light or dark.
- It uses fonts and icon themes that are already installed, and falls back to the closest one.
- No system logos or original wallpapers are included. The wallpapers are drawn by the app.

## Tests

    python3 -m unittest discover tests
