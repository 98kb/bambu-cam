---
name: Bambu Cam
description: A compact workbench look that shows more facts without getting in the way of the picture.
colors:
  now: "#ff7a1f"
  now-hover: "#ff9147"
  on-now: "#1f0e03"
  alert: "#b3170e"
  on-alert: "#ffffff"
  tape: "#e8dcc0"
  glass: "#0c0f10b3"
  track: "#0c0f10cc"
  outline: "#0c0f10"
  edge-line: "#ffffff2e"
  on-picture: "#ffffff"
  on-picture-soft: "#ffffffd9"
  screen: "#0a0c0d"
  screen-soft: "#a7b1b5"
  sheet-light: "#f4f6f6"
  ink-light: "#14181a"
  soft-light: "#545f64"
  well-light: "#ffffff"
  edge-light: "#7c878c"
  sheet-dark: "#14181a"
  ink-dark: "#eef1f2"
  soft-dark: "#a7b1b5"
  well-dark: "#0a0c0d"
  edge-dark: "#6f7a7f"
typography:
  title:
    fontFamily: "B612, sans-serif"
    fontSize: "18px"
    fontWeight: 700
    lineHeight: 1.25
  body:
    fontFamily: "B612, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  small:
    fontFamily: "B612, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.5
  figures:
    fontFamily: "B612 Mono, monospace"
    fontSize: "12px"
    fontWeight: 400
    letterSpacing: "-0.03em"
rounded:
  inner: "2px"
  control: "3px"
  window: "6px"
spacing:
  inset: "8px"
  tag: "9px"
  field-gap: "10px"
  section: "14px"
  sheet: "16px"
components:
  tag:
    backgroundColor: "{colors.glass}"
    textColor: "{colors.on-picture}"
    rounded: "{rounded.control}"
    height: "24px"
    padding: "0 9px"
  button-main:
    backgroundColor: "{colors.now}"
    textColor: "{colors.on-now}"
    rounded: "{rounded.control}"
    height: "34px"
    padding: "0 20px"
  button-main-hover:
    backgroundColor: "{colors.now-hover}"
  field:
    backgroundColor: "{colors.well-light}"
    textColor: "{colors.ink-light}"
    rounded: "{rounded.control}"
    height: "34px"
    padding: "0 10px"
  alert:
    backgroundColor: "{colors.alert}"
    textColor: "{colors.on-alert}"
    rounded: "{rounded.control}"
    height: "30px"
---

# Design System: Bambu Cam

These rules come from ten sign-offs: the look, `internal/prototypes/2026-12-25-vd1-look/signoff.md`, the camera window, `internal/prototypes/2026-12-25-vd2-camera-window/signoff.md`, the first run, `internal/prototypes/2026-12-25-vd3-first-run/signoff.md`, the settings, `internal/prototypes/2026-12-25-vd4-menu-settings/signoff.md`, the desktop around the window, `internal/prototypes/2026-12-25-vd5-desktop/signoff.md`, the website, `internal/prototypes/2026-12-25-vd6-website/signoff.md`, the agent connection, `internal/prototypes/2026-12-26-vd1-agent-connection/signoff.md`, the beta label, `internal/prototypes/2026-12-26-vd1-beta-label/signoff.md`, the updates setting, `internal/prototypes/2026-12-26-vd2-updates-setting/signoff.md`, and the bulb on the website, `internal/prototypes/2026-12-27-vd1-bulb/signoff.md`. The shared prototype, `internal/prototypes/2026-12-25-design-system-overhaul/`, shows them in use. Where the two differ, this file is right.

## Overview

Bambu Cam looks like a good tool on a workbench. It is compact and exact, and it stays out of the way.

The picture is always the main thing. At rest, the camera window shows one small tag, a thin progress bar and a small print head. It shows the other facts only when the user points at it or moves the keyboard focus to it.

- The camera picture fills its window. Controls lie on it, on dark glass.
- The app and the website use the values in this file.
- The layered camera icon and the orange stay.

## Colors

Neutral greys, one orange, one red and the colour of masking tape.

- **Orange (`now`)** means "this is happening now, or do this next": the live light, the progress tip, the print head, the top layer of the app and tray icons, and the main button. Use it for nothing else. There is one main button on a page. The website has its own exceptions, under **Website**.
- **Red (`alert`)** is only for a possible failure or an error. Always put words with it.
- **Tape (`tape`)** is the masking tape on the website papers, and the beta tag in the app, on the website and in the README. It is not a state, so it never means "now" or a failure. Put `ink-light` text on it.
- **Glass, track and outline** lie on the camera picture. They are the same on a light and a dark desktop.
- **Sheet, ink, soft, well and edge** are for forms and settings. The app uses only the dark set. The light set is for the website.
- Put dark text (`on-now`) on orange, never white: white does not have enough contrast.
- Green has no role.

Contrast is at least 4.5:1 for text, and 3:1 for icons and control edges, on bright and dark pictures. The glass alpha of 0.7 gives this for white text on a white print, so do not make the glass lighter.

One exception: the edge of the main button on a light sheet is 2.4:1. Its bold text is 7.2:1, and the text shows where the button is.

**The app is always dark.** The first run, all settings and the updates are in the camera window, and Bambu Cam has no separate dialogs. Only the tray icon follows the desktop: it is pale on a dark bar and dark on a light one.

## Typography

B612 is a typeface made for cockpit screens. It stays clear at small sizes. Use B612 for words, and B612 Mono for figures that change: percent, time and temperature.

- Bold marks the title, the state, the percent, the main button and a red message. Everything else is regular.
- The smallest size is 12 px. The failure message in the smallest camera window can use 11 px.
- Do not set words in capitals.
- Both fonts have the SIL Open Font License. Ship the licence with them.

## Layout

- Tags sit 8 px from the sides and the top of the picture.
- In the camera window, each fact has a fixed corner. Top left: the state and the job. Top right: the buttons. Bottom left: the percent and the time left. Bottom right: the temperatures.
- In the camera window, a form is 480 px wide. Labels are on the left of the fields, and the buttons are at the bottom, with the main button at the far right.
- The settings are 480 by 348 px, in the place of the camera window. On the left are the small camera picture, the list of pages, **Printer settings…** and **Quit Bambu Cam**. On the right is one page. This page is small, so its fields are 28 px high.
- The pages are **Window**, **Timelapse**, **Alerts**, **Agent** and **Bambu Cam**, in this order.
- An update has a page in the settings, under **Bambu Cam**. The questions, the download, a failure and the Linux command are all there. Do not open another window or a message box. One exception: the command that adds or removes the nightly apt source is under the **Updates** choice, on the **Bambu Cam** page.
- The camera window has no right-click menu. A right-click, the Menu key or Shift+F10 opens the settings.
- The pages are small. Leave 10 px between fields, 14 px between groups, and 16 px at the sides of a page (14 px at the right of the settings). Parts of one group are 5 or 6 px apart.
- Do not divide a sheet with lines or boxes.

## Elevation & Depth

Depth comes from one soft shadow under a floating window. Nothing inside a window has a shadow.

- **Camera window:** `0 1px 3px #0005, 0 12px 28px -4px #0007`.
- **Edge line:** a 1 px `edge-line` inside the edge of the camera window. It separates a dark picture from a dark desktop.
- **Glass:** a 12 px blur of the picture, then the `glass` colour. No shine, no bright rim, no lens effect.

## Shapes

- Windows have 6 px corners, tags, fields and buttons 3 px, and a button inside a tag 2 px.
- There are no pills and no circles. The live light is a 7 px square.
- Icons are line drawings on a 24-unit grid, shown at 16 px (13 px beside a temperature), with a stroke of 1.5 units and square ends.
- A filled icon means that the function is on.

## Components

### Tag
Dark glass, 24 px high, with white text. Buttons in a tag are 28 px wide and get a lighter background on hover.

### Progress bar
It lies on the lower edge of the picture: white for the finished part, `track` for the rest, and a 10 px orange tip with a 2 px dark line before it. It is 5 px high at rest and 11 px on hover. The tip is grey (`screen-soft`) when the print is paused or failed, because nothing happens now.

### Print head
A small orange print head with a round fan and a pointed nozzle, 22 by 24 px, with a dark outline. It stands on the progress tip at rest and goes away on hover. It is the one playful detail, so do not add faces, movement or other characters. It is grey when the print is paused. It is not on the picture when the print failed, or when there is no print or no connection.

### Agent sign
It shows only while an agent session keeps the agent connection open. It does not say that the agent reads now.

- A `>_` prompt icon, 13 px, at the end of the state tag, at rest and on hover. While **Camera pictures** is on, an eye icon follows it.
- When the window has no picture, the state tag is not there, so the sign has its own small tag at top left.
- It does not move, and it has no colour. Its name and tooltip are "An agent is connected", and "It can see the camera pictures" is added while pictures are on.

### Beta tag
It says that Bambu Cam is beta software. It is a label only: the app works the same with it.

- The word "Beta" on a piece of tape (`tape`), with `ink-light` text, B612 regular 12 px, 6 px at the sides and 2 px corners. It follows the name, and it is quieter than the name: smaller, not bold and low in colour.
- **App:** at the right of the title of the **Bambu Cam** page, 8 px after it, 18 px high and centred on the title. It lies flat. It is not in the camera window, the tray or a notification.
- **Website:** in the header, in the link with the name, after "Bambu Cam". It is 20 px high and turned by −1 degree, as the papers are. When the chamber light is off, the tape is `#6f6a5c` and the text is `#eef1f2`.
- **README:** a 40 by 20 px badge, `.github/readme/beta.svg`, at the start of the line that says what the app is. Its alternative text is "Beta". GitHub cannot load B612 into an image, so its letters are Verdana.

### Live light
An orange square with a 1 px `outline` line around it when the picture is live. A white outline when there is no connection.

### Failed print
The state tag is solid `alert` red, with white text: "Failed at 58%".

### Failure message
Solid red, 30 px high, with a white button in it. It is always visible until the user answers it or the failure ends.

### Buttons
- **Main:** orange, 34 px high.
- **Other:** text only, with a faint background on hover.
- **Outlined:** a 1 px `edge` line, 26 px high in a row of settings. Use it for an action that belongs to one setting. Use it also when no answer is the recommended one, as in the question before pictures leave the network; there it is 34 px high, and the focus is on the answer that changes nothing.
- **Not available:** `soft` text, never only a lower opacity.

### Settings
A filled part means that it is on, as in the icons. Settings never use orange for this.

- **Check box:** 16 px square with 2 px corners and an `edge` line. When it is on, it is filled with `ink` and has a tick in the colour of the sheet. When it is not available, its label is `soft` text and its edge is a `soft` line.
- **Choice row:** two to four short choices in one row, 28 px high. The chosen one is filled with `ink`.
- **Page list:** the open page is filled with `ink`.
- **Command:** a command for a terminal that a setting needs. It is in the place of the line below the setting: one line that says why, then a 28 px read-only field in B612 Mono 12 px, and an outlined **Copy** of the same height. After a click, **Copy** says **Copied**. The command goes away when it is no longer necessary.
- Each change works at once. Only a setup that must download or test something has a main button.
- One line in `soft` text below a setting says what it does. The present state is in `ink`.

### Tray menu
The desktop draws it, so it has only words. It has **Show camera window** or **Hide camera window**, **Settings…**, **Printer settings…** and **Quit Bambu Cam**. What needs the user now is at the top, and only while it is true: **Not a failure**, **Try again now** and **Update to X…**.

### App icon
A camera made of print layers, on a dark tile. The finished layers and the lens are pale (`ink-dark`), and the short top layer is orange, because it prints now. The tile is `sheet-dark`. There are two drawings: four layers, and three thicker ones for 16 to 48 px.

### Tray icon
The same camera with three layers and no tile. The layers show the state, so do not add a dot or a badge.

| State | Drawing | Tooltip |
|---|---|---|
| Live | All filled | Bambu Cam · Live |
| Timelapse | The top layer is orange | Bambu Cam · Timelapse is running |
| No connection | All outlines | Bambu Cam · No connection |
| The window is hidden, and nothing needs the camera | Only the lens is an outline | Bambu Cam · Hidden, camera not in use |

While an agent is connected, the drawing does not change. The tooltip adds "· Agent connected": "Bambu Cam · Live · Agent connected".

Draw it on whole pixels for each size. On a light bar, orange is only 2.3:1, so the orange layer has a 1 px `outline` edge there.

### Notifications
The desktop draws them. The title is what happened, and the text is the name of the print: "Failed at 58%", then "Benchy". A long name then cannot hide the state. A notification about the picture has a square cut from the middle of it. All others have the app icon.

### Fields
34 px high with a 1 px `edge` line. With focus, the line is 2 px: orange on a dark sheet, `ink` on a light one.

### Website
The website is the workbench itself. These rules are only for the website. All other rules in this file apply there too.

- **Mat:** the page is a dark cutting mat, `#263035`, with a faint grid. When the chamber light in the demo goes off, it is `#0f1315`, and the papers go dark too, `#2a3033`, with a `#1b2023` well. Control edges are lighter than `edge-dark`, because the mat and the dark papers are lighter than a dark sheet: `#8b969b` on the mat, and `#7f8a8f` on a dark paper.
- **Papers:** each part of the text is on a `sheet-light` paper with a piece of tape, `#e8dcc0`, or `#6f6a5c` in the dark. A paper is plain, lined or squared, and turned by less than 1 degree. It has a soft shadow, because it lies on the mat.
- **Filament:** one orange strand runs from a spool, under the papers, to a nozzle. It moves only with the scroll.
- **Printed footer:** the nozzle prints an orange block with layer lines and raised dark letters. It stands on a dark plate with the legal text. It stays orange when the light is off.
- **Orange** is only for the filament, the printed footer and the main button. The demo uses it as the app does, and for the light in the bulb. On the orange, the main button is dark (`on-now`), with white text.
- **Download buttons:** 56 px high, with a second line in 12 px for the system and the size. They are on the page twice, at the top and in the footer. The main one is for the system of the visitor.
- **Text:** 16 px, and 18 px for the first paragraph (17 px on a phone). The header and the button labels are 15 px. The commands, **Copy** and the footer are 14 px. The page title is 44 to 80 px, **Install it** 34 to 58 px, a paper title 24 to 30 px, and the letters in the footer 40 to 84 px. The large printed letters have a contrast of at least 3:1.
- **Demo:** the camera window of the app, with all its rules. It lies on top of the page and must not cover text. In the part about the chamber light, orange light pulses in the bulb icon, because the visitor must use it next. It fades in and out in 1 s, until the visitor uses it or goes to another part. It is brightest in the middle of the bulb and never goes past the white outline. The icon keeps its size.
- **Pictures:** real prints with a licence, with the credit in the footer. Blur the name of the manufacturer.

### Focus
A 2 px outline on each control that has the keyboard focus. On the picture it is white and inside the control.

### Motion
- Tags fade in 0.12 s. The progress bar changes height in 0.14 s.
- Nothing moves on its own. The one exception is the bulb icon in the demo on the website.
- When the system asks for less motion, changes are immediate. The bulb icon in the demo then stays lit.

### Words
One name for each thing, in the window, menus, notifications and website.

| Use | Not |
|---|---|
| Printing, Preparing, Paused, Finished, Idle | |
| Failed | Error |
| Connecting… | Detecting printer… |
| Live (a picture, but no print data) | LIVE |
| No connection | Offline |
| Possible spaghetti, Possible detached part | Failure detected |
| Not a failure | Dismiss |
| Try again now | Reconnect |
| 42 min left | -42m |
| Timelapse is running | Capturing timelapse |
| Hidden, camera not in use | Paused (for a hidden window) |
| The print is not watched (checks do not work) | |
| Chamber light | Lamp |
| camera window | widget |
| Agent connection, Camera pictures (the settings) | |
| Agent connected, 2 agents connected | Agent reading |
| Beta (the tag), and "Bambu Cam 1.15.0 beta" (a release title) | BETA, Preview |
| Updates, Stable, Nightly (the setting) | |
| nightly apt source | |

Write plain, short sentences. A button names its action. On the website, each title below the page title says what the app does, without a slogan. An error says what went wrong, and what to do next.

## Do's and Don'ts

### Do:
- **Do** keep the middle of the picture clear.
- **Do** show less at rest, and the full facts on hover or focus.
- **Do** check each surface on a pale print and in a dark chamber.

### Don't:
- **Don't** use orange as decoration in the app.
- **Don't** put coloured or light glass on the picture.
- **Don't** copy the look of Bambu Lab products or their app.
- **Don't** add a colour, size or term that is not in this file. Propose a change to this file first.
