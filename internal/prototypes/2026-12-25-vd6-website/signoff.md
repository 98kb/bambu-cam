---
decision: VD6
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: bench
---

# Website: sign-off

Signed off by the owner on 2026-12-26.

Chosen: **Workbench**, the recommended direction of round 2. The page is a cutting mat with taped papers. One strand of filament runs from the spool to a nozzle, and the nozzle prints the footer as you scroll. The real camera window floats on top.

The owner liked the floating window of "On top of your work" in round 1, but said that the site "looks too bland and corporatey". Round 2 kept the window and changed the page below it. The owner then kept the new title, liked the contrast of today's footer, and suggested a 3D printed one.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/website.html` (`website.js`, `site.js`, `float.js`, `share.js` and their styles). `index.html` in this directory still shows both rounds. Open them over HTTP, from the directory above.

## Accepted surfaces

The owner answered "accept all" to the question for a verdict on each surface.

| Surface | What the owner accepted |
|---|---|
| Header | The new app icon, **Install** and **Star** |
| First screen | "Stop walking to the printer.", the two download buttons, a plan of the boat, the spool, and the camera window on top |
| Tour | Six taped papers: details, light, size, timelapse, alerts and network |
| Install section | Four papers with the same steps, commands and links as today |
| Footer | An orange printed block with "Put your next print in view." and the two buttons. It stands on a dark plate with the legal text, the links and the picture credit. The scroll uncovers it from the plate up. |
| Live demo | The camera window of the shared prototype, not a copy. It follows the tour until the visitor moves it. The page goes dark with the chamber light. |
| Textures | A mat grid, papers, tape, and layer lines in the footer |
| Share image | The title, the camera window, and the nozzle that prints the lower edge |
| README images | The share image, and an orange and a dark download button |
| Phone and laptop widths | From 320 to 1920 px. On a phone, the window stays at the top during the tour. |

## Changed small choices

- The simulated print of an orange vase goes. A real recorded print, with its credit, replaces it.
- The page is no longer orange with the light on. It is a dark mat, and it gets darker with the light off. The footer stays orange, so it always has the contrast.
- The diagonal texture `top.webp` goes. `layers.webp` stays, in the footer.
- The fonts Bricolage Grotesque and Instrument Sans go. B612 and B612 Mono replace them.
- The main button is for the system of the visitor: Linux on Linux, and Windows on all others. Today both buttons look the same.
- The second drawing of a star in the **Star** link goes, and so does the small lift of a button under the pointer.
- The tour has a new part about alerts and the print watcher. The app has both today, but the website does not name them.
- New titles: "Still printing? Point at it.", "Lights off, from your chair", "As big or as small as you like" and "Every print becomes a film".
- "Menu" becomes "settings". The update check is under **Bambu Cam**.
- In the demo, the mouse wheel scrolls the page and does not change the size. The text says that it does in the app.
- The name of the manufacturer is blurred in the pictures that the website uses, because the site must not look official.

## Changed after the sign-off

On 2026-12-26 the owner asked for no slop in the words of the website. The titles that were slogans now say what the app does. This replaces the four new titles above, "It tells you when a print needs you", "It stays on your own network" and "Put your next print in view." The page title "Stop walking to the printer." stays.

## Reversed rules

- VD1: orange is only for "now" or the main action, and a page has one main button. On the website, orange is also the filament and the printed footer, and the download buttons are there twice. The reason is the choice of this direction and the contrast that the owner wants in the footer.
- VD1: nothing inside a window has a shadow. The papers on the website have one, because they lie on a mat.

No earlier decision was found wrong, so no decision was opened again (R17).

## Rejected

The notes say what each one lacked against the choice. Only the first reason is from the owner.

- **On top of your work** (round 1): "too bland and corporatey". Its floating window is in the choice.
- **One print** (round 1): the full-size picture, where the scroll drives the print.
- **Layers** (round 1, wildcard): the app icon as the page, with one layer open at a time.
- **Your desktop** (round 2): each part of the tour is a window on an orange desktop.
- **Printed** (round 2): an orange printed page, as today, with very large words. The printed idea is in the footer of the choice.

## Tested

In Chrome: the tour, all demo controls, drag, keyboard order with visible focus and names, **Install on Linux**, all links, hide and show, phone sizes, and less motion. The camera window covers no text in the tour, the install section or the footer at six laptop widths. The keyboard focus never lands on a covered part of the footer. The pages of VD1 to VD5 still load.

Contrast was calculated at eight sizes, with the light on and off: text is at least 5.6:1, and control edges at least 3.4:1. The large printed letters in the footer are at least 3:1, measured from the lightest line in a letter to the darkest line around it.

The automatic detector gives four warnings, which the owner accepted. Three say that footer text is covered; that is true only until the visitor scrolls there. One is about the layer lines in the printed letters.

**Copy** was not confirmed on this page in the test browser. It showed "Press Ctrl+C" there, which is the correct answer when the browser refuses. The same code copied the commands in round 1.

Not tested: other browsers, a real phone, Windows and a screen reader.

## For the rebuild

- Do not publish `docs/` before the release that has the new app (R25).
- The prototype has no page description, share tags, canonical link or theme colour. Keep those of today. Change the theme colour, and the words that repeat the old title.
- `docs/icon.svg`, `docs/og.jpg` and both README buttons must change together. `website.html?share` and `website.html?button` show only the pictures.
- File sizes are in `docs/index.html` and `.github/readme/windows.png`, as `RELEASING.md` says. They are also in the new Windows button.
- The README uses a camera picture too, so it needs the CC BY 4.0 credit. Its text still says "widget", "red dot" and the old menu paths.
- The website must have its own copies of the fonts, with their licence, and of the picture and the video (1.7 MB). The prototype loads the video completely at the start.
- The page needs a version of the demo that does not load the settings and the setup of the whole prototype.
- Without JavaScript, the demo and the filament are missing. The text, links and buttons must still be there, as today.
- If the footer is taller than 85% of the screen, it scrolls as usual.

## Proposed changes outside this directory

The owner got this list with the surfaces, and accepted all of it on 2026-12-26.

- [accepted] DESIGN.md, Typography and Components: larger text sizes on the website, and 56 px download buttons with a second line.
- [accepted] DESIGN.md, Components: the workbench, with a dark mat, papers, tape and a filament spool.
- [accepted] DESIGN.md, Colors: orange also for the filament and the printed footer, with a dark main button on the orange.
- [accepted] DESIGN.md, Colors: the download buttons are on the website twice, at the top and in the footer.
