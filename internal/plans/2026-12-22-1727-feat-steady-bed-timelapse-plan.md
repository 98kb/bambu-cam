---
title: Steady Bed Timelapse - Plan
type: feat
date: 2026-12-22
topic: steady-bed-timelapse
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Steady Bed Timelapse - Plan

## Goal Capsule

- **Objective:** A timelapse that Bambu Cam makes of an A1 or A1 mini print shows the bed and the object steady, with no added print time.
- **Means:** Post-processing of the camera frames that the app already captures. The app does not command the printer.
- **Product authority:** The repository owner confirmed the scope on 2026-12-22. Other printer models and crop or zoom on the object are not active scope.
- **Open blockers:** None.
- **Execution profile:** One pull request from `trunk/steady-bed-timelapse` to `main`. Units U1-U6 land in order on that branch.
- **Authority:** The Product Contract wins on behavior. The KTDs win on mechanism. An implementer stops and reports when a test shows that a settled Key Decision cannot work.
- **Stop conditions:** Stop when the synthetic tests show that the bed tracker cannot find a moving textured bed (U1), or when Move frames cannot keep today's frame size.
- **Product Contract preservation:** Product Contract unchanged. The Deferred to Planning questions are answered in the Planning Contract.

---

## Product Contract

### Summary

The **Timelapse** menu gets a *Steady bed* setting, for the A1 and A1 mini only, with the choices *Off*, *Pick frames* and *Move frames*.
*Pick frames* is the default. It keeps the frames where the bed is closest to a reference position, and it does not change them. The reference position changes only when the bed's working area changes.
*Move frames* first picks in the same way, then shifts each frame so that the bed lines up.
Both modes drop frames they cannot steady, and fall back to the normal video when too many are dropped.

### Problem Frame

On the A1 and A1 mini the bed moves front to back during printing.
Each timelapse frame catches the bed at a different position, so the object shakes across the video.
The printer's own smooth timelapse moves the bed to one position before each photo, but it adds print time, saves to the SD card, and does not work with the "by object" print order.

### Key Decisions

- **Watch only, do not command the printer** (session-settled: user-directed — chosen over the printer's smooth timelapse: it adds print time, saves to the SD card and does not support "by object" print order). Governs R5, R7.
- **Offer two steady modes** (session-settled: user-directed — chosen over offering only *Pick frames* or only *Move frames*: the user wants both). Governs R1, R5, R7.
- **Pick frames is the default** (session-settled: user-approved — chosen over *Off* and *Move frames*: videos get steadier with no user action, and in the worst case a video is as shaky as today). Governs R2.
- **Move frames drops a frame it cannot align** (session-settled: user-approved — chosen over keeping it unmoved or reusing the last alignment: the video stays steady). Governs R8.
- **Pick frames drops a frame when the bed is far in the full window** (session-settled: user-approved — chosen over keeping the closest frame: a multi-color print would jump at many filament changes). Governs R12.
- **A video that cannot be steadied is saved unmoved, with one notification** (session-settled: user-approved — chosen over a silent unmoved video or a very short aligned video: a print cannot be repeated, so its video must not be lost). Governs R9.
- **Filament-change drops do not count toward the half limit** (session-settled: user-approved — chosen over counting all dropped frames: a print with many filament changes would lose its steady video). Governs R9.
- **Move frames picks before it moves** (session-settled: user-approved — chosen over moving every frame as captured or a maximum cut: a deep object would otherwise lose most of the picture). Governs R7.
- **Frames can come from a wider time window** (session-settled: user-approved — chosen over the normal window: short prints would get little or no steadying, and uneven time is harder to see than shake). Governs R5.
- **One jump when the bed's working area changes** (session-settled: user-approved — chosen over one position for the full video: in "by object" order, aligning a far object would cut a large part of every frame). Governs R11.
- **The setting is shown only for the A1 and A1 mini.** On the X1, P1 and other models the bed only moves down, so there is nothing to correct. Governs R1.

### Requirements

**Setting**

- R1. When the connected printer is an A1 or A1 mini, the **Timelapse** menu has a *Steady bed* choice of *Off*, *Pick frames* and *Move frames*. For other models and unknown models, the choice is not shown.
- R2. *Pick frames* is the default. The app remembers the choice.
- R3. A change to *Steady bed* during a print applies from the next print, as a length mode change does.
- R4. *Steady bed* works with both length modes, *Same length* and *Longer for longer prints*.
- R10. When `ffmpeg` is missing, *Steady bed* cannot be selected, in the same way as the length modes (timelapse plan R15).

**Pick frames**

- R5. For each frame that the video keeps, the app chooses the camera frame where the bed is closest to a reference position, from a time window wider than the capture interval. The app does not change the chosen frame.
- R11. The reference position changes only when the bed's working area changes, for example when the printer moves to another object in "by object" order. The video then jumps once.
- R6. When no frame in the window shows the bed clearly, the app keeps the frame it keeps today, with no message.
- R12. When the bed is far from the reference position in every frame of the window, for example during a filament change, the app drops that video frame.

**Move frames**

- R7. The app first chooses frames as in R5, R11 and R12, then shifts and scales each chosen frame so that the bed lines up with the reference position. The cut is the same for the full video, and the video keeps today's frame size.
- R8. The app drops a frame in which it cannot find the bed.

**Both modes**

- R13. A video with dropped frames (R8, R12) can be shorter than its length mode gives.
- R9. The app saves the video as *Off* would in two cases: *Move frames* cannot find the bed in more than half of the frames that it chose (R8), or, in either mode, the kept frames give a video shorter than 1 second. Frames that R12 drops do not count toward the half limit. One system notification says that the video is not steady, with the reason. If the video is also incomplete, the same notification gives both reasons.

### Acceptance Examples

- AE1. **Covers R5.** Given *Pick frames* on an A1, when a print with a wide object finishes, then the bed is at about the same place in most frames, and each frame is a full camera picture.
- AE2. **Covers R6.** Given *Pick frames*, when the print head covers the bed for one full window, then the video keeps the normal frame and no notification shows.
- AE3. **Covers R1.** Given an X1 or P1, when the user opens the **Timelapse** menu, then there is no *Steady bed* choice.
- AE4. **Covers R3.** Given *Off* during a print, when the user selects *Move frames*, then the video of that print is not steadied and the next print's video is.
- AE5. **Covers R8.** Given *Move frames*, when the bed cannot be found in 20 of 900 frames, then those 20 frames are dropped and the video is steady.
- AE6. **Covers R9.** Given *Move frames* and a dark chamber, when a 10-hour print finishes, then the unmoved video is saved and one notification says that it is not steady.
- AE7. **Covers R5.** Given *Pick frames* and *Same length*, when a 30-minute print finishes, then its video is steadier than today's video of the same print.
- AE8. **Covers R7.** Given *Move frames*, when a print of a deep object finishes, then the video loses only a small strip at the edges, and the edges do not flicker.
- AE9. **Covers R7, R11.** Given *Move frames* and "by object" order with two objects at the front and back of the plate, when the print finishes, then each object is steady, the video jumps once between them, and the cut stays small.
- AE10. **Covers R12, R13.** Given *Pick frames* and a multi-color print on an A1 with an AMS lite, when the print finishes, then the video does not jump at the filament changes, and those changes play slightly faster.

### Success Criteria

- A *Pick frames* video of an A1 print shakes visibly less than today's video of the same print.
- In a *Move frames* video, the bed does not visibly move. Only parts far from the bed can still move a little, because the camera views the bed at an angle.

### Scope Boundaries

- Crop and zoom on a small or off-center object.
- *Steady bed* for the X1, P1, H2D or other models.
- Saving the unmoved video as well as the steady one.
- Any printer command, such as parking the bed before a frame.
- A setting for the half limit in R9.
- A notification when *Pick frames* keeps a frame that it could not steady (R6).

### Dependencies / Assumptions

- The existing timelapse (`internal/plans/2026-12-21-1744-feat-automatic-timelapse-plan.md`) stays as it is. All its rules apply, including its R12, R17 and R20.
- Unverified assumption: the A1 camera gives about one picture per second. The code does not state the rate.
- While the widget is hidden, the app decodes at most one frame per second (`bambu_cam.py:76`). *Pick frames* then has fewer frames to choose from.
- The bed detection in *Pick frames* runs during the full print. Its processor use must stay small enough for a laptop to run a long print.
- The app does not turn on the chamber light. In a dark chamber, both modes find the bed less often, and R6 and R9 apply.

### Outstanding Questions

**Answered in planning**

- How the app measures the bed position: KTD2, KTD3.
- How the app selects the reference position and tells R11 from R12: KTD4.
- The size of the time window in R5: KTD5.
- Candidate-frame storage and *Same length* thinning: KTD6. The app keeps the *Off* frame for each video frame until the video is saved, also when R8 or R12 drops it, because the R9 fallback needs it.
- The R9 notification title and text: KTD8.

### Sources / Research

- Model from serial: `bambu_cam.py:2008-2009` (`"030"` A1 mini, `"039"` A1), lookup at `bambu_cam.py:2044`.
- A1 uses the JPEG stream on port 6000: `bambu_cam.py:12`, `README.md:130`.
- Capture interval and *Same length* thinning: `bambu_cam.py:509`, `bambu_cam.py:564-575`, `bambu_cam.py:593`.
- Frames are JPEG files until the `Saver` encodes them with `ffmpeg`: `bambu_cam.py:780`, `bambu_cam.py:815`.
- "Timelapse incomplete" notification pattern: `bambu_cam.py:1856-1857`.
- **Timelapse** menu: `bambu_cam.py:70`, `bambu_cam.py:1978-1989`.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Pure Python and Qt, no new library.** The tracker reads each JPEG at a small size through `QImageReader.setScaledSize`, so libjpeg decodes at 1/8 scale in C++. Python then works on about 64 x 36 gray pixels. Rejected: numpy or OpenCV. Both need new pins in `packaging/requirements.txt`, `packaging/windows/requirements.txt`, the PyInstaller spec and the .deb, for a problem that fits in a few thousand pixels.
- KTD2. **The bed position is the 2-D shift of the moving part of the picture.** The tracker keeps a slow running average of the small gray frames. The fixed parts of the printer cancel out in "frame minus average", so what is left is mostly the bed, the object and the head. The tracker finds the shift `(dx, dy)` that best matches this residual to an anchor residual. It searches coarse-to-fine: all shifts up to about 30 % of the frame at half size, then plus or minus one pixel at full size, with a parabola for sub-pixel precision. Positions are fractions of the frame width and height. Rejected: a fixed bed-edge detector, which needs the camera geometry that we cannot verify without an A1.
- KTD3. **When the bed is "found".** The bed is found when the residual has enough contrast and the best match is clearly better than the median match over all shifts. In a dark chamber or under the head, neither holds. The anchor is the first residual with enough contrast after a warm-up of the running average. The anchor is replaced, at most every 5 minutes, by a found frame whose shift rounds to zero. The tracker stores that frame's measured sub-pixel shift as the anchor offset and adds it to every later shift, so the coordinates do not drift. The tracker measures at most one frame per second of printing (R5 Dependencies: processor use), on the GUI thread. One measurement, decode included, takes under 40 ms on the developer machine.
- KTD4. **Reference position and working area.** The reference is the median of the found positions in the first 10 found frames. The app also keeps the median of the found positions of the last 2 minutes of printing. When that recent median stays more than `FAR` from the reference for 3 minutes of printing, it becomes the new reference (R11). A shorter move away, such as a filament change, does not change the reference, and its windows are dropped (R12). `FAR` is 6 % of the frame width.
- KTD5. **The window.** Each video frame has a window of two capture intervals, centered on the time when *Off* would take its frame. Two windows overlap, so a candidate can serve either. A frame is chosen once: a later video frame only takes a later camera frame. The window is decided when it ends, one interval after the *Off* frame.
- KTD6. **Candidate storage.** For each open window, the app holds candidates in memory, as JPEG bytes. Two windows are open at most. The half before the due time is also the half after it of the window before, and a chosen frame must come later than the frame that window chose. So that half keeps each frame within FAR that is nearer than all later ones, in time order, and the window takes the first one later than the last chosen frame. The half after the due time starts after the window before has ended, so it keeps only its nearest frame. At the end of a window, the app writes the chosen frame next to the *Off* frame as `<number>-steady.jpg` (only when it is a different camera frame), and appends one line to `steady.jsonl`: the frame number, the outcome (`pick`, `keep`, `far`) and the shift from the reference. The *Same length* thinning deletes the steady file with its *Off* frame. Disk use is at most twice today's. `Clip.load` ignores the steady files when it lists frames, and reads `steady.jsonl`. A window with no line, after the app was killed, counts as `keep`.
- KTD7. **Move frames runs in the Saver.** The cut must be the same for the full video, so the app knows it only at the end. The `Saver` thread takes the largest shift of the kept frames, which is at most `FAR` by KTD4, and crops each frame by the same zoom, centered on the frame's shift, then scales it back to the original size with `QImage` (safe off the GUI thread). A window with outcome `keep` has no found bed, so in *Move frames* it is an R8 drop. R9 counts those drops against the frames the mode chose (all windows except `far`).
- KTD8. **The R9 notification.** Title `Timelapse not steady`. Text `<print name>: <reason>`, where the reason is `The bed was hard to see in most pictures.` (R8 half limit) or `Too few steady pictures for a video.` (shorter than 1 second). When the video is also incomplete, the text adds ` The video is also incomplete: <reason>.`, and no second notification shows.
- KTD9. **The model comes from the status report.** Every report carries `_model` (`bambu_cam.py:459`). The app keeps the last model it saw. The menu shows *Steady bed* only for `A1` and `A1 mini` (R1). A new video gets steadying only when its first report names one of these models, and keeps the mode it started with (R3).

### High-Level Technical Design

```mermaid
flowchart LR
    F[Camera JPEG] --> T[Timelapse.frame]
    T --> C[Clip.offer]
    C -->|due time| O[Off frame N.jpg]
    C -->|at most 1/s, steady on| B[BedTracker: small gray, residual, shift search]
    B -->|position or none| W[Windows: best 2 candidates each]
    W -->|window ends| S[N-steady.jpg + steady.jsonl line]
    O --> V[Saver]
    S --> V
    V -->|R9 check| X{steady?}
    X -->|yes| M[Pick: chosen frames / Move: crop + scale]
    X -->|no| P[Off frames + one notification]
```

Window outcome (KTD5, R5, R6, R12):

| Candidates in the window | Outcome | *Pick frames* | *Move frames* |
|---|---|---|---|
| At least one found within `FAR` of the reference | `pick` | nearest frame | nearest frame, shifted |
| Found, but all farther than `FAR` | `far` | dropped (R12) | dropped (R12), not counted for R9 |
| None found, or no reference yet | `keep` | *Off* frame (R6) | dropped (R8), counted for R9 |

### Assumptions

- The A1 camera gives about one picture per second, and the moving bed has enough texture (the PEI plate, the object) to match. The synthetic tests prove the mechanism, not the real camera. Tuning of `FAR`, the found threshold and the 3-minute switch on a real A1 stays "check on the device".
- A filament change on an A1 with an AMS lite takes less than 3 minutes of printing.
- The A1 reports `RUNNING` during its start sequence (leveling, purge line). The first 10 found frames can then set a reference away from the object, and windows are `far` until the R11 switch about 3 minutes later. Check on the device.

### Risks

| Risk | Mitigation |
|---|---|
| The tracker locks on the moving head, not the bed | The head is small next to the bed; the found test rejects weak matches; R6 and R9 keep a video in the worst case |
| The anchor ages as the object grows | KTD3 refreshes it with a zero-shift frame |
| The GUI stutters during the shift search | At most one search per second, within the KTD3 time budget |

---

## Implementation Units

### U1. Bed tracker

**Goal:** Measure the bed position in a JPEG, or say that the bed is not found.
**Requirements:** R5, R6, R8. KTD1, KTD2, KTD3.
**Dependencies:** None.
**Files:** `bambu_cam.py` (new `BedTracker` in the timelapse section), `packaging/test_steady.py` (new).
**Approach:**
1. Decode at a small size with `QImageReader` on a `QBuffer`, gray, width 64.
2. Update the running average and form the integer residual.
3. Coarse-to-fine shift search against the anchor, with a sub-pixel parabola.
4. Found test, anchor set and anchor refresh.
**Patterns to follow:** The pure rule classes `Timelapse` and `Alerts`: no Qt signals, the caller gives the input.
**Test scenarios:**
- A textured bed on a fixed background, moved by known shifts: the measured shift is within 1.5 % of the frame of the true shift.
- A dark frame (all near black): not found.
- A frame equal to the running average (nothing moves): not found.
- A head-sized textured block moving over a still bed does not give a large bed shift.
- After many anchor refreshes on a bed that does not move, the measured position stays within 1.5 % of the start position.
**Verification:** The tests pass, and one measurement meets the KTD3 time budget.

### U2. Windows, reference and outcomes

**Goal:** Choose the steady frame for each video frame and record the outcome.
**Requirements:** R5, R6, R11, R12, R13. KTD4, KTD5, KTD6.
**Dependencies:** U1.
**Files:** `bambu_cam.py` (`Clip`: steady mode, `offer`, thinning, `load`, new `end`), `packaging/test_steady.py`.
**Approach:**
1. `Clip` takes a `steady` mode (`off`, `pick`, `move`, default `off`), stored in `clip.json`.
2. In `offer`, with steady on, measure at most once per second of printing, then feed the open windows.
3. Close a window when printing passes its end; write the steady file and the `steady.jsonl` line.
4. `Timelapse.finish` calls `clip.end()` to close the open windows before `done`.
5. The thinning deletes `<n>-steady.jpg` with `<n>.jpg`. `load` lists only `<n>.jpg` and reads the outcomes.
**Patterns to follow:** `Clip.offer` error handling: a write error sets `clip.error`.
**Test scenarios:**
- Covers AE1. A bed that moves back and forth: most kept frames are within `FAR` of the reference, and each is a camera frame unchanged.
- Covers AE2. The bed hidden for a full window: outcome `keep`, the *Off* frame is the video frame.
- Covers AE10. A 2-minute move far away: those windows are `far`, and the reference does not change.
- Covers AE9. The bed moves to a new working area for 10 minutes: one reference change, then `pick` again.
- No camera frame is chosen twice.
- *Same length* thinning on a long print deletes steady files with their *Off* frames.
- `Clip.load` after a kill gives the same *Off* frames and the outcomes written so far.
**Verification:** The tests pass. `packaging/test_timelapse.py` passes unchanged.

### U3. Saver: steady video, Move frames and R9 fallback

**Goal:** Encode the steady video, or the *Off* video with one notification.
**Requirements:** R7, R8, R9, R13. KTD7, KTD8.
**Dependencies:** U2.
**Files:** `bambu_cam.py` (`Clip` video list, `Saver`, `App.on_saved`), `packaging/test_steady.py`.
**Approach:**
1. `Clip` gives the video frames as `(path, shift or None)` and the R9 reason, from `picked()` and the outcomes.
2. `Saver._encode` crops and scales each *Move frames* frame with `QImage`, then writes JPEG to `ffmpeg`.
3. `Saver` keeps the R9 reason. `App.on_saved` shows one notification with both reasons when needed.
**Patterns to follow:** `App.on_saved` and `notify_timelapse`.
**Test scenarios:**
- Covers AE5. *Move frames*, 20 of 900 windows `keep`: 880 frames, all with the bed at the same place.
- Covers AE6. *Move frames*, all windows `keep`: the *Off* video is saved, with reason "hard to see".
- Covers AE8. A video with shifts up to `FAR`: the frame size is today's, and the cut is the same in every frame.
- Kept frames under 30: the *Off* video, with reason "Too few steady pictures".
- `far` windows do not count for the half limit: 600 `far` and 300 `pick` gives a steady video.
- Not steady and incomplete: one notification with both reasons.
**Verification:** The tests pass, and a saved *Move frames* video plays with the bed still.

### U4. Setting, model and menu

**Goal:** The *Steady bed* choice in the **Timelapse** menu.
**Requirements:** R1, R2, R3, R4, R10. KTD9.
**Dependencies:** U2.
**Files:** `bambu_cam.py` (`Timelapse`, `App`, `fill_menu`), `packaging/test_steady.py`.
**Approach:**
1. `Timelapse` gets `steady`. When the first report names an A1 or A1 mini, it sets `steady` on the clip that `new_clip(mode, name)` returns. The `new_clip` signature does not change.
2. `App` keeps the last `_model` and the `steady` setting (default `pick`).
3. `fill_menu` adds a *Steady bed* submenu in **Timelapse**: *Off*, *Pick frames*, *Move frames*, shown for the A1 models only and disabled without `ffmpeg`.
**Patterns to follow:** The length mode radio group in `fill_menu`.
**Test scenarios:**
- Covers AE3. A P1S report: no *Steady bed* in the menu.
- An A1 report: *Steady bed* shows, *Pick frames* checked by default.
- Covers AE4. A change from *Off* to *Move frames* during a print: the open clip keeps `off`, the next clip gets `move`.
- Without `ffmpeg`: the three choices are disabled.
- An X1 report: a new clip gets `off` even with *Move frames* set.
**Verification:** The tests pass.

### U5. CI and evidence recipe

**Goal:** Run the new tests in CI and render the PR evidence.
**Requirements:** Repository CLAUDE.md visual evidence.
**Dependencies:** U3, U4.
**Files:** `.github/workflows/windows.yml`, `packaging/evidence/steady_bed.py` (new).
**Approach:**
1. Add a "Steady the bed" step after the timelapse step.
2. The recipe opens the **Timelapse** menu and its *Steady bed* submenu for an A1, and sends the R9 notification through `App.on_saved`. On a base without the feature, it saves the menu only.
**Patterns to follow:** `packaging/evidence/print_alerts.py`.
**Test expectation:** none -- the recipe is run by `evidence.py capture`, and the step runs U1-U4 tests.
**Verification:** `evidence.py capture` renders a base/head menu still and a head notification still.

### U6. Documentation

**Goal:** Users can find the setting.
**Requirements:** R1.
**Dependencies:** U4.
**Files:** `README.md` (timelapse section), the module docstring in `bambu_cam.py`.
**Test expectation:** none -- text only.
**Verification:** The README names *Steady bed* and its three choices, and says it is for the A1 and A1 mini.

---

## Verification Contract

- `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_steady.py`
- `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_timelapse.py` (unchanged behavior for other models and for *Off*)
- `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_alerts.py`
- `python3 packaging/evidence/evidence.py capture packaging/evidence/steady_bed.py --base origin/main --head HEAD --out /tmp/evidence`
- On the device: a real A1 print with *Pick frames* and *Move frames* (Success Criteria). This stays "check on the device" in the PR ledger.

## Definition of Done

- U1-U6 are done and their tests pass.
- `packaging/test_timelapse.py` and `packaging/test_alerts.py` pass without changes to their checks.
- No new dependency in any requirements file.
- The PR shows the menu still and the R9 notification still.
- No abandoned-attempt code is left in the diff.
