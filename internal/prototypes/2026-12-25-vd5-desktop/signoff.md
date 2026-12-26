---
decision: VD5
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: layer
---

# Around the desktop: sign-off

Signed off by the owner on 2026-12-25.

Chosen: **In the layers**, the recommended direction. The camera is the print: pale layers are done, and the orange one prints now. The owner gave no reason.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/`, now with these surfaces (`around.js`, `icons.js`, `words.js`, `around.css`, and the update page in `look.js`). `index.html` in this directory still shows all of round 1. Open it over HTTP, from the directory above.

## Accepted surfaces

The owner answered "In the layers, accept all" to the question for a verdict on each surface.

| Surface | What the owner accepted |
|---|---|
| App icon drawing | Pale layers and lens, and a short orange layer on top, on a dark tile with smaller corners. A second drawing with fewer layers for 16 to 48 px. |
| Tray icon and tooltip | No dot. All filled: **Live**. Orange top layer: **Timelapse is running**. All outlines: **No connection**. Only the lens in outline: **Hidden, camera not in use**. Drawn on whole pixels for each size. |
| Print notifications | The state is the title, and the print name is the text: "Failed at 58%", "Benchy". With a square cut of the camera picture. |
| Print watcher notifications | "Possible spaghetti at 58%". When checks do not work, the title is always "The print is not watched", and the text says why. |
| Timelapse notifications | "Timelapse not saved", "not steady" and "incomplete", with the print name and the reason |
| Update notifications | A new version, the download, the failure, and a new one: "Bambu Cam 1.12.0 waits for your print" |
| Update questions and the Linux update window | One page in the settings, under **Bambu Cam**. No separate window is left. On Linux, the page has the command and **Copy**. |
| Installer | The icon on each page, a tall picture of the layers on the last page, and words about the access code. The first page says that Bambu Cam is unofficial. The Linux package has a new description. |
| Application menu entry | "Bambu Cam", "3D Printer Camera", "Live camera window for Bambu Lab printers" |

## Changed small choices

- **Update to X…** in the tray menu opens the update page. Today it starts the download immediately when there is no print.
- When a print starts during the download, the app no longer asks. It takes the default answer of today, waits for the print, and says so in a notification. **Update now** is on the page.
- The question after a click on the update notification goes. The page with **Update** and **Later** replaces it.
- The answers of **Check now** are in the settings, not in message windows. "Could not check for updates" is there too.
- The Windows and Linux stock pictures for information and warning go. The app icon replaces them.
- A click on a notification about a new version goes to the settings, also on Linux.

## Reversed rules

- VD1 and VD4: "The remaining dialogs, such as the update windows, follow the desktop." No separate window is left, so all that Bambu Cam draws is dark.
- Timelapse plan, R19: the red dot, the amber dot and *Capturing timelapse*. Red is only for a failure now. The orange layer and "Timelapse is running" replace them.
- Update plan, R4, R11, R17 and R19, and KTD11: message windows with these questions. The page has the same answers.
- Update plan, KD6: a menu click does not ask first. It opens the page now.
- Print alerts plan, KTD5: the title of a print alert is the print name, and the body is the event. The state is the title now, and the print name is the text, so a long print name cannot hide the state.

The reason for all of them is the choice of this direction and the colour rules of VD1.

## Rejected

The owner gave no separate reason against the others. The notes say only what each one lacked against the choice.

- **Beside**: a square beside the camera for the state, the print name first, and separate update windows. A long print name can hide the state.
- **Print head** (wildcard): the print head in the icon and in the tray, full sentences, and update questions on the picture. In the smallest window, the Linux command does not fit.

## Tested

In Chrome: the full update flow on Windows and Linux, in all three directions: no print, a print with a timelapse, a print that starts during the download, waiting, cancelling, a failed download, taking a quit back, the installer and the new version. All notifications, the tray in each state, and the three answers of **Check now**. The pages of VD1 to VD4 still load.

Contrast was calculated: text on the surfaces of this decision is at least 5.8:1. The tray icon is 14:1 on a dark bar and 15:1 on a light one. Orange is 6.3:1 on a dark bar, but only 2.3:1 on a light one, so there it has a dark edge, as the live light has. Orange on that edge is 7.4:1. AE5 does not apply: VD1 stays closed.

Not tested: Qt, Windows, a real tray and real notifications on any desktop, the real installer, and a screen reader. The bars, notifications and installer frame in the prototype are stand-ins.

For the rebuild:

- On Linux, the app always takes the bar for a dark one. On a light panel, the pale icon cannot be read today.
- Without a tray, notifications go through `notify-send`, and a click does nothing. "Click to…" is wrong there.
- The app must open the update page when the user clicks the notification, also while the window is hidden.
- The reason of a failed check or a failed download is not shown, as today.
- After an apt update, a second start of the app changes to the new version. The Linux page depends on this.
- The website icon (`docs/icon.svg`) must change with the app icon. VD6 covers the website.
- The page "loading" has no way to stop the download, as today.

## Proposed changes outside this directory

The owner got this list after the choice, and accepted all of it on 2026-12-25.

- [accepted] DESIGN.md, Colors: Bambu Cam has no separate dialogs, so the light sheet colours have no use in the app. The website can still use them.
- [accepted] DESIGN.md, Components: the app icon, and the tray icon with its four states and the dark edge around orange on a light bar.
- [accepted] DESIGN.md, Components: notifications start with the state, then the print name, with a square cut of the picture.
- [accepted] DESIGN.md, Layout: the update page in the settings, and no other window.
- [accepted] DESIGN.md, Words: "Timelapse is running", not "Capturing timelapse"; "Hidden, camera not in use", not "Paused"; "The print is not watched".
