---
title: Design-to-Print Agent Skill - Plan
type: feat
date: 2026-12-26
topic: design-to-print-skill
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Design-to-Print Agent Skill - Plan

## Goal Capsule

- **Objective:** A Bambu Cam user can give a model file to an AI agent on the same computer and get it ready to print with their own profiles, then let the agent watch the print and tell them only when something needs attention, while the user presses Print and decides every printer action.
- **Means:** a skill file that leads the dialogue and the watch, and one helper script for the steps that must be exact: find profiles, merge them, slice, name and open the file (KTD1, KTD2).
- **Product authority:** this Product Contract (owner-confirmed 2026-12-26). It depends on the agent connection, `internal/plans/2026-12-26-1600-feat-agent-connection-build-plan.md`, section `ce-section: work-relationships`. GUI automation of Bambu Studio and printer control are not active scope. The Product Contract wins on behavior; the KTDs win on mechanism.
- **Open blockers:** none. On 2026-12-26 the owner directed the build to assume that the three proofs of R24 pass. On 2026-12-27 proof 3 ran and passed; proofs 1 and 2 are not run. On 2026-12-27 the owner directed that the device check is also assumed to pass, and it is not run. The steps stay in Outstanding Questions, "R24 proofs", for a later check.
- **Stop conditions:** change this plan first when a later proof of R24 fails. Stop when a step needs a printer action or GUI automation.
- **Execution profile:** two pull requests. PR1 ships the skill in the app packages. PR2 tells users about it, and merges only when the release with PR1 is public.
- **Who finishes:** an agent builds PR1 and PR2. The device check, with the R24 proofs, is assumed to pass by owner direction (2026-12-27). The owner merges.

---

## Product Contract

### Summary

An agent skill that ships with Bambu Cam. It slices a model file with the Bambu Studio CLI and a profile the user chooses, opens the result in Bambu Studio for the user to finish and print, and then watches that print through the read-only Bambu Cam tools. It reports only alerts of that print and its end.

### Problem Frame

To print a model, the user must choose profiles, slice, check the result and start the print in Bambu Studio. Then they walk to the printer, or keep the camera window in view, to see how it goes. An agent can run the slicer and can read the print through the Bambu Cam agent connection. But it has no steps that keep each printer action with the user, and it cannot tell its own print from another print.

The agent cannot start, pause or stop a print anyway: since 2025 the firmware rejects these commands from software that Bambu has not signed, and Bambu Studio has no API that another program can drive. The CLI cannot paint, set per-object settings or map AMS slots.

<!-- ce-section: work-relationships -->
### How This Work Fits Together

This plan covers the design-to-print agent skill. The list below is the current understanding, not a committed roadmap.

- The agent connection, `internal/plans/2026-12-26-1600-feat-agent-connection-build-plan.md`. This skill **depends on** it for the job name, the print status, the alerts and the alert pictures.
  - The design-to-print agent skill (this plan).
  - GUI automation of Bambu Studio, for settings the CLI cannot set. **Still to decide**. This plan does not need it.

### Actors

- A1. The user: gives the model file, chooses the profiles, finishes the job in Bambu Studio, presses Print, and decides each pause or stop.
- A2. The agent: a program that reads skill files, such as Claude Code, on the same computer as Bambu Cam. It follows the skill.
- A3. Bambu Studio: its CLI slices; its window shows the sliced file and sends the print.
- A4. Bambu Cam: gives the print status, the alerts and, while Camera pictures is on, the pictures, through the four read-only tools.

### Key Decisions

- **Ships with Bambu Cam for all users, on Linux and Windows.** (session-settled: user-directed — chosen over owner-only and owner-first: the skill is a feature of the product.) Governs R22, R23.
- **The user chooses the profile before the skill slices.** (session-settled: user-directed — chosen over silent last-used profiles and an agent choice: the profile decides the print, so the user owns it.) Governs R2, R3.
- **Bambu Studio is where the user finishes the job; no GUI automation.** (session-settled: user-directed — chosen over GUI automation and a path only: the CLI cannot paint, set per-object settings or map AMS slots, and GUI automation is fragile.) Governs R8, R10.
- **A slicer problem stops the handoff.** (session-settled: user-approved — chosen over opening Bambu Studio anyway and offering a retry: a file the CLI rejects is not ready to print.) Governs R6.
- **A unique name links the file to the print, and the user confirms a mismatch.** (session-settled: user-directed — chosen over watching the next print and stopping on a mismatch: a reprint has the same name, and the user can change the name in the Print dialog.) Governs R7, R9, R12, R13, R14.
- **The watch reports only alerts and the end.** (session-settled: user-directed — chosen over progress reports and a confirm-only skill: the product is quiet until it matters.) Governs R16, R17.
- **Older alerts are ignored.** (session-settled: user-approved — chosen over marking them as from an earlier print: old alerts look like a problem with this print.) Governs R18.
- **The watch lasts only while the agent session is open, and the skill says so.** (session-settled: user-approved — chosen over saying nothing: Bambu Cam's own alerts stay the safety net.) Governs R15.
- **Pictures go only with alerts, and only while Camera pictures is on.** (session-settled: user-directed — chosen over also at the first layer and never: pictures go to the AI provider.) Governs R19, R20.
- **Read-only: no printer action, not even the light.** (session-settled: user-directed — chosen over any agent control, in the agent connection plan: only a missing control can stop an agent.) Governs R11, R21.
- **Slicing stays out of Bambu Cam.** (session-settled: user-directed — chosen over app code for slicing, in the agent connection plan: the agent runs the CLI itself.) Governs R4.
- **The skill starts from a model file and does not design parts.** (session-settled: user-approved — chosen over making a simple model from a description: design is a separate job.) Governs R1.
- **Skill-reading agents first.** (session-settled: user-approved — chosen over a pasteable prompt for other agents and Claude Code only: other agents still have the four tools.) Governs R23.
- **System profiles when the user has none.** The same choose-first rule applies, so a new user is not blocked. Governs R3.
- **Prove the risky facts before the build, on Linux.** (session-settled: user-directed — chosen over proving them during the build: name matching, opening the file and profile choice all depend on them; the owner chose to assume that Windows works the same.) Governs R24.

### Requirements

**Starting and slicing**

- R1. The skill starts from a model file that the user gives, in a format the Bambu Studio CLI accepts.
- R2. The skill suggests one set of the user's printer, process and filament profiles that match, with a reason, says how many profiles the user can choose from and shows them when the user asks, and slices only after the user chooses.
- R3. When the user has no matching user profiles, the skill shows matching system profiles under the rule of R2.
- R4. The skill slices with the Bambu Studio CLI, and the chosen user profiles keep the values that the user set.
- R5. When the input is a 3MF, the sliced file keeps its painting.
- R6. When the slicer reports a problem, such as a model too big for the plate or a filament that does not suit the plate, the skill tells the user in plain words what went wrong and what to do next, and does not open Bambu Studio.

**Handing off to Bambu Studio**

- R7. The skill gives each sliced file a unique name, so that two prints of the same model have different names.
- R8. The skill opens the sliced file in Bambu Studio without slicing it again; when that fails, it gives the user the path of the file.
- R9. The skill asks the user to keep the unique name in the Print dialog.
- R10. The skill does not set painting, per-object settings or AMS slots; it tells the user to do these in Bambu Studio.
- R11. The skill does no printer action and no GUI automation; the user presses Print.

**Confirming the print**

- R12. When a print starts with the unique name, the skill takes it as its print.
- R13. When a print starts with a different name, the skill asks "Is this the print I prepared?" and watches only after the user says yes.
- R14. When no print starts within a time limit, the skill asks the user whether to keep waiting, and does not wait forever.

**Watching**

- R15. Before it watches, the skill says in one line that it watches only while this session is open, and that Bambu Cam's own alerts still work if it stops.
- R16. The skill watches until the print ends, and reports only alerts and the end, with no progress reports.
- R17. The user can ask for the state of the print at any time during the watch.
- R18. The skill reports only alerts of its own print, from the time that print started, and ignores older alerts.
- R19. The skill shows a picture only with an alert, and only while Camera pictures is on.
- R20. The skill does not describe an alert picture as the current state of the print, because the picture can be older than the alert.
- R21. On trouble, the skill only tells the user; the user decides each pause or stop.

**Delivery**

- R22. The skill ships with Bambu Cam, and README and the website tell users on Linux and Windows how to add it to their agent.
- R23. README and the website say that the skill is for agents that read skill files, Claude Code first, and that other agents still use the four Bambu Cam tools without it.
- R24. Before the build, a real printer and Bambu Studio on Linux prove the three facts in Dependencies / Assumptions; if one is false, this plan changes first.
- R25. The words of the skill, README and the website use the names in the Words table of `DESIGN.md`.

### Key Flows

- F1. Prepare a print
  - **Trigger:** the user gives the agent a model file and asks to print it.
  - **Actors:** A1, A2, A3
  - **Steps:** the skill suggests one set of matching profiles and says how many there are; the user chooses; the CLI slices; the skill names the file and opens it in Bambu Studio; it asks the user to keep the name and to do painting, per-object settings and AMS slots there.
  - **Outcome:** the sliced file is open in Bambu Studio, or the user has its path, or the user knows what went wrong.
  - **Covered by:** R1 to R11
- F2. Confirm and watch the print
  - **Trigger:** the skill has handed off a file.
  - **Actors:** A1, A2, A4
  - **Steps:** the skill says how long it watches; it waits for a print; it matches the name or asks the user; it watches and reports alerts and the end.
  - **Outcome:** the user learns of each alert of their print and of its end, without walking to the printer.
  - **Covered by:** R12 to R21

### Acceptance Examples

- AE1. **Covers R6.** **Given** the model is too big for the plate, **when** the CLI slices, **then** the skill says that the model is too big and what to do next, and Bambu Studio does not open.
- AE2. **Covers R8.** **Given** Bambu Studio cannot open the file, **when** the skill hands off, **then** the user gets the path of the sliced file.
- AE3. **Covers R12, R13.** **Given** the user changed the name in the Print dialog, **when** that print starts, **then** the skill asks "Is this the print I prepared?" and watches only after yes; **after** no, it does not watch that print.
- AE4. **Covers R14.** **Given** the user never presses Print, **when** the time limit ends, **then** the skill asks the user and does not wait forever.
- AE5. **Covers R18.** **Given** a "Possible spaghetti" alert from an earlier print, **when** the skill watches a new print, **then** it does not report that alert.
- AE6. **Covers R19, R20.** **Given** Camera pictures is on and the camera was down, **when** an alert comes with an old picture, **then** the skill shows it as the picture at alert time, not as the print now.
- AE7. **Covers R19.** **Given** Camera pictures is off, **when** an alert comes, **then** the skill reports the alert with no picture.

### Success Criteria

- A user prints a model from a model file to the end of the print with no slicing step of their own, and walks to the printer only when the skill reports an alert.

### Scope Boundaries

**Deferred for later**

- GUI automation of Bambu Studio.
- A watch that continues after the agent session closes.
- Progress reports during the print, and a picture at the first layer.
- Access for an agent on another computer.

**Outside this product's identity**

- Any printer action by the agent, including the chamber light, start, pause and stop.
- Slicing inside Bambu Cam.
- Designing parts.

### Dependencies / Assumptions

- The agent connection is built: `print_status` gives the job name from `subtask_name`, and `print_alerts` gives numbered alerts with their time and, while Camera pictures is on, their picture.
- The three facts that R24 proves:
  - The name in the Print dialog reaches the printer as `subtask_name`. By default Bambu Studio adds "_plate_1".
  - Bambu Studio opens the sliced file without slicing it again.
  - User profiles slice after the skill merges them with their system parent profiles.
- Assumption: these three facts hold on Windows as on Linux. The owner chose not to prove them on a Windows computer.
- An alert picture is the newest frame at alert time, and can be old when the camera was down.

### Outstanding Questions

**Resolved in planning** (Product Contract unchanged; these answers are now KTDs)

- The install step and where the skill lives: KTD5.
- The time limit of R14: KTD7.
- How the skill finds and suggests profiles: KTD3.
- How the skill opens the file: KTD6.
- How the skill knows that its print started, for R18: KTD8.
- The website text follows `DESIGN.md` exactly and opens no visual decision: KTD10.

**R24 proofs** (assumed to pass by owner direction on 2026-12-26; proof 3 ran on 2026-12-27, proofs 1 and 2 are not run)

Each proof uses the printer and Bambu Studio on Linux. A print can stop while it heats: the proofs need only the job name. An agent session runs the CLI parts with the owner. The owner does each step in the Bambu Studio window and on the printer.

1. Proof 3, profiles. The agent merges the owner's chosen user printer, process and filament profiles with their system parent profiles into a temporary folder, per KTD2. It slices a small model with the CLI, with `--export-3mf` and without `--min-save`, to `~/proof.3mf`. The merged profiles go in a folder in the home folder, because the flatpak cannot see `/tmp`. Pass: the CLI exits 0, `result.json` gives return code 0, and one value that the owner set in a user profile, such as the layer height, is the same in the sliced file.
2. Proof 2, open. With Bambu Studio closed, the owner runs `flatpak run com.bambulab.BambuStudio ~/proof.3mf` (or `bambu-studio ~/proof.3mf` for a native install). Then the owner runs the same command again while Bambu Studio is open. Pass: each time, the file opens in the Preview tab with the sliced result and an active Print plate button, and Bambu Studio does not slice again. Write down what each run does.
3. Proof 1, job name. The owner presses Print plate, writes down the name that the Print dialog shows, keeps it and sends the print. When the printer shows Preparing, the owner reads the job name in the Bambu Cam window, or asks the agent for `print_status` and reads `job`. Then the owner stops the print on the printer. The owner prints the same file again, changes the name to `proof-2` and reads the job name again. Pass: the first name reaches the printer as the dialog showed it, and the second print shows `proof-2`. Write down each exact name, including any "_plate_1".

The device check is assumed to pass by owner direction (2026-12-27). When the owner runs the other steps later, write the results here, with the Bambu Studio version and the install type. A failed proof changes this plan (R24).

Results on 2026-12-27, Linux, Bambu Cam 1.15.0 (deb), Bambu Studio 2.9.2.65 (flatpak), with the installed skill helper and no printer:

- Proof 3, profiles: **pass.** The model was a 20 mm cube STL in the home folder. The profiles were the owner's user process "Pill Pod - 0.12mm @BBL A1 PETG Basic" (it inherits "0.20mm Standard @BBL A1" and sets the layer height to 0.12), the user filament "Pill Pod - Bambu PETG Basic @BBL A1", the system printer "Bambu Lab A1 0.4 nozzle" and the Textured PEI Plate. `slice` gave `Proof cube 1227-1815.3mf` with no `problem` in 2 s. In the sliced file, `layer_height` is 0.12, `wall_loops` is 4, the profile names are the chosen ones, the plate is Textured PEI Plate, and the G-code has 166 layers.
- AE1, model too big: **pass.** A 400 mm cube with the system A1 set gave the `problem` "The model is too big for the plate. Make it smaller in Bambu Studio, or choose a printer with a bigger plate." No sliced file was made.
- R1, formats (2026-12-28): **pass** for STL, OBJ and 3MF. A generated 20 mm cube with the system A1 set sliced from each format, with 100 layers and a height of 20 mm. A STEP file does not slice: the CLI answers "Unknown file format. Input file must have .stl, .obj, .amf(.xml), .gltf, .glb, .fbx extension." The CLI on Windows is not tested.
- R5, painting: **pass.** The models were 3MF projects of a 20 mm cube that Bambu Studio wrote, with the paint attributes added to the triangles in the file, not with the brushes in the window. The profiles were the system A1 set. With `paint_supports` on two triangles and `paint_seam` on one, the sliced file has the same three attributes. With `paint_color` for filament 2 on two triangles of a two-filament project, the sliced file has the same two attributes and both filaments, and the G-code changes to filament 2 49 times. The helper passes one filament, and the project kept its two. A 3MF that a person painted in Bambu Studio is not tested.
- Proofs 1 and 2, and AE2 to AE7: not run. They need a real printer, or the owner in the Bambu Studio window.

**Changes after the release of 1.15.0** (2026-12-27, by owner direction)

- R1: the skill offers STL, 3MF and OBJ, and asks the user to export a STEP file as STL or 3MF. In 1.15.0 it also offered STEP, which the Bambu Studio CLI cannot read.
- R2: the skill shows the suggested set and the number of choices, not each matching profile. A list of all profiles can be long, and the user can still see each choice.
- R18: the skill checks that "The print is not watched" is from its own print (KTD8).
- R16: the watch also ends when `print_status` shows the job as Finished or Failed, so that it stops when the end alert is lost (KTD9).
- R2, R3: a system printer preset matches only the profiles that name it. In 1.15.0 a printer with a 0.2, 0.6 or 0.8 nozzle also got profiles of the 0.4 nozzle (KTD3).
- R13: a print with the name of the job before the handoff is also a new print, so the skill asks about it.
- R19: the skill says that it shows a picture only with an alert, and that it does not call `camera_picture`. In 1.15.0 it listed that tool with no limit.

### Sources / Research

- `internal/plans/2026-12-26-1600-feat-agent-connection-build-plan.md`, `ce-section: work-relationships`: the place of this skill.
- `internal/plans/2026-12-26-1333-feat-agent-connection-plan.md`: the read-only rule, the firmware limit and the unproven job-name assumption.
- `bambu_cam.py`: the four tools and their answers; `print_alerts` has a `latest` field; alert pictures and their age.
- Bambu Studio CLI: https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage. Its `result.json` gives a return code per problem: -50 too big, -52 partly outside the plate, -61 plate and filament do not match, -5 a profile file it cannot read, -15 to -17 profiles that do not suit the printer (`src/libslic3r/Utils.hpp`). With no plate type, the CLI uses Cool Plate.
- Similar work: `DMontgomery40/bambu-printer-mcp` slices with the Bambu Studio CLI and controls printers in Developer Mode.

---

## Planning Contract

Product Contract preservation: changed: R24 — on 2026-12-26 the owner directed the build to assume that the proofs pass, so the build no longer waits on them. The Outstanding Questions deferred to planning are answered in place.

### Key Technical Decisions

- KTD1. **A skill folder with a skill file and one helper script.** `skills/design-to-print/SKILL.md` leads the dialogue and the watch (F1, F2). `skills/design-to-print/slicer.py` does the steps that must be exact. Chosen over a skill file only, where the agent merges profile JSON by itself: R4 needs an exact merge that a test can prove. Slicing stays out of the app (Key Decision "Slicing stays out of Bambu Cam", R4).
- KTD2. **The helper is one Python 3 file with the standard library only, and it writes JSON.** It has three commands: `profiles`, `slice` and `open`. Each one writes one JSON object to stdout, with `problem` set to a plain sentence when it fails. The merge follows `inherits` by name through the user presets and then the system presets of the same kind. The parent comes first, the child keys win, and `inherits` is removed. The merged presets go in a hidden `.design-to-print` folder in the folder of the sliced file, and the helper removes it after the slice, because the flatpak cannot see `/tmp`. With the flatpak, a model file outside the home folder gets a `problem` that tells the user to move it into the home folder. Linux desktops have `python3`. On Windows, when neither `py` nor `python` runs, the skill tells the user to install Python 3 from python.org.
- KTD3. **Profiles come from the Bambu Studio config folder, and the suggestion is the set used last.** The helper looks in `~/.config/BambuStudio`, then `~/.var/app/com.bambulab.BambuStudio/config/BambuStudio` (flatpak), and on Windows `%APPDATA%\BambuStudio`. User presets are in `user/<id>/{machine,process,filament}/`, and system presets are in `system/BBL/`. A printer preset matches when its `printer_model` is "Bambu Lab " plus the `printer` of `print_status`. When the printer is not connected, or its model is not a known Bambu Lab model, the helper lists all printer presets for the user to choose. A process or filament preset matches when its merged `compatible_printers` names the chosen printer preset or, for a user printer preset, a parent up to its system preset. The parent of a system preset does not count, because the 0.2 nozzle preset inherits the 0.4 nozzle preset. An empty list matches all printers. The suggestion is the set and the plate type that `BambuStudio.conf` selected last, with the reason "you used this set last in Bambu Studio". When that set does not match, the suggestion is the first match by name, and the reason says that. The plate type is part of the choice, because with no plate type the CLI uses Cool Plate (R2, R3).
- KTD4. **The unique name is the model name plus the date and time.** The form is `<model name> <MMDD-HHMM>`, for example `Bracket 1226-1430`. The sliced 3MF has this name and goes in the folder of the model file. When the file exists, the name gets `-2`, `-3`. A job matches when its name is the unique name, or the unique name plus `_plate_<N>`, the suffix that Bambu Studio adds by default (R7, R12). Proof 1 confirms the suffix.
- KTD5. **The app installs the skill folder, and the user links it into the agent.** The deb installs it at `/opt/bambu-cam/skills/design-to-print`, and the Windows installer at `{app}\skills\design-to-print`. For Claude Code the user runs one command. On Linux it is `ln -s /opt/bambu-cam/skills/design-to-print ~/.claude/skills/design-to-print`. On Windows it is `mklink /J "%USERPROFILE%\.claude\skills\design-to-print" "%LOCALAPPDATA%\Programs\Bambu Cam\skills\design-to-print"`. A link is chosen over a copy, so that each app update also updates the skill. A junction needs no administrator rights (R22).
- KTD6. **The helper opens the file with the Bambu Studio program and the file as its argument.** It finds `bambu-studio` on the PATH, then the flatpak `com.bambulab.BambuStudio`, then `%ProgramFiles%\Bambu Studio\bambu-studio.exe` on Windows. The same program slices. The helper starts it detached. The helper waits 5 seconds after the start. When no program is found, or the program exits with an error in those 5 seconds, the answer gives the file path (R8). Otherwise the answer is ok. Proof 2 shows what a running Bambu Studio does.
- KTD7. **The skill waits 30 minutes for a print, and checks for alerts every 2 minutes.** While it waits, it reads `print_status` every 30 seconds. After 30 minutes it asks the user whether to keep waiting (R14). While it watches, it reads `print_alerts` every 2 minutes. The watch runs in the foreground of the session. The skill waits with a shell wait that is shorter than the command time limit of the agent, such as `sleep 110` in Claude Code. The user interrupts the wait to ask a question (R17). Bambu Cam's own alerts stay faster (R15).
- KTD8. **The skill takes `latest` of `print_alerts` at the handoff, and reads only newer alerts of its job.** Right before it opens Bambu Studio, the skill reads `print_alerts` and keeps `latest`. During the watch it asks with `after` set to that number. For a print with another name it uses the start number of the job (below), because an earlier print can have that name too. It reports an alert only when the alert text is its job name, or starts with its job name and a comma, as "Connected again" does. Bambu Cam puts the job name in the alert text (R18). The alert "The print is not watched" has no job name. When the skill first sees a new job, it keeps `latest` as the start number of that job, and it reports this alert only when its number is higher, so that an alert of a print that still ran after the handoff is not reported.
- KTD9. **The watch ends at a "Finished" or "Failed at" alert of the job, or when `print_status` shows the job as Finished or Failed, another job, or Idle.** The skill reads `print_status` after each read of `print_alerts`, because Bambu Cam gives no end alert when it restarts and the print ends in that time. "No connection since" is an alert, and the watch continues after it (R16).
- KTD10. **The help in README and on the website follows the agent connection help and `DESIGN.md` exactly.** It adds one step with one command box for Linux and one for Windows, as the agent command boxes do (commit 4c777d4). It opens no visual decision under `internal/visual-decisions.md`. The change gets base and head stills from `packaging/evidence/website.py` (R22, R23).
- KTD11. **The help merges only when the release with the skill is public.** A merge to `main` publishes the website and README at once, but users get the skill only with the next release. This is the rule of the agent connection help (commit c5bee20).

### High-Level Technical Design

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent (SKILL.md)
    participant H as slicer.py
    participant S as Bambu Studio
    participant C as Bambu Cam tools
    U->>A: model file
    A->>C: print_status (printer)
    A->>H: profiles
    H-->>A: matching sets + suggestion
    A->>U: suggestion, reason, number of choices
    U->>A: chosen set + plate
    A->>H: slice
    H->>S: CLI slice (merged profiles)
    H-->>A: file + unique name, or problem
    A->>C: print_alerts (keep latest)
    A->>H: open
    H->>S: open file
    A->>U: keep the name, paint and map AMS here, press Print
    loop until a match or 30 min
        A->>C: print_status
    end
    loop until the end
        A->>C: print_alerts after=latest
        A->>U: alerts of this job only
    end
```

### Assumptions

- The R24 proofs pass: the owner directed this assumption on 2026-12-26. The KTDs that depend on them: KTD2 (proof 3), KTD6 (proof 2), KTD4 (proof 1).
- The plate type number in `BambuStudio.conf` maps to the names that `--curr-bed-type` takes. The build reads the map in the Bambu Studio source.
- Claude Code finds a skill through a symbolic link on Linux and a junction on Windows. The device check proves it.

### Scope Boundaries (planning)

- Not built: a check that the agent connection is on before the skill starts. The tools already answer with the steps to turn it on.
- Not built: a retry when the CLI fails. The Key Decision "A slicer problem stops the handoff" governs R6.
- Not built: a check of the Bambu Studio version. A failed slice already gives a problem in plain words. A version check becomes worth it only when a version is known to break the merge.

---

## Implementation Units

### PR1: The skill in the app packages

Waits on: PR #26 (the agent connection), merge order only.

### U1. Find, merge and suggest profiles

- **Goal:** `slicer.py profiles` gives the matching printer, process and filament presets and one suggested set with a reason.
- **Requirements:** R2, R3, R4
- **Dependencies:** none
- **Files:** `skills/design-to-print/slicer.py`, `packaging/test_skill.py`
- **Approach:** KTD2, KTD3. The input is the printer model name from `print_status`. The output lists user presets first and system presets only when no user preset matches. The merge writes the flattened presets to a temporary folder that the `slice` command uses.
- **Patterns to follow:** the stand-alone test scripts in `packaging/` with a usage line in the docstring, such as `packaging/test_relay.py`.
- **Test scenarios:** a fake config folder in a temporary directory.
  - A user process preset that inherits a system preset and sets the layer height: the merged preset has that layer height and the other system keys, and has no `inherits`.
  - A chain of two parents: the nearest parent wins over the far one.
  - A printer "X1 Carbon" with user presets for the X1 Carbon and the P1S: only the X1 Carbon set is listed.
  - No user preset matches: the system presets are listed.
  - A user printer preset that inherits a system printer preset: the system process and filament presets of that printer are listed.
  - An unknown printer model: all printer presets are listed.
  - A model file outside the home folder with the flatpak: `problem` tells the user to move it.
  - `BambuStudio.conf` selected a matching set: that set and its plate type are the suggestion, with the reason "you used this set last".
  - The set selected last does not match: the first match by name is the suggestion, and the reason says so.
  - No config folder exists: `problem` says that Bambu Studio is not found and what to do.
  - A parent preset is missing: `problem` names the preset.
- **Verification:** each scenario passes on Linux and in the Windows CI.

### U2. Slice, name and open

- **Goal:** `slicer.py slice` gives a sliced 3MF with a unique name or a plain problem, and `slicer.py open` opens it or gives its path.
- **Requirements:** R4, R5, R6, R7, R8
- **Dependencies:** U1
- **Files:** `skills/design-to-print/slicer.py`, `packaging/test_skill.py`
- **Approach:** KTD4, KTD6. The CLI flags are the ones in Sources: `--load-settings`, `--load-filaments`, `--curr-bed-type`, `--slice 0`, `--export-3mf`, with no `--min-save`, so that a 3MF keeps its painting (R5) and the user can edit the file in Bambu Studio (R10). The return codes of `result.json` map to plain sentences that say what to do next:
  - -50: the model is too big for the plate.
  - -52: part of the model is outside the plate.
  - -61: the filament does not suit the plate type.
  - -5: Bambu Studio cannot read the profiles.
  - -15 to -17: the profiles do not suit this printer.
  - Other codes: the `error_string`, and that the user can open the model in Bambu Studio to see the problem.
- **Test scenarios:** a fake CLI, a small script that writes `result.json` and the output file.
  - Return code 0: the answer has the file path and the unique name, and the CLI got the merged presets and the plate type.
  - Covers AE1. Return code -50: `problem` says that the model is too big and what to do, and no file path is given.
  - Return codes -52, -61, -5 and -16: each gives its sentence.
  - An unknown code: `problem` has the `error_string`.
  - The CLI exits with no `result.json`: `problem` says that the slice failed.
  - Two slices of one model in one minute: the second name ends in `-2`.
  - A 3MF input: the CLI command has no `--min-save`.
  - Covers AE2. `open` finds no program: the answer gives the file path.
  - `open` finds a program that keeps running: the answer is ok after 5 seconds.
  - `open` finds a program that exits with an error at once: the answer gives the file path.
- **Verification:** each scenario passes on Linux and in the Windows CI.

### U3. The skill file

- **Goal:** `SKILL.md` takes the agent through F1 and F2 with the helper and the four tools.
- **Requirements:** R1, R2, R3, R6, R8 to R21, R25
- **Dependencies:** U1, U2
- **Files:** `skills/design-to-print/SKILL.md`
- **Approach:**
  1. The frontmatter has `name: design-to-print` and a description that names a model file and printing with Bambu Cam.
  2. Prepare (F1): read `print_status` and run `profiles`. Show the suggested set as one line each for printer, process, filament and plate type, with the reason and the number of choices. The user says yes, or names the line to change, and the skill lists the matches for that line. It slices only after a yes. Then run `slice`, keep `latest` of `print_alerts` (KTD8), run `open`. Then tell the user to keep the name, and to do painting, per-object settings and AMS slots in Bambu Studio (R9, R10).
  3. Confirm (F2): the one line of R15, then KTD7 and KTD4 to match the job. At the handoff the skill keeps the job name of `print_status`, so that only a new job starts the match. For another name it asks the question of R13. After no, it waits again for its job, and the 30-minute limit continues. After no to the question of R14, it stops and says that it does not watch and that Bambu Cam's own alerts still work.
  4. Watch: KTD7, KTD8 and KTD9. Show an alert picture only when it comes, and call it the picture at alert time (R19, R20). Answer a question about the print with `print_status` and continue (R17). At the end, say in one sentence that the print is Finished, Failed at N%, or ended with no alert, and that the watch is over.
  5. A rule section: no printer action, no GUI automation, on trouble only tell the user (R11, R21).
  6. The words follow the Words table of `DESIGN.md` (R25).
- **Test expectation:** none in code: the file is instructions. The device check proves it.
- **Verification:** the device check in the Verification Contract.

### U4. Ship the skill folder in both packages

- **Goal:** the deb and the Windows installer install `skills/design-to-print`.
- **Requirements:** R22
- **Dependencies:** U3
- **Files:** `build-deb.sh`, `build-windows.sh`, `.github/workflows/windows.yml`
- **Approach:** KTD5. `build-deb.sh` installs the folder under `$OPT/skills/`. `build-windows.sh` copies it into `$APP/skills/`, and the Inno Setup line that copies `{#AppDir}\*` already takes it. The Windows workflow runs `packaging/test_skill.py`.
- **Execution note:** packaging; prove it with the built packages, not with unit tests.
- **Test expectation:** none in code: the packages are the proof.
- **Verification:** the deb lists `opt/bambu-cam/skills/design-to-print/SKILL.md` and `slicer.py`. The Windows CI build has `skills\design-to-print` in the app folder, and the test step passes.

### PR2: Tell users about the skill

Waits on: PR1, merge order only. PR #27 (the agent connection help), needed before this group can start, because the new step goes below its step. The public release with PR1, before this group merges (KTD11).

This group is a separate PR because it cannot merge until the release with PR1 is public.

### U5. README and website help

- **Goal:** README and the website tell users on Linux and Windows how to add the skill, and which agents it is for.
- **Requirements:** R22, R23, R25
- **Dependencies:** U4
- **Files:** `README.md`, `docs/index.html`, `packaging/evidence/website.py`
- **Approach:** KTD5, KTD10. In README, a short part below the agent connection help: what the skill does, the Linux and the Windows command, that Python 3 is needed on Windows (KTD2), and that the skill is for agents that read skill files, Claude Code first, while other agents still use the four tools (R23). On the website, one line, one command box for Linux and one for Windows in the agent step, and the Python 3 note for Windows. The evidence recipe renders the new step.
- **Test expectation:** none in code. `packaging/test_design.py` still passes, and the stills show the change.
- **Verification:** base and head stills in the PR body. The commands in the text are the ones in KTD5.

---

## Verification Contract

| Check | Command or step | Proves |
|---|---|---|
| Helper tests, Linux | `python3 packaging/test_skill.py` | U1, U2 |
| Helper tests, Windows | the `packaging/test_skill.py` step in `.github/workflows/windows.yml` | U1, U2 on Windows |
| Deb contents | `./build-deb.sh`, then `dpkg -c` on the deb | U4 |
| Design values | `python3 packaging/test_design.py` | U5 keeps the design values |
| Website stills | `packaging/evidence/website.py` (its docstring has the commands) | U5 |
| Device check (owner, Linux) | link the skill, give Claude Code a small model, choose a set, check the file in Bambu Studio, press Print, see the match, stop the print and see the "Failed at" report | U3, AE3 to AE7 on a real printer |

Windows stays "check on the device": the owner chose to assume that it works the same.

---

## Definition of Done

- The R24 proofs are assumed by owner direction (2026-12-26).
- U1 to U4 are in PR1, and the helper tests pass on Linux and in the Windows CI.
- The device check on Linux is assumed to pass by owner direction (2026-12-27).
- U5 is in PR2 with base and head stills, and PR2 merges only after the release.
- No code from a dropped approach stays in the diff.
