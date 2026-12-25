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
- **Open blockers:** None. The owner signed off VD1 to VD6 by 2026-12-26, so implementation planning can start (R14).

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

**Deferred to Planning**

- How do the app and the website share the values in `DESIGN.md` so that they do not drift apart again?
- Which existing tests hold menu text, banner position or colours that the signed-off design changes?
- What does the app do with a saved setting whose choice was removed under R26?
- How does the work reach `main` in reviewable parts while R25 holds?

### Sources / Research

- `bambu_cam.py`: `CamWidget` (camera window), `SetupDialog`, `WatcherDialog`, `AptDialog`, `SETUP_STYLE` (dialog style) and `fill_menu` (both menus). All app surfaces are in this file.
- `docs/style.css`, `docs/index.html` and `docs/widget.js`: the website, its six colour variables and the demo.
- `build-deb.sh` and `packaging/windows/bambu-cam.spec`: each new asset file, such as a font, must be added to both packages.
- `packaging/evidence/evidence.py`: renders before and after stills of the real app under Xvfb. It can also serve the comparison in R16.
- `packaging/test_watch_app.py`, `packaging/test_update.py`, `packaging/test_timelapse.py`, `packaging/test_watch_package.py` and `packaging/windows/test_tray.py`: hold interface text, positions or colours.
- Earlier rules that R8 covers are in the Key Decisions sections of the five plans in `internal/plans/` dated 2026-12-21 to 2026-12-23.
- `RELEASING.md`: the release steps that R25 depends on.
