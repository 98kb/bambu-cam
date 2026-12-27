---
decision: VD2
plan: internal/plans/2026-12-26-2039-feat-release-channels-plan.md
outcome: chosen
chosen: b
---

# Updates setting: sign-off

Signed off by the owner on 2026-12-27: "B".

Chosen: direction b, **Under the choice**, as round 1 left it. The owner gave no other reason.
Rejected: a (**A step on the update page**), because the owner chose b. The owner gave no other reason. c (**Two channels side by side**, the wildcard), because the owner chose b. The owner gave no other reason.
Prototype game: `internal/prototypes/2026-12-26-release-channels-game/`, now with direction b (`updates.js`, `updates.css`). Its bar has Windows and Linux, and on Linux a box for the nightly apt source. `index.html` in this directory still shows all three directions. Open it over HTTP, from `internal/prototypes/`.

## Accepted surfaces

| Surface | What the owner accepted |
|---|---|
| Stable / Nightly choice (R9) | On the Bambu Cam page, under **Check for updates automatically**: a choice row, **Updates**, with **Stable** and **Nightly**. Stable is the default. The choice works at once. Under it, one `soft` line: Stable, "Tested releases only."; Nightly, "A new build each night that the code changed. It is not tested." The state follows in `ink`: on Linux with the source, "The nightly apt source is in use."; on Stable with a nightly build, "You keep 1.14.0+nightly.20261228 until a newer stable release is out." |
| Linux add command (R12) | On Linux, Nightly with no nightly apt source: in place of the line, "Run this once, so that apt gets nightly builds:", then a 28 px read-only field with the command in B612 Mono 12 px, and an outlined **Copy**, 28 px high, which then says **Copied**. Nothing opens. The command goes away when the app finds the source. |
| Linux remove command (R13) | On Linux, Stable while the nightly apt source is in use: the same place and parts, with "Run this once, so that apt stops nightly builds:". |
| README (R13) | A "Nightly builds" section after the apt install steps, with the add command and the remove command, and "You keep the nightly build until a newer stable release is out." |

The commands are a stand-in with the real shape. The exact apt line and the place of the nightly key are for build planning.

## Tested

In headless Chrome at 1440x900 with a mouse, and at 390x844 with touch emulation. In each direction I went through Nightly, the add command, Stable, the remove command and Windows. Nothing overflows. With the command, B uses 240 of the 260 px that the page has for its body. The game shows b on Linux and Windows, and the README section.

Not tested: a real phone, Qt, and a real terminal.

## Proposed changes outside this directory

The owner answered "accept all changes" on 2026-12-27. All three are made in DESIGN.md.

- [accepted] DESIGN.md, Layout: an exception to "the Linux command is on the update page". The command that adds or removes the nightly apt source is under the **Updates** choice, on the Bambu Cam page.
- [accepted] DESIGN.md, Components, Settings: a command under a setting. A 28 px read-only field in B612 Mono, with an outlined **Copy** of the same height, in place of the line under the setting.
- [accepted] DESIGN.md, Words: **Updates**, **Stable**, **Nightly** (the setting), and "nightly apt source".
