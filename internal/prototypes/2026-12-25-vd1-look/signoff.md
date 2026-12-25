---
decision: VD1
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: corners
---

# The look: sign-off

Signed off by the owner on 2026-12-25.

Chosen: **Corners**, a calm version of the Viewfinder. The owner chose the Viewfinder because it can carry more information in a compact, workbench style, on the condition that it does not feel cluttered or get in the way. Corners shows its facts in four small tags, and covers the least of the picture.

Dialogs follow the light or dark desktop. The camera window is always dark, because it lies on a picture.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/`, now with Corners.

## Accepted parts

The owner accepted each part: colour roles, type, glass, shape and spacing, icon style, motion, and the light and dark dialogs. The owner also asked for these:

- The progress bar thickens on hover, and its orange tip is visible at rest.
- A short tip (a first version of 28 px was too long), with a cute glyph on it at rest that is not girly or kawaii. It is a small print head.

At sign-off, two values were rounded so that Qt and the website can both use them: text on the picture is 12 px (it was 11.5) and the camera window has 6 px corners (it was 5), the same as dialogs.

## Rejected

The owner named the direction they liked, and gave no separate reason against the others. The notes below say only what each one lacked against the owner's choice.

- Round 1, **Plain sentence**: one sentence carries less information.
- Round 1, **Layers**: at rest the bars do not say how much time is left.
- Round 1, **Lamp** (the wildcard): its large figures take the most room on the picture.
- Round 1, **Viewfinder** as first built: divider lines, tick marks and a LIVE label made it cluttered.
- Round 2, **Two rails**: bars cover both edges of the picture.
- Round 2, **One strip**: a two-line bar covers the bottom of the picture.

## Qt match

Accepted by the owner on 2026-12-25 (R16).

`qt/render.py` draws the look with Qt Widgets. In each picture the prototype is on
the left and Qt is on the right:

- `qt/compare-camera.jpg`: at rest, on hover, and a failed print, at 2x scale.
- `qt/compare-dialog.jpg`: the connect dialog in three states, at 2x scale.
- `qt/compare-normal-size.png`: hover and the dialog, at 1x scale.

Known differences: the arrows in the hint text are bolder in Qt, some text and
fields sit about 1 px away, and the Qt dialog has no frame because the desktop
draws it.

Not tested: Windows, the native window frame, hover and focus on the Qt dialog
controls, and motion.

## Proposed changes outside this directory

- [accepted] DESIGN.md: new file with these rules.

## Reopened from VD3

On 2026-12-25 the VD3 contrast check showed that the edge of the orange main button is 2.4:1 on a light dialog, below the 3:1 rule. The owner accepted it, because the text on the button is 7.2:1. The look does not change.

- [accepted] DESIGN.md: this exception to the contrast rule.
