"""Test the update check: the version file, the release rules, the check and the download against a
local server, and the update flow of the app with stubbed dialogs.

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


def release_json(tag="v1.12.0", installer=True, notes=None, **extra):
    url = f"{SERVER}/download/bambu-cam-setup.exe"
    return {"tag_name": tag, "html_url": "https://github.com/98kb/bambu-cam/releases/tag/" + tag,
            "body": f"Notes\n\n```\n{DIGEST}  bambu-cam-setup.exe\n```\n" if notes is None else notes,
            "assets": [{"name": "bambu-cam-setup.exe", "browser_download_url": url}] if installer else [],
            **extra}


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
    check(updates.menu_text() is None, "an update item with no newer release")
    check(updates.checked(release) and updates.state == "available", "no notification for a newer release")
    check(not updates.checked(release), "a second notification for one version")
    check(updates.menu_text() == ("Update to 1.12.0…", True), f"item: {updates.menu_text()}")
    again = bambu_cam.Updates("1.11.0", updates.notified)  # the app after a restart
    check(not again.checked(release) and again.state == "available", "a notification after a restart")
    check(not again.checked(bambu_cam.release_from_json(release_json(tag="v1.11.0"))), "the running version")
    newest = bambu_cam.release_from_json(release_json(tag="v1.13.0"))
    check(again.checked(newest) and again.release is newest, "no notification for a newer version")
    again.state = "waiting"
    check(again.menu_text() == ("Update to 1.13.0 after this print…", True), f"waiting: {again.menu_text()}")
    again.state, again.target, again.percent = "downloading", newest, 42
    check(again.menu_text() == ("Downloading 1.13.0… 42%", False), f"downloading: {again.menu_text()}")


# ---------- check and download against a local server ----------

class Handler(http.server.BaseHTTPRequestHandler):
    release = None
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
        data = json.dumps(Handler.release).encode() if self.path == "/latest" else Handler.body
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

class Ask:
    """Stands in for the dialogs: answers in order, and keeps each question. With no answer left,
    Enter chooses the default button; the answer "Esc" presses Esc."""

    def __init__(self, app):
        self.answers, self.asked = [], []
        app.ask = self

    def __call__(self, text, buttons, default=None, escape=None):
        self.asked.append((text, buttons, default))
        answer = self.answers.pop(0) if self.answers else default
        if callable(answer):  # something happens while the question is open
            answer = answer()
        return escape if answer == "Esc" else answer


def start(version="1.11.0"):
    bambu_cam.app_version = lambda folder=None: version
    settings = bambu_cam.QSettings("bambu-cam", "widget")
    settings.setValue("alerts", False)
    app = bambu_cam.App(tl.QAPP, {"ip": "127.0.0.79", "access_code": "12345678", "model": "p1"})
    app.messages = []
    app.tray.showMessage = lambda title, text, icon: app.messages.append((title, text))
    app.installs = True  # the Windows path
    ask = Ask(app)
    app.show()
    return app, ask


def stop(app):
    app.linger = 0
    app.installer = None
    tl.stop(app)


def update_item(app):
    """The first menu item, with the menu that keeps it alive."""
    m = bambu_cam.QMenu()
    app.fill_menu(m)
    return m, m.actions()[0]


def top_item(app):
    """The text of the first menu item, and whether it can be selected."""
    m, a = update_item(app)
    return a.text(), a.isEnabled()


def choose_update(app):
    m, a = update_item(app)
    a.trigger()


def item(app, text):
    m = bambu_cam.QMenu()
    app.fill_menu(m)
    return m, next(a for a in m.actions() if a.text() == text)


def choose(app, text):
    m, a = item(app, text)
    a.trigger()


def report(app, state):
    app.on_report({"_session": 1, "gcode_state": state, "subtask_name": "Benchy", "mc_percent": 40})


def test_no_version():
    app, _ = start(version=None)
    pause(0.3)
    m = bambu_cam.QMenu()
    app.fill_menu(m)
    texts = [a.text() for a in m.actions()]
    check(not any("pdate" in t for t in texts), f"update items with no version: {texts}")
    check(app.checker is None, "a check with no version")
    stop(app)


def test_app():
    Handler.release, Handler.status, Handler.body, Handler.requests = release_json(), 200, INSTALLER, []
    app, ask = start()
    wait("start check", lambda: app.updates.state == "available")
    check(app.messages == [("Bambu Cam 1.12.0 is available", "Select Update to 1.12.0… in the menu.")],
          f"messages: {app.messages}")
    m, first = update_item(app)
    check(first.text() == "Update to 1.12.0…" and first.isEnabled(), f"first item: {first.text()}")
    check(app.widget.status is not None, "no status connection while an update is offered")

    # a print runs: Enter waits for its end, and the video is saved first
    report(app, "RUNNING")
    first.trigger()
    check(ask.asked[-1][1:] == (["After this print", "Update now"], "After this print"), f"asked: {ask.asked}")
    check(app.updates.state == "waiting" and len(Handler.requests) == 1, "the update did not wait")
    check(top_item(app) == ("Update to 1.12.0 after this print…", True), "no waiting item")

    # the notification click opens the waiting choice; cancel brings the item back
    ask.answers = ["Cancel the waiting update"]
    app.tray.messageClicked.emit()
    check(ask.asked[-1][0] == "Bambu Cam 1.12.0 installs after this print.", f"asked: {ask.asked[-1]}")
    check(app.updates.state == "available", "cancel did not end the wait")
    ask.answers = ["After this print"]
    choose_update(app)
    check(app.updates.state == "waiting", "no wait after the second choice")

    # Esc on the print warning changes nothing
    app.updates.state = "available"
    ask.answers = ["Esc"]
    choose_update(app)
    check(app.updates.state == "available", "Esc on the print warning changed the state")
    ask.answers = ["After this print"]
    choose_update(app)

    app.savers.add("a video")  # the print ends; its video is not saved yet
    report(app, "FINISH")
    pause(0.3)
    check(app.updates.state == "waiting", "the download started before the video was saved")
    app.savers.clear()
    app.follow()
    check(app.updates.state == "downloading", "the download did not start after the print")
    check(app.messages[-1] == ("Downloading Bambu Cam 1.12.0", "It installs when the download is done."),
          f"messages: {app.messages}")
    text, enabled = top_item(app)
    check(text.startswith("Downloading 1.12.0…") and not enabled, f"the item during the download: {text}")
    app.tray.messageClicked.emit()  # a click on the download message does nothing
    asked = len(ask.asked)
    wait("install", lambda: app.updates.state == "installing")
    check(len(ask.asked) == asked, "a question after the click on the download message")
    check(Path(app.installer).read_bytes() == INSTALLER and app.quitting, "no install after the download")

    # the user takes the quit back: no installer runs at a later quit
    folder = Path(app.installer).parent
    app.show()
    check(app.installer is None and not folder.exists() and app.updates.state == "available",
          "show() kept the installer")

    # a newer release: its notification asks first; a print that starts during the download gets
    # the warning before the installer runs
    report(app, "IDLE")
    Handler.release = release_json(tag="v1.13.0")
    app.check_updates()
    wait("check", lambda: app.messages[-1][0] == "Bambu Cam 1.13.0 is available")
    ask.answers = ["Update", "After this print"]
    app.tray.messageClicked.emit()
    check(ask.asked[-1][0] == "Update Bambu Cam to 1.13.0?", f"asked: {ask.asked[-1]}")
    report(app, "RUNNING")
    wait("print check", lambda: app.updates.state == "waiting" and app.downloader is None)
    check(ask.asked[-1][0].startswith("A print is running."), f"asked: {ask.asked[-1]}")
    check(app.installer is None and not app.quitting, "the installer ran during a print")

    # a failed download tells the user, and a click opens the release page
    report(app, "IDLE")
    Handler.body = b"bad"
    app.updates.state = "available"
    ask.answers = ["Update"]
    opened = []
    bambu_cam.QDesktopServices.openUrl = lambda url: opened.append(url.toString())
    app.tray.messageClicked.emit()
    wait("failure", lambda: app.updates.state == "available" and app.messages[-1][0] == "Update failed")
    app.tray.messageClicked.emit()
    check(opened == ["https://github.com/98kb/bambu-cam/releases/tag/v1.13.0"], f"opened: {opened}")

    # the print ends while the waiting question is open: the answer does not apply to the download
    report(app, "RUNNING")
    ask.answers = ["After this print"]
    choose_update(app)

    def print_ends():
        report(app, "FINISH")
        return "Cancel the waiting update"

    ask.answers = [print_ends]
    choose_update(app)
    check(app.updates.state == "downloading", f"a late answer changed the download: {app.updates.state}")
    wait("failure", lambda: app.downloader is None)

    # the manual check reports in a dialog, also with the toggle off
    m, toggle = item(app, "Check for updates automatically")
    check(toggle.isChecked(), "the automatic check is off at the first start")
    toggle.trigger()
    Handler.release = release_json(tag="v1.11.0")
    Handler.body = INSTALLER
    choose(app, "Check for updates now")
    wait("manual check", lambda: ask.asked[-1][0] == "You have the latest version (1.11.0)")
    Handler.status = 500
    choose(app, "Check for updates now")
    wait("failed check", lambda: ask.asked[-1][0] == "Could not check for updates")
    Handler.status = 200
    stop(app)

    app, ask = start()
    pause(0.5)
    m, toggle = item(app, "Check for updates automatically")
    check(not toggle.isChecked() and app.checker is None, "the toggle is lost after a restart")
    stop(app)


def test_linux():
    Handler.release, Handler.status, Handler.requests = release_json(), 200, []
    bambu_cam.QSettings("bambu-cam", "widget").setValue("update/auto", True)
    bambu_cam.QSettings("bambu-cam", "widget").setValue("update/notified", "")
    app, ask = start()
    app.installs = False
    wait("start check", lambda: app.updates.state == "available")
    check(app.messages[-1] == ("Bambu Cam 1.12.0 is available", "Run sudo apt update && sudo apt upgrade."),
          f"messages: {app.messages}")
    report(app, "RUNNING")
    choose_update(app)
    window = app.apt_window
    check(window.isVisible() and window.command.text() == "sudo apt update && sudo apt upgrade", "no apt window")
    window.copy.click()
    check(bambu_cam.QApplication.clipboard().text() == "sudo apt update && sudo apt upgrade", "Copy")
    check(ask.asked == [] and app.updates.state == "available" and len(Handler.requests) == 1,
          "Linux downloads or asks")
    window.close()
    stop(app)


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
    app, ask = start()
    app.check_updates()  # test_app turned the automatic check off
    wait("check", lambda: app.updates.state == "available")
    choose_update(app)
    check(app.updates.state == "downloading", "no download")
    downloader = app.downloader
    stop(app)
    Handler.slow = False
    check(downloader.isFinished(), "the download runs after the quit")
    left = set(Path(bambu_cam.tempfile.gettempdir()).glob("bambu-cam-update-*")) - before
    check(not left, f"a stopped download leaves files: {left}")


TESTS = [test_version, test_rules, test_check, test_download, test_installer_command, test_no_version,
         test_app, test_quit, test_linux]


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
