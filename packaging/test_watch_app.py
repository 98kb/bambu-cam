"""Test the setup of the print watcher in the settings, and the watcher in the app with a simulated printer.

The model is a function here; test_watch_model.py and test_detector.py test the real sources.
It needs openssl. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_watch_app.py
"""
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_alerts as ta  # noqa: E402  (its simulated printer)
import test_watch_model as tm  # noqa: E402  (its model server)
from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QMouseEvent  # noqa: E402

bambu_cam, tl, check, wait, pause = ta.bambu_cam, ta.tl, ta.check, ta.wait, ta.pause
EMPTY = bambu_cam.load_watcher()
MODEL = {"source": "own", "address": "http://localhost:11434", "model": "m"}
if sys.platform == "win32":  # without a screen, Qt finds no fonts there and draws wide boxes
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    tl.QAPP.setFont(QFont("Segoe UI"))


# ---------- setup ----------

class Setup:
    """The open setup of the watcher, in an app without a printer. `saved` holds what it saves."""

    def __init__(self, source="own", **settings):
        self.app = bambu_cam.App(tl.QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
        self.app.clock.stop()
        self.saved = []
        self.app.save_watcher = self.saved.append
        self.app.watcher = {**EMPTY, "source": source, **settings}
        self.pane = tl.settings(self.app, "alerts", "watcher")

    @property
    def open(self):
        return self.app.widget.page.pane is self.pane

    def close(self):
        self.app.shutdown()
        tl.QAPP.aboutToQuit.disconnect(self.app.shutdown)


def fill(d, address, model="m"):
    d.address.setText(address)
    d.model.setText(model)
    d.go.click()
    wait("the end of the test", lambda: d.worker is None)


def test_own_model():
    server = tm.Server()
    s = Setup()
    fill(s.pane, server.address)
    check(not s.open and s.pane.asking == "", f"a home server: {s.pane.red.said} {s.pane.message.said}")
    saved = s.saved[0]
    check((saved["source"], saved["address"], saved["own_interval"]) == ("own", server.address, 120), f"{saved}")
    picture = bambu_cam.json.loads(server.requests[0][2])["messages"][0]["content"][1]["image_url"]["url"].split(",")[1]
    check(bambu_cam.base64.b64decode(picture) == bambu_cam.test_picture(), "the test picture")
    s.close()

    s = Setup()
    d = s.pane
    fill(d, tm.Server(status=404, body='{"error": {"message": "model m not found"}}').address)
    check(s.open and (d.red.said, d.message.said) == ("The test failed.", "127.0.0.1 says: model m not found"),
          f"{d.red.said} {d.message.said}")
    check(d.go.isEnabled(), "no second try after a failed test")
    fill(d, "", "")
    check(d.red.said == "Enter the address and the name of the model.", f"an empty form: {d.red.said}")
    fill(d, "http://")
    check(d.red.said and s.open, "a bad address")
    fill(d, server.address)
    check(not s.open and len(s.saved) == 1, "the second try")
    s.close()


def test_confirm_host():
    server = tm.Server()
    port, home = server.server_address[1], bambu_cam.at_home
    bambu_cam.at_home = lambda ip: False  # the local server plays an internet host
    s = Setup()
    d = s.pane
    try:
        fill(d, f"http://localhost:{port}")
        check("https://" in d.red.said and not d.asking, "HTTP to the internet")
        fill(d, f"https://localhost:{port}")
        check(d.asking == "localhost" and d.question.isVisible() and not d.form.isVisible(), "no question")
        check("localhost" in d.consent.said and "during each print" in d.consent.said, d.consent.said)
        check(d.focusWidget() is d.refuse_button, "the focus is not on the safe answer")
        s.app.widget.page.leave()  # Esc
        check(s.open and d.form.isVisible() and d.settings["hosts"] == [] and s.app.watcher["hosts"] == [],
              "Esc confirmed the host")
        fill(d, f"https://localhost:{port}")
        d.refuse_button.click()
        check(d.settings["hosts"] == [] and not d.asking, "Do not send confirmed the host")
        fill(d, f"https://localhost:{port}")
        d.allow_button.click()
        wait("the end of the test", lambda: d.worker is None)
        check(d.settings["hosts"] == ["localhost"] and not d.asking, "the host is not confirmed")
        fill(d, f"https://localhost:{port}")
        check(not d.asking, "asks again for a confirmed host")
    finally:
        bambu_cam.at_home = home
        s.close()


def test_close():
    """Leaving the setup in a test ends the test soon, and changes no settings."""
    s = Setup(address=tm.Server(delay=5).address, model="m")
    s.pane.go.click()
    pause(0.3)
    start = time.monotonic()
    s.app.widget.page.leave()
    check(time.monotonic() - start < 0.2 and s.saved == [] and not s.open, "the page waits for the test")
    wait("the end of the stopped test", lambda: not bambu_cam.RETIRED, 2)
    s.close()


def test_detector_view():
    installed = []

    class Installer(bambu_cam.QThread):
        progress, done = bambu_cam.Signal(int), bambu_cam.Signal(str)
        error = "The disk is full."

        def run(self):
            self.progress.emit(42)
            if not self.error:
                installed.append(tl.TMP)
            self.done.emit(self.error)

    real = (bambu_cam.DetectorInstaller, bambu_cam.installed_detector, bambu_cam.detector_downloads,
            bambu_cam.remove_detector)
    bambu_cam.DetectorInstaller, bambu_cam.installed_detector = Installer, lambda: installed[0] if installed else None
    bambu_cam.detector_downloads = lambda: (bambu_cam.OBICO.model,)
    bambu_cam.remove_detector = installed.clear
    try:
        s = Setup("")
        d = s.pane
        check(d.cards["detector"].isChecked() and d.interval.currentData() == 30, "the first choice")
        check(d.go.text() == "Download and turn on" and not d.remove_button.isVisible(), d.go.text())
        d.cards["own"].click()
        check(d.interval.currentData() == 120 and d.own_view.isVisible() and not d.detector_view.isVisible(), "the own model")
        d.cards["detector"].click()
        d.interval.setCurrentIndex(0)
        d.interval.activated.emit(0)
        d.go.click()
        check("0%" in d.message.said and "stops if you leave" in d.message.said, d.message.said)
        wait("the failed download", lambda: d.worker is None)
        check((d.red.said, d.message.said) == ("The detector is not installed.", "The disk is full.") and s.open,
              f"{d.red.said} {d.message.said}")
        Installer.error = ""
        d.go.click()
        wait("the download", lambda: not s.open)
        check(s.saved[0]["detector_interval"] == 10 and s.saved[0]["own_interval"] == 120, f"{s.saved}")
        s.close()
        s = Setup("detector")
        d = s.pane
        check(d.go.text() == "Turn on" and d.remove_button.isVisible(), "an installed detector")
        d.remove_button.click()
        check(d.go.text() == "Download and turn on" and not d.remove_button.isVisible(), "after a removal")
        s.close()
        bambu_cam.detector_downloads = lambda: ()
        s = Setup("detector")
        check(not s.pane.go.isEnabled(), "a download that cannot run on this system")
        s.close()
    finally:
        (bambu_cam.DetectorInstaller, bambu_cam.installed_detector, bambu_cam.detector_downloads,
         bambu_cam.remove_detector) = real


# ---------- the app with a simulated printer ----------

def message_pixel(widget):
    """The colour of the window where the failure message is, left of its text."""
    box = widget._failure_rects()[0].translated(bambu_cam.MARGIN.left(), bambu_cam.MARGIN.top())
    return widget.grab().toImage().pixelColor(round(box.left()) + 7, round(box.center().y())).getRgb()


class Source:
    """The model: it gives `answer`, and counts."""
    answer, checks = "good", 0

    def stop(self):
        pass

    def __call__(self, jpg):
        Source.checks += 1
        if isinstance(Source.answer, Exception):
            raise Source.answer
        return Source.answer


def rows(app):
    """The tray menu: {text: function}."""
    return dict(filter(None, app.menu_rows()))


def watch_box(app):
    """The check box in the settings."""
    return tl.settings(app, "alerts").watcher


def titles_of(app):
    return [title for title, *_ in app.messages]


def texts_of(app):
    return [text for _, text, _ in app.messages]


def click(widget):
    pos = QPointF(widget.rect().center())
    for kind, buttons in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)):
        tl.QAPP.sendEvent(widget, QMouseEvent(kind, pos, widget.mapToGlobal(pos), Qt.LeftButton, buttons, Qt.NoModifier))


def test_app():
    bambu_cam.QSettings("bambu-cam", "widget").setValue("alerts", False)
    printer = ta.Printer()
    stale = bambu_cam.detectors_folder() / "stopped-download"
    stale.mkdir(parents=True)
    app = ta.start()
    check(not stale.exists(), "the start keeps a stopped download")
    box = watch_box(app)
    check(not box.isChecked() and "Not a failure" not in rows(app), "the watcher is on at the first start")
    box.click()
    check(isinstance(app.widget.page.pane, bambu_cam.WatcherPane) and not app.watching
          and ta.connections(app) == (True, True), "the check box without a source")
    app.close_settings()

    app.watcher.update(MODEL, own_interval=0.2)
    bambu_cam.make_source = lambda settings: Source() if settings["source"] else None
    app.set_watching(True)
    app.hide()
    pause(0.3)
    check(ta.connections(app) == (False, True), f"hidden with no print: {ta.connections(app)}")
    printer.report.update(gcode_state="RUNNING", mc_percent=42)
    wait("checks while hidden", lambda: Source.checks > 2)
    check(app.messages == [] and app.widget.stream.min_gap == bambu_cam.HIDDEN_GAP, f"good checks: {app.messages}")
    Source.answer = "spaghetti"
    wait("alert", lambda: app.messages)
    check(app.messages[0][:2] == ("Possible spaghetti at 42%", "Benchy") and len(app.messages) == 1, f"{app.messages}")
    app.tray.messageClicked.emit()
    wait("widget after a click", app.widget.isVisible)
    check(app.widget.failure == "Possible spaghetti", "no message in the window")
    painted = message_pixel(app.widget)
    pause(0.2)
    check("Not a failure" in [a.text() for a in app.tray_menu.actions()], "the tray menu")

    widget, moves = app.widget, []
    widget.windowHandle().startSystemMove = lambda: moves.append(1)
    for width in (bambu_cam.MIN_W, 480, 960):
        widget.set_width(width)
        box, button = widget._failure_rects()
        tools = widget.close_button.geometry().translated(-bambu_cam.MARGIN.left(), -bambu_cam.MARGIN.top())
        check(box.contains(button) and widget.crect().contains(box) and box.top() > tools.bottom()
              and widget.dismiss_button.isVisible(), f"the message at {width} pixels: {box} {button}")
    check(widget.ui == 0, "the pointer is over the window")
    click(widget.dismiss_button)
    check(not widget.failure and app.watch.dismissed and moves == [], "a click on Not a failure")
    widget.set_width(480)
    check(message_pixel(widget) != painted, "the message is not painted, or it stays")
    check("Not a failure" not in rows(app), "the menu item after Not a failure")
    pause(0.3)
    n = Source.checks
    pause(0.5)
    check(Source.checks == n and app.source is None, "checks or a loaded model after Not a failure")
    app.hide()
    pause(0.3)
    check(ta.connections(app) == (False, True), "the camera is open after Not a failure")

    printer.report["gcode_state"] = "FINISH"
    pause(0.3)
    printer.report.update(gcode_state="RUNNING", mc_percent=3)
    wait("alert in the next print", lambda: len(app.messages) == 2)
    rows(app)["Not a failure"]()
    check(app.watch.dismissed, "the menu item has no effect")
    printer.report["gcode_state"] = "FINISH"
    pause(0.3)
    check(len(app.messages) == 2, f"the end of a print with Print alerts off: {app.messages}")

    Source.answer = bambu_cam.NoAnswer("it is away.")
    bambu_cam.RETRY = 0.1
    printer.report["gcode_state"] = "RUNNING"
    wait("message about the model", lambda: len(app.messages) == 3)
    check(app.messages[2][:2] == ("The print is not watched", "The model does not answer: it is away."), f"{app.messages[2]}")
    Source.answer = ValueError("broken")
    app.reset_watch()
    wait("message about another error", lambda: len(app.messages) == 4)
    check(texts_of(app)[3].endswith("ValueError: broken"), texts_of(app)[3])

    class Slow(Source):
        def __call__(self, jpg):
            time.sleep(0.5)
            return bambu_cam.DARK  # one such result is enough for a message

    bambu_cam.make_source = lambda settings: Slow() if settings["source"] else None
    app.reset_watch()
    wait("a slow check", lambda: app.checking and isinstance(app.checking.source, Slow))
    watch_box(app).click()
    app.hide()
    check(not app.watching, "the check box did not turn the watcher off")
    wait("end of the check that ran when the watcher was turned off", lambda: app.checking is None)
    check(len(app.messages) == 4, f"a message from a result after the watcher was turned off: {texts_of(app)[4:]}")
    check(app.watch.failure is None, f"a failure after the watcher was turned off: {app.watch.failure}")
    pause(0.3)
    check(app.checking is None, "a new check after the watcher was turned off")
    check(ta.connections(app) == (False, False), "connections with everything off")
    app.set_watching(True)
    wait("a check at the end", lambda: app.checking)
    ta.stop(app)
    app = ta.start()
    check(not app.watching, "on without a source")  # watcher.toml was never saved
    ta.stop(app)

    # the setup window, the dark picture, the stage, both alerts and another printer
    bambu_cam.make_source, Source.answer = lambda settings: Source() if settings["source"] else None, "spaghetti"
    tl.picture, real_picture = lambda _: real_picture((5, 5, 5)), tl.picture
    printer.report["gcode_state"] = "IDLE"
    app = ta.start()

    app.edit_watcher()
    pane = app.widget.page.pane
    pane.settings.update(MODEL, own_interval=10)
    pane.accept()
    app.close_settings()
    check(app.watching and bambu_cam.load_watcher()["own_interval"] == 10, "the setup is not saved, or does not turn it on")
    app.watch.interval = 0.2
    printer.report["gcode_state"] = "RUNNING"
    wait("message about the dark picture", lambda: app.messages)
    check(texts_of(app)[0].startswith("The picture is too dark"), f"{app.messages}")
    tl.picture = real_picture
    app.widget.reconnect()
    printer.report["stg_cur"] = 4
    wait("the stage", lambda: app.watch._stage == 4)
    pause(0.3)
    n = Source.checks
    pause(0.4)
    check(Source.checks == n and app.watch.failure is None, "checks in a filament change")
    printer.report["stg_cur"] = 0
    wait("the failure", lambda: app.watch.failure)
    app.set_alerts(True)
    wait("the print in both rules", lambda: app.alerts.active)
    app.on_tick()  # each second, the watcher learns if Print alerts tells about a lost contact
    app.messages.clear()
    bambu_cam.SILENCE_LIMIT, limit = 1, bambu_cam.SILENCE_LIMIT
    printer.silent = True
    wait("one message about the contact", lambda: app.messages)
    app.on_tick()
    pause(1.5)
    check(titles_of(app) in (["No connection since 42%"], ["No connection since 3%"]), f"{app.messages}")
    app.messages.clear()
    app.set_alerts(False)
    app.set_alerts(True)  # Print alerts knows no print now, so it stays silent
    wait("the message of the watcher", lambda: app.messages)
    check(texts_of(app) == ["There is no connection to the printer."], f"{app.messages}")
    printer.silent, bambu_cam.SILENCE_LIMIT = False, limit
    app.set_alerts(False)
    wait("the message in the window", lambda: app.widget.failure)
    Source.answer = "good"
    wait("the end of the message after good checks", lambda: not app.widget.failure)
    Source.answer = "spaghetti"
    wait("the message again", lambda: app.widget.failure)
    printer.report["gcode_state"] = "FINISH"
    wait("the end of the message after the print", lambda: not app.widget.failure)
    printer.report["gcode_state"] = "RUNNING"
    wait("the message in the next print", lambda: app.widget.failure)

    app.save_printer({**app.widget.cfg, "ip": "127.0.0.78"}, None)
    check(app.watch.state is None and not app.widget.failure, "the failure of another printer")
    ta.stop(app)

    bambu_cam.save_watcher({**EMPTY, **MODEL})
    app = ta.start()
    check(app.watching and app.watch.interval == 120, "the toggle or the settings are lost after a restart")
    app.on_detector_removed()
    check(app.watching, "the removal of a detector turned off the user's own model")
    app.watcher["source"] = "detector"
    removed = []
    bambu_cam.remove_detector = lambda: removed.append(1)
    app.on_detector_removed()
    check(removed, "the files stay")
    check(not app.watching, "the watcher is on without its detector")
    ta.stop(app)


TESTS = [test_own_model, test_confirm_host, test_close, test_detector_view, test_app]


def main():
    bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
    bambu_cam.QUICK_CHECK, bambu_cam.HIDDEN_GAP = 0.05, 0.01
    try:
        for test in TESTS:
            test()
            print(f"OK: {test.__name__.removeprefix('test_').replace('_', ' ')}", flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
