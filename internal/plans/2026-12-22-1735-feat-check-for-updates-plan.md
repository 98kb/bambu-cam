---
title: Check for Updates - Plan
type: feat
date: 2026-12-22
topic: check-for-updates
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Check for Updates - Plan

## Goal Capsule

- **Objective:** A Bambu Cam user learns that a newer release exists without looking for it, and a Windows user gets that release with one click, without losing a print's timelapse by accident.
- **Product authority:** The repository owner confirmed the scope on 2026-12-22. Automatic install without a prompt and an install on Linux are not active scope.
- **Open blockers:** None.
- **Means:** see the Planning Contract (KTD1-KTD12).
- **Execution profile:** one pull request; `ce-work` implements, the owner merges.

---

## Product Contract

### Summary

Bambu Cam checks GitHub for the latest release when it starts and then once a day, and the user can turn the automatic check off.
When it finds a newer version, it shows one notification and keeps an **Update to X…** item at the top of the menu.
On Windows, one click downloads the installer, checks it, installs it and starts the new version; on Linux, the item shows the apt command to run.

### Problem Frame

Windows users have no update path. They stay on the version they first installed until they download the installer again.
Releases come often (five from 1.9.2 to 1.11.0 between 21 and 22 December), so these users miss fixes for printers they watch every day.
Linux users get updates through the apt repository, but many desktops do not show updates from a third-party repository, so these users do not know a new version exists either.
The app cannot tell them, because it does not know its own version. The version exists only in the tag, the `.deb` metadata and the installer metadata (`build-deb.sh:93`, `build-windows.sh:52`).

---

### Key Decisions

- KD1. **Tell, then install on one click (Windows).** The user starts each install; the app does the download, the check and the restart. (session-settled: user-directed — chosen over tell-only and over silent automatic install: tell-only keeps the manual download step users skip, and a silent install can cut a print's timelapse.) Governs R12-R18.
- KD2. **Automatic check, on by default, with an off switch.** This is the first request the app makes to the internet, so the user can turn it off and the documents say so. (session-settled: user-directed — chosen over off-by-default and over manual-only: a check the user must start does not run.) Governs R2, R3, R22.
- KD3. **Warn during a print, then let the user choose.** "After this print" is the default, and "Update now" stays possible for a user who needs a fix at once. (session-settled: user-directed — chosen over always waiting and over no check.) Governs R17-R19.
- KD4. **Linux tells only.** apt already installs updates, so the app shows the command and installs nothing. (session-settled: user-directed — chosen over no Linux support and over a `pkexec` install: a privileged install path duplicates apt and fails on systems without `pkexec` or with a held apt lock.) Governs R20.
- KD5. **One notification per version.** After it, only the menu item stays. (session-settled: user-directed — chosen over a "Skip this version" button and over a daily reminder: releases come often, so a reminder is noise, and a skip state has no real use beside a quiet menu item.) Governs R8, R9.
- KD6. **A notification click asks first on Windows; a menu click does not.** A click on a toast is often an accident, and a menu click is deliberate. (session-settled: user-directed — chosen over no confirmation and over a click that only shows the widget.) Governs R11.
- KD7. **The installer shows only its progress window.** The user sees that the update is running, with no extra clicks. (session-settled: user-directed — chosen over a silent install, which hides why the widget is gone, and over the full wizard, which adds clicks.) Governs R16.
- KD8. **A failed update tells the user and opens nothing.** A waiting update can fail when no one is at the computer, so the app never opens a window the user did not ask for. (session-settled: user-directed — chosen over always opening the release page, and over opening it only after a download the user just started.) Governs R15.

---

### Requirements

**Version**

- R1. Each release build carries its version inside the app; a copy with no version, such as a run from source, makes no update check and shows no update menu items.

**Checking**

- R2. The app checks for the latest release when it starts and then once a day while it runs.
- R3. A menu toggle, **Check for updates automatically**, is on by default and stops the checks of R2 when it is off; the setting persists.
- R4. A menu item, **Check for updates now**, is present in each build that has a version (R1) and reports one of three results: a newer version, "You have the latest version (X)", or that the check failed.
- R5. An automatic check that fails shows nothing to the user and waits for the next scheduled check.
- R6. Only the latest normal release counts, and only when its version is greater than the running version; the app never offers a pre-release or an older version.
- R7. The check sends only the request for the latest release, with no printer data, no user data and no identifier.

**Telling the user**

- R8. The first time the app finds a given newer version, it shows one desktop notification; it never shows a notification for that version again, also after a restart.
- R9. While a newer version exists, both the tray menu and the right-click menu show **Update to X…** at the top.
- R10. The update notification shows also when **Print alerts** is off.
- R11. A click on the update notification does what **Update to X…** does; on Windows it first asks "Update Bambu Cam to X?" with **Update** and **Later**, and during a print the warning of R17 is the only question.

**Windows install**

- R12. Selecting **Update to X…** downloads that release's installer and compares its SHA-256 with the digest in the release notes.
- R13. During the download, the menu item reads "Downloading X… N%" and cannot be selected.
- R14. Each time a download starts, one notification says "Downloading Bambu Cam X. It installs when the download is done."; R8's once-per-version rule does not apply to it.
- R15. When the download fails, the notes hold no digest for the installer, or the digests differ, the app installs nothing and shows a notification that the update failed, whose click opens the release page; the menu item returns to **Update to X…**.
- R16. With a verified installer, the app runs it and quits; the installer shows only its progress window, with no pages or buttons, and the new version starts when the install ends.
- R17. When a print is running, a dialog first warns that updating now ends the print's timelapse early, when one is recording, and offers **After this print** (the default) and **Update now**. The app checks again just before it runs the installer, so a print that started after the user chose to update gets the same warning.
- R18. **After this print** starts the install of R12-R16 when the print finishes, fails or is cancelled, after the timelapse video is saved, and the menu item shows that an update is waiting.
- R19. Selecting the waiting item asks **Update now** or **Cancel the waiting update**; cancel puts **Update to X…** back.

**Linux**

- R20. Selecting **Update to X…** on Linux opens a window that shows `sudo apt update && sudo apt upgrade` with a **Copy** button, and installs nothing.

**Documents**

- R22. The README and the website say that the app asks GitHub for the latest release, and how to turn that off.

---

### Key Flows

- F1. Windows update with no print running
  - **Trigger:** A check (R2 or R4) finds a newer version.
  - **Steps:** Notification (R8); the user selects **Update to X…** (R9), or clicks the notification and confirms (R11); a notification says the download started (R14) and the menu item shows progress (R13); digest check (R12); the installer runs with its progress window and the app quits; the new version starts (R16).
  - **Covered by:** R2, R8, R9, R11, R12, R13, R14, R16
- F2. Windows update during a print
  - **Trigger:** The user selects **Update to X…** while a print runs.
  - **Steps:** Warning dialog (R17); on **After this print**, the menu shows the waiting update and the download starts when the print ends (R18); on **Update now**, F1 continues from the download; while it waits, the user can update now or cancel (R19).
  - **Covered by:** R17, R18, R19

---

### Acceptance Examples

- AE1. **Covers R17, R18, R14.** Given a print at 40% with a timelapse recording, when the user selects **Update to X…** and presses Enter, then nothing installs; when the print finishes and the video is saved, the "Downloading…" notification shows and the install starts.
- AE2. **Covers R15.** Given a downloaded installer whose SHA-256 differs from the release notes, when the check runs, then nothing installs, a notification says the update failed, no browser window opens, and the menu shows **Update to X…** again.
- AE3. **Covers R5, R4.** Given no network, when the daily check runs, then the user sees nothing; when the user selects **Check for updates now**, then the user sees that the check failed.
- AE4. **Covers R8.** Given the user saw the notification for 1.12.0 and then restarted the app, when the next check finds 1.12.0 again, then no notification shows, and **Update to 1.12.0…** is still in the menu.
- AE5. **Covers R20.** Given a Linux system, when the user selects **Update to X…**, then the window shows the apt command with a **Copy** button, and nothing installs.
- AE6. **Covers R11.** Given no print running on Windows, when the user clicks the update notification, then a dialog asks "Update Bambu Cam to X?"; **Later** closes it and changes nothing, **Update** starts F1 at the download.
- AE7. **Covers R1.** Given the app run from source with no version, then it makes no update check and its menus have no update items.

---

### Success Criteria

- A Windows user on the previous release reaches the new release with one click and no visit to the browser, verified on a real Windows 10 or 11 device.

---

### Scope Boundaries

- An automatic install with no prompt.
- An install on Linux, through `pkexec` or otherwise.
- A "Skip this version" button and repeated reminders.
- Release notes inside the app; the release page has them.
- A pre-release or beta channel.
- Code signing of the installer and delta updates.

---

### Dependencies / Assumptions

- The release notes keep the SHA-256 block in `sha256sum` format, as `RELEASING.md` step 2 requires and v1.11.0 does.
- Each `.deb` from 1.9.3 on installs the apt source as a conffile (`build-deb.sh:84`), so each Linux install that has the update check also has the apt repository.
- The installer keeps its fixed name, `bambu-cam-setup.exe`, and installs per user with no administrator rights (`packaging/windows/bambu-cam.iss:12`, `:16`).
- On Linux without a tray, `notify-send` reports no click, so R11 applies only where the tray shows the notification (`bambu_cam.py:1878`).
- Unverified assumption: Windows SmartScreen does not stop an installer that the app downloaded itself; check on a real device.
- The menu items and the dialogs change what the user sees, so the pull request needs visual evidence stills (`packaging/evidence/`).

---

### Outstanding Questions

**Resolved in planning** (each answer is a KTD in the Planning Contract)

- How the app starts the new version after the installer ends: KTD6.
- Whether a waiting **After this print** update (R18) survives a quit or a restart of the app: KTD8.
- How long the app waits without contact before it treats the print as ended: KTD8.
- Which GitHub address the check reads, and the rate limit: KTD2.
- How **Update now** during a recording (R17) keeps the video: KTD7.
- Whether a waiting update installs X or the newest release: KTD8.

---

### Sources / Research

- `RELEASING.md`: release names, the SHA-256 block, the `latest` links.
- `bambu_cam.py:1770` saves the frames of an interrupted timelapse as a shorter video at the next start.
- `bambu_cam.py:1878` falls back to `notify-send` when there is no tray.
- `bambu_cam.py:1954` (`fill_menu`) builds both the tray menu and the right-click menu.
- `build-deb.sh:84` installs the apt source as a conffile.

---

## Planning Contract

**Product Contract preservation:** Product Contract unchanged. The Deferred to Planning questions moved to "Resolved in planning", with each answer in a KTD below.

**Means:** a version file that the builds write, one GitHub API request for the latest release, rule classes without Qt, and the Inno Setup installer in silent mode with a restart flag (KTD1-KTD12).

### Key Technical Decisions

- KTD1. **The version is a file next to the app, written by the build.** `build-deb.sh` writes `$VERSION` to `/opt/bambu-cam/version`; `build-windows.sh` writes it to the stage folder, and `bambu-cam.spec` adds it to the app folder (`APP_DIR`). `app_version()` reads `APP_DIR / "version"` and accepts only `x.y.z`. A run from source has no file, so it gets `None`, which removes every update item and every check (R1, AE7). A CI build without a version input writes `0.0.0`; that build is never published.
- KTD2. **The check reads `https://api.github.com/repos/98kb/bambu-cam/releases/latest`.** GitHub returns only the newest normal release from this address, never a draft or a pre-release (R6). The request has `User-Agent: bambu-cam` and `Accept: application/vnd.github+json`, with no version, no token, no cookie, and no header beyond the `Host`, `Accept-Encoding` and `Connection` headers that `urllib` adds (R7). A check at the start, one each day and one on each **Check for updates now** stay far under the limit of 60 requests per hour for each address with no account. A `403` or `429` answer counts as a failed check (R5).
- KTD3. **Network work runs in a `QThread` with `urllib`; the rules have no Qt.** `Qt` TLS is not in the Windows build (`bambu-cam.spec` drops `tls`), so `urllib` with `ssl.create_default_context()` makes the requests, as Python's own TLS check of the GitHub certificate. A pure `Updates` class holds the state (none, available, downloading, waiting) and decides the notifications, as `Alerts` and `Timelapse` do (KTD1 of the print-alerts plan). Pure helpers parse the version, read the release JSON and find the installer digest in the notes.
- KTD4. **The daily check uses the wall clock.** The app keeps the wall-clock time of the last check in memory; the start check sets it. A one-hour `QTimer` checks when 24 hours have passed, so a computer that slept still checks once a day (R2). The toggle stops the timer and the start check; **Check for updates now** works also when the toggle is off (R3, R4).
- KTD5. **The notified version persists in `QSettings`.** `update/notified` holds the last version that got a notification; a check notifies only for a greater version (R8, AE4). A manual check always reports its result in a dialog, also for a version already notified; the dialog is not a notification, so R8 holds (R4, KTD11).
- KTD6. **The installer runs as `bambu-cam-setup.exe /SILENT /SUPPRESSMSGBOXES /NORESTART /update=1`, after the app has quit.** `/SILENT` shows only the progress window (KD7, R16). A new `[Run]` entry starts `bambu-cam.exe` when `{param:update}` is `1`; the existing entry keeps `skipifsilent`, so the CI's silent install still starts nothing. The app starts the installer from `main()` after `qapp.exec()` returns, as the Linux restart uses `os.execv` there. It starts it detached through `cmd /c` (no window) so that a nonzero exit code, from a failure or from Cancel in the progress window, starts the old `bambu-cam.exe` again; Inno rolls back, so the old version is still installed.
- KTD7. **"Update now" during a recording keeps the video.** The update calls `App.quit()`, which finishes the open clip and waits until each `Saver` is done; only then does `qapp.exec()` return and the installer start. So the installer's `CloseApplications=yes` never meets a running encode. While the app waits for the encode, the menu item reads "Installing X when the video is saved…" and cannot be selected. `App.show()` already takes a quit back (`restart = False`); it also clears `app.installer`, deletes the file and returns the state to available, so a later normal quit never runs an installer. The new version starts a second video for the rest of the print; this is the "ends the print's timelapse early" of R17.
- KTD8. **A waiting update lives only in memory and installs the newest known release.** A quit or restart drops it, and the menu shows **Update to X…** again (no persisted state). It starts when the print state leaves `ACTIVE` (`FINISH`, `FAILED`, `IDLE`), or after `STATUS_LIMIT` (30 minutes) with no report, the same limit that ends a timelapse video; then it waits until no `Saver` runs (R18). It installs the release of the latest check at that time, which is X or newer; when a check finds a newer Y during the wait, the waiting item text changes to Y and the state stays waiting.
- KTD9. **The app keeps the status connection while it offers a Windows update.** R17 needs the print state. Today the status connection is open only for a timelapse mode or alerts. `App.follow` also keeps it while an update is available, downloading or waiting on Windows. "A print is running" means the last report's `gcode_state` is in `ACTIVE`.
- KTD10. **A click on a notification follows the kind of the last message.** `alert_shown` becomes `message`: `alert`, `update`, `failed`, or `None`. The R14 "Downloading…" notification has kind `None`, so a click on it does nothing. An `update` click follows the current menu item: the R11 confirm when available, nothing while downloading or installing, the R19 dialog while waiting. `failed` opens the release page with `QDesktopServices.openUrl` (R15). `notify-send` reports no click, as before.
- KTD11. **Dialogs are `QMessageBox` with named buttons; the Linux window is a small `QDialog`.** Confirm (R11): "Update Bambu Cam to X?" with **Update** and **Later**. Print warning (R17): **After this print** is the default button, so Enter waits (AE1). Waiting (R19): **Update now** and **Cancel the waiting update**. Esc and the close button mean **Later** on R11, close with no change on R17 (the state stays available), and keep the wait on R19. Manual check (R4): a dialog with the result; for a newer version it has **Update to X…** and **Close**. Linux (R20): a read-only line with `sudo apt update && sudo apt upgrade` and a **Copy** button that sets the clipboard.
- KTD12. **The menu item text follows the state, set in place.** `fill_menu` adds the update item first, then a separator. Progress (R13) changes the text of the live `QAction`s, so an open menu is not rebuilt each percent. The toggle and **Check for updates now** go after **Start at login**.

### High-Level Technical Design

```mermaid
stateDiagram-v2
  [*] --> None
  None --> Available: check finds newer X (notify once, R8)
  Available --> Available: check finds newer Y (notify once)
  Available --> Downloading: Update (no print, or Update now)
  Available --> Waiting: After this print (R17)
  Waiting --> Available: Cancel the waiting update (R19)
  Waiting --> Downloading: print ended and video saved (R18), or Update now
  Downloading --> Available: failure or digest mismatch (R15)
  Downloading --> Waiting: print check, After this print (R17); file deleted
  Downloading --> Installing: digest equal; no print, or Update now (R17)
  Installing --> Available: show() takes the quit back
  Installing --> [*]: app quits, installer runs, new version starts (R16)
```

```mermaid
flowchart LR
  Timer[1 h timer / start / menu] --> Check[Checker QThread: GitHub API]
  Check -- release --> Updates[Updates rules]
  Updates -- notify, menu text --> App
  App -- Update --> Download[Downloader QThread: installer + SHA-256]
  Download -- path --> App
  App -- quit, savers done --> Main[main: run installer]
```

### Texts

| Where | Text |
|---|---|
| Notification, new version (R8) | Title "Bambu Cam X is available"; body "Select Update to X… in the menu." (Linux: "Run sudo apt update && sudo apt upgrade.") |
| Manual check dialog, newer (R4) | "Bambu Cam X is available." |
| Manual check dialog, latest (R4) | "You have the latest version (X)" |
| Manual check dialog, failed (R4) | "Could not check for updates" |
| Download start (R14) | "Downloading Bambu Cam X. It installs when the download is done." |
| Failed (R15) | Title "Update failed"; body "Bambu Cam X was not installed. Click to open the release page." |
| Print warning (R17), recording | "A print is running. Updating now ends its timelapse early." |
| Print warning (R17), no recording | "A print is running. Bambu Cam closes while it updates." |
| Menu, waiting (R18) | "Update to X after this print…" |
| Waiting dialog (R19) | "Bambu Cam X installs after this print." |
| Menu, installing (KTD7) | "Installing X when the video is saved…" |

### Assumptions

- The release JSON has `tag_name` `vX.Y.Z`, `html_url`, `body` and an asset named `bambu-cam-setup.exe` with a `browser_download_url`. A release without the asset counts as a failed download (R15).
- The digest line in the notes is `sha256sum` format: 64 hex characters, two spaces or a space and `*`, then `bambu-cam-setup.exe`.
- The bundled Python on Linux finds the system CA certificates (`/etc/ssl`); unverified, it shows as a failed check if not.

### Considered and not built

- Reading `releases/latest/download/…` with no API: it gives the installer but not the version or the notes.
- Persisting a waiting update across restarts: no requirement needs it, and a stale wait after a restart could install during a later print.

### Risks

- SmartScreen can stop the downloaded installer (assumption in the Product Contract); only a real device proves it.
- `docs/` publishes on merge, before a release with the feature exists; the text says what the app does from its next version.

---

## Implementation Units

### U1. Version in the build

- **Goal:** Each release build knows its version; a run from source does not.
- **Requirements:** R1, AE7
- **Dependencies:** None
- **Files:** `bambu_cam.py`, `build-deb.sh`, `build-windows.sh`, `packaging/windows/bambu-cam.spec`, `packaging/test_update.py`
- **Approach:** KTD1. `app_version(folder=APP_DIR)` returns the stripped text of `version` when it matches `^\d+\.\d+\.\d+$`, else `None`.
- **Test scenarios:** no file gives `None`; `1.12.0\n` gives `"1.12.0"`; `junk` gives `None`.
- **Verification:** `packaging/test_update.py` passes; `build-deb.sh` with `VERSION=9.9.9` puts `9.9.9` in `/opt/bambu-cam/version` of the package.

### U2. Release check and update rules

- **Goal:** Decide from the running version and a release what the user sees.
- **Requirements:** R2, R4, R5, R6, R7, R8, R10
- **Dependencies:** U1
- **Files:** `bambu_cam.py`, `packaging/test_update.py`
- **Approach:** KTD2-KTD5. Pure `parse_version`, `release_from_json`, `installer_digest`; class `Updates` with the states of the design; `Checker(QThread)` emits the release or an error.
- **Test scenarios:** (the seam is the pure functions, `Updates` and `Checker` against a local HTTP server; not GitHub itself)
  - `1.12.0` > `1.11.0`; `1.10.0` > `1.9.9`; equal or older gives no update (R6).
  - First find of 1.12.0 notifies once; a second find, also after a new `Updates` with the same stored version, does not (R8, AE4).
  - An automatic failure sends nothing; a manual failure says the check failed; a manual check with no newer version says "You have the latest version (X)" (R4, R5, AE3).
  - The request has `User-Agent: bambu-cam` and `Accept`, and no other header except `Host`, `Accept-Encoding: identity` and `Connection: close` (R7).
  - Digest found in notes with `*` and without; missing gives `None`.
- **Verification:** the scenarios pass.

### U3. Download, verify and install (Windows)

- **Goal:** One click gets the verified installer to run and the new version to start.
- **Requirements:** R12, R13, R14, R15, R16
- **Dependencies:** U2
- **Files:** `bambu_cam.py`, `packaging/windows/bambu-cam.iss`, `.github/workflows/windows.yml`, `packaging/test_update.py`
- **Approach:** KTD6, KTD10. `Downloader(QThread)` writes to a private temp folder, emits percent, and at the end compares SHA-256 with the notes. Success sets `app.installer`, then U4's print check (R17) runs: with no print, or on **Update now**, the app calls `app.quit()`; on **After this print**, the app deletes the file and the state becomes waiting (KTD8). `main()` starts the installer detached after `qapp.exec()` (KTD6). Failure notifies and returns the state to available.
- **Test scenarios:** local server: equal digest gives the file; changed bytes, no digest and a 404 each give a failure with no file left (R12, R15, AE2); progress reaches 100.
- **Verification:** the scenarios pass; the Windows workflow installs with `/SILENT /update=1` and sees the app start, and a step reads the real `releases/latest` with `Checker` and `Downloader` and matches the digest (no install).

### U4. Print-aware flow, menus and dialogs

- **Goal:** The user starts, delays or cancels the update from the menu or the notification.
- **Requirements:** R3, R9, R11, R13, R17, R18, R19, R20, F1, F2, AE1, AE5, AE6
- **Dependencies:** U2, U3
- **Files:** `bambu_cam.py`, `packaging/test_update.py`
- **Approach:** KTD7-KTD12. App wiring: settings, timers, menu items, notification click, dialogs, status connection, waiting update ending on print end and saver idle, R17 re-check before the installer runs.
- **Test scenarios:** (the app with stubbed dialogs, network and tray; not a real printer)
  - A running print and Enter in the warning: nothing downloads; a `FINISH` report and no saver start the download (AE1).
  - Waiting, then **Cancel the waiting update**: the item reads **Update to X…** again (R19).
  - A print that starts during the download gets the warning before the installer runs (R17).
  - No version: the menu has no update item (AE7); the toggle off: no automatic check runs (R3).
  - Linux path: the item opens the apt window and nothing downloads (AE5).
  - A verified download, then `show()` before the savers finish, then a normal quit: no installer runs (KTD7).
  - A click on the update notification while downloading does nothing; while waiting it opens the R19 dialog (KTD10).
  - Esc on the R17 dialog leaves the state available (KTD11).
- **Verification:** the scenarios pass, and `test_alerts.py`, `test_timelapse.py`, `test_relay.py` and `linux/test_restart.py` still pass.

### U5. Documents and visual evidence

- **Goal:** Users know the app asks GitHub and how to stop it; the PR shows each new look.
- **Requirements:** R22
- **Dependencies:** U4
- **Files:** `README.md`, `docs/index.html`, `packaging/evidence/check_for_updates.py`
- **Approach:** a README section **Updates** and a sentence on the website's "It stays on your own network" section; an evidence recipe that renders the menu in the available, downloading (with a percent) and waiting states, each with the toggle and **Check for updates now**; the R4, R11, R17 and R19 dialogs; the Linux window; and the notifications.
- **Test expectation:** none for text; the recipe runs under `evidence.py capture`.
- **Verification:** the recipe gives stills at the head commit.

---

## Verification Contract

| Check | Command | Proves |
|---|---|---|
| Updates | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_update.py` | U1 to U4 on Linux |
| Alerts | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_alerts.py` | No regression |
| Timelapse | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_timelapse.py` | No regression |
| Relay | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_relay.py` | No regression |
| Restart | `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/linux/test_restart.py` | Quit and restart still work |
| Package | `VERSION=9.9.9 ./build-deb.sh` and `dpkg-deb --fsys-tarfile` | The version file is in the package |
| Windows build | GitHub Actions workflow *Windows build* | Tests on Windows; install with `/update=1` starts the app; the real `releases/latest` is read, its installer downloaded and its digest matched |
| Evidence | `packaging/evidence/evidence.py capture packaging/evidence/check_for_updates.py` | Stills for the PR |

Not provable here, to report as unverified: SmartScreen, Cancel in the progress window restarting the old version, the progress window look, and the success criterion on a real Windows 10 or 11 device.

## Definition of Done

- Each requirement has a passing check, or is named as unverified in the pull request.
- The checks above pass at the head commit.
- `docs/` changes only for R22.
- The diff has no code from abandoned attempts.
