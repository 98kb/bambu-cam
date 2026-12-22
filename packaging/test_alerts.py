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
    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.run(3 * MINUTE, status=False)
    p.reconnect("FAILED", subtask_name="Benchy.3mf", mc_percent=63)
    check(p.texts() == ["Lost contact at 63%", "Failed at 63%"], f"failed while silent: {p.texts()}")

    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.run(3 * MINUTE, status=False)
    p.reconnect("IDLE")
    check(p.texts() == ["Lost contact at 63%", "Back in contact: Idle"], f"idle after a power cut: {p.texts()}")
    check(p.sent[1][0] == "Benchy.3mf", "the back in contact alert does not name the lost print")

    p = Print()
    p.say("RUNNING", mc_percent=63)
    p.run(3 * MINUTE, status=False)
    p.reconnect("FINISH", subtask_name="Benchy.3mf", mc_percent=2)
    check(p.texts() == ["Lost contact at 63%", "Back in contact: Finished"], f"another print: {p.texts()}")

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


TESTS = [test_events, test_silence, test_after_silence, test_keepalive]


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
