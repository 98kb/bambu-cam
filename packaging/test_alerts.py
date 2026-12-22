"""Test the print alerts: the alert rules, the contact from the printer, and the app with a simulated printer.

The rules run with invented times. The rest needs openssl. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_alerts.py
"""
import contextlib
import json
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders, settings and simulated printer)

bambu_cam, check, wait, pause = tl.bambu_cam, tl.check, tl.wait, tl.pause
MINUTE, HOUR = 60, 3600


# ---------- alert rules ----------

class Print:
    """A printer and a camera in front of the alert rules, with an invented clock."""

    def __init__(self):
        self.now = 1000.0
        self.sent = []
        self.report = {"_session": 1, "subtask_name": "Benchy.3mf", "mc_percent": 0}
        self.rules = bambu_cam.Alerts(lambda title, text, jpg: self.sent.append((title, text, jpg)))

    def say(self, state=None, **fields):
        self.report.update(fields, **({"gcode_state": state} if state else {}))
        self.rules.report(dict(self.report), self.now)

    def run(self, seconds, status=True):
        """Let time pass, with a report each second while the printer talks."""
        for _ in range(int(seconds)):
            self.now += 1
            self.rules.tick(self.now)
            if status:
                self.say()

    def reconnect(self, state, **fields):
        self.report = {"_session": self.report["_session"] + 1}
        self.say(state, **fields)

    def texts(self):
        return [text for _, text, _ in self.sent]


def test_events():
    p = Print()
    p.say("FINISH", mc_percent=100)
    p.run(10 * MINUTE)
    check(p.sent == [], "a print that ended before the start gave an alert")

    p = Print()
    p.say("RUNNING", mc_percent=40)
    p.run(10)
    p.say("PAUSE")
    p.run(10)
    p.say("RUNNING")
    p.run(10)
    p.say("PAUSE")
    p.say("RUNNING", mc_percent=63)
    p.say("FAILED")
    p.run(10 * MINUTE)
    check(p.texts() == ["Paused at 40%", "Paused at 40%", "Failed at 63%"], f"pause, resume, pause: {p.texts()}")
    check(all(title == "Benchy.3mf" for title, _, _ in p.sent), "the alert does not name the print")

    p = Print()
    p.say("PREPARE")
    p.say("RUNNING", mc_percent=99)
    p.rules.frame(b"jpg 1")
    p.rules.frame(b"jpg 2")
    p.say("FINISH", mc_percent=100)
    check(p.sent == [("Benchy.3mf", "Finished at 100%", b"jpg 2")], f"finished: {p.sent}")

    p = Print()
    p.report["subtask_name"] = ""
    p.say("RUNNING")
    p.say("FAILED")
    check(p.sent == [("Print", "Failed at 0%", None)], f"a print without a name or a frame: {p.sent}")

    p = Print()
    p.say("IDLE")
    p.say("PREPARE")
    p.say("IDLE")
    check(p.sent == [], "a print that did not start gave an alert")


def test_silence():
    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.rules.frame(b"before")
    p.run(3 * MINUTE, status=False)
    check(p.sent == [("Benchy.3mf", "Lost contact at 63%", b"before")], f"3 minutes of silence: {p.sent}")
    p.reconnect("RUNNING", subtask_name="Benchy.3mf", mc_percent=65)
    check(p.texts()[1:] == ["Back in contact: Printing at 65%"], f"after the silence: {p.texts()}")
    check(p.sent[1][0] == "Benchy.3mf", "the back in contact alert does not name the print")
    p.run(2 * MINUTE, status=False)
    check(p.texts()[2:] == ["Lost contact at 65%"], f"a second silence: {p.texts()}")

    p = Print()
    p.say("RUNNING", mc_percent=40)
    p.run(90, status=False)
    p.reconnect("RUNNING", subtask_name="Benchy.3mf", mc_percent=41)
    p.run(10 * MINUTE)
    check(p.sent == [], f"90 seconds of silence: {p.sent}")

    p = Print()
    p.say("RUNNING")
    for _ in range(10):
        p.run(MINUTE, status=False)
        p.rules.contact(p.now)
    check(p.sent == [], "a keepalive reply does not count as contact")

    for state in ("IDLE", "FINISH", "FAILED"):
        p = Print()
        p.say("RUNNING")
        p.say(state)
        p.run(5 * MINUTE, status=False)
        check(len(p.sent) <= 1 and "Lost" not in "".join(p.texts()), f"silence after {state}: {p.texts()}")


def test_after_silence():
    for state, percent, end in (("FAILED", 63, "Failed at 63%"), ("FINISH", 100, "Finished at 100%")):
        p = Print()
        p.say("RUNNING", mc_percent=63)
        p.run(3 * MINUTE, status=False)
        p.reconnect(state, subtask_name="Benchy.3mf", mc_percent=percent)
        check(p.texts() == ["Lost contact at 63%", end], f"{state} while silent: {p.texts()}")

    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.run(3 * MINUTE, status=False)
    p.reconnect("IDLE")
    check(p.texts() == ["Lost contact at 63%", "Back in contact: Idle at 0%"], f"idle after a power cut: {p.texts()}")
    check(p.sent[1][0] == "Benchy.3mf", "the back in contact alert does not name the lost print")

    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.run(3 * MINUTE, status=False)
    p.reconnect("FINISH", subtask_name="Benchy.3mf", mc_percent=2)
    check(p.texts() == ["Lost contact at 63%", "Back in contact: Finished at 2%"], f"another print: {p.texts()}")

    p = Print()
    p.say("RUNNING", mc_percent=50)
    p.now += HOUR  # the computer sleeps
    p.run(70, status=False)
    p.reconnect("FINISH", subtask_name="Benchy.3mf", mc_percent=100)
    check(p.texts() == ["Finished at 100%"], f"a sleep of 1 hour: {p.texts()}")

    p = Print()
    p.say("RUNNING", mc_percent=60)
    p.run(30, status=False)
    p.reconnect("FINISH", subtask_name="Boat.3mf", mc_percent=100)
    check(p.sent == [], "another print after a short drop gave an alert")

    p = Print()
    p.say("RUNNING", mc_percent=60)
    p.rules.frame(b"jpg")
    p.rules.forget()
    p.say("FINISH", mc_percent=100)
    p.run(5 * MINUTE, status=False)
    check(p.sent == [] and not p.rules.active, "an alert after forget")


# ---------- contact from the status connection ----------

def test_keepalive():
    """A printer that sends no report and only answers keepalive still gives contact."""
    app_side, printer_side = socket.socketpair()
    heard, stop = [], threading.Event()

    def printer():
        with printer_side:
            printer_side.recv(1024)  # CONNECT
            printer_side.sendall(b"\x20\x02\x00\x00")  # CONNACK
            while data := printer_side.recv(1024):
                if data.endswith(b"\xc0\x00"):  # PINGREQ
                    printer_side.sendall(b"\xd0\x00")  # PINGRESP

    def app():
        reports = bambu_cam.printer_reports(lambda port: app_side, "code", "serial", stop.is_set,
                                            bambu_cam.collections.deque(), lambda: heard.append(1),
                                            keepalive=1)
        with contextlib.suppress(ConnectionError):
            check(next(reports, None) is None, "a report from a printer that sent none")

    threading.Thread(target=printer, daemon=True).start()
    thread = threading.Thread(target=app, daemon=True)
    thread.start()
    deadline = time.monotonic() + 8
    while len(heard) < 2:
        check(time.monotonic() < deadline, "no contact from keepalive replies")
        time.sleep(0.01)
    stop.set()
    thread.join(5)


# ---------- the app with a simulated printer ----------

class Printer(tl.Printer):
    """The simulated P1S of the timelapse test, which can also go silent."""
    silent = False

    def status(self, s):
        s.sendall(b"\x20\x02\x00\x00")
        while True:
            if not self.silent:
                body = bambu_cam._mqtt_str(b"device/x/report") + json.dumps({"print": self.report}).encode()
                s.sendall(bambu_cam._mqtt_packet(0x30, body))
            time.sleep(0.05)


def start():
    app = bambu_cam.App(tl.QAPP, {"ip": Printer.IP, "access_code": "12345678", "model": "p1"})
    app.messages = []
    app.tray.showMessage = lambda title, text, icon: app.messages.append((title, text, icon))
    app.show()
    return app


def stop(app):
    app.linger = 0  # do not wait for a notification
    tl.stop(app)


def alerts_item(app):
    """The menu item, with the menu that keeps it alive."""
    m = bambu_cam.QMenu()
    app.fill_menu(m)
    return m, next(a for a in m.actions() if a.text() == "Print alerts")


def connections(app):
    return app.widget.stream is not None, app.widget.status is not None


def test_app():
    printer = Printer()
    app = start()
    m, item = alerts_item(app)
    check(item.isChecked(), "alerts are off at the first start")
    wait("picture", lambda: app.state == "live")
    printer.report["gcode_state"] = "RUNNING"
    wait("print", lambda: app.alerts.state == "RUNNING")
    printer.report.update(gcode_state="FINISH", mc_percent=100)
    wait("alert", lambda: app.messages)
    pause(0.3)
    title, text, icon = app.messages[0]
    check(len(app.messages) == 1 and (title, text) == ("Benchy", "Finished at 100%"), f"messages: {app.messages}")
    check(isinstance(icon, bambu_cam.QIcon) and not icon.isNull(), "the alert has no frame")

    app.hide()
    pause(0.3)
    check(connections(app) == (False, True), f"hidden with no print: {connections(app)}")
    app.messages.clear()
    printer.report.update(gcode_state="RUNNING", mc_percent=63)
    wait("camera while hidden", lambda: connections(app) == (True, True))
    check(app.widget.stream.min_gap == bambu_cam.HIDDEN_GAP, "the hidden camera runs at the full rate")
    wait("frame while hidden", lambda: app.alerts.jpg)
    printer.silent = True
    wait("lost contact", lambda: app.messages)
    check([m[:2] for m in app.messages] == [("Benchy", "Lost contact at 63%")], f"messages: {app.messages}")
    printer.report["mc_percent"] = 65
    printer.silent = False
    wait("back in contact", lambda: len(app.messages) == 2)
    check(app.messages[1][:2] == ("Benchy", "Back in contact: Printing at 65%"), f"messages: {app.messages}")

    app.tray.messageClicked.emit()
    wait("widget after a click", app.widget.isVisible)
    app.hide()
    app.notify("Timelapse not saved", "Benchy: disk full")
    app.tray.messageClicked.emit()
    pause(0.2)
    check(not app.widget.isVisible(), "a click on a timelapse message shows the widget")

    runtime = tl.TMP / "run"
    runtime.mkdir(mode=0o700)
    bambu_cam.runtime_dir, real_runtime = (lambda: runtime), bambu_cam.runtime_dir
    calls, real_run = [], bambu_cam.subprocess.run
    bambu_cam.subprocess.run = lambda args, **_: calls.append(args)
    tray, app.tray = app.tray, None
    try:
        app.notify("Benchy", "Failed at 63%", b"frame", alert=True)
    finally:
        app.tray, bambu_cam.subprocess.run, bambu_cam.runtime_dir = tray, real_run, real_runtime
    path = runtime / "bambu-cam-alert.jpg"
    check(calls == [["notify-send", "--app-name=Bambu Cam", "-i", str(path), "--", "Benchy", "Failed at 63%"]]
          and path.read_bytes() == b"frame", f"without a tray: {calls}")

    class OtherPrinter:
        def __init__(self, cfg):
            self.config = {**cfg, "ip": "127.0.0.78"}

        def exec(self):
            return bambu_cam.QDialog.Accepted

    app.messages.clear()
    bambu_cam.SetupDialog, real_dialog = OtherPrinter, bambu_cam.SetupDialog
    app.edit_printer()
    bambu_cam.SetupDialog = real_dialog
    printer.report["gcode_state"] = "FINISH"
    pause(2 * bambu_cam.SILENCE_LIMIT + 0.5)
    check(app.messages == [], f"alerts after a change of printer: {app.messages}")

    m, item = alerts_item(app)
    item.trigger()
    pause(0.3)
    check(connections(app) == (False, False), f"hidden with alerts off: {connections(app)}")
    stop(app)
    app = start()
    m, item = alerts_item(app)
    check(not item.isChecked(), "the choice is lost after a restart")
    stop(app)


TESTS = [test_events, test_silence, test_after_silence, test_keepalive, test_app]


def main():
    try:
        for test in TESTS:
            if test is test_app:  # from here on, contact is lost in seconds
                bambu_cam.SILENCE_LIMIT, bambu_cam.HIDDEN_GAP = 1, 0.01
                bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
