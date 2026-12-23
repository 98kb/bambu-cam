---
title: Print Watcher - Plan
type: feat
date: 2026-12-23
topic: print-watcher
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Print Watcher - Plan

## Goal Capsule

- **Objective:** A user near their computer learns soon after a print turns to spaghetti, without looking at the camera.
- **Means:** A vision model checks camera pictures at an interval during a print. The user downloads a detector or connects their own model.
- **Product authority:** The repository owner confirmed the scope on 2026-12-23. Phone alerts and printer control are not active scope.
- **Stop conditions:** Test the detectors against the Success Criteria before building the rest. If none passes, stop and ask the owner whether to release with only the user's own model.
- **Open blockers:** The detector test (U1) needs timed recordings of at least 10 failed prints from Bambu cameras. A search on 2026-12-23 found none in public sources (see Open Questions). No unit after U1 starts before the gate passes or the owner decides.
- **Execution profile:** One pull request, units in order. U1 is the gate. The owner merges.

---

## Product Contract

### Summary

Bambu Cam gets an optional print watcher that checks the camera picture while the printer prints and alerts the user when it finds a failure.
The user chooses the model after install: a downloaded spaghetti detector that runs on the computer, or their own model through an endpoint such as Ollama or a cloud service.

### Problem Frame

The owner sees two failures: spaghetti and parts that come off the bed.
Today they find them by looking at the camera every so often.
Print alerts do not help here, because they report only what the printer reports, and a printer that does not notice the failure keeps printing.
Until someone looks, the print wastes filament and time.

### Key Decisions

- **No model in the installer** (session-settled: user-directed — chosen over a bundled model: the user decides after install whether to download one). Governs R4, R5.
- **Two kinds of source: a downloaded detector and the user's own endpoint** (session-settled: user-directed — chosen over either one alone: the download needs no model server, and the endpoint gives reach). Governs R4, R9.
- **A list of detectors in more than one size** (session-settled: user-directed — chosen over a single detector: users can trade download size against quality). Governs R5, R6.
- **The large model runs in Ollama** (session-settled: user-approved — chosen over a one-click large download: that needs a second, heavier engine on both systems). Governs R10.
- **Downloaded detectors find only spaghetti** (session-settled: user-directed — chosen over a local vision-language model and over comparing pictures: the first is large and slow, the second is unproven). Governs R8.
- **Each source has its own interval, and a second check confirms** (session-settled: user-directed — chosen over one fixed interval: local checks are free, and endpoint checks can cost money). Governs R14, R15.
- **Default intervals of 30 seconds and 2 minutes** (session-settled: user-directed — chosen over 1 minute for an endpoint and over a longer maximum: this balances cost and delay). Governs R14.
- **Check only in the Printing state** (session-settled: user-approved — chosen over all active states: purge strands can look like spaghetti, and a paused print cannot get worse). Governs R13.
- **The watcher does not depend on Print alerts** (session-settled: user-approved — chosen over one shared toggle: a user who turns off "Finished" messages keeps failure detection). Governs R2, R3.
- **Not a failure sits in the camera window and the menus** (session-settled: user-approved — chosen over a button in the notification: tray notifications cannot have buttons, and the user sees the live picture first). Governs R19, R20.
- **Repeat the alert until the user answers** (session-settled: user-directed — chosen over one alert for each print: a missed failure costs more than a repeated message). Governs R18, R20.
- **Opening the camera is not an answer** (session-settled: user-directed — chosen over stopping the alerts when the user opens the camera: the user can look and then forget). Governs R18, R20.
- **Tell the user when the picture is too dark** (session-settled: user-directed — chosen over turning on the printer light and over a note in the setup only: the app does not control the light for a timelapse either, and a dark picture hides a failure). Governs R24.
- **Report every cause that stops the checks** (session-settled: user-directed — chosen over reporting only a model that does not answer: the watcher is also blind without the camera or the printer). Governs R16.
- **One message for each stop** (session-settled: user-directed — chosen over one message for each print: a later stop would leave the print unwatched in silence). Governs R16, R24.
- **Test the user's own model in the setup** (session-settled: user-directed — chosen over saving without a test: a wrong model name would show only during a print). Governs R23.
- **Warn before pictures go to the internet, and require HTTPS there** (session-settled: user-approved — chosen over no distinction between hosts: users of a local camera app expect their pictures to stay at home). Governs R11, R12.
- **Let the computer sleep** (session-settled: user-approved — chosen over keeping it awake for each print: the alert reaches only this computer). Governs R22.

### Requirements

**Control**

- R1. The watcher is off until the user sets up a source; a completed setup turns it on.
- R2. The watcher has its own menu toggle, which persists between runs and works whether Print alerts is on or off.
- R25. One source is active at a time. When the user removes the active detector, the watcher turns off.
- R3. While the watcher is on, the app keeps the connections it needs open, also when the widget is hidden. The camera uses the slow hidden rate and stays open only during a print.

**Downloaded detectors**

- R4. The installer contains no model and no model runtime; a user who does not choose a detector downloads nothing extra.
- R5. The app shows a list of detectors. Each entry gives its total download size, maker, license and what it can find.
- R6. A detector is in the list only when it meets the Success Criteria.
- R7. The app checks each downloaded file against a known hash before use. The user can remove a detector to free its disk space.
- R8. Downloaded detectors run on this computer, send no pictures anywhere, and look only for spaghetti.

**The user's own model**

- R9. The user can connect a vision model by address, model name and optional key, through the OpenAI-compatible chat API. The watcher asks it about spaghetti and detached parts.
- R10. The setup screen has a short guide for Ollama. It says that detection quality depends on the chosen model.
- R11. Before the first picture goes to an internet host, the app names the host, says that camera pictures will be sent to it during each print, and asks for confirmation. A new host asks again.
- R12. An internet host must use HTTPS. This computer and the home network can use HTTP and need no confirmation.
- R23. The setup sends one test picture to the model, after any confirmation from R11. The setup completes only when the model gives a usable answer; if not, it shows the reason.

**Checks**

- R13. The watcher checks only while the print state is Printing, and only a new camera picture.
- R14. Each kind of source has its own interval: 30 seconds by default for a downloaded detector and 2 minutes for an endpoint. The user can set each from 10 seconds to 5 minutes.
- R15. One suspect result sends no alert. The watcher checks again quickly, and only a second suspect result confirms a failure.
- R16. When checks stop working during a print, the app tells the user once for each stop and gives the reason: the model does not answer, there is no camera picture, or there is no contact with the printer. A new message comes only after checks worked again. A short dropout gives no message, and the watcher does not repeat a lost contact that Print alerts reported.
- R24. When the picture is too dark to check, the app tells the user once for each dark period. A dark picture counts as neither suspect nor good, and checks continue when there is light.

**Alerts**

- R17. A confirmed failure sends a desktop notification with the kind of failure, the percent and the picture where the operating system can show one, for example "Possible spaghetti at 42%". A click shows the widget where the operating system reports the click.
- R18. While checks stay suspect, the alert repeats. Failure alerts in one print come at most once every few minutes, also after good checks or a pause. Only **Not a failure**, a print that is no longer Printing, or later good checks stop it.
- R19. The camera window shows the failure over the live picture with a **Not a failure** button. The message stays until the user selects the button, the print ends, or later checks look good.
- R20. **Not a failure** is also in the right-click menu and the tray menu. It is there only while a failure message (R19) is active, also when the widget is hidden. In each place, it stops the checks and the watcher alerts for the rest of that print, so no more pictures go to an endpoint.
- R21. The next print starts with watcher alerts active again.

**Sleep**

- R22. The watcher does not keep the computer awake. The setup screen says that the watcher stops while the computer sleeps, and checks start again after it wakes.

### Key Flows

- F1. Set up a downloaded detector
  - **Trigger:** The user opens the watcher setup from the menu.
  - **Steps:** The user picks a detector from the list; the app downloads it and checks its hash; the watcher turns on.
  - **Outcome:** The next check runs when the printer prints.
  - **Covered by:** R1, R5, R7, R13
- F2. Connect an own model
  - **Trigger:** The user chooses their own model in the setup.
  - **Steps:** The user enters the address, model name and optional key; for an internet host, the user confirms the warning; the setup tests the model; the watcher turns on.
  - **Outcome:** Pictures go to that model during each print.
  - **Covered by:** R1, R9, R11, R12, R23
- F3. Handle an alert
  - **Trigger:** A second check confirms a failure.
  - **Steps:** The notification appears; the user clicks it; the camera window shows the live picture and the message; the user goes to the printer or selects **Not a failure**.
  - **Outcome:** A real failure is found early, or a false alarm is silent for that print.
  - **Covered by:** R15, R17, R18, R19, R20

```mermaid
stateDiagram-v2
  [*] --> Watching: state is Printing (R13)
  Watching --> Suspect: suspect result (R15)
  Suspect --> Watching: second check looks good
  Suspect --> Alerting: second check is suspect (R17)
  Alerting --> Alerting: still suspect, alert repeats (R18)
  Alerting --> Watching: later checks look good (R19)
  Alerting --> Silent: Not a failure (R20)
  Watching --> Paused: print pauses (R13)
  Alerting --> Paused: print pauses, alert stops (R18)
  Paused --> Watching: Printing again (R13)
  Paused --> Silent: Not a failure (R20)
  Silent --> [*]: print ends (R21)
  Watching --> [*]: print ends
  Paused --> [*]: print ends
  Alerting --> [*]: print ends (R19)
```

### Acceptance Examples

- AE1. **Covers R15.** Given a print at 40%, when one check is suspect and the quick second check looks good, then no alert is sent.
- AE2. **Covers R17, R18.** Given a confirmed failure at 42%, when the user opens the camera but does not select **Not a failure**, and later checks stay suspect, then the user gets another alert after a few minutes.
- AE3. **Covers R20, R21.** Given the user selected **Not a failure**, then no more checks run and no watcher alert is sent in that print; when a failure is confirmed in the next print, then an alert is sent.
- AE4. **Covers R13.** Given a print is Preparing or Paused, then no check runs; when it changes to Printing, then checks run.
- AE5. **Covers R2, R3.** Given Print alerts is off, the watcher is on and the widget is hidden, when spaghetti is confirmed, then the user gets the watcher alert; when the print finishes, then the user gets no "Finished" alert.
- AE6. **Covers R11, R12.** Given an Ollama address on the home network with HTTP, then setup shows no warning and completes when the model passes the test.
- AE7. **Covers R11, R12.** Given an internet address with HTTP, then the app does not accept it; with HTTPS, then the app sends no picture until the user confirms the host.
- AE8. **Covers R16.** Given the endpoint stops answering at 30%, when the next checks also fail, then the user gets one message, not one for each check; when checks work again and the camera stops later in that print, then the user gets a second message with the new reason.
- AE9. **Covers R7.** Given a downloaded file does not match its hash, then the app does not use it and the watcher stays off.
- AE10. **Covers R24.** Given the printer light is off and the picture is too dark, when several checks run, then the user gets one message; when the light turns on, then checks give results again.
- AE11. **Covers R18.** Given a failure alert repeats, when the user pauses the print, then the alert stops; when the print continues and checks are still suspect, then it can repeat again.
- AE12. **Covers R16.** Given Print alerts is off, when the camera gives no picture for longer than a short dropout, then the user gets one message with that reason.
- AE13. **Covers R23.** Given a wrong model name, when the user completes the form, then the setup shows the reason and the watcher stays off.

### Success Criteria

These targets apply to each downloaded detector at the default interval. They do not apply to a model that the user connects.

- It finds spaghetti in at least 8 of 10 failed prints.
- It gives at most 1 false alarm in 10 good prints.
- Its alert comes within 2 minutes after the spaghetti is clearly visible.

The test uses timed recordings from Bambu cameras, from at least 10 failed and 10 good prints. Single pictures are not enough, because the test measures confirmed alerts (R15) and their delay. A failed print's recording starts before the spaghetti is visible and continues for at least 2 minutes after. A good print's recording covers the whole time in the Printing state.

### Scope Boundaries

- Pausing or stopping the print. Bambu's Authorization Control limits it for other apps, and a false alarm could stop a good print.
- Alerts on a phone. This is the likely next feature and would serve Print alerts too.
- A history of detections.
- Finding detached parts with a downloaded detector.
- A one-click download of a large model.
- The printer's own error causes, which are idea I2 in the ideation document.

### Dependencies / Assumptions

- Obico's detector is the candidate for the medium size. The app gets it from Obico's own release, so this project does not distribute an AGPL file. This lowers the license risk but is not legal advice.
- No small detector is confirmed. If none meets R6, the first release has one size.
- The accuracy of every candidate on Bambu cameras is unverified.
- After a restart of the app during a print, the app does not remember **Not a failure**, so watcher alerts can start again in that print.
- That Ollama, LM Studio and the large cloud providers accept pictures through the OpenAI-compatible chat API is unverified.
- With no system tray, hiding the widget quits the app, so the watcher works there only while the widget is open.

### Outstanding Questions

The questions that were deferred to planning are answered in the Planning Contract, except the source of the failed-print recordings, which is in Open Questions there.

### Sources / Research

- `bambu_cam.py` `Alerts`: the print alert rules. `PrintIdentity` tells one print from the next only after a reconnect; while connected, the print state shows the end of a print. The watcher needs both for R20 and R21.
- `bambu_cam.py` `App.follow`: the one place that decides which connections stay open. Today the hidden camera stays open only for a timelapse, or for Print alerts during a print.
- `bambu_cam.py` `App.notify`: with a tray, notifications go through `QSystemTrayIcon.showMessage`, which has no buttons. `notify-send` is used only without a tray.
- `bambu_cam.py` `HIDDEN_GAP`: one picture each second while hidden, which is enough for every interval here.
- `bambu_cam.py` `Downloader` and `installer_digest`: the existing download with a hash check.
- `internal/plans/2026-12-22-1148-feat-print-alerts-plan.md`: the alert behavior that this plan extends.
- `internal/ideation/2026-12-22-features-ideation.html`: idea I2 and the notes on Authorization Control.
- Download sizes, checked on 2026-12-23:

| Candidate | Model size | License | Note |
|---|---|---|---|
| [Obico](https://github.com/TheSpaghettiDetective/obico-server/tree/release/ml_api/model) | 202 MB (ONNX) | Repository is AGPL-3.0; no separate license found for the model | [obico-bambu](https://github.com/Fexiven/obico-bambu) uses it with Bambu printers |
| [3dprintfails-yolo5vs](https://huggingface.co/Javiai/3dprintfails-yolo5vs) | 14 MB (PyTorch) | Labeled Apache-2.0; doubtful, because it is a YOLOv5 model | Needs conversion, and hosting the result makes this project its distributor |
| [PiNozCam](https://huggingface.co/DrAlexLiu/PiNozCam) | 37-42 MB for a CPU | AGPL-3.0 | Needs a different runtime |

- The ONNX runtime and numpy add about 29 MB on Windows and 44 MB on Linux, as compressed packages.

**Product Contract preservation:** Product Contract unchanged. Only its deferred questions moved to the Planning Contract.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **The test uses the same rules as the app.** The gate replays each recording through the `Watch` rules of KTD2, so U1 creates those rules first. A separate test rule could pass while the app fails.
- KTD2. **`Watch` is a class of plain rules, like `Alerts` and `Timelapse`.** The caller gives it reports, pictures, results and the time. It returns when to check and calls one function to send a message. It knows nothing about Qt, HTTP or the detector.
- KTD3. **A source is one function: a JPEG in, one result out.** The result is good, spaghetti or detached. A source that cannot answer raises an error with a reason. A worker thread runs one check at a time.
- KTD4. **Times.** These are start values, and U1 can change them.

| Rule | Value | Governs |
|---|---|---|
| Quick second check | 10 seconds after a suspect result | R15 |
| Shortest time between two failure alerts | 5 minutes | R18 |
| Good checks in a row that end an alert | 3 | R18, R19 |
| Short dropout without a message | 2 minutes, equal to `SILENCE_LIMIT` | R16 |
| Failed checks before "the model does not answer" | 2 in a row, and the second comes 30 seconds after the first | R16 |

- KTD5. **The watcher reads the printer's stage.** The app adds `stg_cur` to `REPORT_FIELDS`. No check runs while the stage is a named step other than printing, such as bed leveling (1), a filament change (4) or nozzle cleaning (14). A stage of 0, -1, 255 or no stage counts as printing, because not every model reports it. The codes come from the ha-bambulab project and are not from Bambu Lab.
- KTD6. **Dark means a low mean brightness.** `small_gray` already gives a small gray picture. The picture is dark when its mean is below 20 of 255. U1 checks this limit against the recordings.
- KTD7. **The runtime is downloaded with the detector.** It is the `onnxruntime` and `numpy` wheels from PyPI, at a fixed version with fixed hashes. The app unpacks them into its data folder and adds that folder to the import path only when a detector is active. The download from Obico's release also has a fixed hash.
- KTD8. **An address is at home only when every IP address of its host is loopback, private or link-local.** The app resolves the host before each request and connects only to the address that it checked. An address that is not clearly at home counts as internet, which includes VPN ranges such as 100.64.0.0/10. The app follows no redirects, because a redirect could send the picture and the key to another host.
- KTD9. **The model answers with one word.** The prompt asks for `NONE`, `SPAGHETTI` or `DETACHED`. The app accepts an answer only when exactly one of these words is in it. Any other answer is a failed check. The request uses no optional fields, because servers differ in what they accept.
- KTD10. **The settings of the user's own model are in `watcher.toml`, next to `config.toml`.** Only the user can read the file, as for the printer access code. The file also holds the hosts that the user confirmed (R11).

### High-Level Technical Design

```mermaid
flowchart TB
  P[Printer reports] --> W[Watch rules]
  C[Camera pictures] --> W
  T[1 second tick] --> W
  W -->|check this picture| K[Worker thread]
  K --> D[Downloaded detector]
  K --> E[User's own model]
  D -->|result or reason| W
  E -->|result or reason| W
  W -->|failure or stop| N[Desktop notification]
  W -->|failure is active| V[Camera window and menus]
  V -->|Not a failure| W
```

The state diagram in Key Flows gives the states of `Watch`.

### Assumptions

- `import onnxruntime` needs only `numpy` from its listed dependencies. U3 checks this first on both systems.
- The packaged Windows app contains only the standard library modules that the app imports, and the Linux build removes some. U3 adds the modules that the runtime needs.
- A picture each second from the hidden camera is new enough for each check.

### Open Questions

**Blocks U1**

- Where do timed recordings of at least 10 failed prints from Bambu cameras come from? Public sources on 2026-12-23 gave none:
  - The [Bambu Timelapse Dataset](https://huggingface.co/datasets/v2thegreat/bambu-timelapse-dataset) (CC BY 4.0) has real-time camera files of 3 good prints. Its timelapses have no times, and 6 of them show spaghetti by the labels of [another project](https://github.com/v3rac1ty/CS441_3DPrintClassifier).
  - CC BY live streams on YouTube show about 9 more good prints from X1C, P2S and H2D cameras. YouTube's terms can still limit a download.
  - No source has confirmed P1 or A1 recordings.
  - Ways to get failures: record failures made on purpose on the owner's printer, or ask people who have recordings.

A pre-check on 2026-12-23 suggests that the recordings are worth making. It ran the Obico model on timelapses from the Bambu Timelapse Dataset, with up to 40 frames from each part of a print and the labels of the other project. It is not a pass, because these clips have no times.

| Prints | Two suspect samples in a row, score limit 0.3 | Score limit 0.4 |
|---|---|---|
| 7 failed (6 spaghetti, 1 detached), after the failure | 6 | 6 |
| The same 7, before the labeled failure | 3 | 1 |
| 40 good | 0 | 0 |

The missed print is one with strands late in the print. The labels before a failure can be late, so the middle row can contain early detections or false alarms.

**Deferred to implementation**

- The score limit of the Obico model. Its input is 416 x 416 RGB, and its output is a score for each of 845 boxes. U1 sets the limit.
- Whether each printer model reports `stg_cur` in the Printing state. The owner's printer can show this for one model.

### Risks

- A detector that passes on recordings from one printer model can fail on another. The detector list names the models that the test used.
- Failures made on purpose can look different from real ones. The test report says which recordings were made on purpose.
- The Obico release can move or go away. The download then fails with a reason, and the watcher stays off.

---

## Implementation Units

### U1. Detector test (gate)

- **Goal:** Show whether a detector meets the Success Criteria.
- **Requirements:** R6, R13, R15, R18, R24, Success Criteria, KTD1, KTD2, KTD4, KTD6
- **Dependencies:** The recordings in Open Questions.
- **Files:** `bambu_cam.py` (the `Watch` rules), `packaging/test_watch.py`, `packaging/detector/record.py`, `packaging/detector/replay.py`, `internal/detector-test.md`
- **Approach:**
  1. Write the `Watch` rules and their tests.
  2. `record.py` saves the camera pictures of one print with their times and the print state. It uses the app's own connection code.
  3. `replay.py` reads a list of recordings with their labels, runs a detector through `Watch` at 30 seconds, and writes the confirmed alert time for each print.
  4. Write the results for each recording, with source, printer model and license, in `internal/detector-test.md`.
- **Execution note:** Test-first for `Watch`. Recordings and models stay out of the repository.
- **Test scenarios:**
  - Covers AE1. A suspect result and then a good quick check gives no alert.
  - Two suspect results give one alert with the percent.
  - Covers AE2. Suspect results for 5 more minutes give a second alert.
  - Three good checks in a row end the failure, and two do not.
  - Covers AE11. A pause stops the alert; the next alert comes at least 5 minutes after the last one.
  - Covers AE3. Not a failure stops the checks for this print, and the next print starts them again.
  - Covers AE4. No check is due in the Preparing or Paused state, or with stage 1, 4 or 14.
  - A check is due with stage 0, -1, 255 and with no stage.
  - Covers AE10. Dark pictures give one message, and a dark picture changes no count of suspect or good checks.
  - Covers AE8. Failed checks give one message, a good check resets this, and a later camera stop gives a second message.
  - Covers AE12. No picture for less than 2 minutes gives no message, and for longer gives one.
  - A lost contact that Print alerts reported gives no second message.
  - A sleep of one hour gives no message when the computer wakes.
  - A result that arrives after the print ended changes nothing.
- **Verification:** The report shows at least 8 of 10 failed prints found, at most 1 false alarm in 10 good prints, and each alert within 2 minutes. If not, the work stops and the owner decides.

### U2. The user's own model

- **Goal:** A source that asks an OpenAI-compatible endpoint.
- **Requirements:** R9, R11, R12, R23, KTD3, KTD8, KTD9, KTD10
- **Dependencies:** U1
- **Files:** `bambu_cam.py`, `packaging/test_watch_model.py`
- **Approach:** Use `urllib` as `http_get` does. The tests use a local HTTP server, which proves the request but not that a real provider accepts it.
- **Test scenarios:**
  - The request has the picture, the model name and the key; with no key there is no authorization header.
  - `SPAGHETTI.` gives spaghetti, and `none` gives good.
  - An answer with two of the words, or none of them, is a failed check with a reason.
  - A wrong model name, a wrong key, a timeout and an answer that is not JSON each give a readable reason without the key in it.
  - 192.168.1.5, ::1 and a host name with only private addresses are at home.
  - 8.8.8.8, 100.64.0.1 and a host with one public address are internet.
  - Covers AE7. An internet address with HTTP is refused before any connection.
  - A redirect is a failed check, and the second host gets no request.
  - The saved file has mode 0600 on Linux.
- **Verification:** The tests pass, and a real Ollama model gives an answer for one picture.

### U3. The downloaded detector

- **Goal:** Download, check, load and remove a detector and its runtime.
- **Requirements:** R4, R5, R7, R8, R25, KTD3, KTD7
- **Dependencies:** U1 passed
- **Files:** `bambu_cam.py`, `packaging/test_detector.py`, `packaging/windows/bambu-cam.spec`, `build-deb.sh`
- **Approach:** Take the download loop with its hash check out of `Downloader`, so both use one loop. The list has only the detectors that passed U1.
- **Test scenarios:**
  - Covers AE9. A file with a wrong hash is deleted, the reason is shown and the detector is not installed.
  - A download that stops halfway leaves no installed detector.
  - A wheel with a path outside its folder is refused.
  - Removing the active detector deletes its files and turns the watcher off.
  - The update download still works (`packaging/test_update.py`).
- **Verification:** The packaged app on Linux and on Windows downloads the detector and checks one picture.

### U4. Setup window

- **Goal:** Choose a source, set its interval and turn the watcher on.
- **Requirements:** R1, R5, R10, R11, R12, R14, R22, R23, F1, F2
- **Dependencies:** U2, U3
- **Files:** `bambu_cam.py`, `packaging/test_watch_setup.py`
- **Patterns to follow:** `SetupDialog` and `Probe`.
- **Test scenarios:**
  - Covers AE6. A home address with HTTP shows no warning and completes when the test passes.
  - Covers AE7. No request goes out before the user confirms an internet host; a new host asks again.
  - Covers AE13. A failed test shows the reason and the watcher stays off.
  - The interval accepts 10 seconds to 5 minutes, and starts at 30 seconds or 2 minutes by kind of source.
  - Closing the window during a download or a test leaves the earlier settings as they were.
- **Verification:** Both flows complete in the running app.

### U5. The watcher in the app

- **Goal:** Checks run during a print, and the user sees and answers alerts.
- **Requirements:** R2, R3, R13, R16, R17, R19, R20, R21, R22, F3
- **Dependencies:** U4
- **Files:** `bambu_cam.py`, `packaging/test_watch_app.py`
- **Approach:** `App` feeds `Watch` where it feeds `Alerts`. `App.follow` adds the watcher's need for the camera and the status. The camera window draws the message and its button; both menus show **Not a failure** while the message is active.
- **Test scenarios:**
  - Covers AE5. With Print alerts off and the widget hidden, a confirmed failure sends an alert and the end of the print sends none.
  - The camera is open while hidden only during a print.
  - A click on the button in the camera window does not drag the window and ends the message.
  - The menu item is absent before a failure and after Not a failure.
  - Turning the watcher off during a check drops the result.
  - A change of printer starts with no known print.
- **Verification:** A simulated print in the app gives the notification, the message and the menu item.

### U6. Documents and stills

- **Goal:** Users can find the feature, and reviewers can see it.
- **Requirements:** R8, R10, R22
- **Dependencies:** U5
- **Files:** `README.md`, `packaging/evidence/print_watcher.py`, `packaging/windows/THIRD-PARTY.txt`
- **Test expectation:** none -- documents and a render recipe.
- **Verification:** The recipe renders the setup window, the message in the camera window and the menus.

---

## Verification Contract

| Gate | Command | Applies to |
|---|---|---|
| Rules and sources | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_<name>.py` for each new test file | U1-U5 |
| Existing behavior | The same command for the other `packaging/test_*.py` files | U1-U5 |
| Detector gate | `packaging/detector/replay.py` on the labeled recordings, results in `internal/detector-test.md` | U1 |
| Linux package | `./build-deb.sh`, then a check of one picture in the packaged app | U3 |
| Windows package | The `Windows build` workflow | U3-U6 |

---

## Definition of Done

- U1 passed, or the owner decided how to continue and the plan records that decision.
- Each requirement has a test or a still, or is marked "check on the device".
- The installers contain no model and no runtime.
- No recordings, models, keys or abandoned code are in the pull request.
