---
title: Release Channels - Plan
type: feat
date: 2026-12-26
topic: release-channels
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-brainstorm
execution: code
---

# Release Channels - Plan

## Goal Capsule

- **Objective:** Users know that Bambu Cam is beta software, and a user who wants changes early gets each night's build of `main` through the normal update path, while all other users stay on stable releases.
- **Product authority:** the owner. This plan owns two parts: the Beta label and the Nightly channel.
- **Open blockers:** VD1 and VD2 (see Visual Decisions) go to the prototyper before build planning.

---

## Product Contract

### Summary

Bambu Cam shows a "Beta" label on the website, in the README, in release titles and on the app's Bambu Cam page.
A new Nightly channel builds `main` each night that it changed, and an app setting, **Updates: Stable / Nightly**, decides which channel the updater checks.

### Problem Frame

Bambu Cam has one release line.
A fix waits for the next stable version, and the owner has no way to put a change on real computers before it reaches every user.
The website and the app also do not tell users that the product is young, so they expect the maturity of finished software.

### Key Decisions

- **Beta is a label only.** It changes no behaviour, adds no crash reports or beta sign in the camera window, and the version numbers stay 1.x. (session-settled: user-directed — chosen over a behaviour change or a 0.x version: a lower number stops updates for current users, because apt and the updater only move up.) Governs R1, R2.
- **One plan for both parts.** (session-settled: user-directed — chosen over a separate plan for each part: the owner wants them together.)
- **One rolling nightly pre-release.** Each night replaces the files of one GitHub pre-release with the tag `nightly`, and the version has the form `1.14.0+nightly.YYYYMMDD`. (session-settled: user-approved — chosen over one tag for each night: no tag clutter, and a nightly user moves to stable at the next stable version.) Governs R4, R5, R6.
- **The app has the channel setting.** (session-settled: user-directed — chosen over manual downloads and an apt source only: users switch channel where they get updates.) Governs R8, R9, R10.
- **On Linux, the app shows the setup command.** (session-settled: user-directed — chosen over a Windows-only setting, or a change of the update check only: the app cannot add an apt source without root, and the user needs the exact command.) Governs R11, R12.
- **Nightly apt files are signed with a separate CI key.** The stable key in `docs/bambu-cam.gpg` stays offline and unchanged. (session-settled: user-directed — chosen over unsigned nightly builds with no apt source: apt users need signed files, and nightly runs while nobody is at the computer.) Governs R7.
- **No downgrade.** A user who switches back to Stable keeps the nightly build until a stable version is newer. Governs R10, AE3.
- **No history of nightly builds.** Only the newest nightly build is available. Governs R4.

### Requirements

**Beta label**

- R1. The website, the README, each release title and the app's Bambu Cam page say that Bambu Cam is beta software.
- R2. Stable releases stay normal GitHub releases, not pre-releases, so the stable updater and the stable apt source keep finding them.

**Nightly build**

- R3. Each night, CI builds `main` for Windows and Debian/Ubuntu only when `main` changed since the last nightly build.
- R4. A nightly build replaces the files of the one `nightly` pre-release: the installer, the `.deb`, the apt files and the notes with the SHA-256 block.
- R5. A nightly build is published only when the same CI tests that a stable build passes also pass.
- R6. A nightly version is the last stable version plus `+nightly.YYYYMMDD`. Windows, apt and the updater sort it above that stable version and below the next one.
- R7. The nightly apt files are signed with the nightly CI key. The public half of the nightly key is published for apt users.
- R8. The nightly notes say that the build is not tested, name the commit, and link to the stable release. The website download buttons give only stable releases.

**Channel setting**

- R9. The settings have **Updates: Stable / Nightly**. Stable is the default for all users, and the choice persists.
- R10. The updater offers the newest build that is newer than the running version: from stable releases and the `nightly` pre-release with Nightly, and from stable releases only with Stable.
- R11. On Windows, a nightly update installs the same way as a stable update, with the SHA-256 check of the installer.
- R12. On Linux, choosing Nightly shows the one-time command that adds the nightly apt source and key. The update message stays "run apt upgrade".
- R13. On Linux, choosing Stable while the nightly apt source is in use shows the command that removes it. The README tells apt users the same two commands.

### Visual Decisions

The directories are under `internal/prototypes/`. Build planning starts only when each decision is signed off or dropped, per `internal/visual-decisions.md`. VD1 comes first.

| ID | Decision | Surfaces that each need a verdict | Directory |
|---|---|---|---|
| VD1 | Beta label | The label on the app's Bambu Cam page, on the website and in the README, its words and its place (R1) | `2026-12-26-vd1-beta-label/` |
| VD2 | Updates setting | The Stable / Nightly choice on the settings page, and the Linux add and remove commands (R9, R12, R13) | `2026-12-26-vd2-updates-setting/` |

### Acceptance Examples

- AE1. **Covers R10, R11.** Given a Windows user on 1.14.0 who chooses Nightly, when a nightly build `1.14.0+nightly.20261228` exists, then the app offers that update and installs it after the SHA-256 check.
- AE2. **Covers R6, R10.** Given a user on `1.14.0+nightly.20261228` with Nightly, when stable 1.15.0 is out and no newer nightly build exists, then 1.15.0 sorts above the nightly build and the app offers it.
- AE3. **Covers R10.** Given a user on `1.14.0+nightly.20261228` who switches to Stable, when the newest stable version is 1.14.0, then the app offers no update and keeps the nightly build.
- AE4. **Covers R12, R13.** Given a Linux user who chooses Nightly, then the app shows the command that adds the nightly source. When the user later chooses Stable, the app shows the command that removes it.
- AE5. **Covers R3.** Given a night with no new commit on `main`, then CI publishes nothing and the `nightly` pre-release stays as it was.
- AE6. **Covers R5.** Given a nightly build whose tests fail, then the `nightly` pre-release keeps the previous build.

### Scope Boundaries

- No change to the stable release procedure in `RELEASING.md` beyond R1 (the title) and R2.
- No crash reports, telemetry or beta sign in the camera window.
- No history of nightly builds, and no way to install an older build.
- The app does not change apt sources itself.
- No Nightly download on the website.

### Dependencies / Assumptions

- The nightly CI key is a new key in a GitHub secret. The owner creates it and adds the secret, because only the owner has access to the repository secrets.
- The current updater reads `releases/latest` and skips pre-releases (`bambu_cam.py:2158`, `bambu_cam.py:2189`). Its version parser accepts only `x.y.z`, so it does not read a nightly version now.
- An apt source can point to the files of one GitHub release tag, in the same way that the stable source points to `releases/latest/download`.

### Outstanding Questions

**Resolve Before Planning**

- VD1 and VD2 (see Visual Decisions).

**Deferred to Planning**

- At what time the nightly job runs, and how it detects that `main` changed.
- Where the public half of the nightly key is published, and the exact apt source line.
- How a nightly build gets its version into the Windows build and the `.deb`.
- Whether the nightly Windows build has the same CI picture checks as a stable build.

### Sources / Research

- `RELEASING.md`: the stable release procedure and the signing rule for `docs/bambu-cam.gpg`.
- `packaging/linux/apt-repo.sh`: makes and signs the apt files.
- `.github/workflows/windows.yml`: the Windows build and its tests, started with a `version` input.
- `bambu_cam.py:2158` to `bambu_cam.py:2195`: the updater, its release URL, the pre-release skip and the version parser.
