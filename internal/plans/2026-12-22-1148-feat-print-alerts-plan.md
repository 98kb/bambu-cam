---
title: Print Alerts - Plan
type: feat
date: 2026-12-22
topic: print-alerts
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Print Alerts - Plan

## Goal Capsule

- **Objective:** The user learns within minutes that a print finished, failed, paused or went silent, with a picture of the printer, while they work in other windows or keep the widget in the tray.
- **Product authority:** The repository owner confirmed the scope on 2026-12-22. Phone push and error reasons are not active scope.
- **Means:** A rules class without Qt decides each alert from reports, contact and time (KTD1), and the tray sends it with the newest frame as its icon (KTD5).
- **Authority:** Product Contract R1-R17 and the Key Decisions win on behavior; KTDs win on mechanism.
- **Execution profile:** One pull request, units U1 to U5 in order.
- **Stop conditions:** Stop and report when a settled Key Decision cannot work, or when the timelapse checks fail after the shared print identity (KTD2).
- **Open blockers:** None.
- **Product Contract preservation:** Product Contract unchanged; the Deferred to Planning questions are answered in KTD2, KTD5 and the Assumptions.

---

## Product Contract

### Summary

Bambu Cam sends a desktop notification when a print needs the user: it finished, failed, paused, or the printer stopped reporting.
Each alert names the print and its percent and shows the newest camera frame where the operating system can show an image.
One **Print alerts** menu toggle, on by default, controls the feature, and alerts work also while the widget is hidden to the tray.

### Problem Frame

A user starts a print and then works in other windows or hides the widget to the tray.
Today the app tells them nothing about the print; they learn its state only when they look.
A failed or paused print then waits for minutes or hours, which costs time and filament.
The app already receives the print state and the camera picture, but only while the widget is visible or a timelapse is recording, and its only notifications are about the timelapse.
A LAN-only Telegram alert tool for P1 and A1 printers exists, which shows that users want this signal.

### Key Decisions

- **Keep the camera open at the slow hidden rate during a print** (session-settled: user-directed — chosen over a frame only on the event and over no frame while hidden: one rule gives a recent frame for all four events, also for lost contact). Governs R9.
- **One toggle, on by default** (session-settled: user-directed — chosen over off by default and over a toggle per event: smallest surface, and most users get the value). Governs R1, R2.
- **Lost contact after 2 minutes of silence** (session-settled: user-directed — chosen over 5 and 30 minutes: a short Wi-Fi drop does not alert, and a real stop is reported quickly). Governs R6.
- **Tell the user when contact comes back** (session-settled: user-approved — chosen over silence after a lost-contact alert: the user must know that the first alert is no longer true). Governs R7, R8.
- **A click on the alert shows the widget; the widget never moves to the front by itself** (session-settled: user-directed — chosen over showing it on top on fail and pause: no window jumps over a full-screen app or a call). Governs R14.
- **Alert also while the widget is visible** (session-settled: user-directed — chosen over alerts only while hidden: the widget is small and the user is often in another app). Governs R13.
- **Alert only on a change the app saw** (session-settled: user-approved — chosen over an alert for any state found: a print that ended before the app started is old news). Governs R8, R12.
- **Alerts do not keep the computer awake** (session-settled: user-approved — chosen over keeping it awake during each print: the timelapse already does that when the user wants it). A sleeping computer sends no alert.

### Requirements

**Control**

- R1. A **Print alerts** menu item turns alerts on and off; it is on by default and the choice persists between runs.
- R2. When alerts are off, the app sends no print alerts and keeps no connection open for them.

**Events**

- R3. When the print state changes to Finished, the app sends one alert.
- R4. When the print state changes to Failed, the app sends one alert, also for a print the user cancelled.
- R5. Each change to Paused sends one alert, also for a pause the user started; a resume sends none.
- R6. When a print is active (Preparing, Printing or Paused) and the app gets nothing from the printer (no report and no keepalive reply) for 2 minutes, the app sends one "Lost contact" alert for that period of silence.
  Time while the computer sleeps does not count as silence.
- R7. When reports come back after a lost-contact alert and the same print is still active, or the printer no longer shows that print, the app sends one "Back in contact" alert with the current state.
- R8. When reports come back after a lost-contact alert and the same print is now Finished or Failed, the app sends that state's alert (R3, R4) instead of R7.

**Alert content**

- R9. While alerts are on and a print is active, the camera stays open at the slow hidden rate, also while the widget is hidden.
- R10. Each alert includes the newest camera frame where the operating system can show an image; for a lost-contact alert, that is the last frame before the silence.
- R11. Each alert is sent as text in all cases and names the print and its percent, for example "Benchy.3mf failed at 63%" or "Lost contact at 63%".

**Behavior**

- R12. A change counts only when the app saw the same print in its earlier state; a print found already ended at app start gives no alert.
- R13. Alerts are sent whether the widget is visible or hidden.
- R14. A click on an alert shows the widget, where the operating system reports the click.
- R15. While alerts are on, the status connection stays open while the widget is hidden, for as long as the app runs.
- R16. The existing timelapse notifications keep their current behavior.
- R17. A change of printer settings forgets the known print and sends no alert.

### Acceptance Examples

- AE1. **Covers R6, R7.** Given a print at 63% and the widget hidden, when Wi-Fi drops for 3 minutes and comes back with the print at 65%, then the user gets "Lost contact at 63%" and then "Back in contact at 65%".
- AE2. **Covers R6.** Given a print at 40%, when the app gets nothing from the printer for 90 seconds and then contact comes back, then no alert is sent.
- AE3. **Covers R8.** Given "Lost contact at 63%" was sent, when reports come back and show the same print as Failed, then the user gets the Failed alert and no "Back in contact" alert.
- AE4. **Covers R5.** Given a print pauses, resumes and pauses again, then the user gets two Paused alerts and no resume alert.
- AE5. **Covers R12.** Given the app starts while the printer shows a Finished print, then no alert is sent.
- AE6. **Covers R2, R15.** Given alerts are off and no timelapse mode is on, when the widget is hidden, then the app closes its printer connections, as it does today.
- AE7. **Covers R13.** Given the widget is visible, when the print finishes, then the user gets the Finished alert.
- AE8. **Covers R6, R12.** Given a print at 50%, when the computer sleeps for an hour and wakes to the same print Finished, then the user gets the Finished alert and no "Lost contact" alert.
- AE9. **Covers R6, R7.** Given "Back in contact at 65%" was sent, when the app again gets nothing from the printer for 2 minutes, then the user gets a new "Lost contact at 65%" alert.
- AE10. **Covers R17.** Given a print is active, when the user changes the printer settings to another printer, then no alert is sent for the first print.
- AE11. **Covers R7.** Given "Lost contact at 63%" was sent, when the printer comes back Idle after a power cut, then the user gets one "Back in contact" alert that says the printer is idle.

### Scope Boundaries

- Phone push (ntfy, Telegram, webhook). It works only while the computer is on, and is a likely follow-up.
- Error reasons and codes in the alert text.
- A toggle for each event, sounds, and quiet hours.
- Moving the widget to the front by itself.
- Keeping the computer awake for alerts.

### Dependencies / Assumptions

- With no system tray, hiding the widget quits the app (`bambu_cam.py`, `App.hide`). On such a desktop, alerts come only while the widget is open.
- The printer's report rate while it prints or is paused is unverified.
- The printer reports a cancelled print as Failed, so the app cannot tell the two apart (unverified).
- Image support in notifications differs per operating system. On Windows the frame can be small or missing.
- Unverified: the printer allows another camera viewer, such as Bambu Handy or Bambu Studio, while the app keeps its camera open (R9). The app already holds the camera during a print while the widget is visible or a timelapse records, so R9 adds no new kind of hold.

### Sources / Research

- `bambu_cam.py` `App.notify`: text-only notifications, tray message or `notify-send` when no tray; used only by the timelapse.
- `bambu_cam.py` `STATES` and `ACTIVE`: printer state names.
- `bambu_cam.py` `CamWidget.keep` and `_connect_needed`: which connections stay open while hidden; `HIDDEN_GAP` sets the slow hidden rate.
- `bambu_cam.py` `App.follow_timelapse`: today the status link stays open while hidden only when a timelapse mode is on.
- `bambu_cam.py` `Timelapse.tick`: silence tracking and a step cap for computer sleep.
- `internal/plans/2026-12-21-1744-feat-automatic-timelapse-plan.md`: the timelapse plan that set the hidden connection rules.
- `internal/ideation/2026-12-22-features-ideation.html`: idea I1.

---

## Planning Contract

### Key Technical Decisions

- KTD1. **The alert rules are one class without Qt, sockets or a clock.** `Alerts` receives reports, contact events, frames and the time, and gives each alert to a callback. R3 to R8, R12 and R17 are then testable with invented times, as `Timelapse` is (see origin: `internal/plans/2026-12-21-1744-feat-automatic-timelapse-plan.md`, KTD3).
- KTD2. **One print identity serves the timelapse and the alerts.** Move the field comparison of `Timelapse._same_print` and its state into a small `PrintIdentity` class. Both rule classes use it. After a new connection, a different name, ID or start time, or a lower percent, means another print (R7, R8, R12).
- KTD3. **Silence is the sum of short steps since the last packet.** The 1-second timer adds at most 5 seconds per step, as `Timelapse.tick` does, so a sleeping computer adds nothing (R6). Every packet from the printer counts as contact, also a keepalive reply. `printer_reports` reports each received packet through a callback, and `Status` and `CamWidget` pass it on as a `contact` signal. `Timelapse` keeps its own rule, which counts only reports (R16).
- KTD4. **The connection rule has one owner.** `App.follow_timelapse` becomes the one place that sets `CamWidget.keep`. Status: a timelapse mode is on, or alerts are on (R15). Camera: a video is open, or alerts are on and the known print is active (R9). Both stop while the app quits, as today.
- KTD5. **The alert goes through the tray with the frame as its icon.** `QSystemTrayIcon.showMessage` takes a `QIcon`, which Qt shows on Windows and on Linux trays. Without a tray, `notify-send -i` gets the frame as a JPEG file in the private runtime folder (`runtime_dir`). Without a frame, the tray uses its information icon (R10, R11). The title is the print name, or "Print" when it has none; the body is the event and the percent.
- KTD6. **A click shows the widget only for a print alert.** `QSystemTrayIcon.messageClicked` calls `App.show` when the last message was a print alert, so a click on a timelapse message does nothing, as today (R14, R16). `notify-send` reports no click.
- KTD7. **The newest frame is the frame of the alert.** `Alerts` keeps the last JPEG it got. When the Wi-Fi drops, the camera also stops, so the newest frame is the last frame before the silence (R10). `forget` drops it.

### High-Level Technical Design

```mermaid
stateDiagram-v2
  [*] --> Unknown
  Unknown --> Known: first report (no alert, R12)
  Known --> Known: same print, state changes\nFinished / Failed / Paused alert (R3-R5)
  Known --> Known: another print\nno alert
  Known --> Lost: active and 2 min without a packet\nLost contact alert (R6)
  Lost --> Known: same print now Finished or Failed\nthat alert (R8)
  Lost --> Known: any other report\nBack in contact alert (R7)
  Known --> Unknown: forget (alerts off, R17)
  Lost --> Unknown: forget (alerts off, R17)
```

```mermaid
flowchart LR
  Status -- report, contact --> CamWidget
  Stream -- JPEG --> CamWidget
  CamWidget -- reported, contacted, framed --> App
  Timer -- time --> App
  App --> Timelapse & Alerts
  Alerts -- alert --> Notify[App.notify: tray or notify-send]
  App -- camera and status needed (KTD4) --> CamWidget
```

### Alert texts

| Event | Body |
|---|---|
| Finished (R3) | Finished at 100% |
| Failed (R4) | Failed at 63% |
| Paused (R5) | Paused at 40% |
| Lost contact (R6) | Lost contact at 63% |
| Back in contact, same print active (R7) | Back in contact: Printing at 65% |
| Back in contact, print gone (R7, AE11) | Back in contact: Idle at 0% |

The title is the print name (KTD5). The percent is the last known `mc_percent`, rounded.

### Assumptions

- A pause from Preparing or Printing counts as a change to Paused (R5). A Finished or Failed alert needs an earlier active state of the same print (R12).
- After a lost-contact alert, a Paused print gets the Back in contact alert with the state Paused, not a second alert.
- R17 applies to each accepted settings change that differs from the current settings, also for the same printer.
- `notify-send` gets one file name for the frame. A second alert replaces the file; the earlier notification can then show the newer frame.

### Considered and not built

- **A frame age limit.** A camera that is offline for a long time gives an old frame. The newest frame is what R10 asks for, and the alert text carries the state. Reports of misleading old frames would change this.
- **A crop of the frame to a square icon.** The system scales the icon. A test on Windows that shows a frame too small to read would change this.

### Risks

- The printer may send nothing for more than 2 minutes while it prints, even with keepalive (KTD3). The keepalive asks for a reply every 30 seconds without other traffic, so contact holds while the connection lives.
- AE8 needs a new connection within 2 minutes after a wake. On Linux the monotonic clock stops during sleep, so a dead connection fails 60 seconds after the wake (`printer_reports`, `keepalive * 2`). The next try then takes up to the 10-second connect timeout plus backoff. When the Wi-Fi returns late, the user gets a Lost contact alert and then the Finished alert (R8); the alert is then true, so no wake detector is built.
- Unverified: the printer keeps `mc_percent` after a failed or cancelled print. If it resets it to 0, a report after silence shows another print (KTD2), and the Failed alert of AE3 becomes a Back in contact alert.
- Qt on Linux shows the icon of a tray message at icon size. The frame is then small; R10 allows that.

---

## Implementation Units

### U1. Shared print identity

- **Goal:** One class tells whether a report shows the print the app saw before.
- **Requirements:** R7, R8, R12, R16
- **Dependencies:** None
- **Files:** `bambu_cam.py`, `packaging/test_timelapse.py`
- **Approach:** Move `_known`, `_session`, `_unchecked` and `_same_print` from `Timelapse` into `PrintIdentity` (KTD2). `Timelapse` keeps its behavior.
- **Execution note:** Refactor only; the timelapse tests prove it.
- **Patterns to follow:** `Timelapse._same_print`.
- **Test scenarios:** (the seam is the timelapse rules; it does not see the alert rules)
  - All current timelapse rule tests pass with no change.
- **Verification:** `packaging/test_timelapse.py` passes.

### U2. Alert rules

- **Goal:** Decide each alert from reports, contact, frames and time.
- **Requirements:** R3, R4, R5, R6, R7, R8, R10, R11, R12, R17
- **Dependencies:** U1
- **Files:** `bambu_cam.py`, `packaging/test_alerts.py`
- **Approach:**
  1. Add `Alerts` (KTD1) with `report`, `contact`, `frame`, `tick` and `forget`, and the 2-minute limit as a constant.
  2. The callback gets the title, the body and the newest JPEG, or None (KTD5, KTD7, Alert texts).
  3. `active` tells whether the known print is Preparing, Printing or Paused, for KTD4.
- **Execution note:** Write the scenarios first.
- **Patterns to follow:** `Timelapse` and the `Print` helper in `packaging/test_timelapse.py`; plain scripts that print `OK:` lines and exit with `FAIL:`.
- **Test scenarios:** (the seam is `Alerts` with invented times; it does not see the wiring of U3 and U4)
  - Covers AE1. Printing at 63%, 3 minutes without contact, then a new connection at 65%: "Lost contact at 63%", then "Back in contact: Printing at 65%".
  - Covers AE2. 90 seconds without contact, then contact: no alert.
  - Covers AE3. After a lost-contact alert, the same print as Failed: only "Failed at 63%".
  - Covers AE4. Pause, resume, pause: two Paused alerts.
  - Covers AE5. A first report with Finished: no alert.
  - Covers AE8. A step of 1 hour, then a new connection with the same print Finished: only the Finished alert.
  - Covers AE9. After "Back in contact", 2 more minutes without contact: a second lost-contact alert.
  - Covers AE10. `forget`, then Finished: no alert.
  - Covers AE11. After a lost-contact alert, Idle: "Back in contact: Idle at 0%".
  - A keepalive reply alone resets the silence.
  - A new connection with a lower percent, then Finished: no alert for the first print.
  - Idle or Finished with 5 minutes without contact: no alert.
  - Each alert carries the newest frame; without a frame, None. Without a print name, the title is "Print".
- **Verification:** The scenarios pass, and the class uses no Qt type.

### U3. Contact from the status connection

- **Goal:** The app sees each packet from the printer, also a keepalive reply.
- **Requirements:** R6
- **Dependencies:** None
- **Files:** `bambu_cam.py`, `packaging/test_alerts.py`
- **Approach:** Add the packet callback to `printer_reports`, a `contact` signal to `Status`, and a `contacted` signal to `CamWidget` with the `_current` check (KTD3).
- **Patterns to follow:** `Status.report` and `CamWidget.reported`.
- **Test scenarios:** (simulated P1 with TLS on local ports; it does not prove the behavior of a real printer)
  - A simulated printer that answers only keepalive gives contact and no report.
- **Verification:** The scenario passes, and `packaging/test_relay.py` still passes.

### U4. Menu, connections and notification

- **Goal:** The user turns alerts on or off and gets each alert, hidden or not.
- **Requirements:** R1, R2, R9, R10, R11, R13, R14, R15, R16, R17
- **Dependencies:** U2, U3
- **Files:** `bambu_cam.py`, `packaging/test_alerts.py`, `packaging/test_timelapse.py`
- **Approach:**
  1. Add the checkable **Print alerts** item after **Timelapse** and store it in `QSettings` as `alerts`, default on (R1).
  2. Feed `Alerts` from `reported`, `contacted`, `framed` and `on_tick`. Turning alerts off calls `forget`.
  3. Set the connections by KTD4.
  4. Give `App.notify` an icon argument and a flag for a print alert (KTD5, KTD6). Timelapse messages keep their title, text and icon (R16).
  5. In `edit_printer`, call `forget` for a changed config (R17).
  6. In `packaging/test_timelapse.py`, start the app with alerts off, so its checks stay as they are.
- **Patterns to follow:** The **Timelapse** submenu and `set_timelapse`; `test_app` in `packaging/test_timelapse.py`.
- **Test scenarios:** (simulated P1, short limits, tray stubbed)
  - Covers AE7. A visible widget, Printing then Finished: one alert with title "Benchy", body "Finished at 100%" and an icon from the frame.
  - Covers AE1 and R15. Hidden, Printing, the simulated printer goes silent past the limit: a lost-contact alert; when it talks again, a Back in contact alert.
  - Covers AE6. Alerts off and timelapse off, hidden: no camera and no status connection.
  - Alerts on, hidden, Idle: a status connection and no camera connection. Printing: both, with the camera at the hidden rate.
  - The menu item is on at the first start, and off after a restart once turned off.
  - Covers AE10. Accepted settings for another printer during a print: no alert.
  - A click on a print alert shows the widget. A click on a timelapse message does not.
  - Without a tray, `notify-send` gets the frame file with `-i`.
- **Verification:** The scenarios pass, and `packaging/test_timelapse.py` passes with no changed expectation.

### U5. README and Windows check

- **Goal:** Users know about print alerts, and the Windows build runs the alert tests.
- **Requirements:** R1, R13
- **Dependencies:** U4
- **Files:** `README.md`, `.github/workflows/windows.yml`
- **Approach:** Add a **Print alerts** feature line and a short section after **Timelapse**: the four events, the menu item, the tray limit and the sleep limit. Run `packaging/test_alerts.py` in the Windows workflow.
- **Test expectation:** none -- text and workflow.
- **Verification:** The README names the menu item, and the Windows workflow passes.

---

## Verification Contract

| Check | Command | Proves |
|---|---|---|
| Alerts | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_alerts.py` | U2 to U4 on Linux |
| Timelapse | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_timelapse.py` | U1 and R16 |
| Relay | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_relay.py` | The X1 path still works |
| Restart | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/linux/test_restart.py` | Quit and restart still work |
| Windows build | GitHub Actions workflow *Windows build* | Tray, timelapse and alerts on Windows |

Not provable here, to report as unverified: a real printer's report rate, a cancelled print as Failed, a second camera viewer (R9), and how each desktop shows the frame.

## Definition of Done

- Each requirement has a passing check, or is named as unverified in the pull request.
- The checks above pass at the head commit.
- Files in `docs/` are unchanged.
- The diff has no code from abandoned attempts.
