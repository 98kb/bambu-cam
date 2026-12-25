"""Test the setup window of the print watcher, and the watcher in the app with a simulated printer.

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
Dialog = bambu_cam.WatcherDialog
EMPTY = bambu_cam.load_watcher()
OFF, ON = "Print watcher (experimental)", True
if sys.platform == "win32":  # without a screen, Qt finds no fonts there and draws wide boxes
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/segoeui.ttf")
    tl.QAPP.setFont(QFont("Segoe UI"))


# ---------- setup window ----------

def dialog(source="own", **settings):
    d = Dialog({**EMPTY, "source": source, **settings})
    d.asked, d.answer = [], "Cancel"
    d.ask = lambda text, *_, **options: (d.asked.append((text, options)), d.answer)[1]
    d.show()
    return d


def fill(d, address, model="m"):
    d.address.setText(address)
    d.model.setText(model)
    d.go.click()
    wait("the end of the test", lambda: d.worker is None)


def test_own_model():
    server = tm.Server()
    d = dialog()
    fill(d, server.address)
    check(d.result() == Dialog.Accepted and d.asked == [], f"a home server: {d.message.text()} {d.asked}")
    check((d.settings["source"], d.settings["address"], d.settings["own_interval"]) == ("own", server.address, 120), f"{d.settings}")
    picture = bambu_cam.json.loads(server.requests[0][2])["messages"][0]["content"][1]["image_url"]["url"].split(",")[1]
    check(bambu_cam.base64.b64decode(picture) == bambu_cam.test_picture(), "the test picture")

    d = dialog()
    fill(d, tm.Server(status=404, body='{"error": {"message": "model m not found"}}').address)
    check(d.isVisible() and d.message.text() == "The test failed: 127.0.0.1 says: model m not found", d.message.text())
    check(d.go.isEnabled(), "no second try after a failed test")
    fill(d, server.address)
    check(d.result() == Dialog.Accepted, "the second try")
    d = dialog()
    fill(d, "", "")
    check("Enter the address" in d.message.text(), "an empty form")


def test_confirm_host():
    server = tm.Server()
    port, home = server.server_address[1], bambu_cam.at_home
    bambu_cam.at_home = lambda ip: False  # the local server plays an internet host
    try:
        d = dialog()
        fill(d, f"http://localhost:{port}")
        check("https://" in d.message.text() and d.asked == [], "HTTP to the internet")
        fill(d, f"https://localhost:{port}")
        check(d.isVisible() and d.settings["hosts"] == [], "Cancel confirmed the host")
        check("localhost" in d.asked[0][0] and "during each print" in d.asked[0][0]
              and d.asked[0][1] == {"default": "Cancel", "escape": "Cancel"}, f"{d.asked}")
        d.answer = "Send pictures"
        fill(d, f"https://localhost:{port}")
        check(d.settings["hosts"] == ["localhost"] and len(d.asked) == 2, "the host is not confirmed")
        fill(d, f"https://localhost:{port}")
        check(len(d.asked) == 2, "asks again for a confirmed host")
        d.reject()
    finally:
        bambu_cam.at_home = home


def test_close():
    """Closing the window in a test ends it soon, and changes no settings."""
    settings = {**EMPTY, "source": "own", "address": tm.Server(delay=5).address, "model": "m"}
    d = Dialog(settings)
    d.show()
    d.go.click()
    pause(0.3)
    start = time.monotonic()
    d.reject()
    check(time.monotonic() - start < 0.2 and settings["hosts"] == [], "the window waits for the test")
    wait("the end of the stopped test", lambda: not bambu_cam.RETIRED, 2)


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

    real = bambu_cam.DetectorInstaller, bambu_cam.installed_detector, bambu_cam.detector_downloads
    bambu_cam.DetectorInstaller, bambu_cam.installed_detector = Installer, lambda: installed[0] if installed else None
    bambu_cam.detector_downloads = lambda: (bambu_cam.OBICO.model,)
    try:
        d = dialog("")
        check(d.source.currentData() == "detector" and d.interval.currentData() == 30, "the first choice")
        check(d.go.text() == "Download and turn on" and not d.remove_btn.isVisible(), d.go.text())
        d.source.setCurrentIndex(1)
        check(d.interval.currentData() == 120 and d.own_view.isVisible() and not d.detector_view.isVisible(), "the own model")
        d.source.setCurrentIndex(0)
        d.interval.setCurrentIndex(0)
        d.interval.activated.emit(0)
        d.go.click()
        wait("the failed download", lambda: d.worker is None)
        check(d.message.text() == "The detector is not installed. The disk is full." and d.isVisible(), d.message.text())
        Installer.error = ""
        d.go.click()
        wait("the download", lambda: not d.isVisible())
        check(d.result() == Dialog.Accepted and d.settings["detector_interval"] == 10 and d.settings["own_interval"] == 120,
              f"{d.settings}")
        d = dialog("detector")
        d.removed.connect(installed.clear)
        check(d.go.text() == "Turn on" and d.remove_btn.isVisible(), "an installed detector")
        d.remove_btn.click()
        check(d.go.text() == "Download and turn on" and not d.remove_btn.isVisible(), "after a removal")
        d.reject()
        bambu_cam.detector_downloads = lambda: ()
        d = dialog("detector")
        check(not d.go.isEnabled(), "a download that cannot run on this system")
        d.reject()
    finally:
        bambu_cam.DetectorInstaller, bambu_cam.installed_detector, bambu_cam.detector_downloads = real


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


def items(app):
    m = bambu_cam.QMenu()
    app.fill_menu(m)
    return m, {a.text(): a for a in m.actions()}


def texts_of(app):
    return [text for _, text, _ in app.messages]


def click(widget, pos):
    pos = pos + QPointF(bambu_cam.MARGIN.left(), bambu_cam.MARGIN.top())
    for kind, buttons in ((QEvent.MouseButtonPress, Qt.LeftButton), (QEvent.MouseButtonRelease, Qt.NoButton)):
        tl.QAPP.sendEvent(widget, QMouseEvent(kind, pos, widget.mapToGlobal(pos), Qt.LeftButton, buttons, Qt.NoModifier))


def test_app():
    bambu_cam.QSettings("bambu-cam", "widget").setValue("alerts", False)
    printer = ta.Printer()
    stale = bambu_cam.detectors_folder() / "stopped-download"
    stale.mkdir(parents=True)
    app = ta.start()
    check(not stale.exists(), "the start keeps a stopped download")
    texts = lambda: [text for _, text, _ in app.messages]
    m, menu = items(app)
    check(not menu[OFF].isChecked() and "Not a failure" not in menu, "the watcher is on at the first start")
    opened = []
    app.edit_watcher = lambda: opened.append(1)
    menu[OFF].trigger()
    check(opened == [1] and not app.watching and ta.connections(app) == (True, True), "the toggle without a source")

    app.watcher.update(source="own", own_interval=0.2)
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
    check(app.messages[0][:2] == ("Benchy", "Possible spaghetti at 42%") and len(app.messages) == 1, f"{app.messages}")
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
        toolbar = widget._toolbar_rect()
        check(box.contains(button) and widget.crect().contains(box.toRect()) and box.top() > toolbar.bottom()
              and button.left() > box.left() + 100, f"the message at {width} pixels: {box} {button}")
    check(widget.ui == 0, "the pointer is over the window")
    click(widget, button.center())
    check(not widget.failure and app.watch.dismissed and moves == [], "a click on Not a failure")
    widget.set_width(480)
    check(message_pixel(widget) != painted, "the message is not painted, or it stays")
    m, menu = items(app)
    check("Not a failure" not in menu, "the menu item after Not a failure")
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
    m, menu = items(app)
    menu["Not a failure"].trigger()
    check(app.watch.dismissed, "the menu item has no effect")
    printer.report["gcode_state"] = "FINISH"
    pause(0.3)
    check(len(app.messages) == 2, f"the end of a print with Print alerts off: {app.messages}")

    Source.answer = bambu_cam.NoAnswer("it is away.")
    bambu_cam.RETRY = 0.1
    printer.report["gcode_state"] = "RUNNING"
    wait("message about the model", lambda: len(app.messages) == 3)
    check(texts()[2] == "The print is not watched. The model does not answer: it is away.", texts()[2])
    Source.answer = ValueError("broken")
    app.reset_watch()
    wait("message about another error", lambda: len(app.messages) == 4)
    check(texts()[3].endswith("ValueError: broken"), texts()[3])

    class Slow(Source):
        def __call__(self, jpg):
            time.sleep(0.5)
            return "spaghetti"

    bambu_cam.make_source = lambda settings: Slow() if settings["source"] else None
    app.reset_watch()
    wait("a slow check", lambda: app.checking and isinstance(app.checking.source, Slow))
    m, menu = items(app)
    menu[OFF].trigger()
    pause(1)
    check(not app.watching and app.checking is None and app.watch.failure is None and len(app.messages) == 4,
          "a result after the watcher was turned off")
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

    class Setup(bambu_cam.WatcherDialog):
        def exec(self):
            self.settings.update(source="own", own_interval=10)
            return Dialog.Accepted

    bambu_cam.WatcherDialog = Setup
    app.edit_watcher()
    check(app.watching and bambu_cam.load_watcher()["own_interval"] == 10, "the setup is not saved, or does not turn it on")
    app.watch.interval = 0.2
    printer.report["gcode_state"] = "RUNNING"
    wait("message about the dark picture", lambda: app.messages)
    check(texts_of(app)[0].startswith("Too dark"), f"{app.messages}")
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
    app.messages.clear()
    bambu_cam.SILENCE_LIMIT, limit = 1, bambu_cam.SILENCE_LIMIT
    printer.silent = True
    wait("one message about the contact", lambda: app.messages)
    app.on_tick()
    pause(1.5)
    check(texts_of(app) == ["Lost contact at 42%"] or texts_of(app) == ["Lost contact at 3%"], f"{app.messages}")
    app.messages.clear()
    app.set_alerts(False)
    app.set_alerts(True)  # Print alerts knows no print now, so it stays silent
    wait("the message of the watcher", lambda: app.messages)
    check(texts_of(app) == ["The print is not watched. There is no contact with the printer."], f"{app.messages}")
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

    class OtherPrinter:
        def __init__(self, cfg):
            self.config = {**cfg, "ip": "127.0.0.78"}

        def exec(self):
            return Dialog.Accepted

    bambu_cam.SetupDialog = OtherPrinter
    app.edit_printer()
    check(app.watch.state is None and not app.widget.failure, "the failure of another printer")
    ta.stop(app)

    bambu_cam.save_watcher({**EMPTY, "source": "own"})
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
