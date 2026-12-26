"""Test the update check: the version file, the release rules, the check and the download against a
local server, and the update flow of the app.

BAMBU_CAM_LIVE=1 also reads the real latest release from GitHub and downloads its installer.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_update.py
"""
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders, settings and helpers)

bambu_cam, check, wait, pause = tl.bambu_cam, tl.check, tl.wait, tl.pause
INSTALLER = b"MZ installer bytes " * 4000
DIGEST = hashlib.sha256(INSTALLER).hexdigest()


# ---------- version and release rules ----------

def test_version():
    folder = tl.TMP / "app"
    folder.mkdir()
    check(bambu_cam.app_version(folder) is None, "a copy with no version file has a version")
    (folder / "version").write_text("1.12.0\n")
    check(bambu_cam.app_version(folder) == "1.12.0", "the version file is not read")
    (folder / "version").write_text("junk\n")
    check(bambu_cam.app_version(folder) is None, "a bad version file gives a version")
    (folder / "version").write_text(f"{NIGHTLY}\n")
    check(bambu_cam.app_version(folder) == NIGHTLY, "the version file of a nightly build is not read")


NIGHTLY = "1.14.0+nightly.20261228"


def test_nightly_versions():
    newer = bambu_cam.newer
    pairs = [("1.14.0+nightly.20261228", "1.14.0"), ("1.15.0", "1.14.0+nightly.20261228"),
             ("1.14.0+nightly.20261229", "1.14.0+nightly.20261228"), ("1.14.1", "1.14.0+nightly.20261231")]
    for high, low in pairs:
        check(newer(high, low) and not newer(low, high), f"{high} is not newer than {low}")
    check(not newer(NIGHTLY, NIGHTLY), "a nightly build is newer than itself")
    for bad in ("1.14.0+nightly.2026122", "1.14.0+beta.20261228", "1.14.0+nightly", "1.14.0-nightly.20261228",
                "1.14.0+nightly.20261228x", "nightly"):
        check(bambu_cam.parse_version(bad) is None, f"a version: {bad}")
    if shutil.which("dpkg"):  # apt must sort the versions as the app does
        for high, low in pairs:
            same = subprocess.run(["dpkg", "--compare-versions", high, "gt", low]).returncode == 0
            check(same, f"dpkg does not sort {high} above {low}")
    root = Path(__file__).resolve().parent.parent
    bash = "bash"
    if sys.platform == "win32" and shutil.which("git"):  # not the bash of WSL in System32
        bash = next((str(p / "bin" / "bash.exe") for p in Path(shutil.which("git")).resolve().parents
                     if (p / "bin" / "bash.exe").exists()), bash)
    for script in ("build-deb.sh", "build-windows.sh"):
        for version, good in ((NIGHTLY, True), ("1.14.0", True), ("1.14.0+nightly.2026122", False), ("1.14", False)):
            # only the line of the script that checks the version
            line = next(l for l in (root / script).read_text(encoding="utf-8").splitlines() if l.startswith('[[ "$VERSION" =~'))
            ran = subprocess.run([bash, "-c", line], env={**os.environ, "VERSION": version}, capture_output=True)
            check((ran.returncode == 0) == good, f"{script} with {version}: exit {ran.returncode}")


def release_json(tag="v1.12.0", installer=True, notes=None, **extra):
    url = f"{SERVER}/download/bambu-cam-setup.exe"
    return {"tag_name": tag, "html_url": "https://github.com/98kb/bambu-cam/releases/tag/" + tag,
            "body": f"Notes\n\n```\n{DIGEST}  bambu-cam-setup.exe\n```\n" if notes is None else notes,
            "assets": [{"name": "bambu-cam-setup.exe", "browser_download_url": url}] if installer else [],
            **extra}


def nightly_json(version=NIGHTLY, **extra):
    """The rolling pre-release of the nightly builds: the tag is always "nightly", the title has the version."""
    return release_json(**{"tag": "nightly", "prerelease": True, "name": f"Bambu Cam {version} beta", **extra})


def test_nightly_rules():
    release = bambu_cam.release_from_json(nightly_json())
    check(release and release.version == NIGHTLY and release.installer.endswith("/bambu-cam-setup.exe"),
          f"nightly release: {release}")
    stable_title = nightly_json(name="Bambu Cam 1.14.0 beta")
    for bad in (release_json(tag="v1.14.0", prerelease=True, name=f"Bambu Cam {NIGHTLY} beta"), stable_title,
                nightly_json(name=None), nightly_json(prerelease=False), nightly_json(draft=True)):
        check(bambu_cam.release_from_json(bad) is None, f"not a nightly release: {bad}")


def test_readme_commands():
    """The README gives apt users the same two commands as the app."""
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    part = text.split("#### Nightly builds", 1)[1].split("\n#", 1)[0]
    blocks = [b.split("\n", 1)[1].replace(" \\\n  ", " ").strip() for b in part.split("```")[1::2]]
    check(blocks == [bambu_cam.NIGHTLY_ADD, bambu_cam.NIGHTLY_REMOVE], f"the README commands differ: {blocks}")


def test_rules():
    newer = bambu_cam.newer
    check(newer("1.12.0", "1.11.0") and newer("1.10.0", "1.9.9") and newer("2.0.0", "1.99.99"),
          "a greater version is not newer")
    check(not newer("1.11.0", "1.11.0") and not newer("1.9.0", "1.11.0"), "an equal or older version is newer")

    release = bambu_cam.release_from_json(release_json())
    check(release.version == "1.12.0" and release.installer.endswith("/bambu-cam-setup.exe"), f"release: {release}")
    for bad in (release_json(prerelease=True), release_json(draft=True), release_json(tag="nightly"), [], None):
        check(bambu_cam.release_from_json(bad) is None, f"not a normal release: {bad}")
    other = bambu_cam.release_from_json(release_json(html_url="https://example.com/"))
    check(other.page == bambu_cam.RELEASES_PAGE, "the release page can point outside the project")

    digest = bambu_cam.installer_digest
    check(digest(f"x\n{DIGEST}  bambu-cam-setup.exe\n") == DIGEST, "two spaces")
    check(digest(f"{DIGEST.upper()} *bambu-cam-setup.exe") == DIGEST, "binary mark")
    check(digest(f"{DIGEST}  bambu-cam_amd64.deb") is None, "the digest of another file")

    updates = bambu_cam.Updates("1.11.0", "")
    check(updates.words() is None, "an update item with no newer release")
    check(updates.checked(release) and updates.state == "available", "no notification for a newer release")
    check(not updates.checked(release), "a second notification for one version")
    check(updates.words() == ("Update to 1.12.0…", True), f"item: {updates.words()}")
    again = bambu_cam.Updates("1.11.0", updates.notified)  # the app after a restart
    check(not again.checked(release) and again.state == "available", "a notification after a restart")
    check(not again.checked(bambu_cam.release_from_json(release_json(tag="v1.11.0"))), "the running version")
    newest = bambu_cam.release_from_json(release_json(tag="v1.13.0"))
    check(again.checked(newest) and again.release is newest, "no notification for a newer version")
    again.failed = True
    check(again.checked(bambu_cam.release_from_json(release_json(tag="v1.14.0"))) and not again.failed,
          "a version that nobody tried is not installed")
    again.checked(newest)
    again.state = "waiting"
    check(again.words() == ("Update to 1.13.0 after this print…", True), f"waiting: {again.words()}")
    again.state, again.target, again.percent = "downloading", newest, 42
    check(again.words() == ("Downloading 1.13.0… 42%", False), f"downloading: {again.words()}")


# ---------- check and download against a local server ----------

class Handler(http.server.BaseHTTPRequestHandler):
    release = None
    nightly = None  # the nightly pre-release, or None for a 404
    status = 200
    body = INSTALLER
    requests = []
    broken = False  # the answer is not HTTP
    slow = False  # the body comes in small pieces, for about a second

    def do_GET(self):
        Handler.requests.append((self.path, dict(self.headers)))
        if Handler.broken:
            self.wfile.write(b"nonsense\n\n")
            return
        if self.path == "/nightly" and Handler.nightly is None:
            self.send_error(404)
            return
        data = (json.dumps(Handler.release).encode() if self.path == "/latest"
                else json.dumps(Handler.nightly).encode() if self.path == "/nightly" else Handler.body)
        self.send_response(Handler.status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        step = 8192 if Handler.slow else max(len(data), 1)
        for i in range(0, len(data), step):
            try:
                self.wfile.write(data[i:i + step])
            except BrokenPipeError:  # the app stopped the download
                return
            if Handler.slow:
                time.sleep(0.1)

    def log_message(self, *_):
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
SERVER = f"http://127.0.0.1:{server.server_address[1]}"
bambu_cam.RELEASES_URL = SERVER + "/latest"
bambu_cam.NIGHTLY_URL = SERVER + "/nightly"


def run(thread):
    """Start the thread and wait for its done signal."""
    got = []
    thread.done.connect(lambda *args: got.append(args))
    thread.start()
    wait("thread", lambda: got)
    thread.wait()
    return got[0]


def test_check():
    Handler.release, Handler.status, Handler.requests = release_json(), 200, []
    release, error = run(bambu_cam.Checker())
    check(error == "" and release.version == "1.12.0", f"check: {release}, {error}")
    path, headers = Handler.requests[0]
    check(path == "/latest" and set(headers) <= {"Host", "User-Agent", "Accept", "Accept-Encoding", "Connection"}
          and headers["User-Agent"] == "bambu-cam", f"the request sends more: {headers}")
    Handler.status = 403
    release, error = run(bambu_cam.Checker())
    check(release is None and error, "a refused check counts as a success")
    Handler.status, Handler.release = 200, release_json(prerelease=True)
    release, error = run(bambu_cam.Checker())
    check(release is None and error, "a pre-release counts as a success")
    Handler.broken, Handler.release = True, release_json()
    release, error = run(bambu_cam.Checker())
    check(release is None and error, "an answer that is not HTTP counts as a success")
    Handler.broken = False


def test_nightly_check():
    paths = lambda: [path for path, _ in Handler.requests]
    Handler.status, Handler.release, Handler.nightly = 200, release_json(tag="v1.14.0"), nightly_json()
    Handler.requests = []
    release, error = run(bambu_cam.Checker())
    check(release.version == "1.14.0" and paths() == ["/latest"], f"stable reads the nightly build: {paths()}")
    release, error = run(bambu_cam.Checker(nightly=True))
    check(error == "" and release.version == NIGHTLY, f"nightly: {release}, {error}")
    Handler.release = release_json(tag="v1.15.0")
    release, error = run(bambu_cam.Checker(nightly=True))
    check(release.version == "1.15.0", f"a newer stable release is not offered: {release}")
    Handler.release, Handler.nightly = release_json(tag="v1.14.0"), None
    release, error = run(bambu_cam.Checker(nightly=True))
    check(error == "" and release.version == "1.14.0", f"no nightly build fails the check: {release}, {error}")
    Handler.nightly, Handler.release = nightly_json(), {"draft": True}
    release, error = run(bambu_cam.Checker(nightly=True))
    check(release is None and error, "a check with no stable release counts as a success")
    Handler.release, Handler.nightly = release_json(), None


def test_nightly_download():
    """The files of the nightly build change each night under the same names, so the download reads the
    release again: an offer from yesterday gets today's build, and its SHA-256 check passes."""
    Handler.status, Handler.body = 200, INSTALLER
    Handler.nightly = nightly_json("1.14.0+nightly.20261229")
    loader = bambu_cam.Downloader(bambu_cam.release_from_json(nightly_json(notes="the notes of yesterday")))
    path, error = run(loader)
    check(error == "" and Path(path).read_bytes() == INSTALLER, f"nightly download: {path}, {error}")
    check(loader.release.version == "1.14.0+nightly.20261229", f"the old build: {loader.release}")
    shutil.rmtree(Path(path).parent)
    Handler.nightly = None
    path, error = run(bambu_cam.Downloader(bambu_cam.release_from_json(nightly_json())))
    check(path == "" and error, "a nightly build that is gone gives an installer")
    Handler.nightly = nightly_json(name="Bambu Cam")  # a release whose title gives no version
    loader = bambu_cam.Downloader(bambu_cam.release_from_json(nightly_json()))
    path, error = run(loader)
    check(path == "" and error and loader.release, f"a nightly build with no version: {loader.release}, {error}")
    Handler.nightly = None


def test_download():
    Handler.status, Handler.body = 200, INSTALLER
    release = bambu_cam.release_from_json(release_json())
    loader, percents = bambu_cam.Downloader(release), []
    loader.progress.connect(percents.append)
    path, error = run(loader)
    check(error == "" and Path(path).read_bytes() == INSTALLER and Path(path).name == "bambu-cam-setup.exe",
          f"download: {path}, {error}")
    check(percents and percents[-1] == 100 and percents == sorted(percents), f"progress: {percents}")
    shutil.rmtree(Path(path).parent)

    def fails(release, what):
        path, error = run(bambu_cam.Downloader(release))
        check(path == "" and error, f"{what} gives an installer")

    before = set(Path(bambu_cam.tempfile.gettempdir()).glob("bambu-cam-update-*"))
    Handler.body = INSTALLER[:-1] + b"!"
    fails(release, "a changed installer")
    Handler.body = INSTALLER
    fails(bambu_cam.release_from_json(release_json(notes="no digest")), "a release with no digest")
    fails(bambu_cam.release_from_json(release_json(installer=False)), "a release with no installer")
    Handler.status = 404
    fails(release, "a missing installer")
    Handler.status, Handler.broken = 200, True
    fails(release, "an answer that is not HTTP")
    Handler.broken = False
    left = set(Path(bambu_cam.tempfile.gettempdir()).glob("bambu-cam-update-*")) - before
    check(not left, f"a failed download leaves files: {left}")


def test_installer_command():
    """The command line that runs the installer. On Windows, cmd runs it with stand-ins for the
    installer and the app: a path with spaces, and the old version starts only after a failure."""
    command = bambu_cam.installer_command(r"C:\a b\setup.exe", r"C:\a b\bambu-cam.exe")
    check(command == r'cmd /s /c ""C:\a b\setup.exe" /SILENT /SUPPRESSMSGBOXES /NORESTART /update=1'
                     r' || start "" "C:\a b\bambu-cam.exe""', f"command: {command}")
    if not bambu_cam.WINDOWS:
        return
    folder = tl.TMP / "update with spaces"
    folder.mkdir(parents=True)
    app = folder / "old app.cmd"
    app.write_text('@echo off\n> "%~dp0started.txt" echo started\nexit\n')
    for code in (0, 1):
        setup = folder / f"setup {code}.cmd"
        setup.write_text(f'@echo off\n> "%~dp0args.txt" echo %*\nexit /b {code}\n')
        subprocess.run(bambu_cam.installer_command(setup, app), check=False, timeout=30)
        args = (folder / "args.txt").read_text().strip()
        check(args == "/SILENT /SUPPRESSMSGBOXES /NORESTART /update=1", f"installer arguments: {args}")
        if code:
            wait("the old version after a failed install", (folder / "started.txt").exists)
        else:
            pause(2)
            check(not (folder / "started.txt").exists(), "the old version started after a good install")


# ---------- the app ----------

def start(version="1.11.0"):
    bambu_cam.app_version = lambda folder=None: version
    settings = bambu_cam.QSettings("bambu-cam", "widget")
    settings.setValue("alerts", False)
    app = bambu_cam.App(tl.QAPP, {"ip": "127.0.0.79", "access_code": "12345678", "model": "p1"})
    app.messages = []
    app.tray.showMessage = lambda title, text, icon: app.messages.append((title, text))
    app.installs = True  # the Windows path
    app.show()
    return app


def stop(app):
    app.linger = 0
    app.installer = None
    tl.stop(app)


def update_row(app):
    """The row of the update in the tray menu. Only the row of a lost connection can be above it."""
    return next(row for row in app.menu_rows()[:2] if row and row[0].startswith(("Update", "Downloading")))


def top_item(app):
    """Its text, and whether the user can select it."""
    text, run = update_row(app)
    return text, run is not None


def choose_update(app):
    update_row(app)[1]()


def page(app):
    """(title, buttons) of the open update page."""
    pane = app.widget.page.pane
    check(isinstance(pane, bambu_cam.UpdatePane), f"no update page: {pane}")
    check(not tl.no_keyboard(app.widget.page), f"controls without keyboard or name: {tl.no_keyboard(app.widget.page)}")
    return pane.heading.text(), [b.text() for b in buttons(pane)]


def buttons(pane):
    return [pane.actions.itemAt(i).widget() for i in range(1, pane.actions.count())]


def press(app, text):
    next(b for b in buttons(app.widget.page.pane) if b.text() == text).click()


def report(app, state):
    app.on_report({"_session": 1, "gcode_state": state, "subtask_name": "Benchy", "mc_percent": 40})


def test_no_version():
    app = start(version=None)
    pause(0.3)
    program = tl.settings(app, "program")
    check(not hasattr(program, "auto") and not any("pdate" in row[0] for row in app.menu_rows() if row),
          "the update settings with no version")
    check(app.checker is None, "a check with no version")
    stop(app)


def test_app():
    Handler.release, Handler.status, Handler.body, Handler.requests = release_json(), 200, INSTALLER, []
    app = start()
    wait("start check", lambda: app.updates.state == "available")
    check(app.messages == [("Bambu Cam 1.12.0 is available", "Click to see how to update. It is also in the settings.")],
          f"messages: {app.messages}")
    check(top_item(app) == ("Update to 1.12.0…", True), f"first item: {top_item(app)}")
    check(app.widget.status is not None, "no status connection while an update is offered")

    # a print runs: the main answer waits for its end, and the video is saved first
    report(app, "RUNNING")
    choose_update(app)
    check(page(app) == ("Update to 1.12.0?", ["Back", "Update now", "After this print"]), f"page: {page(app)}")
    press(app, "After this print")
    check(app.updates.state == "waiting" and len(Handler.requests) == 1, "the update did not wait")
    check(page(app)[0] == "Bambu Cam 1.12.0 installs after this print", f"page: {page(app)}")
    check(top_item(app) == ("Update to 1.12.0 after this print…", True), "no waiting item")

    # the notification click opens the page of the waiting update; cancel offers the update again
    app.close_settings()
    app.tray.messageClicked.emit()
    check(page(app)[1] == ["Back", "Cancel the update", "Update now"], f"page: {page(app)}")
    press(app, "Cancel the update")
    check(app.updates.state == "available", "cancel did not end the wait")
    check(isinstance(app.widget.page.pane, bambu_cam.ProgramPane), "cancel left the page open")

    # Esc on the page changes nothing
    choose_update(app)
    app.widget.page.leave()
    check(app.updates.state == "available", "Esc on the page changed the state")
    choose_update(app)
    press(app, "After this print")

    app.savers.add("a video")  # the print ends; its video is not saved yet
    report(app, "FINISH")
    pause(0.3)
    check(app.updates.state == "waiting", "the download started before the video was saved")
    app.savers.clear()
    app.follow()
    check(app.updates.state == "downloading", "the download did not start after the print")
    check(page(app) == ("Downloading 1.12.0", ["Done"]), f"the open page did not follow: {page(app)}")
    check(app.messages[-1] == ("Downloading Bambu Cam 1.12.0", "It installs when the download is done."),
          f"messages: {app.messages}")
    text, enabled = top_item(app)
    check(text.startswith("Downloading 1.12.0…") and not enabled, f"the item during the download: {text}")
    app.close_settings()
    app.tray.messageClicked.emit()  # a click on the download message does nothing
    check(app.widget.page is None, "a page after the click on the download message")
    wait("install", lambda: app.updates.state == "installing")
    check(Path(app.installer).read_bytes() == INSTALLER and app.quitting, "no install after the download")

    # the user takes the quit back: no installer runs at a later quit
    folder = Path(app.installer).parent
    app.show()
    check(app.installer is None and not folder.exists() and app.updates.state == "available",
          "show() kept the installer")

    # a newer release: its notification opens the page; a print that starts during the download
    # makes the update wait before the installer runs
    report(app, "IDLE")
    Handler.release = release_json(tag="v1.13.0")
    app.check_updates()
    wait("check", lambda: app.messages[-1][0] == "Bambu Cam 1.13.0 is available")
    app.tray.messageClicked.emit()
    check(page(app) == ("Update to 1.13.0?", ["Later", "Update"]), f"page: {page(app)}")
    press(app, "Update")
    report(app, "RUNNING")
    wait("print check", lambda: app.updates.state == "waiting" and app.downloader is None)
    check(app.messages[-1][0] == "Bambu Cam 1.13.0 waits for your print", f"messages: {app.messages[-1]}")
    check(app.installer is None and not app.quitting, "the installer ran during a print")

    # Update now during a print: the user accepted it, so the install does not wait
    app.widget.page.pane.refresh()
    press(app, "Update now")
    wait("install during a print", lambda: app.updates.state == "installing")
    app.show()
    report(app, "IDLE")

    # a failed download: its page says so, and a click on the notification opens the release page
    Handler.body = b"bad"
    opened = []
    bambu_cam.QDesktopServices.openUrl = lambda url: opened.append(url.toString())
    choose_update(app)
    press(app, "Update")
    wait("failure", lambda: app.updates.state == "available" and app.messages[-1][0] == "Update failed")
    pane = app.widget.page.pane
    check(page(app) == ("Update failed", ["Release page", "Try again"]) and pane.red.said, f"page: {page(app)}")
    app.tray.messageClicked.emit()
    press(app, "Release page")
    check(opened == ["https://github.com/98kb/bambu-cam/releases/tag/v1.13.0"] * 2, f"opened: {opened}")
    Handler.body = INSTALLER

    # the manual check answers in its place, also with the automatic check off
    program = tl.settings(app, "program")
    check(program.auto.isChecked(), "the automatic check is off at the first start")
    program.auto.click()
    for status, tag, wanted in ((200, "v1.11.0", "You have the latest version (1.11.0)."),
                                (500, "v1.11.0", "Could not check for updates. Try again later."),
                                (200, "v1.13.0", "Bambu Cam 1.13.0 is available.")):
        Handler.status, Handler.release = status, release_json(tag=tag)
        program.check_button.click()
        check(program.version.said == "Checking…", program.version.said)
        wait(wanted, lambda: program.version.said == wanted)
    check(program.update_button.isVisible() and program.shown_strips == [], "the update shows twice, or not at all")
    stop(app)

    app = start()
    pause(0.5)
    check(not tl.settings(app, "program").auto.isChecked() and app.checker is None, "the choice is lost after a restart")
    stop(app)


def test_linux():
    Handler.release, Handler.status, Handler.requests = release_json(), 200, []
    bambu_cam.QSettings("bambu-cam", "widget").setValue("update/auto", True)
    bambu_cam.QSettings("bambu-cam", "widget").setValue("update/notified", "")
    app = start()
    app.installs = False
    wait("start check", lambda: app.updates.state == "available")
    report(app, "RUNNING")
    app.tray.messageClicked.emit()
    pane = app.widget.page.pane
    check(page(app) == ("Bambu Cam 1.12.0 is available", ["Back"]), f"page: {page(app)}")
    check(pane.command.isVisible() and pane.command.text() == "sudo apt update && sudo apt upgrade", "no command")
    pane.copy.click()
    check(bambu_cam.QApplication.clipboard().text() == "sudo apt update && sudo apt upgrade"
          and pane.copy.text() == "Copied", "Copy")
    check(app.updates.state == "available" and len(Handler.requests) == 1, "Linux downloads")
    stop(app)


def test_channel():
    """Updates: Stable / Nightly. Stable is the default, the choice persists, and it works at once."""
    settings = bambu_cam.QSettings("bambu-cam", "widget")
    settings.setValue("update/auto", True)
    settings.setValue("update/notified", "")
    settings.remove("update/channel")
    bambu_cam.NIGHTLY_SOURCE = tl.TMP / "bambu-cam-nightly.list"
    Handler.status, Handler.release, Handler.nightly = 200, release_json(tag="v1.14.0"), nightly_json()
    paths = lambda: [path for path, _ in Handler.requests]

    def checked(app):
        wait("the check before", lambda: app.checker is None)
        Handler.requests = []
        app.check_updates()
        wait("a check", lambda: app.checker is None and Handler.requests)
        return paths()

    app = start("1.14.0")
    wait("the check at the start", lambda: Handler.requests)
    check(app.channel == "stable" and checked(app) == ["/latest"] and app.updates.state == "none",
          f"a new install: {app.channel}, {paths()}")
    app.set_channel("nightly")
    wait("the nightly build", lambda: app.updates.state == "available")
    check(app.updates.release.version == NIGHTLY and settings.value("update/channel") == "nightly",
          f"nightly: {app.updates.release}")
    Handler.requests = []
    app.set_channel("stable")
    check(app.updates.state == "none" and app.updates.release is None, "the nightly build is still offered")
    wait("the check after the change", lambda: app.checker is None and Handler.requests)
    check(paths() == ["/latest"] and app.updates.state == "none", f"stable after nightly: {paths()}")
    app.set_channel("nightly")
    wait("the nightly build", lambda: app.updates.state == "available")
    app.updates.state = "waiting"  # a nightly build that waits for the print goes too
    app.set_channel("stable")
    check(app.updates.state == "none" and app.updates.release is None, "a waiting nightly build is still offered")
    wait("the check after the change", lambda: app.checker is None)
    app.set_channel("nightly")
    wait("the nightly build", lambda: app.updates.state == "available")
    app.checked = "new"  # Check now found it
    app.set_channel("stable")
    check(app.checked == "", f"the words still say a new build: {app.checked}")
    wait("the check after the change", lambda: app.checker is None)
    app.set_channel("nightly")
    wait("the nightly build", lambda: app.updates.state == "available")
    app.updates.state = "downloading"  # a download that has started goes on
    app.set_channel("stable")
    check(app.updates.state == "downloading", "the change stopped a download")
    app.updates.state = "none"

    app.installs = False  # Linux: apt gets a nightly build only with the nightly apt source
    app.set_channel("nightly")
    check(checked(app) == ["/latest"], f"a nightly check with no nightly apt source: {paths()}")
    bambu_cam.NIGHTLY_SOURCE.write_text("deb …\n")
    check(checked(app) == ["/latest", "/nightly"], f"no nightly check with the nightly apt source: {paths()}")
    bambu_cam.NIGHTLY_SOURCE.unlink()
    stop(app)

    settings.setValue("update/channel", "weekly")
    app = start("1.14.0")
    check(app.channel == "stable", f"an unknown channel: {app.channel}")
    stop(app)
    settings.remove("update/channel")
    Handler.release, Handler.nightly = release_json(), None


def test_live():
    """The real latest release: its version, its installer and the digest in its notes."""
    bambu_cam.RELEASES_URL = "https://api.github.com/repos/98kb/bambu-cam/releases/latest"
    release, error = run(bambu_cam.Checker())
    check(release and not error, f"live check: {error}")
    path, error = run(bambu_cam.Downloader(release))
    check(path and not error, f"live download of {release.version}: {error}")
    print("live:", release.version, path, flush=True)


def test_quit():
    """A quit during a download stops it and leaves no file."""
    Handler.release, Handler.status, Handler.body, Handler.slow = release_json(), 200, INSTALLER, True
    before = set(Path(bambu_cam.tempfile.gettempdir()).glob("bambu-cam-update-*"))
    app = start()
    app.check_updates()  # test_app turned the automatic check off
    wait("check", lambda: app.updates.state == "available")
    choose_update(app)
    press(app, "Update")
    check(app.updates.state == "downloading", "no download")
    downloader = app.downloader
    stop(app)
    Handler.slow = False
    check(downloader.isFinished(), "the download runs after the quit")
    left = set(Path(bambu_cam.tempfile.gettempdir()).glob("bambu-cam-update-*")) - before
    check(not left, f"a stopped download leaves files: {left}")


TESTS = [test_version, test_nightly_versions, test_nightly_rules, test_readme_commands, test_rules, test_check, test_nightly_check,
         test_nightly_download, test_download, test_installer_command, test_no_version, test_app, test_quit, test_linux,
         test_channel]


def main():
    tests = TESTS + ([test_live] if os.environ.get("BAMBU_CAM_LIVE") else [])
    try:
        for test in tests:
            if test is test_no_version:
                bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
