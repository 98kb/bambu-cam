---
decision: VD4
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: inside
---

# Menu and settings: sign-off

Signed off by the owner on 2026-12-25.

Chosen: **In the window**, the wildcard. The camera window has no menu. A right-click makes the picture small, and the settings take its place. **Short menu, one settings window** was recommended. The owner chose this one and gave no reason.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/`, now with these settings (`settings.js`, `settings.css`, and the markup in `look.js`). `index.html` in this directory still shows all of round 1. Open it over HTTP, from the directory above.

## Accepted surfaces

The owner got this list with the choice, and answered "accept all".

| Surface | What the owner accepted |
|---|---|
| Right-click and tray menus | A right-click opens the settings. The tray menu has Show or Hide, **Settings…**, **Printer settings…** and **Quit Bambu Cam**. **Not a failure**, **Try again now** and updates show at the top while they are needed. |
| Window size and look | Small (320), Medium (480), Large (960) and **Keep on top of other windows**, on the **Window** page |
| Timelapse and steady bed | One page. A line says what each choice does. Steady bed shows only for A1 printers. After a change during a print, it says that the open video keeps its mode. |
| Print alerts | A check box on the **Alerts** page, above the watcher |
| Print watcher setup, download and test | On the same small page: two sources side by side, the download with its progress, the test, and each error in red. It says "experimental", and that it can miss failures and give false alarms. |
| Consent to send pictures to the internet | A question with the address, how often, and a sample picture. No button is orange, and **Do not send** has the focus. |
| Start at login | A check box on the **Bambu Cam** page, with the update check |

## Changed small choices

- **Reset position** goes. The camera window must then always open on the screen.
- **Reconnect** is now **Try again now**, and shows only when there is no connection. The app also tries again by itself.
- **Size** and **Keep on top** leave the tray menu. They are in the settings.
- All settings leave the tray menu. **Settings…** opens them, also while the camera window is hidden.

## Reversed rules

- VD1: "Dialogs follow the light or dark desktop." All settings are now always dark, because they are in the camera window. The remaining dialogs, such as the update windows, still follow the desktop.
- VD2: "**Not a failure** stays in the window and the menus", and print watcher plan, R20. The camera window has no menu now. The button is in the window, the settings and the tray menu.
- VD2: the sizes are in the menu. They are now in the settings.
- Timelapse plan, R5 and R15; steady bed plan, R1; print alerts plan, R1; print watcher plan, R2 and R26; update plan, R3 and R4: the menu items for these settings. They are now in the settings, with the same choices and defaults.
- Update plan, R9: **Update to X…** in the right-click menu. It is now in the settings and at the top of the tray menu.

The reason for all of them is the choice of this direction.

## Rejected

The owner gave no separate reason against the others. The notes say only what each one lacked against the choice.

- **Short menu, one settings window**: a separate window, while the printer settings stay in the camera window.
- **Everything in the menu**: a long menu, with no room to explain a setting.

## Tested

In Chrome: 30 states with no overlap and no cut text, on a light and a dark desktop. The full flow with mouse and keyboard: each page, a stopped and a repeated download, an own model with no address and with an address that is not safe, the consent refused and given, **Remove**, **Not a failure**, a second try, hide, the tray menu, the printer settings, quit and start again. The settings open with a right-click, the Menu key and Shift+F10, and stay on the screen from two corners at 240, 320 and 960 px. With less motion on, nothing moves.

Contrast was calculated from the colours in the browser: text is at least 5.1:1, and control edges are at least 3:1. In a choice row that is not available, the chosen one has a `soft` line and no filling.

Not tested: Qt, Windows, a screen reader, the three failures of an own-model test (one was seen as a state), and the real tray menu. The one in the prototype is a stand-in, because the desktop draws it.

For the rebuild:

- A window that was on a screen that is now gone must open on a screen that is there.
- A desktop without a tray has nothing to hide to. Today, hiding quits the app there. The prototype does not show that case.
- A change of Steady bed during a print also starts with the next print. The prototype says this only for the timelapse.
- While a video is open, **Off** ends it. The prototype does not say this.
- The settings of a copy that runs from source have no update check, because it has no version.
- The update windows and the answer of a check for updates belong to VD5. Here, the answer shows below the check box.

## Proposed changes outside this directory

All were accepted by the owner in the same answer.

- [accepted] DESIGN.md, Colors: all settings are in the camera window, so they are always dark. The remaining dialogs follow the desktop.
- [accepted] DESIGN.md, Layout: the settings in the place of the camera window, and no right-click menu.
- [accepted] DESIGN.md, Components: the check box, the choice row, the page list, the outlined button and the tray menu.
- [accepted] DESIGN.md, Words: "Try again now", not "Reconnect".
