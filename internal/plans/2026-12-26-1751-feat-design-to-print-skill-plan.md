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
- **Product authority:** this Product Contract (owner-confirmed 2026-12-26). It depends on the agent connection, `internal/plans/2026-12-26-1600-feat-agent-connection-build-plan.md`, section `ce-section: work-relationships`. GUI automation of Bambu Studio and printer control are not active scope.
- **Open blockers:** none for planning. The build waits on the proofs in R24.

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
- R2. The skill shows the user's printer, process and filament profiles that match, suggests one set with a reason, and slices only after the user chooses.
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
  - **Steps:** the skill shows matching profiles and suggests one; the user chooses; the CLI slices; the skill names the file and opens it in Bambu Studio; it asks the user to keep the name and to do painting, per-object settings and AMS slots there.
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

**Deferred to Planning**

- How the user adds the skill to their agent: the install step for Claude Code and where the skill file lives.
- The time limit of R14.
- How the skill finds the profiles that match the model and printer, and what reason it gives for its suggestion.
- How the skill opens the file in a running Bambu Studio, on Linux (including the flatpak) and on Windows.
- How the skill knows that its print started, so that R18 ignores older alerts.
- Whether the website text opens a visual decision under `internal/visual-decisions.md`, or follows `DESIGN.md` exactly.

### Sources / Research

- `internal/plans/2026-12-26-1600-feat-agent-connection-build-plan.md`, `ce-section: work-relationships`: the place of this skill.
- `internal/plans/2026-12-26-1333-feat-agent-connection-plan.md`: the read-only rule, the firmware limit and the unproven job-name assumption.
- `bambu_cam.py`: the four tools and their answers; `print_alerts` has a `latest` field; alert pictures and their age.
- Bambu Studio CLI: https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage. Its `result.json` gives a return code per problem: -50 too big, -52 partly outside the plate, -61 plate and filament do not match, -5 incompatible profile. With no plate type, the CLI uses Cool Plate.
- Similar work: `DMontgomery40/bambu-printer-mcp` slices with the Bambu Studio CLI and controls printers in Developer Mode.
