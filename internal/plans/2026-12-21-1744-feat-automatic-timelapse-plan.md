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
- **Means:** Keep selected camera frames on disk during the print and encode them with `ffmpeg` at the end (KTD1, KTD2).
- **Authority:** The Product Contract wins on behavior. The Planning Contract wins on mechanism.
- **Stop conditions:** Stop when a decision marked `session-settled` cannot work.
- **Execution profile:** One pull request against `main`. The executor opens it. The owner merges it.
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
- **The tray keeps the capture sign during a pause** (session-settled: user-approved — chosen over the normal tray state during a pause: the video is not complete until the print ends). Governs R19.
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
- R20. When a video cannot be saved, the app shows one system notification with the reason. This includes a video that is shorter than 1 second because the camera gave too few frames. A video that R17 discards without a message does not count as a failure. If some frames could not be written, for example on a full disk, the app saves the video without them and one notification says that it is incomplete, with the reason.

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
- AE17. **Covers R20.** Given a disk that is full for a part of a print, when the print ends and its video can be saved, then one notification says that the video is incomplete and gives the reason.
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

### Sources / Research

- `bambu_cam.py`: `Stream` supplies camera frames, `Status` supplies the print state, and `CamWidget.hideEvent` stops both.
- `bambu_cam.py`: `STATES` maps the printer states, and `App.fill_menu` builds the menu that gets the new entry.
- `build-deb.sh` lists `ffmpeg` under `Recommends`. `build-windows.sh` bundles an LGPL build.
- `task_id`, `subtask_id` and `gcode_start_time` in the printer's MQTT report: the [ha-bambulab](https://github.com/greghesp/ha-bambulab/blob/main/custom_components/bambu_lab/pybambu/models.py) client uses the job name, `task_id` and `gcode_start_time` to tell two runs of one file apart. The IDs are `0` for local prints ([OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI/blob/main/mqtt.md)), and not every printer sends the start time.
- GNOME suspends an idle computer unless a client of `org.gnome.SessionManager` inhibits it (`gsd-power-manager.c`). Chromium uses that interface and `org.freedesktop.PowerManagement` for the same purpose.
- `packaging/windows/test_x1.py` already encodes with `libopenh264` from the bundled LGPL `ffmpeg`.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **Frames are JPEG files in a private folder of the app until the video is saved.** The folder is under the app's local data folder, not `/tmp`, which can be in memory. Each video has its own folder with a small `clip.json` (name, date, mode). *Same length* starts with one frame every 2 seconds of printing. At 1800 frames it deletes every second one and doubles the interval, so it never holds more than 1800. *Longer for longer prints* keeps every frame, which is about 70 MB per hour at 200 KB per frame.
- KTD2. **The video is H.264 in MP4 at 30 fps.** `ffmpeg` gets the frames through a pipe. The encoder is `libx264` when `ffmpeg` has it, otherwise `libopenh264`, which the LGPL build has. Common players on Windows and Linux open this format.
- KTD3. **The capture rules are one class without Qt, sockets or a clock.** `Timelapse` receives reports, frames and the time, and hands a finished clip to a callback. The rules for R1 to R12, R17 and R21 are then testable with invented times.
- KTD4. **A new status connection triggers the check for a different print (R10).** The printer states show the end of a print while the app is connected. After a new connection, a different job name, `task_id`, `subtask_id` or `gcode_start_time`, or a lower percentage, means a different print. Empty and `0` values are ignored. The first reports of a connection can be partial, so each field is compared once, at its first usable value. A later change on the same connection never splits a video.
- KTD5. **Time that counts is the sum of short steps.** A 1-second timer adds at most 5 seconds per step to the printing time and to the 30 minutes of R21. A sleeping computer therefore adds nothing on any system.
- KTD6. **The camera connects only while the widget is visible or a video is open.** The status connection stays open while the widget is visible or a timelapse mode is on. While hidden, the app decodes at most one frame per second.
- KTD7. **Frames that remain after a crash, a kill or a logout become a video at the next start.** A failed save deletes its frames after the notification, because a retry at each start would repeat the notification and keep the disk full. The app copies a video to the Videos folder under a temporary name and then renames it, so a kill during the copy leaves no partial video under a final name.
- KTD8. **Quit waits for the video.** The widget closes, the tray stays until the video is saved, then the app ends. A launch during that time shows the widget again. After a failed save the tray stays for 10 more seconds, because Windows removes the notification with the icon.
- KTD9. **On Linux the app holds a session-bus inhibitor through `libdbus` and `ctypes`.** It tries `org.gnome.SessionManager` with the flag for suspend only, then `org.freedesktop.PowerManagement`. Both leave the screen and a manual sleep alone (R16). `libdbus-1-3` is already a package dependency, and Qt's Python binding cannot send the unsigned numbers that these calls need. Windows uses `SetThreadExecutionState`.
- KTD10. **The notification uses the tray icon, or `notify-send` on a desktop without a tray.** The Debian package recommends `libnotify-bin` for this.

### High-Level Technical Design

```mermaid
flowchart LR
  Status -- report --> Timelapse
  Stream -- JPEG --> Timelapse
  Timer -- time --> Timelapse
  Timelapse -- finished clip --> Saver
  Saver -- ffmpeg --> Video[Videos/Bambu Cam]
  Timelapse -- open, printing --> App
  App --> Tray & Awake[Keep awake]
  App -- camera and status needed --> CamWidget
  CamWidget --> Stream & Status
```

The state diagram in Key Flows governs `Timelapse`. *Completed* covers the time in `Saver`; the tray sign stays until the save ends (R19).

### Assumptions

- *Same length* reaches 30 seconds after 30 minutes of printing. A shorter print gives a shorter video (R6).
- The R17 limit follows the capture interval at the start: 60 seconds of printing for *Same length*, 5 minutes for *Longer for longer prints*.
- A video that starts and ends with the same name on the same day gets a number: `Benchy 2026-12-21 (2).mp4`.
- After a lost connection, a print without IDs or a start time counts as the same print when its name is equal and its percentage is not lower.

### Considered and not built

- **Encoding during the print.** It would save disk space for *Longer for longer prints*, but a crash would damage the video. Reports of full disks would change this.
- **A second try after a failed save.** See KTD7.
- **An inhibitor for desktops without either interface of KTD9.** COSMIC is one: it suspends an idle computer, and its only inhibitor also keeps the screen on, which R16 excludes. There, an idle computer can still sleep during a print. The README names this. The owner can choose to accept a lit screen instead.

### Deferred to Follow-Up Work

- The website (`docs/`) goes live at each merge, before a release has the feature. Its `ffmpeg` sentence changes with that release.

---

## Implementation Units

### U1. Capture rules

- **Goal:** Decide from reports, frames and time which frames belong to which video.
- **Requirements:** R1, R2, R3, R4, R6, R7, R8, R10, R11, R12, R17, R21
- **Dependencies:** None
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`
- **Approach:**
  1. Add `task_id`, `subtask_id` and `gcode_start_time` to `REPORT_FIELDS`, and mark each report with its connection.
  2. Add the clip (KTD1) and `Timelapse` (KTD3, KTD4, KTD5).
  3. A write error of a frame is kept as the reason for R20 and does not stop the capture.
- **Execution note:** Write the scenarios below first.
- **Patterns to follow:** The plain test scripts in `packaging/`, which print `OK:` lines and exit with `FAIL:`.
- **Test scenarios:** (the seam is `Timelapse` with invented times; it does not catch errors in the wiring of U3 and U4)
  - Covers AE1. A print with three pauses gives one clip, and no frame from a pause is in it.
  - Covers AE2. `PAUSE` then `FAILED` gives one clip.
  - Covers AE3. *Same length* with 1 hour and 20 hours of printing gives 900 frames each, spread over the full print, and never more than 1800 files.
  - Covers AE4. *Longer* with 1 hour of printing gives 360 frames, give or take one.
  - Covers AE8. *Longer* with 40 seconds of printing gives no clip and no error.
  - Covers AE13. 10 hours of printing without a frame gives one error and no clip.
  - Covers AE14. After a new connection, a changed start time, a changed ID or a lower percentage gives a second clip. The same values, or a later percentage, continue the clip.
  - Covers AE15. 30 minutes without a report completes the clip. A step of 8 hours during sleep counts as 5 seconds.
  - `PREPARE` captures nothing. A start during `PAUSE` captures from the resume.
  - *Off* completes the clip. A change between the modes changes only the next clip.
  - A partial first report without IDs, then a full report with a changed ID, gives a second clip.
  - A start time that changes during one connection does not split the clip.
- **Verification:** The scenarios pass, and the class uses no Qt type.

### U2. Save the video

- **Goal:** Turn a finished clip into one video, or into one reason for a failure.
- **Requirements:** R6, R7, R13, R14, R17, R20
- **Dependencies:** U1
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`, `.github/workflows/windows.yml`
- **Approach:**
  1. Find `ffmpeg` next to the packaged Windows program first, then on the `PATH`.
  2. Encode into the clip folder in a thread (KTD2), then copy to a name that did not exist before.
  3. Remove characters that Windows does not allow from the job name.
  4. At the start of the app, save the clips that remain (KTD7).
- **Test scenarios:**
  - 60 frames give an H.264 file of 2 seconds. The Windows workflow runs this with the bundled `ffmpeg`.
  - Covers AE7. The same job on the same day gives a second file, and the first file is unchanged.
  - Covers AE12. A folder that cannot be written gives one reason, no partial video and no remaining frames.
  - A job named `a/b:c?` and an empty job name give valid file names.
  - A folder with 60 frames from an earlier run becomes a video. One with 10 frames is deleted without a message.
- **Verification:** The scenarios pass on Linux and in the Windows workflow.

### U3. Connections that do not depend on the widget

- **Goal:** Camera and status run when they are needed, visible or not.
- **Requirements:** R9, R10
- **Dependencies:** U1
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`
- **Approach:** `CamWidget` starts and stops each connection by need (KTD6). Showing the widget does not restart a connection that runs. A hidden widget keeps the last picture and does no scaling.
- **Test scenarios:** (simulated P1 with TLS on local ports; it does not prove the behavior of a real printer)
  - Covers AE5. The app captures from a simulated printer while the widget is hidden.
  - With the timelapse off, hiding the widget stops both connections, as today.
  - With a mode on and no print, a hidden widget has a status connection and no camera connection.
- **Verification:** `packaging/linux/test_restart.py` and `packaging/windows/test_tray.py` still pass.

### U4. Menu, tray, notification and quit

- **Goal:** The user can set the timelapse, see it and learn of a failure.
- **Requirements:** R5, R8, R11, R12, R15, R19, R20
- **Dependencies:** U1, U2, U3
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`
- **Approach:**
  1. Add the **Timelapse** submenu and store the choice in `QSettings`.
  2. Give `tray_icon` a red dot. Amber wins when the camera is offline.
  3. Complete the clip when the user connects a different printer. The pinned certificate, or the IP address without one, identifies the printer.
  4. Quit as KTD8 says, also for the restart after an update.
- **Test scenarios:**
  - Covers AE11 and AE16. While hidden and capturing, or paused, the tooltip is *Bambu Cam · Capturing timelapse* and the dot is red.
  - Covers AE6. Quit during a print saves a video before the process ends, and the next start makes a second one.
  - Without `ffmpeg`, the menu says that it is needed, both modes are disabled and *Off* is checked.
  - The choice survives a restart, and an unknown stored value means *Off*.
  - Covers AE12. A failed save shows one notification.
- **Verification:** One run of the app against the simulated printer gives one video, with the widget hidden and a pause.

### U5. Keep the computer awake

- **Goal:** An idle computer does not sleep while the app captures.
- **Requirements:** R16, R21
- **Dependencies:** U4
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`
- **Approach:** Hold the inhibitor of KTD9 only while the print state is *Printing* and a video is open.
- **Test scenarios:**
  - Covers AE10 and AE15. The request is held while printing, and released on pause, at the end and after the 30 minutes.
  - A computer without a session bus captures without an error.
- **Verification:** On GNOME, `InhibitedActions` of the session manager shows the suspend flag during capture and not after it.

### U6. README and package

- **Goal:** Users know the menu, the folder, the light, the need for `ffmpeg` and the limit on COSMIC.
- **Requirements:** R13, R15, R18
- **Dependencies:** U4
- **Files:** `README.md`, `build-deb.sh`, `packaging/windows/THIRD-PARTY.txt`, `build-windows.sh`
- **Approach:** Say that X1 printers and the timelapse need `ffmpeg`. Correct comments that name only the X1 as its user. Recommend `libnotify-bin` (KTD10).
- **Test expectation:** none -- text and package metadata.
- **Verification:** The README tells users to keep the chamber light on.

---

## Verification Contract

| Check | Command | Proves |
|---|---|---|
| Timelapse | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_timelapse.py` | U1 to U5 on Linux |
| Relay | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_relay.py` | The X1 path still works |
| Restart | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/linux/test_restart.py` | Quit and restart still work |
| Windows build | GitHub Actions workflow *Windows build* | Tray and timelapse tests with the bundled `ffmpeg` |

Not provable here, to report as unverified: the behavior of a real printer during bed heating, and a camera connection that lasts a full print.

## Definition of Done

- Each requirement has a passing check, or is named as unverified in the pull request.
- The four checks above pass at the head commit.
- Files in `docs/` are unchanged.
- The diff has no code from abandoned attempts.
