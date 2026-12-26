---
title: Design System and UI Overhaul - Plan
type: feat
date: 2026-12-25
topic: design-system-overhaul
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Design System and UI Overhaul - Plan

## Goal Capsule

- **Objective:** A person who installs and uses Bambu Cam sees one finished product, from the website to the last dialog, and later changes keep it that way.
- **Means:** Written design rules, six prototype decisions made one at a time in one shared prototype, then a rebuild of every surface to match it.
- **Product authority:** The repository owner confirmed the scope on 2026-12-25. New product features are not active scope.
- **Authority:** The Product Contract, then `DESIGN.md`, then the sign-offs, then the shared prototype. Where two differ, the first one is right.
- **Execution profile:** Two pull requests: the app, then the website. `ce-work` implements, and the calling pipeline ships. The run ends at open pull requests.
- **Stop conditions:** A signed-off design cannot be built with Qt Widgets (R17), or a fact shows that a settled decision cannot work. Tell the owner, and do not choose a new direction.
- **Open blockers:** None. The owner signed off VD1 to VD6 by 2026-12-26 (R14).

---

## Product Contract

### Summary

Bambu Cam gets a documented design system, a fixed procedure for visual decisions, and a redesign of every visual surface and user flow in the app and on the website.
The work is one effort: the rules first, then six prototype decisions, then the rebuild.

### Problem Frame

The owner's judgement of the current product is "it works, it just looks unfinished".
No flow is known to be broken, and no user report names a usability failure.

The parts were styled one at a time, and no document says how they should look.

- **Two identities.** The icon, website and README use orange (`#ff7a1f`). The app never uses it, and its accent is green (`#34d378`).
- **Three levels of finish.** The camera window is custom-painted glass, three dialogs share a dark style, and the menu and message boxes are plain Qt.
- **A copied demo.** The website demo repeats the app window by hand. Its text size, glass, shadow and fade time now differ from the app.
- **Words that disagree.** The same failed print reads "Error" in the window and "Failed" in the notification.
- **Weak access.** The camera window handles only the Esc key, and its painted buttons have no tooltips or accessible names.

Reasons for visual choices exist only in code comments and in separate feature plans, so each new surface starts without rules.

### First User

One person with a Bambu Lab printer at home, often an entry-level model, who works on a computer on the same network while it prints.
They are comfortable installing an app but are not a network expert.
They want to know at a glance that the print is fine, and otherwise forget the window is there.
The owner's reason for the product is that entry-level models do not come with good camera and AI features, and Bambu Cam fills the gaps that are feasible to build.

### Key Decisions

- **Keep three anchors and redesign the rest** (session-settled: user-directed — chosen over replacing everything and over only unifying the current looks: it ends the split and keeps what people recognise). Governs R5, R6.
- **All behaviour is open, earlier plan rules included** (session-settled: user-directed — chosen over keeping the earlier rules and over changing only the finish: the owner wants freedom in every flow). Governs R7, R8.
- **`ce-prototype` is the procedure for every visual decision** (session-settled: user-directed — chosen over settling the look in text or in code: the owner judges what they can see and drive). Governs R9.
- **One look decision, then scenes, judged surface by surface** (session-settled: user-directed — chosen over scenes alone or surfaces alone: one decision owns the look, and no surface escapes a verdict). Governs R12, R13.
- **One shared production-grade prototype, one decision at a time** (session-settled: user-directed — chosen over a separate prototype for each decision: each choice is judged inside the results of the earlier ones). Governs R9, R10, R11.
- **Public licensed camera pictures** (session-settled: user-directed — chosen over the owner's own recordings and over private pictures kept out of the repository: they need no work from the owner and can be published). Governs R27.
- **Compare a real Qt render with the look before the scenes** (session-settled: user-approved — chosen over trusting the web prototype: the web cannot prove how Qt draws glass, text and shadows). Governs R16.
- **Design first for a home user with an entry-level printer** (session-settled: user-directed — chosen over no named user: it settles conflicts between good designs). Governs R1, R29, R30.
- **No new features** (session-settled: user-approved — chosen over adding functions during the redesign: the effort changes how people see and control the product). Governs R7.
- **Small choices may go, functions stay** (session-settled: user-directed — chosen over keeping every option: fewer choices make the product smaller and easier to finish). Governs R7, R26.
- **Release without a check on Windows 10 or 11** (session-settled: user-directed — chosen over an owner check on Windows 11 and over a later Windows release: both platforms ship together, and the notes state the limit). Governs R28.
- **The website and the app change together** (session-settled: user-approved — chosen over publishing each when ready: `docs/` goes live on each push to `main`, and the app needs a release). Governs R25.

### Visual Decisions

They run in this order.
The directories are under `internal/prototypes/`. All six are signed off, and each directory has its record in `signoff.md`.

| ID | Decision | Surfaces that each need a verdict | Directory |
|---|---|---|---|
| VD1 | The look | Colour roles, type, glass, shape and spacing, icon style, motion, light and dark dialogs; judged on the camera window and one dialog together | `2026-12-25-vd1-look/` |
| VD2 | Camera window | Edge, shadow and picture texture; status chip in all states; toolbar; printer label; temperatures; job progress; no-picture background; failure message; sizes; move, resize, hide and keyboard use | `2026-12-25-vd2-camera-window/` |
| VD3 | First run and connection | Printer search and choice; access code; hints; connection test; each error; saving without a picture; first picture; changed certificate; later visits to the printer settings | `2026-12-25-vd3-first-run/` |
| VD4 | Menu and settings | Right-click and tray menus; window size and look choices; timelapse and steady bed; print alerts; print watcher setup, download and test; consent to send pictures to the internet; start at login | `2026-12-25-vd4-menu-settings/` |
| VD5 | Around the desktop | App icon drawing; tray icon in all states and its tooltip; the four notification groups (print, watcher, timelapse, update); update questions and the Linux update window; installer; application menu entry | `2026-12-25-vd5-desktop/` |
| VD6 | Website | Header, first screen, tour, install section and footer; live demo; textures; share image; README images; phone and laptop widths | `2026-12-25-vd6-website/` |

### Requirements

**Design system**

- R1. `PRODUCT.md` states the users, purpose, constraints and platforms of Bambu Cam, and contains no visual rules.
- R29. The design is calm before dense, uses plain words before technical ones, and assumes one printer.
- R30. The camera, timelapse and watcher look good and are easy to find for a person with an entry-level printer.
- R2. `DESIGN.md` states the visual rules that VD1 settles: colour roles, type, glass, shape, spacing, icons, motion and copy terms.
- R3. The app and the website use the values in `DESIGN.md`, so the same role has the same value in both.
- R4. Each product state has one name in all places that show it.

**What may change**

- R5. The layered camera icon idea, the brand orange, and glass controls over a full-bleed picture stay.
- R6. Every other visual property of every surface in the Visual Decisions table is open to redesign.
- R7. Flows, steps, wording, grouping and control placement may change, but the camera, timelapse, alert, watcher and update functions keep their capabilities.
- R26. A smaller choice, such as a shadow level or **Reset position**, may be removed or merged when the sign-off names it and says what users get instead.
- R8. A sign-off that reverses a rule from an earlier plan names the rule and the reason.

**Prototype procedure**

- R9. Every visual decision is prototyped with `ce-prototype` at high fidelity and production-grade finish in every round, with real states and motion.
- R10. All decisions of one effort build into one shared interactive prototype. For this effort it is `internal/prototypes/2026-12-25-design-system-overhaul/`: a desktop with the camera window, dialogs, menu, tray and notifications, plus the website.
- R27. The prototype shows real camera pictures from public sources whose licence allows reuse here, with the source and licence recorded. The set covers a bright chamber, a dark chamber, a pale print, a failed print and the lower picture quality of an entry-level printer. If no failed print has a suitable licence, the failure message is shown over one of the other real pictures.
- R11. Only one decision is open at a time, and the next starts after the current one is signed off or dropped.
- R12. Each decision offers more than one direction, and exactly one of them is a wildcard that departs from the design system. In VD1, where no design system exists yet, the wildcard is the direction furthest from today's look.
- R31. The first VD1 round shows directions that differ clearly in colour use, type, shape, density and motion, because the owner has named no reference product. All of them keep the anchors in R5.
- R13. A decision closes only when the owner has accepted, changed or dropped each surface it lists. A surface that stays unsettled can become its own decision.
- R14. Implementation planning for an effort starts only when each of its visual decisions is signed off or dropped.
- R15. The chosen direction goes into the shared prototype at sign-off, and the finished shared prototype is the target for the rebuild.
- R16. After the VD1 sign-off, a real Qt render of the same content is compared with the prototype, and VD2 starts only when the owner accepts the match.
- R17. If a later decision shows that a closed one is wrong, the current one pauses while the closed one alone is reopened.
- R18. Each decision has a committed record of its outcome, the chosen direction, the reasons for the choice and each rejection, and any proposed change to `DESIGN.md` with the owner's answer.
- R19. The project instructions state R9 to R18 as the procedure for all later visual changes, each effort with its own shared prototype.
- R20. The project instructions say how `impeccable` is used here: product and design files, critique and quality floor for all surfaces, and its automatic detector for the website only.

**Quality of the rebuilt surfaces**

- R21. Every surface in the Visual Decisions table is rebuilt to match the finished shared prototype. A surface whose change was dropped keeps its layout and flow and takes only the values in `DESIGN.md`.
- R22. On every surface that Bambu Cam draws, a person can reach and use each control with the keyboard, and each control has an accessible name.
- R23. Text and controls that Bambu Cam draws stay readable on bright and dark camera pictures: at least 4.5:1 contrast for text and 3:1 for icons and control edges.
- R24. Where the operating system draws the surface, such as notifications and the installer, the redesign covers the words, icons and pictures that Bambu Cam supplies.

**Delivery**

- R25. The new website goes live only when the release that contains the new app is ready to publish.
- R28. Before that release, the owner judges pictures of the app from the Windows Server build, and the release notes list Windows 10 and 11 as not tested.

### Key Flow

```mermaid
flowchart TB
  A[Open the next decision] --> B[Build directions in the shared prototype]
  B --> C{Owner judges each surface}
  C -->|change| B
  C -->|all settled| D[Commit the record]
  D --> E[Put the choice in the shared prototype]
  E --> F{Was it VD1?}
  F -->|yes| G[Compare a real Qt render]
  G -->|does not match| B
  G -->|match accepted| H{More decisions?}
  F -->|no| H
  H -->|yes| A
  H -->|no| I[Plan the rebuild]
```

- F1. One visual decision
  - **Trigger:** The previous decision is signed off or dropped.
  - **Steps:** The agent builds the directions inside the shared prototype. The owner gives each surface a verdict, for as many rounds as they want. The agent commits the record and puts the choice in the shared prototype.
  - **Outcome:** The next decision opens on the updated prototype. A dropped decision leaves the prototype as it was.
  - **Covered by:** R9 to R18

### Acceptance Examples

- AE1. **Covers R11.** **Given** VD2 is open, **when** the owner asks to start VD3, **then** VD3 waits until VD2 is signed off or dropped.
- AE2. **Covers R13.** **Given** all VD4 surfaces are accepted except the watcher setup, **when** the owner splits that surface out, **then** VD4 closes and the watcher setup is the next decision.
- AE3. **Covers R8.** **Given** the earlier rule that only the tray shows a running timelapse, **when** the owner chooses a camera window that also shows it, **then** the VD2 record names that rule and says why it changed.
- AE4. **Covers R16.** **Given** VD1 is signed off, **when** Qt cannot draw the chosen glass, **then** VD1 goes back to the owner and VD2 does not start.
- AE5. **Covers R17.** **Given** VD5 is open, **when** the chosen accent cannot be read in the tray, **then** VD5 pauses and only VD1 is reopened.
- AE6. **Covers R4.** **Given** a failed print, **when** the camera window, the notification and the website name that state, **then** all use the same word.
- AE7. **Covers R21.** **Given** a surface whose change was dropped, **when** the rebuild is complete, **then** that surface has its current layout and flow in the new colours, type and shapes.

### Success Criteria

- The owner looks at the rebuilt app and website together and no longer calls any surface unfinished.
- An agent that has not seen this work can design a new dialog from `DESIGN.md` and the project instructions without inventing a colour, size or term.

### Scope Boundaries

**Deferred for later**

- An automatic check that stops a plan with unsigned visual decisions. R19 starts as a written rule.
- New functions that fill more gaps of entry-level printers. They need their own effort after this one.

**Outside this effort**

- A check of the redesign on a real Windows 10 or 11 computer.
- New camera, timelapse, alert, watcher or update functions.
- Changes to how the operating system draws notifications or the installer frame.

### Dependencies / Assumptions

- The owner is available to judge each round, because no agent may choose a direction for them.
- Prototypes and records are committed in this public repository, so they contain no access code, printer address or private picture.
- No other feature work runs during this effort. `main` can still ship a bug fix.
- Public pictures can differ from a Bambu printer's camera in angle and quality.
- The existing visual evidence rule in `AGENTS.md` applies to the rebuild. No current recipe captures the setup window, the hover toolbar or the website.
- The app packages contain no Qt Quick, so the chosen look must be possible with Qt Widgets and custom painting.

### Outstanding Questions

**Resolved by the sign-offs**

- VD1. What does the finished product look like, and do dialogs follow a light desktop theme? Chosen direction: **Corners**. The app is always dark.
- VD2. How does the camera window show its status, controls and failures at every size? Chosen direction: **Four corners**.
- VD3. How does a person get from the first start to the first picture? Chosen direction: **In the window**.
- VD4. What stays in the menu, and where do the other settings go? Chosen direction: **In the window**.
- VD5. How do the tray, notifications, updates and installer speak as the same product? Chosen direction: **In the layers**.
- VD6. How does the website show the redesigned app and its demo? Chosen direction: **Workbench**.

**Resolved in planning**

- How do the app and the website share the values in `DESIGN.md`? A test compares both with its front matter (KTD1).
- Which existing tests hold text, positions or colours that change? The list is under Verification Contract.
- What does the app do with a saved setting whose choice was removed under R26? It deletes the setting (KTD5).
- How does the work reach `main` while R25 holds? In two pull requests (KTD6).

### Sources / Research

- `bambu_cam.py`: `CamWidget` (camera window), `SetupDialog`, `WatcherDialog`, `AptDialog`, `SETUP_STYLE` (dialog style) and `fill_menu` (both menus). All app surfaces are in this file.
- `docs/style.css`, `docs/index.html` and `docs/widget.js`: the website, its six colour variables and the demo.
- `build-deb.sh` and `packaging/windows/bambu-cam.spec`: each new asset file, such as a font, must be added to both packages.
- `packaging/evidence/evidence.py`: renders before and after stills of the real app under Xvfb. It can also serve the comparison in R16.
- `packaging/test_watch_app.py`, `packaging/test_update.py`, `packaging/test_timelapse.py`, `packaging/test_watch_package.py` and `packaging/windows/test_tray.py`: hold interface text, positions or colours.
- Earlier rules that R8 covers are in the Key Decisions sections of the five plans in `internal/plans/` dated 2026-12-21 to 2026-12-23.
- `RELEASING.md`: the release steps that R25 depends on.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **`DESIGN.md` is the source, and a test keeps the copies equal.** `bambu_cam.py` and `docs/style.css` each hold the values as named constants. `packaging/test_design.py` reads the front matter of `DESIGN.md` and fails when a value differs. A build step that makes both files would add a tool to two packages and a website that has no build.
- KTD2. **One window with pages.** `CamWidget` stays the only top-level window that Bambu Cam draws. It shows one page: the camera, the setup or the settings. `SetupDialog`, `WatcherDialog`, `AptDialog`, `ask` and the right-click menu go away. The place and size of the camera are stored apart from those of the other pages. Only they are saved, and a new picture never resizes another page.
- KTD3. **Real Qt controls over a painted picture.** The window paints the picture, glass, bar and print head. Each button is a `QAbstractButton` child, so keyboard focus, tooltips and accessible names come from Qt (R22).
- KTD4. **One place for words.** One function turns the printer report and the connection into the state name. The tag, notification and accessible name use it (R4). The tray has its own four names, from the tray table in `DESIGN.md`.
- KTD5. **Delete removed settings.** At start, the app removes `shadows` and `grain`. The user gets the clean picture and the one designed shadow. The saved place and size stay, and a window that is on no screen moves to the main one.
- KTD6. **Two pull requests.** The app and its rules can merge before the release, because nobody gets them until a release is built. The website and the README go live on merge, so they wait for the release (R25).
- KTD7. **Stay in one source file.** The interface moves inside `bambu_cam.py`. `packaging/linux/test_restart.py` copies that file alone, and the README runs it from source. A split into modules is a separate change.
- KTD8. **Fonts are files beside the app.** `fonts/` holds the four B612 files and their licence. The app loads them from `APP_DIR`. If a file is missing, the app starts with the system font.

### High-Level Technical Design

```mermaid
flowchart TB
  St[Stream and Status threads] --> A[App]
  W[Watch, Alerts, Updates, Timelapse] --> A
  A -->|state name, facts, picture| C[Camera page]
  A -->|what needs the user| S[Settings pages]
  A -->|state| T[Tray icon and menu]
  A -->|state, print name, square picture| N[Notifications]
  P[Probe thread] --> F[Setup page]
  F -->|address, code, certificate| A
  subgraph Window[CamWidget: one window]
    C
    F
    S
  end
```

```mermaid
stateDiagram-v2
  [*] --> Setup: no saved printer
  [*] --> Camera: saved printer
  Setup --> Camera: connected, or Save without a picture
  Camera --> Settings: right-click, Menu key, tray
  Settings --> Camera: Done or Esc
  Settings --> Hidden: Done or Esc, when opened while hidden
  Hidden --> Settings: tray, or click on an update notification
  Camera --> Hidden: Hide
  Hidden --> Camera: Show camera window
  Camera --> Setup: Printer settings…
  Settings --> Setup: Printer settings…
  Setup --> Camera: Cancel (not at first start)
  Settings --> Settings: update and watcher pages
```

### Assumptions

- The README goes with the website, because it shows the new app and GitHub shows it on `main`.
- Without a tray, hiding the window quits the app, as today. The button says so.
- Without a tray, a notification does not say "Click to…", because a click does nothing there.
- On Linux, only KDE gives its panel the colour scheme that Qt reports, so the app uses the dark tray icon on a light KDE desktop. The GNOME bar is dark. Other desktops give no sign of a light panel and get the pale icon. The pull request names this limit.

### Sequencing

U1 first. U2 needs U1. U3 and U4 need U2. U5 needs U4. U6 to U8 need the finished app. U9 and U10 need pictures of the finished app.

---

## Implementation Units

| Unit | Result | Pull request |
|---|---|---|
| U1 | Values, fonts and icons | App |
| U2 | Camera window | App |
| U3 | First run and printer settings | App |
| U4 | Settings, tray menu and update pages | App |
| U5 | Icons, tray states and notifications | App |
| U6 | Packages and installer | App |
| U7 | Project rules | App |
| U8 | Evidence recipes | App |
| U9 | Website | Website |
| U10 | README and shared pictures | Website |

### Pull request 1: App

Waits on: nothing.

### U1. Values, fonts and icons

- **Goal:** The app has the values, fonts and line icons of `DESIGN.md`.
- **Requirements:** R2, R3, R5, KTD1, KTD8
- **Files:** `bambu_cam.py`, `fonts/`, `packaging/test_design.py`
- **Approach:** Take the accepted Qt drawing code from `internal/prototypes/2026-12-25-vd1-look/qt/render.py`. Take the icon paths from the shared prototype.
- **Test scenarios:** Each colour, size and radius in the app equals the front matter. A changed value makes the test fail. All four font files load. The app starts when `fonts/` is missing.
- **Verification:** `packaging/test_design.py` passes.

### U2. Camera window

- **Goal:** The camera window is "Four corners".
- **Requirements:** R4, R5, R6, R7, R21, R22, R23, R26, R29, KTD2, KTD3, KTD4, KTD5
- **Files:** `bambu_cam.py`, `packaging/test_window.py`, `packaging/test_watch_app.py`
- **Approach:** Follow `camera.js` and `look.css` of the shared prototype. Replace the toolbar, chip, shadow levels and grain. Keep the X11 input region for the transparent margin.
- **Test scenarios:**
  - Each state shows its one name; a failed print shows "Failed at 58%" in the red tag.
  - No print: no bar and no print head. Paused and failed: grey tip. Failed: no print head.
  - No connection: the last picture is grey, and the retry text counts down. Print data lost alone: "Live", with no old facts.
  - 300 px and narrower: no temperatures and no job. The failure message has two lines.
  - Tab reaches each control in order, and each has a name. Arrows move, Shift moves by 1 px, + and − resize, Esc hides.
  - The window does not cover the corner it is anchored to when it changes size.
  - A saved place on a screen that is gone opens on an existing screen. Old `shadows` and `grain` keys are gone after start.
- **Verification:** `packaging/test_window.py` passes, and stills match the prototype at three sizes.

### U3. First run and printer settings

- **Goal:** A person goes from the first start to the first picture inside the window.
- **Requirements:** R4, R7, R21, R22, R29, R30, KTD2
- **Files:** `bambu_cam.py`, `packaging/test_setup.py`, `packaging/test_alerts.py`, `packaging/windows/test_tray.py`, `packaging/linux/test_restart.py`
- **Approach:** Follow `setup.js`. `Probe` tests with the saved certificate while the address is the same. `slicer_access_codes()` also returns the slicer that had each code, so that the hint names it. `main` makes the `App` first, and the `App` opens the setup page.
- **Test scenarios:**
  - One printer found fills the address. A saved slicer code fills an empty field and replaces an earlier slicer code when the printer changes. Without a saved code for the new printer, the field becomes empty. A typed code is never replaced.
  - Each error has its text and puts the focus on the field to correct.
  - A changed certificate needs **Trust and connect**, which trusts exactly the certificate that caused the warning. A third one gives the error again. **Cancel** keeps the old one. A new address accepts a new certificate.
  - **Save without a picture** shows after each error except the certificate. At the same address, it keeps the saved certificate.
  - Without a printer, no `Stream` or `Status` starts, and tray actions show the setup page.
  - First start has **Quit**; later visits have **Cancel**, which changes nothing. Esc does the same.
- **Verification:** `packaging/test_setup.py` passes.

### U4. Settings, tray menu and update pages

- **Goal:** All settings and the update are pages in the window, and the tray menu has only words that matter.
- **Requirements:** R4, R7, R21, R22, R26, R29, R30, KTD2
- **Files:** `bambu_cam.py`, `packaging/test_settings.py`, `packaging/test_watch_app.py`, `packaging/test_update.py`, `packaging/test_timelapse.py`, `packaging/test_steady.py`, `packaging/test_alerts.py`
- **Approach:** Follow `settings.js` and `words.js`. `App` keeps the rules; the pages only show state and call it.
- **Test scenarios:**
  - Right-click, Menu key and Shift+F10 open the settings; Done and Esc return to the earlier place and size, or hide the window again if it was hidden. Quit, hide and restart from a page keep the camera size.
  - Each setting works at once and is saved. During a print, a new video length or steady bed setting starts with the next print, and the page says so. **Off** ends an open video now, and the page says so.
  - The watcher setup keeps the present model until the new one passes its test.
  - Pictures leave the network only after the consent page. The focus there is on **Do not send**.
  - Update: question, download, failure and the Linux command are pages. A copy from source has no update check.
  - The tray menu has **Not a failure**, **Try again now** and **Update to X…** only while they are true.
- **Verification:** All listed tests pass.

### U5. Icons, tray states and notifications

- **Goal:** The desktop shows Bambu Cam in the drawings and words of `DESIGN.md`.
- **Requirements:** R4, R5, R21, R23, R24, KTD4
- **Files:** `bambu_cam.py`, `packaging/bambu-cam.svg`, `packaging/bambu-cam-small.svg`, `packaging/test_alerts.py`, `packaging/windows/test_tray.py`
- **Approach:** Draw the tray icon on whole pixels from the grids in `icons.js`. The notification title is the event, and its text is the print name. A picture notification uses a square from the middle.
- **Test scenarios:** Four states give four drawings and four tooltips at 16 to 32 px. Orange on a light bar has the dark edge. A light KDE desktop gets the dark drawing. A click on an update notification opens the update page while the window is hidden. A notification without a tray does not say "Click".
- **Verification:** Tests pass, and a click test runs with a real notification server.

### U6. Packages and installer

- **Goal:** Both packages contain the new files and the new words.
- **Requirements:** R21, R24, R28, KTD8
- **Files:** `build-deb.sh`, `build-windows.sh`, `packaging/bambu-cam.desktop`, `packaging/windows/bambu-cam.spec`, `packaging/windows/bambu-cam.iss`, `packaging/windows/`, `.github/workflows/`, `THIRD-PARTY.txt` or its source, `packaging/test_watch_package.py`
- **Approach:** Add `fonts/` with the licence to both packages. Add the installer pictures from the VD5 sign-off. Change both start checks that look for the old window title. The Windows workflow runs the new tests, starts on changes to `fonts/` and `DESIGN.md`, and uploads pictures of the camera window, first run, settings and update page for R28.
- **Test scenarios:** The built `.deb` holds the fonts and the licence, and its app loads B612. The Windows workflow finds the window of the first start.
- **Verification:** `build-deb.sh` runs here. The Windows build runs in CI.

### U7. Project rules

- **Goal:** A later agent follows the same procedure.
- **Requirements:** R19, R20
- **Files:** `AGENTS.md`, `internal/visual-decisions.md`
- **Approach:** `AGENTS.md` routes to one procedure file that states R9 to R18 and the use of `impeccable`.
- **Test expectation:** none; it is text only.
- **Verification:** Each of R9 to R18 has a rule in the file.

### U8. Evidence recipes

- **Goal:** Committed recipes show each changed surface, base beside head.
- **Requirements:** R21, R23
- **Files:** `packaging/evidence/`
- **Approach:** One recipe for each surface group: window states, first run, settings, tray and notifications. They replace `print_alerts.py`, `print_watcher.py`, `steady_bed.py` and `check_for_updates.py`, which drive the old dialogs and menus. Each recipe has a path for the old app and one for the new app. The installer has no offscreen still, and the pull request says why.
- **Test expectation:** none; the recipes are the check.
- **Verification:** `evidence.py` renders all recipes at base and head.

### Pull request 2: Website

Waits on: pull request 1 (merge order only). The owner merges it with the release that has the new app.

It is separate because it cannot merge until that release is ready: a merge publishes it (R25).

### U9. Website

- **Goal:** `docs/` is the "Workbench" with a live demo of the new window.
- **Requirements:** R3, R4, R7, R21, R22, R23, R25, R30, KTD1
- **Files:** `docs/`, `packaging/test_design.py`, `packaging/evidence/website.py`, `.github/workflows/windows.yml`
- **Approach:** Follow `website.html` and its files. The demo has the camera window only, without setup or settings. Keep the page description, share tags, canonical link, `CNAME` and the package key, but change the theme colour and the words that repeat the old title. The site has its own fonts with the licence, picture and video, and the video does not hold up the page. A website recipe makes the stills at 390 and 1440 px.
- **Test scenarios:**
  - Without JavaScript, all text, links and downloads work.
  - Phone and laptop widths have no sideways scroll, and the demo does not cover text at the end of the page.
  - The demo works with the keyboard. Less motion stops the video, the filament and the fades.
  - A footer that is taller than 85% of the screen scrolls as usual.
  - The colours equal `DESIGN.md`. The CC BY 4.0 credit is on the page. Nothing loads from `internal/`.
- **Verification:** Browser tests at phone and laptop widths, and `packaging/test_design.py`.

### U10. README and shared pictures

- **Goal:** GitHub and link previews show the same product.
- **Requirements:** R4, R21, R25, R27
- **Files:** `README.md`, `.github/readme/`, `docs/og.jpg`, `docs/icon.svg`, `RELEASING.md`
- **Approach:** Export the share picture and both buttons from the prototype. Use the new words and menu paths, and add the picture credit. Keep the three-line apt block and its indent, because `packaging/linux/test_apt.sh` reads it. `RELEASING.md` names each place with a file size.
- **Test expectation:** none; pictures and text only.
- **Verification:** No old term from the Words table is in the README. The pictures have the sizes that they replace.

---

## Verification Contract

| Check | Covers |
|---|---|
| `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_<name>.py` for each test, offscreen | U1 to U5 |
| `./build-deb.sh`, then `packaging/linux/test_restart.py` | U3, U6 |
| The command lookup of `packaging/linux/test_apt.sh` on the new README | U10 |
| The Windows workflow in CI | U6 |
| `packaging/evidence/evidence.py` at base and head | U8 and all visual rows |
| Browser tests of `docs/` at 390 and 1440 px, with and without JavaScript | U9 |

These tests hold old text, positions, colours or structure, so they change with the units:

- `packaging/test_alerts.py`: title and text order, "Lost contact", "Back in contact", menu items, setup stand-in.
- `packaging/test_watch.py` and `packaging/test_watch_app.py`: watcher dialog, menu items, message place and colour.
- `packaging/test_update.py`: `ask`, menu items, `AptDialog`.
- `packaging/test_timelapse.py` and `packaging/test_steady.py`: tooltip, red dot, menu items.
- `packaging/windows/test_tray.py`: position of the tray drawing.
- `.github/workflows/windows.yml`: the window title of the first start, in two steps.
- `packaging/linux/test_restart.py`: one exact line of `main`.

A changed test must still prove the function that it proved before (R7).

Not checked in this effort: Windows 10 and 11, a real phone, a screen reader, and browsers other than Chrome.

## Definition of Done

- Each unit meets its verification.
- No old dialog, right-click menu, green accent, shadow level or grain code is left.
- No old term from the Words table is in the app or, in the second pull request, in the README and on the website.
- Both pull requests are open, with stills base beside head and an evidence ledger.
- The website pull request says that it waits for the release (R25). The app pull request names the Windows Server pictures and the release notes that R28 needs.
- No abandoned or experimental code is left in the diff.

### Release check (R28)

On 2026-12-26 the owner judged the pictures of the app from the Windows Server build of 1.13.0 ([run 51906796311](https://github.com/98kb/bambu-cam/actions/runs/51906796311), artifact `app-pictures`) and accepted them. The owner also accepted the release notes, which list Windows 10 and 11 as not tested.
