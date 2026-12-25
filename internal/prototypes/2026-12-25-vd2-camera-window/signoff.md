---
decision: VD2
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: four-corners
---

# The camera window: sign-off

Signed off by the owner on 2026-12-25.

Chosen: **Four corners**, with a clean picture and the edge line. Each fact has its own corner, at every size. It was recommended because it covers the least of the picture and stays nearest to the look from VD1. The owner gave no other reason.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/`, now with this camera window (`camera.js`, `camera.css`). `index.html` in this directory still shows all of round 1. Open it over HTTP, from the directory above.

## Accepted surfaces

| Surface | What the owner accepted |
|---|---|
| Edge, shadow and picture texture | Edge line, the shadow from `DESIGN.md`, and a clean picture |
| Status in all states | One tag top left. It shows the time left while printing, and the state in all other cases. A paused print has a grey tip and print head. A failed print has a red tag. |
| Toolbar | Chamber light, keep on top, size and hide, top right, at every size. The light shows only when there is print data. The size button names its action: **Make larger** or **Make smaller**. |
| Printer label | The model shows on hover, in the place of the job, when there is no job |
| Temperatures | Bottom right on hover. A filled icon means heating. Not in windows of 300 px or less. |
| Job progress | Percent and time left bottom left on hover, the job name top left. The job name is not in windows of 300 px or less. |
| No-picture background | Dark, with the reason and the next step. **Printer settings…** shows with each reason (changed on reopening, see below). After a lost connection, the last picture stays, in grey. |
| Failure message | Red, bottom left, with **Not a failure**. It does not move on hover. At 300 px or less it has two lines. |
| Sizes | 240 px is the smallest. The menu has 320, 480 and 960. |
| Move, resize, hide and keyboard use | Drag, wheel and double-click. Arrows move by 20 px, or 1 px with Shift. + and − resize. Tab goes to the buttons. Esc hides. The window grows away from the nearest screen edge, and **Make smaller** puts it back if nobody moved it. |

## Removed small choices

- The **Shadows** and **Texture** menus, each with four levels. Users always get the clean picture instead.

## Reversed rules

None. The timelapse still shows only in the tray, and **Not a failure** stays in the window and the menus.

## Reopened from VD3

On 2026-12-25 VD3 showed a gap (R17). When the printer gets a new address, the window says "The printer does not answer", and it had no way to the settings except the right-click menu. The owner accepted **Printer settings…** in this message too. In windows of 300 px or less, the button takes the place of "Check that it is on, and on the same network." Checked in Chrome at seven widths from 240 to 960 px: no overlap.

Only this message was reopened. The round 1 page shows the button in Four corners, not in the rejected directions.

## Rejected

The owner gave no separate reason against the others. The notes say only what each one lacked against the choice.

- **One card**: the card covers more of the picture.
- **Frame** (the wildcard): at rest it does not say how much time is left.

## Changes after the choice

The contrast was calculated on a fully white and a fully black picture. Text is at least 5.8:1. Two parts were too weak on a white picture:

- Live light: 2.8:1 on glass. It now has a 1 px dark outline.
- Red progress tip of a failed print: 1.5:1 on the bar. The tip is now grey, and the state tag is red.

## Tested

In Chrome: no overlap and no cut text in 12 states at 240, 320, 480 and 960 px, at rest and open. Drag, wheel, double-click, arrows, +, Tab, Enter and Esc work.

Not tested: Qt, Windows, the − key and arrows with Shift, a screen reader, and less motion.

For the rebuild:

- The rejected code and the changed certificate have new texts here. VD3 settles their full flow.
- A desktop without a tray has nothing to hide to, and today the hide button quits the app there. The prototype does not show that case.
- The prototype shows the camera and the print data lost together. In the app, one can be lost alone.

## Proposed changes outside this directory

- [accepted] DESIGN.md: the edge line, the outline on the live light, the grey tip when paused or failed, the red tag for a failed print, and the words "Connecting…" and "Live". The line that left the corners to VD2 now names them.
