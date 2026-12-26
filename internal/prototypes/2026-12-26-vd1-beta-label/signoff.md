---
decision: VD1
plan: internal/plans/2026-12-26-2039-feat-release-channels-plan.md
outcome: chosen
chosen: c
---

# Beta label: sign-off

Signed off by the owner on 2026-12-26: "Sign off the beta tag, accept all changes".

Chosen: direction c, **A beta tag** (the wildcard), as round 2 left it. "Beta" is on a piece of the website's masking tape, `#e8dcc0`, after the name on every surface. In round 2 the owner asked for "better colour based on the identity" and a fixed hierarchy. So the tag left the yellow of round 1 for the tape. It is also regular weight, 12 px, and quieter than the name.

Rejected: a (**With the name**), because the owner chose c. The owner gave no other reason. b (**Say what it means**), because the owner chose c. The owner gave no other reason.

Prototype game: `internal/prototypes/2026-12-26-release-channels-game/`, now with direction c (`beta.js`, `beta.css`). `index.html` in this directory still shows all three directions. Open it over HTTP, from `internal/prototypes/`.

## Accepted surfaces

| Surface | What the owner accepted |
|---|---|
| App, Bambu Cam page (R1) | Title "Bambu Cam", then 8 px, then the tag: 18 px high, `#e8dcc0` with `ink-light` (`#14181a`) text, B612 regular 12 px, 2 px corners, centred on the title. The tag is flat. The rest of the page does not change. |
| Website (R1) | The tag is inside the brand link of the header, after "Bambu Cam": 20 px high, `var(--tape)`, `#14181a` text, 12 px regular, 2 px corners, turned by −1° as the papers are. With the chamber light off, the tape is `#6f6a5c` and the text is `#eef1f2`. |
| README (R1) | A 40 by 20 px tape badge at the start of the centred tagline: "[Beta] A small live camera window for Bambu Lab printers. …". The badge is a committed SVG, with alt text "Beta". |
| Words (R1) | "Beta", in the tag. Release title: "Bambu Cam 1.15.0 beta". |

## Tested

In headless Chrome at 1440x900 and 390x844, and with GitHub in light and dark. I tapped through the directions and surfaces at 390x844. Nothing overflows and all images load. The game shows the tag on all three surfaces.

Not tested: real touch (the emulator did not report a touch pointer), Qt, Windows, GitHub's own renderer (the README is a local stand-in of the GitHub page), and the website with the chamber light off (its contrast, about 4.8:1, is from the colour values only).

## Proposed changes outside this directory

The owner answered "accept all changes" on 2026-12-26. None of them is made yet.

- [accepted] DESIGN.md, Colors: the tape colour, `#e8dcc0`, is also for the beta tag in the app and in the README, and not only for the website papers.
- [accepted] DESIGN.md, Components: a beta tag. "Beta" on tape after the name, regular 12 px, 2 px corners, quieter than the name. 18 px high in the app, flat. 20 px high on the website, turned by −1°, and dark tape with light text when the chamber light is off.
- [accepted] DESIGN.md, Words: "Beta" (the tag), and "beta" in a release title.
- [accepted] `.github/readme/beta.svg`: the README badge, a 40 by 20 px tape rectangle with "Beta". GitHub cannot load B612 in an image, so its letters fall back to Verdana.
- [accepted] RELEASING.md: the release title is "Bambu Cam X.Y.Z beta".
