# Switcheroo

Makes a KDE Plasma 6 desktop look like Windows 11, Windows 10, Windows XP, macOS, iPad, Pixel Tablet,
Ubuntu or Pop!_OS, in light or dark, with your own accent color, shade and tint.

## Install

You need KDE Plasma 6 on a Debian or Ubuntu based system, such as Kubuntu.

1. Download `switcheroo_1.4.0_all.deb`.
2. Double-click it and choose Install. If nothing opens, run `sudo apt install ./switcheroo_1.4.0_all.deb` in the
   folder you downloaded it to.
3. Open Switcheroo from the app menu, pick a look and press Apply look. Show app drawer lets you see its app drawer first.

To update, install the newer file the same way.

To remove it, first open Switcheroo and choose More, then "Restore my original desktop". Removing the app does not
change your desktop back by itself. Then uninstall it from your software app, or run `sudo apt remove switcheroo`.

## Automatic dark mode

Choose Auto next to Light and Dark, then press Apply look. Your look turns dark at sunset and light at sunrise, or at
times you set. Sunset is worked out on your computer from its time zone, so it can be some minutes off if you live far
from the zone's main city. Nothing is looked up online.

Each desktop can be Light, Dark or Auto, and the times are shared. If you pick other colors in KDE's System Settings,
Switcheroo leaves them alone until you apply a look or move to a desktop with a different look.

## Pointer, sounds and lock screen

Each look also has its own mouse pointer, system sounds and lock screen picture. All three are drawn or made by
Switcheroo, so they are in the style of each system, not copies. Untick any of them under Also change to keep yours.

- If you have turned system sounds off in KDE, they stay off.
- Only the lock screen's picture changes. Its layout, password and timeout are never touched.
- The login screen, which you see before logging in, is not changed.

## Window behavior

| Look | How windows behave |
|---|---|
| Windows 11 | Drag a window to the top of the screen for snap layouts: drop it on a box to place it there. Edges and corners snap too |
| Windows 10 | Edges and corners snap |
| Windows XP | No snapping |
| macOS | Top-left corner shows all windows. Windows shrink into the dock, and Alt+Tab switches between apps |
| iPad | Apps open full size. Swipe up from the bottom on a touchscreen to see all windows |
| Pixel Tablet | The same, with window pictures in Alt+Tab |
| Ubuntu | Top-left corner shows all windows. Edges snap, and Alt+Tab switches between apps |
| Pop!_OS | Windows tile side by side. Drag one onto another to swap them, drag between them to resize, and press Meta+Y to turn tiling on or off |

Untick Window behavior under Also change to keep your own.

## Saved looks

Set up a look you like and choose Save this look. It is kept under Saved looks with its system, mode, colors and dock
thickness. Pick it there any time and press Apply look.

To share one, pick it, then choose Edit and "Save as a file to share". The other person opens that file by
double-clicking it, or with Open a look file. The file holds only the look's name and settings. Fonts and icons are not
included, so it can look a little different on a computer that does not have the same ones.

## Commands

    switcheroo            open the app
    switcheroo undo       undo the last change
    switcheroo restore    go back to the desktop from before Switcheroo
    switcheroo apply win11 --auto
    switcheroo apply win11 --auto --dark-from 19:30 --dark-until 7:00
    switcheroo saved      list your saved looks
    switcheroo use "Night work"
    switcheroo apply macos --dark --accent "#3a7bd5" --shade -20 --tint 30 --dock 70

To run it from this folder without installing, use `./switcheroo.sh` in place of `switcheroo`. That needs
`python3-pyqt6`, and `./switcheroo.sh install` adds it to the app menu.

## How it works

One palette (`looks.py`) is turned into theme files (`generate.py`) for KDE and Qt apps, GTK apps, GNOME apps,
window borders and the taskbar. `engine.py` saves a snapshot before every change, then applies them.
`panel.js` arranges the taskbar: your own panel keeps the tray, clock and other widgets, and the launcher and pinned
apps move to a separate dock for the macOS, iPad, Pixel, Ubuntu and Pop!_OS looks. `drawer/` is the app drawer,
a Plasma widget with one layout per look; it takes the place of your launcher unless "App drawer" is unticked. `watch.py` runs only while Desktop 2 has its own look
or a look is on Auto, and `daylight.py` decides when it is dark. `windows.py` lists how windows
behave, and `kwin/` has the snap layouts and tiling. `pointers.py` draws the mouse pointers and `chimes.py` makes the sounds.
Snapshots are in `~/.local/share/switcheroo/snapshots`;
the first one is never deleted.

## Limits

- KDE has one color scheme for all apps, so windows on both desktops change together when you switch.
- The taskbar's position always follows Desktop 1.
- Some open apps, mostly GNOME ones, need reopening to change.
- Apps with their own themes (terminal color profiles, some Electron apps) at most follow light or dark.
- It uses fonts and icon themes that are already installed, and falls back to the closest one.
  The package brings matching ones for Pixel, Ubuntu and Pop!_OS. There are no packaged Windows or Apple icons, so those
  looks use KDE's icons unless you add a set such as Fluent or WhiteSur yourself.
- No system logos, original wallpapers, pointers or sounds are included. The app makes its own.

## Tests

    python3 -m unittest discover tests

## Build the package

    packaging/build-deb.sh

This writes `dist/switcheroo_<version>_all.deb`. The version number is in `switcheroo/__init__.py`.
