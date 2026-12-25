---
decision: VD3
plan: internal/plans/2026-12-25-1856-feat-design-system-overhaul-plan.md
outcome: chosen
chosen: window
---

# First run and connection: sign-off

Signed off by the owner on 2026-12-25.

Chosen: **In the window**, the wildcard. There is no dialog. The camera window asks for the printer and its code, and the picture then comes in the same place. **One sheet** was recommended. The owner chose this one and gave no reason.

Shared prototype: `internal/prototypes/2026-12-25-design-system-overhaul/`, now with this first run (`setup.js`, `setup.css`). `index.html` in this directory still shows all of round 1. Open it over HTTP, from the directory above.

## Accepted surfaces

The owner was asked to name each surface to change, and named none. All nine are accepted.

| Surface | What the owner accepted |
|---|---|
| Printer search and choice | The search starts by itself and fills in the first printer. The list has the others, and an address can be typed. **Search again** is bottom left. With more than one printer, it asks the user to check the choice. |
| Access code | Hidden, with a button to show it. A code from the slicer is filled in, and is replaced when another printer is chosen. A code that the user typed is never replaced. |
| Hints | Where to find the code on the printer screen, or that it was filled in. X1 printers also get the LAN Mode Liveview hint. |
| Connection test | The form goes away, and the window says "Connecting…" and "This can take 20 seconds." **Quit** or **Cancel** stops it. |
| Each error | Red, with what went wrong and what to do next. The form comes back with the values, and the focus is on the thing to correct. **Try again** is the main button. |
| Saving without a picture | **Save without a picture**, beside **Try again**, after each error except a changed certificate |
| First picture | It fills the window for a moment with "Connected". Then the window is the normal camera window. |
| Changed certificate | It says that it can be a different printer, or the same one after a reset, and that no code was sent. **Trust and connect** is the main button. |
| Later visits | The same window, with the title **Printer settings**. It opens from the menu and from each no-connection message. The window is 480 px wide during this, then goes back to its earlier size. |

## Changed small choices

- **Save anyway** goes. Users get **Try again** and **Save without a picture**, so a second try needs no edit.
- **Cancel** at the first start is now **Quit**, because it stops the app. Later it is **Cancel**.
- The line "Your printer and this computer must be on the same network" goes from the form. It is now in the message for no printer found.
- The preview area of the dialog goes. The window itself shows the picture.

## Reversed rules

- VD1: "Dialogs follow the light or dark desktop." The first run and the printer settings are now always dark, because they are in the camera window. Other dialogs still follow the desktop.
- VD1: a dialog has the form on the left and the picture on the right. The form now fills the window, and the picture takes its place.
- Today, **Connect** in the settings accepts a changed certificate without a question. Now the user must choose **Trust and connect**.

## Rejected

The owner gave no separate reason against the others. The notes say only what each one lacked against the choice.

- **One sheet**: a separate dialog, with only a small picture in it.
- **One question at a time**: a separate dialog, and the user must open the camera window at the end.

## Changes after the choice

- The message for no printer found now also names the network.
- VD2 was reopened for one message, and VD1 for one contrast value. Both records say what the owner answered.

## Tested

In Chrome: 19 states with no overlap and no cut text, on a light and a dark desktop. The full flow by keyboard: a saved code, no code, a rejected and corrected code, each other error, saving without a picture, later visits, trust, a second printer, a typed address, and quit and start again. Text is at least 5.2:1, and field edges and focus lines are at least 3.4:1.

Not tested: Qt, Windows, a screen reader, and use with less motion.

For the rebuild:

- To see a changed certificate from the settings, test with the saved certificate while the address is the same. Today the test always accepts a new one.
- The hint must name the slicer that had the code. The prototype always says Bambu Studio.
- After a lost connection, the last picture stays and has no **Printer settings…** button. The right-click menu has it.

## Proposed changes outside this directory

- [accepted] DESIGN.md: the contrast exception for the main button on a light dialog (from VD1).
- [accepted] DESIGN.md, Colors: "The first run and the printer settings are in the camera window, so they are always dark. Other dialogs follow the desktop."
- [accepted] DESIGN.md, Layout: "In the camera window, a form is 480 px wide. Labels are on the left of the fields, and the buttons are at the bottom, with the main button at the far right."
