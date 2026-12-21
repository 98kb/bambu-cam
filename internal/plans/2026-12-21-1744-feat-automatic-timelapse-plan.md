---
title: Automatic Timelapse - Plan
type: feat
date: 2026-12-21
topic: automatic-timelapse
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Automatic Timelapse - Plan

## Goal Capsule

- **Objective:** After each print, the user finds a finished timelapse video on their computer without starting or stopping anything.
- **Product authority:** The repository owner confirmed the scope on 2026-12-21. Manual and full recording are not active scope.
- **Open blockers:** None.

---

## Product Contract

### Summary

Bambu Cam makes one timelapse video per print from the live camera.
Capture follows the print state: it starts with printing, stops during a pause and continues on resume.
A **Timelapse** menu turns it on and sets how the video length is chosen.

### Problem Frame

A user who wants a timelapse must remember to record the print, or must get the video from the printer.
A forgotten recording cannot be repeated, because the print is over.
Bambu Cam already receives the camera picture and the print state, but it keeps neither.
It also closes the camera connection when the widget is hidden, which is common during a long print.

### Key Decisions

- **Timelapse without a full recording.** Selected frames are enough for the result and need much less disk space. Governs R6, R7.
- **A paused print stays one video** (session-settled: user-directed — chosen over a new video after each pause: the user wants the same video to continue on resume). Governs R2, R3.
- **The user chooses between two length modes** (session-settled: user-directed — chosen over a single fixed behavior: the user wants to configure either one). Governs R5, R6, R7.
- **Off by default** (session-settled: user-approved — chosen over on by default: the app must not save video of a room before the user agrees). Governs R5.
- **Capture does not depend on the widget being visible** (session-settled: user-approved — chosen over capture only while visible: hiding the widget would leave a gap in the video). Governs R9.
- **Keep the computer awake during capture** (session-settled: user-approved — chosen over letting it sleep: an overnight print would lose most of its video). Governs R16.
- **The app does not control the light** (session-settled: user-directed — chosen over turning it on for capture: a light that turns on by itself can be unwelcome). A dark chamber can give a dark video. Governs R18.
- **No video shorter than 1 second** (session-settled: user-directed — chosen over keeping every video: nobody can watch them). Governs R17.
- **Only the tray shows that capture is running** (session-settled: user-directed — chosen over a sign in the widget as well: a sign there would cover part of the picture during the full print). Governs R19.
- **A failed video gives one notification** (session-settled: user-directed — chosen over a message in the menu or no message: the timelapse runs unattended, so the user must learn of a failure before the next print). Governs R20.
- **The tray shows an open video, also during a pause** (session-settled: user-approved — chosen over the normal tray state during a pause: the video is not complete until the print ends). Governs R19.
- **A lost printer completes the video after 30 minutes** (session-settled: user-approved — chosen over an open video until the printer returns or the app quits: a printer that is switched off must not keep the computer awake with no limit). Governs R21.

### Requirements

**Capture**

- R1. Capture starts when the printer state changes to *Printing*, not during *Preparing*.
- R2. Capture stops while the print is paused, and the pause does not show in the video.
- R3. When a paused print resumes, capture continues in the same video.
- R4. The video is completed when the print finishes, fails or is cancelled, including a cancel during a pause.

**Length modes**

- R5. The **Timelapse** menu has the choices *Off*, *Same length* and *Longer for longer prints*, with *Off* as the default. The app remembers the choice.
- R6. *Same length* gives a video of about 30 seconds for any print. A print too short to fill 30 seconds gives a shorter video.
- R7. *Longer for longer prints* captures one frame every 10 seconds of printing and plays at 30 fps.

**Continuity**

- R8. If the app starts, or the user turns the timelapse on, during a print, the video starts from that moment. If the print is paused at that time, the video starts on resume.
- R9. While a timelapse mode is on, capture works when the widget is hidden.
- R10. If the camera or status connection is lost and returns during the same print, capture continues in the same video, within the limit of R21. If that print ended in the meantime, the video is completed with the frames it has. If a different print is running, the first video is completed and a new video starts. This also applies when the new print is the same job again, so the job name alone does not identify a print.
- R21. If no print status arrives for 30 minutes while a video is open, the video is completed with the frames it has and the computer can sleep again. Time when the computer sleeps does not count. If the same print returns later, R8 applies and it makes a second video.
- R11. If the user quits the app, selects *Off* or connects a different printer during a print, the video is completed with the frames it has. Later capture of that print makes a second video.
- R12. A change between the two length modes during a print applies from the next print.
- R16. The computer does not go to sleep from inactivity while the app captures a print. The screen can still turn off, and the user can still put the computer to sleep.

**Visibility**

- R19. From the start of capture until the video is completed, pauses included, the tray icon shows a red dot and the text *Capturing timelapse*, with the widget visible or hidden. If the camera connection drops, the dot is amber, as it is today.
- R20. When a video cannot be saved, the app shows one system notification with the reason. This includes a video that is shorter than 1 second because the camera gave too few frames. A video that R17 discards without a message does not count as a failure.

**Output**

- R13. Each video is saved in a "Bambu Cam" folder inside the user's Videos folder, named by job and date.
- R14. A new video never replaces an existing one, and the app never deletes finished videos.
- R15. When `ffmpeg` is missing, the **Timelapse** menu says that it is needed, and only *Off* can be selected.
- R17. The app does not save a video shorter than 1 second. If the captured part of the print was too short for a 1-second video, it discards the frames without a message. If the camera gave too few frames for that part, R20 applies.
- R18. The README tells users to keep the chamber light on for a timelapse.

### Key Flows

- F1. Print with a pause
  - **Trigger:** The printer state changes to *Printing* while a timelapse mode is on.
  - **Steps:** Capture starts. The print pauses and capture stops. The print resumes and capture continues. The print ends and the video is completed.
  - **Outcome:** One video in the Videos folder.
  - **Covered by:** R1, R2, R3, R4, R13

```mermaid
stateDiagram-v2
  [*] --> Waiting
  Waiting --> Capturing: printing
  Capturing --> Held: paused
  Held --> Capturing: resumed
  Capturing --> Completed: ended, R10, R11 or R21
  Held --> Completed: ended, R10, R11 or R21
  Completed --> Waiting
```

### Acceptance Examples

- AE1. **Covers R2, R3.** Given a print that pauses three times, when it finishes, then there is one video and no pause shows in it.
- AE2. **Covers R4.** Given a paused print, when the user cancels it, then the video is completed with the frames before the pause.
- AE3. **Covers R6.** Given *Same length*, when a 1-hour print and a 20-hour print finish, then each video is about 30 seconds long.
- AE4. **Covers R7.** Given *Longer for longer prints*, when a print with 1 hour of printing time finishes, then the video is about 12 seconds long.
- AE5. **Covers R9.** Given a timelapse mode is on, when the widget is hidden during a full print, then the video shows the full print.
- AE11. **Covers R9, R19.** Given the app is capturing, when the user hides the widget, then the tray shows the red dot and *Capturing timelapse*, not *Paused*.
- AE6. **Covers R11.** Given a print in progress, when the user quits and opens the app again before it ends, then there are two videos of that print.
- AE7. **Covers R14.** Given an existing video, when the same job prints again, then both videos exist.
- AE8. **Covers R17.** Given *Longer for longer prints*, when the user cancels a print after 40 seconds of printing, then no video is saved.
- AE9. **Covers R4, R17.** Given *Longer for longer prints*, when a print fails after 1 hour of printing, then its video is saved.
- AE10. **Covers R16.** Given a computer that sleeps when idle, when a print runs overnight without a pause, then the video shows the full print.
- AE12. **Covers R20.** Given a full disk, when a print ends and its video cannot be saved, then one notification gives the reason.
- AE13. **Covers R17, R20.** Given a timelapse mode is on, when the camera gives no picture during a 10-hour print, then no video is saved and one notification gives the reason.
- AE14. **Covers R10.** Given the status connection is lost during a print, when it returns while the same job prints again, then there are two videos.
- AE15. **Covers R21.** Given a print in progress, when the printer is switched off, then after 30 minutes the video is completed and the computer can sleep.
- AE16. **Covers R19.** Given the app is capturing and the widget is hidden, when the print pauses, then the tray still shows the red dot and *Capturing timelapse*.

### Scope Boundaries

- Manual recording with a record button.
- Full recording of a print, and a timelapse made from it later.
- One frame per layer.
- Settings for the 30-second length, the 10-second interval or the folder.
- Switching the chamber light for a timelapse.
- Keeping the computer awake during a pause. If it sleeps through the resume, the video misses that part until it wakes.
- A capture sign in the widget.
- A notification for a video that is saved correctly.
- Moving the print head out of view before each frame. The app only watches the camera.

### Dependencies / Assumptions

- The app must be running during the print. *Start at login* already exists for this.
- Making a video needs `ffmpeg`. The Windows installer bundles it. The Debian package only recommends it.
- P1 and A1 printers do not need `ffmpeg` for live view today, so R15 matters most to their Linux users.
- Not verified: the printer may report *Printing* during bed heating or calibration. If so, those minutes show in the video.
- On a desktop without a system tray, hiding the widget quits the app today, so R11 applies there instead of R9.
- Not verified on a printer: how the camera behaves during a connection that lasts the full print.

### Outstanding Questions

**Deferred to Planning**

- Which video format does the bundled LGPL `ffmpeg` encode that common players on Windows and Linux open?
- How are frames kept during a print so that disk use stays limited in *Same length*?
- Can the camera stay disconnected while the widget is hidden and no print is active?
- What happens to captured frames after a crash or a failed save?
- How does R20 reach the user on a desktop without a system tray?

### Sources / Research

- `bambu_cam.py`: `Stream` supplies camera frames, `Status` supplies the print state, and `CamWidget.hideEvent` stops both.
- `bambu_cam.py`: `STATES` maps the printer states, and `App.fill_menu` builds the menu that gets the new entry.
- `build-deb.sh` lists `ffmpeg` under `Recommends`. `build-windows.sh` bundles an LGPL build.
