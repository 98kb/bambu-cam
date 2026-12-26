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
- **Means:** one rolling `nightly` pre-release that CI rebuilds from `main` (KTD3, KTD4), a version with a `+nightly.YYYYMMDD` part that every updater sorts (KTD1), and a channel setting that adds the nightly pre-release to the update check (KTD5).
- **Open blockers:** none. VD1 and VD2 are signed off (see Visual Decisions).
- **Product Contract preservation:** Product Contract unchanged, except that VD1 and VD2 now say that they are signed off, and Resolve Before Planning is empty.
- **Stop conditions:** stop when a requirement can be met only by the app changing apt sources, by a new runtime dependency, or by a change to the stable key or the stable release procedure beyond R1 and R2.
- **Execution profile:** one PR, from branch `t3/release-channels` to `main`. `ce-work` implements, the lfg pipeline reviews and opens the PR, the owner merges after the merge gates in Open Questions.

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

The directories are under `internal/prototypes/`. Both decisions are signed off: VD1 on 2026-12-26, direction c, **A beta tag**; VD2 on 2026-12-27, direction b, **Under the choice**. The build target is the prototype game `internal/prototypes/2026-12-26-release-channels-game/` (`beta.js`, `beta.css`, `updates.js`, `updates.css`), and DESIGN.md has the rules (commits 63918c1 and 682e794).

| ID | Decision | Surfaces that each need a verdict | Directory |
|---|---|---|---|
| VD1 | Beta label | The label on the app's Bambu Cam page, on the website and in the README, its words and its place (R1) | `2026-12-26-vd1-beta-label/` (signed off) |
| VD2 | Updates setting | The Stable / Nightly choice on the settings page, and the Linux add and remove commands (R9, R12, R13) | `2026-12-26-vd2-updates-setting/` (signed off) |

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

- None. VD1 and VD2 are signed off.

**Deferred to Planning** (all resolved in the Planning Contract)

- At what time the nightly job runs, and how it detects that `main` changed: KTD3.
- Where the public half of the nightly key is published, and the exact apt source line: KTD6.
- How a nightly build gets its version into the Windows build and the `.deb`: KTD1, KTD4.
- Whether the nightly Windows build has the same CI picture checks as a stable build: yes, KTD4.

**Merge gates** (the owner clears them; they do not block the build)

- G1. The owner runs `packaging/linux/nightly-key.sh` (U4). It adds the environment `nightly` with the secret `NIGHTLY_SIGNING_KEY` and writes `docs/bambu-cam-nightly.gpg`, which the owner commits to this branch. Without it, the Linux add command points to a missing key and the nightly job fails at its publish step.
- G2. The first release with the title "Bambu Cam X.Y.Z beta" is public (RELEASING.md, step 3), because a merge publishes the README badge and the website tag. The beta tag in the app then ships with the release after it.

### Sources / Research

- `RELEASING.md`: the stable release procedure and the signing rule for `docs/bambu-cam.gpg`.
- `packaging/linux/apt-repo.sh`: makes and signs the apt files.
- `.github/workflows/windows.yml`: the Windows build and its tests, started with a `version` input.
- `bambu_cam.py:2158` to `bambu_cam.py:2195`: the updater, its release URL, the pre-release skip and the version parser.

---

## Planning Contract

### Key Technical Decisions

- **KTD1. One version grammar everywhere: `X.Y.Z` or `X.Y.Z+nightly.YYYYMMDD`.** The app parses it as four numbers, with 0 as the fourth for a stable version, so `1.14.0` < `1.14.0+nightly.20261228` < `1.15.0`. `build-deb.sh` and `build-windows.sh` accept the same two forms and nothing else. Debian sorts `+` after the end of a version, so apt agrees with the app without a revision or a `~`. Inno Setup gets the version only as `AppVersion` text and compares nothing. Governs R6.
- **KTD2. The updater reads the nightly version from the release title.** The tag is always `nightly`, so it cannot carry the version. The title is "Bambu Cam 1.14.0+nightly.20261228 beta" (R1 asks for "beta" in each release title), and the updater takes the word after "Bambu Cam ". A pre-release is accepted only with the tag `nightly` and a title in that form; a stable release is still read only from its tag. Chosen over a version asset, which costs a second download, and over a line in the notes, which a person edits by hand. Governs R6, R10.
- **KTD3. The nightly job runs at 02:30 UTC, and it builds only when `main` moved.** A `plan` job compares the commit of `main` with the commit that the notes of the `nightly` pre-release name (R8), and it stops the run when they are equal (AE5). The notes are the record, not the tag: GitHub can refuse to move a tag with the job token when the commits between change `.github/workflows/`. The job builds only from `main`: a run on another ref stops, so no unreviewed branch reaches nightly users. Every job builds, names and tags the one commit `github.sha`. It also stops when the `nightly` pre-release already has today's version: one version must never name two different packages, because apt keeps the first one it saw and a client that downloads during the change gets a hash failure. `workflow_dispatch` starts the same job by hand. Governs R3.
- **KTD4. The nightly job calls the Windows workflow that a stable build uses.** `windows.yml` gets a `workflow_call` trigger with the same `version` input, so the nightly installer passes every test and makes every picture of a stable build. A `linux` job builds the `.deb` from the same commit with `build-deb.sh`. A `publish` job runs only when both pass (AE6, R5). It is the only job with `contents: write` and the only one that gets the key. Chosen over a copy of the Windows steps, which would drift from the stable checks. Governs R3, R4, R5.
- **KTD5. The channel is the QSettings key `update/channel`: `stable` or `nightly`, and any other value reads as `stable`.** With Nightly, the check asks for `releases/latest` and `releases/tags/nightly`, and it offers the newest of the two that is newer than the running version. A failure or a 404 of the nightly request leaves the stable answer; a failure of the stable request is a failed check, as now. On Linux the nightly request is made only when the nightly apt source exists, because apt cannot install a nightly build without it. Governs R9, R10, AE1, AE2, AE3. (Rule from the Key Decision "No downgrade".)
- **KTD6. The nightly key and the apt line.** The public key is `docs/bambu-cam-nightly.gpg`, served at `https://bambu-cam.98kb.dev/bambu-cam-nightly.gpg`, next to the stable key and from the same signed-off `main`. Chosen over an asset of the `nightly` release: anyone who can replace the files could then also replace the key. The source line is `deb [arch=amd64 signed-by=/etc/apt/keyrings/bambu-cam-nightly.gpg] https://github.com/98kb/bambu-cam/releases/download/nightly /`, in `/etc/apt/sources.list.d/bambu-cam-nightly.list`. The commands are the ones of the prototype game (`updates.js`, `ADD` and `REMOVE`): they already have this shape. The stable source stays, so apt takes the higher of the two versions, and after the remove command the installed nightly build stays (no downgrade). Governs R7, R12, R13.
- **KTD7. The app finds the nightly source by the file `/etc/apt/sources.list.d/bambu-cam-nightly.list`.** It reads nothing else and changes nothing. Governs R12, R13. (Key Decision "On Linux, the app shows the setup command".)
- **KTD8. The private nightly key is an ASCII-armoured key without a passphrase, in the secret `NIGHTLY_SIGNING_KEY`.** Nobody is at the computer at 02:30. The secret is in the GitHub environment `nightly`, whose deployment branch is only `main`, so a workflow on another branch cannot read it. A small owner script makes the key in a throwaway GnuPG home, makes the environment when it is missing, sets the secret with `gh secret set --env nightly`, writes the public keyring and deletes the rest, so the private key exists only in the secret. `apt-repo.sh` gets an optional keyring argument; with none it signs with the stable key exactly as now. Governs R7.
- **KTD9. Publishing replaces files in a fixed order.** The job uploads the installer and the `.deb`, then `Packages`, then `InRelease`, then the notes and the title, and moves the `nightly` tag last, through the API; when GitHub refuses the move, the job gives a warning and does not fail, because the notes hold the commit. It creates the pre-release on the first run. It is always `--prerelease` and never `--latest`, so `releases/latest` and the website stay on stable releases. During the minute of the upload, an apt update can fail its hash check; it fails safe and works on the next try. A Windows client reads the `nightly` release again just before it downloads (U2), so an offer from before the upload does not fail against the new installer. Governs R2, R4, R8.

### High-Level Technical Design

```mermaid
flowchart LR
  cron["02:30 UTC or by hand"] --> plan["plan: main moved? version not yet published?"]
  plan -- no --> stop["nothing published (AE5)"]
  plan -- yes --> win["windows: windows.yml, all tests and pictures"]
  plan -- yes --> deb["linux: build-deb.sh"]
  win --> pub["publish: apt-repo.sh with the nightly key, upload, notes, move tag"]
  deb --> pub
  win -. a test fails .-> keep["the nightly pre-release keeps the last build (AE6)"]
```

The update check, as a decision table (directional):

| System | Channel | Nightly source | Releases that the check reads | Under the choice |
|---|---|---|---|---|
| Windows | Stable | — | latest | "Tested releases only.", and the keep line on a nightly build |
| Windows | Nightly | — | latest and nightly | "A new build each night…" |
| Linux | Nightly | no | latest | the add command (R12) |
| Linux | Nightly | yes | latest and nightly | "A new build each night…" + "The nightly apt source is in use." |
| Linux | Stable | yes | latest | the remove command (R13) |
| Linux | Stable | no | latest | "Tested releases only.", and the keep line on a nightly build |

### Assumptions

- The nightly date is the UTC date of the run.
- The "last stable version" of R6 is the tag of `releases/latest`.
- A change of the channel saves at once and starts a check. An update that is only offered and comes from the other channel is dropped; a download or an install that has started goes on.
- Two nightly builds on one UTC day are not possible (KTD3); the second waits for the next night.
- The research for this plan was done in this session from the files below, without research subagents.

### Considered and Not Built

- A check in the `plan` job for a missing `docs/bambu-cam-nightly.gpg`: G1 gates the merge on it, and without it the publish step fails visibly to the owner. A repeated failure after the merge would change this.
- A signature of the Windows installer beyond its SHA-256 in the notes: stable releases have the same trust today (R11 asks for the same check). A leak of a token with `contents: write` would change this.

### Implementation Constraints

- `bambu_cam.py` stays one file, with no new runtime dependency.
- The look follows DESIGN.md (Beta tag, Settings, Words) and the prototype game; where they differ, DESIGN.md is right.
- The stable key, the stable apt source and the stable steps of RELEASING.md do not change.
- The checkout is shared with the prototyper thread: change only the files below.

### Sources / Research

- `bambu_cam.py`: `parse_version`, `newer`, `app_version`, `release_from_json`, `Updates`, `Checker` (section "updates"); `ProgramPane`, `Choice`, `Heading`, `UpdatePane` (the Linux command and Copy); `COLORS`.
- `packaging/test_update.py` (rules, a local server for the check, the app), `packaging/test_settings.py`, `packaging/test_design.py` (fails now on `colors.tape`).
- `.github/workflows/windows.yml`, `build-windows.sh`, `build-deb.sh`, `packaging/linux/apt-repo.sh`, `packaging/linux/test_apt.sh`, `RELEASING.md`.
- `packaging/evidence/settings.py`, `packaging/evidence/website.py`, `packaging/evidence/evidence.py`.

---

## Implementation Units

### U1. Versions with a nightly part

**Goal:** the app, the `.deb` build and the Windows build accept and sort `X.Y.Z+nightly.YYYYMMDD`.
**Requirements:** R6, AE2; KTD1.
**Dependencies:** none.
**Files:** `bambu_cam.py`, `build-deb.sh`, `build-windows.sh`, `packaging/test_update.py`.
**Approach:**
1. `parse_version` accepts the optional `+nightly.` part with an eight-digit date and gives four numbers; `newer` and `app_version` follow it.
2. The two build scripts use the same pattern for `VERSION`.
**Test scenarios:**
- `newer("1.14.0+nightly.20261228", "1.14.0")` is true, and `newer("1.15.0", "1.14.0+nightly.20261228")` is true. Covers AE2.
- `newer("1.14.0+nightly.20261229", "1.14.0+nightly.20261228")` is true; equal versions are not newer.
- `1.14.0+nightly.2026122`, `1.14.0+beta.20261228`, `1.14.0+nightly` and `1.14.0-nightly.20261228` give no version.
- A version file with a nightly version is read.
- Where `dpkg` exists, `dpkg --compare-versions` agrees with `newer` for the pairs above.
- `build-deb.sh` and `build-windows.sh` refuse a bad version before they build (read the pattern; no full build).
**Verification:** the version tests in `test_update.py` pass.

### U2. The update check reads the channel

**Goal:** with Nightly, the check also reads the `nightly` pre-release and offers the newest newer build.
**Requirements:** R9, R10, R11, AE1, AE2, AE3; KTD2, KTD5, KTD7.
**Dependencies:** U1.
**Files:** `bambu_cam.py`, `packaging/test_update.py`.
**Approach:**
1. `release_from_json` accepts a pre-release only with the tag `nightly` and a title that names a nightly version (KTD2).
2. `Checker` gets the list of URLs for the channel and returns the newest newer release; the nightly request fails soft (KTD5).
3. The app keeps the channel in `update/channel`, and a setter saves it, drops an offered update of the other channel and starts a check.
4. On Linux, a small function says whether the nightly source file exists (KTD7); the check and the page use it.
5. The Windows download of a nightly installer is the same `Downloader`, with the SHA-256 block of the nightly notes (R11). For a release with the tag `nightly`, it first reads `releases/tags/nightly` again and downloads that release, because the files change each night under the same names (KTD9).
**Test scenarios:**
- Covers AE1. On 1.14.0 with Nightly, the local server has stable 1.14.0 and nightly `1.14.0+nightly.20261228`: the check offers the nightly build, and the download passes the SHA-256 check.
- Covers AE2. On `1.14.0+nightly.20261228` with Nightly, stable is 1.15.0 and nightly is still `…20261228`: the check offers 1.15.0.
- Covers AE3. On `1.14.0+nightly.20261228` with Stable, stable is 1.14.0: no update.
- With Stable, the check makes no nightly request.
- With Nightly and a 404 for `releases/tags/nightly`, the check gives the stable answer and does not fail.
- With Nightly and a failure of `releases/latest`, the check fails as now.
- A pre-release with another tag, a `nightly` release with a stable title, and a `nightly` release with no title are not read.
- A stored channel `"weekly"` reads as Stable; a new install is Stable.
- On Linux with Nightly and no nightly source file, the check makes no nightly request.
- After a switch from Nightly to Stable, an offered nightly update is gone; a download that has started goes on.
- The app offers `…20261228`, then the server changes to `…20261229`: Update downloads `…20261229`, and its SHA-256 check passes.
**Verification:** `test_update.py` passes, including the app tests.

### U3. The Bambu Cam page: the beta tag and the Updates choice

**Goal:** the page shows the signed-off beta tag and the **Updates** choice, with the Linux commands under it.
**Requirements:** R1, R9, R12, R13, AE4; KTD6, KTD7. Look: DESIGN.md Beta tag and Settings, VD1 and VD2 sign-offs.
**Dependencies:** U2.
**Files:** `bambu_cam.py`, `packaging/test_settings.py`, `packaging/test_design.py` (no change expected; it must pass).
**Approach:**
1. `COLORS` gets `tape` and `ink-light` from DESIGN.md; this makes `test_design.py` pass.
2. A flat beta tag after the title of the Bambu Cam page: 18 px high, 8 px after the title, centred on it, `tape` with `ink-light` text, B612 regular 12 px, 6 px at the sides, 2 px corners. Only on this page.
3. Under **Check for updates automatically**: the label **Updates** and a `Choice` of **Stable** and **Nightly**, then one `soft` line with the state in `ink`, with the words of `updates.js` (`W`, `said`).
4. On Linux, when the add or the remove command is needed (the `facts` rule in `updates.js`), the line gives way to its lead-in, a 28 px read-only field with the command in B612 Mono 12 px, and an outlined **Copy** of 28 px, which then says **Copied**. Copy puts the command on the clipboard. The field has the accessible name "Add the nightly apt source" or "Remove the nightly apt source".
5. The page reads the source file each time it refreshes; it refreshes when it opens and when the settings window gets the focus, so the command goes away after the user has run it in a terminal and comes back. The update check reads the file when it starts.
6. A run from source has no updates, so it shows the tag and no choice, as now.
**Patterns to follow:** `TimelapsePane` (a choice and its line), `UpdatePane` (the command field and Copy), `beside`, `indented`.
**Test scenarios:**
- A new install shows Stable chosen and "Tested releases only.".
- Choosing Nightly saves `nightly` at once and shows "A new build each night that the code changed. It is not tested.".
- On Stable while the running version is a nightly version (Windows), the line ends with "You keep 1.14.0+nightly.20261228 until a newer stable release is out.".
- Covers AE4. Linux, Nightly, no source file: the add lead-in, the add command and Copy show; Copy puts the add command on the clipboard and says Copied.
- Covers AE4. Linux, Stable, source file present: the remove lead-in and the remove command show.
- Linux, Nightly, source file present: no command, and "The nightly apt source is in use.".
- The source file appears while the page is open: after the window gets the focus again, the command is gone.
- The beta tag reads "Beta", is on the Bambu Cam page and on no other page.
- The body of the page with a command fits in the page (no scroll bar, nothing cut).
**Verification:** `test_design.py`, `test_settings.py` and `test_window.py` pass.

### U4. The nightly build in CI, and the owner's key script

**Goal:** each night that `main` moved, CI publishes a tested build to the `nightly` pre-release, signed with the nightly key.
**Requirements:** R2, R3, R4, R5, R6, R7, R8, AE5, AE6; KTD3, KTD4, KTD8, KTD9.
**Dependencies:** U1.
**Files:** `.github/workflows/nightly.yml` (new), `.github/workflows/windows.yml`, `packaging/linux/apt-repo.sh`, `packaging/linux/nightly-key.sh` (new).
**Approach:**
1. `windows.yml`: add `workflow_call` with the `version` input; nothing else changes.
2. `nightly.yml`, job `plan`: read `main`, the `nightly` tag and `releases/latest`; give the version `X.Y.Z+nightly.YYYYMMDD` and whether to build (KTD3): not on a ref other than `main`, not when the notes name `github.sha`, not when today's version is published.
3. Job `windows`: calls `windows.yml` with the version.
4. Job `linux`: on Ubuntu, `build-deb.sh` with the version, checks `dpkg-deb -f … Version`, uploads the `.deb` as an artifact.
5. Job `publish`: needs both; runs in the environment `nightly`; imports `NIGHTLY_SIGNING_KEY` into a throwaway GnuPG home; runs `apt-repo.sh` with `docs/bambu-cam-nightly.gpg`; writes the notes (R8: not tested, the commit as a link, a link to the stable release, the SHA-256 block of the installer and the `.deb`); then publishes in the order of KTD9. A `concurrency` group lets one nightly run at a time.
6. `apt-repo.sh`: an optional second argument, the keyring; the default is `docs/bambu-cam.gpg`, so the stable procedure is the same.
7. `nightly-key.sh` (KTD8): needs `gpg` and `gh`; makes the environment `nightly` with `main` as its only deployment branch; refuses to overwrite an existing `docs/bambu-cam-nightly.gpg`; prints the fingerprint and what to commit.
**Execution note:** this is mostly CI and packaging: prove it with a lint of the workflows, `apt-repo.sh` with a throwaway key, and one dispatch of `windows.yml` on the branch with a nightly version.
**Test scenarios:**
- `apt-repo.sh <folder> <throwaway keyring>` signs, and `gpgv` with that keyring accepts `InRelease`; with no second argument it still uses `docs/bambu-cam.gpg`.
- `nightly-key.sh` in a throwaway copy, with `gh` replaced by a stub, writes a keyring that `gpg --show-keys` reads, hands an armoured private key to the stub, and leaves no private key on disk.
- Covers AE5. The `plan` logic, when the notes name the commit of `main`, gives "do not build".
- The `plan` logic on a ref other than `main` gives "do not build".
- The `plan` logic with today's version already published gives "do not build".
- Covers AE6. The `publish` job needs `windows` and `linux`, so a failed test publishes nothing (read from the workflow graph).
- The workflows pass `actionlint` when it is available, else a YAML parse.
**Verification:** the lints pass; `windows.yml` dispatched on the branch with version `1.14.0+nightly.YYYYMMDD` builds and passes (after the push).

### U5. Words: README, website and RELEASING.md

**Goal:** apt users find the two commands, the website shows the beta tag, and the release procedure tells about the nightly build.
**Requirements:** R1, R8, R13; KTD6.
**Dependencies:** U2 (the commands live in the app).
**Files:** `README.md`, `docs/index.html`, `docs/style.css`, `RELEASING.md`, `packaging/test_update.py`.
**Approach:**
1. README: the "Nightly builds" section of `updates.js` after the apt steps, and in **Updates** one line on the **Updates** setting.
2. Website: the tag in the brand link of the header and the CSS of `beta.js`; with the chamber light off, the dark tape and light text.
3. RELEASING.md: a short "Nightly builds" part: what the job does, the key and its environment, how to run it by hand, that it never touches the stable release, and what to do when the nightly key leaks (delete the secret and the nightly files, make a new key with the script, commit the new public key, and tell nightly users to run the remove and then the add command).
4. A test that the commands in the README, joined, are the app's two commands, so the two cannot drift.
**Test scenarios:**
- The README add and remove blocks equal the app's commands.
- The website header has the tag, with the light on and off (in the website still).
**Verification:** the README test passes; `test_design.py` `test_website` passes.

### U6. Visual evidence

**Goal:** the PR shows each change of the look as a still, base beside head.
**Requirements:** CLAUDE.md "Visual evidence"; R1, R9, R12, R13.
**Dependencies:** U3, U5.
**Files:** `packaging/evidence/settings.py`.
**Approach:**
1. The still "4-bambu-cam" already exists; it shows the tag and the choice on the head side.
2. New stills on the head side: Nightly; Stable on a nightly build (the keep line); Linux add command; Linux remove command. The base has no such state, so these stills are head only.
3. The website stills of `website.py` show the header tag.
4. Capture and publish with `evidence.py`; the README section is text and has no still.
**Test expectation:** none -- the recipe is the evidence; it must run without errors.
**Verification:** `evidence.py capture` makes the stills, and `publish` writes `evidence.md`.

---

## Verification Contract

- `uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_update.py`, and the same for `packaging/test_settings.py`, `packaging/test_design.py`, `packaging/test_window.py`, `packaging/test_setup.py`; under `QT_QPA_PLATFORM=offscreen` when there is no display.
- `python3 -m pyflakes bambu_cam.py packaging/test_update.py packaging/test_settings.py` when available, else `python3 -m py_compile`.
- `bash -n` and `shellcheck` (when available) for `build-deb.sh`, `build-windows.sh`, `packaging/linux/apt-repo.sh`, `packaging/linux/nightly-key.sh`; `actionlint` (when available) for both workflows.
- `apt-repo.sh` with a throwaway key on a small `.deb`, when `apt-ftparchive` is available.
- After the push: the Windows workflow on the PR, and one dispatch of `windows.yml` on the branch with a nightly version.
- The evidence capture and publish of U6, and the `evidence` skill before and after the PR opens.

## Definition of Done

- U1 to U6 are done and their verification passes, or a failure is in the PR with its cause.
- `test_design.py` passes (the `colors.tape` failure is gone).
- With Stable, the app reads only `releases/latest`, as before; with Nightly, AE1 to AE3 hold.
- No code path changes apt sources or downgrades the app.
- The PR body lists G1 and G2 as merge gates, has the stills and the evidence ledger.
- No dead-end or experimental code is left in the diff.
