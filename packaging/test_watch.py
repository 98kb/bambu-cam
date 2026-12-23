"""Test the print watcher: its rules, the recorder with a simulated printer, and the detector test.

The rules run with invented times. The recorder needs openssl. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_watch.py
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "detector")]
import test_timelapse as tl  # noqa: E402  (its folders and simulated printer)
import record  # noqa: E402
import replay  # noqa: E402

bambu_cam, check = tl.bambu_cam, tl.check
MINUTE, HOUR = 60, 3600
GOOD, DARK, BAD = bambu_cam.GOOD, bambu_cam.DARK, "spaghetti"


# ---------- rules ----------

class Print:
    """A printer, a camera and a model in front of the watcher rules, with an invented clock."""

    def __init__(self, interval=30, state="RUNNING"):
        self.now, self.answer = 1000.0, GOOD
        self.sent, self.checks = [], []
        self.report = {"_session": 1, "subtask_name": "Benchy", "mc_percent": 42}
        self.rules = bambu_cam.Watch(lambda title, text, jpg: self.sent.append((self.now, title, text, jpg)), interval)
        self.say(state)

    def say(self, state=None, **fields):
        self.report.update(fields, **({"gcode_state": state} if state else {}))
        self.rules.report(dict(self.report), self.now)

    def run(self, seconds, answer=None, camera=True, status=True):
        """Let time pass. An answer that is an exception is a check without a result."""
        self.answer = answer or self.answer
        for _ in range(int(seconds)):
            self.now += 1
            self.rules.tick(self.now)
            if status:
                self.say()
            if camera:
                self.rules.frame(f"jpg {self.now}".encode(), self.now)
            jpg = self.rules.due()
            if jpg:
                self.checks.append(self.now)
                if isinstance(self.answer, Exception):
                    self.rules.no_answer(jpg, str(self.answer), self.now)
                else:
                    self.rules.result(jpg, self.answer, self.now)

    def until_check(self, answer):
        """Let time pass until one more check has this answer."""
        n = len(self.checks)
        while len(self.checks) == n:
            self.run(1, answer)

    def texts(self):
        return [text for _, _, text, _ in self.sent]


ALERT = "Possible spaghetti at 42%"


def test_confirm():
    p = Print()
    p.until_check(BAD)
    p.until_check(GOOD)
    check(p.checks[1] - p.checks[0] == 10, f"the quick check: {p.checks}")
    p.run(10 * MINUTE, GOOD)
    check(p.sent == [], f"one suspect result: {p.sent}")
    check(p.checks[3] - p.checks[2] == 30, f"the interval: {p.checks[:5]}")

    p = Print()
    p.until_check(BAD)
    check(p.sent == [] and p.rules.failure is None, "the first suspect result gave an alert")
    p.until_check(BAD)
    jpg = f"jpg {p.now}".encode()
    check([m[1:] for m in p.sent] == [("Benchy", ALERT, jpg)], f"a confirmed failure: {p.sent}")
    check(p.rules.failure == "spaghetti", "no failure to show")

    p = Print()
    p.run(MINUTE, "detached")
    check(p.texts() == ["Possible detached part at 42%"], f"a detached part: {p.texts()}")


def test_repeat():
    p = Print()
    p.run(16 * MINUTE, BAD)
    times = [t for t, *_ in p.sent]
    check(len(times) == 4 and all(300 <= b - a <= 330 for a, b in zip(times, times[1:])), f"16 minutes: {times}")

    p = Print()
    p.run(MINUTE, BAD)
    p.until_check(GOOD)
    p.until_check(GOOD)
    check(p.rules.failure, "two good checks ended the failure")
    p.until_check(GOOD)
    check(not p.rules.failure, "three good checks did not end the failure")
    p.run(MINUTE, BAD)
    check(p.rules.failure and len(p.sent) == 1, f"a new failure in the first 5 minutes: {p.sent}")
    p.run(5 * MINUTE, BAD)
    check(len(p.sent) == 2, f"a new failure after 5 minutes: {p.sent}")


def test_pause():
    p = Print()
    p.run(MINUTE, BAD)
    p.say("PAUSE")
    n = len(p.checks)
    p.run(HOUR)
    check(len(p.checks) == n and len(p.sent) == 1, "checks or alerts in a pause")
    check(p.rules.failure, "a pause ended the failure that the user sees")
    p.say("RUNNING")
    p.run(5)
    check(len(p.sent) == 2, "no alert after the pause")
    p.say("PAUSE")
    p.run(5)
    p.say("RUNNING")
    p.run(MINUTE)
    check(len(p.sent) == 2, "a short pause gave an early alert")

    p = Print()
    p.until_check(BAD)
    p.say("PAUSE")
    p.say("RUNNING")
    p.until_check(BAD)
    check(p.sent == [], "suspect results before and after a pause gave an alert")


def test_dismiss():
    p = Print()
    p.run(MINUTE, BAD)
    p.rules.dismiss()
    n = len(p.checks)
    p.run(HOUR, camera=False)
    p.run(HOUR)
    check(not p.rules.failure and len(p.checks) == n and len(p.sent) == 1, "checks or messages after Not a failure")
    p.say("FINISH")
    p.run(MINUTE)
    p.say("PREPARE")
    p.run(MINUTE)
    p.say("RUNNING", mc_percent=0)
    p.run(MINUTE)
    check(p.texts()[1:] == ["Possible spaghetti at 0%"], f"the next print: {p.texts()}")

    p = Print()
    p.run(MINUTE, BAD)
    p.rules.dismiss()
    p.say("RUNNING", _session=2)
    p.run(MINUTE)
    check(len(p.sent) == 1, "a new connection forgot Not a failure")
    p.say("RUNNING", _session=3, subtask_name="Vase")
    p.run(MINUTE)
    check([m[1] for m in p.sent] == ["Benchy", "Vase"], "another print after a new connection")


def test_state():
    for state in ("PREPARE", "PAUSE", "IDLE", "FINISH", "FAILED"):
        p = Print(state=state)
        p.run(10 * MINUTE, BAD)
        check(p.checks == [] and p.sent == [], f"checks in {state}")
        p.say("RUNNING")
        p.run(5)
        check(p.checks, f"no check after {state}")
    for stage in (1, 4, 14):
        p = Print()
        p.say(stg_cur=stage)
        p.run(10 * MINUTE, BAD)
        check(p.checks == [] and p.sent == [], f"checks in stage {stage}")
    for stage in (0, -1, 255):
        p = Print()
        p.say(stg_cur=stage)
        p.run(5)
        check(p.checks, f"no check in stage {stage}")

    p = Print()
    p.rules.frame(b"jpg", p.now)
    jpg = p.rules.due()
    check(jpg == b"jpg" and p.rules.due() is None, "two checks at a time")
    p.say("FINISH")
    p.say("RUNNING")
    p.rules.result(jpg, BAD, p.now)
    p.until_check(BAD)
    check(p.sent == [], "a result from the last print counts in this one")

    p = Print()
    p.rules.frame(b"jpg", p.now)
    jpg = p.rules.due()
    p.rules.dismiss()
    p.rules.no_answer(jpg, "late", p.now)
    p.say("FINISH")
    p.say("RUNNING")
    p.until_check(OSError("refused"))
    check(p.sent == [], "a late check without an answer counts in the next print")


def test_dark():
    p = Print()
    p.until_check(BAD)
    p.run(10 * MINUTE, DARK)
    check(p.texts() == ["Too dark to check the print. Turn on the printer light."], f"10 dark minutes: {p.texts()}")
    p.until_check(BAD)
    check(p.texts()[1:] == [ALERT], "a dark picture counted as a good check")
    p.run(MINUTE, DARK)
    check(len(p.sent) == 3, "no message for a second dark period")


def test_stops():
    p = Print()
    p.until_check(OSError("refused"))
    p.run(5)
    check(p.sent == [], "one check without an answer gave a message")
    p.run(10 * MINUTE)
    check(p.checks[1] - p.checks[0] == 30, f"the retry: {p.checks[:3]}")
    check(p.texts() == ["The print is not watched. The model does not answer: refused"], f"no answer: {p.texts()}")
    p.until_check(GOOD)
    p.run(119, camera=False)
    check(len(p.sent) == 1, "a short dropout of the camera gave a message")
    p.run(10 * MINUTE, camera=False)
    check(p.texts()[1:] == ["The print is not watched. There is no camera picture."], f"no camera: {p.texts()}")
    p.run(MINUTE)
    p.run(10 * MINUTE, status=False, camera=True)
    check(p.texts()[2:] == ["The print is not watched. There is no contact with the printer."],
          f"no contact: {p.texts()}")
    n = len(p.checks)
    p.run(MINUTE, status=False)
    check(len(p.checks) == n, "checks without contact")

    p = Print()
    p.rules.contact_alerts = True
    p.run(10 * MINUTE, status=False)
    check(p.sent == [], f"repeats the lost contact of Print alerts: {p.sent}")

    p = Print()
    p.run(MINUTE)
    p.now += HOUR
    p.rules.tick(p.now)
    check(p.sent == [], "a sleep of the computer gave a message")
    p.run(MINUTE)
    check(p.sent == [], "the time after a sleep gave a message")


# ---------- recorder and detector test ----------

WHITE, BLACK, RED = (250, 250, 250), (0, 0, 0), (200, 0, 0)


def recording(name, end=30 * MINUTE, red=None, label=None, visible=None, from_start=True, state="FINISH", hole=()):
    """A recording with a white picture each 5 seconds, or a red one from `red` on."""
    root = tl.TMP / "recordings"
    r = record.Recorder(root, lambda _: None)
    pictures = tl.picture(WHITE), tl.picture(RED)
    if from_start:
        r.report({"gcode_state": "PREPARE"}, 0)
    r.report({"gcode_state": "RUNNING", "mc_percent": 1, "_model": "P1S"}, 0)
    for t in range(0, end, 5):
        if t not in hole:
            r.frame(pictures[red is not None and t >= red], t)
    folder = r.folder
    if state:
        r.report({"gcode_state": state, "mc_percent": 100}, end)
    folder = folder.rename(root / name)
    if label:
        record.label(folder, label, visible, False)
    return folder


def detect(jpg):
    """Red is spaghetti."""
    c = bambu_cam.QImage.fromData(jpg, "JPG").pixelColor(9, 9)
    return BAD if c.red() - c.green() > 100 else GOOD


def report(root=None):
    lines = []
    passed = replay.test(root or tl.TMP / "recordings", detect, lines.append)
    shutil.rmtree(tl.TMP / "recordings", ignore_errors=True)
    return passed, "\n".join(lines)


def test_recorder():
    said = []
    r = record.Recorder(tl.TMP / "recordings", said.append)
    r.frame(tl.picture(WHITE), 90)
    r.report({"gcode_state": "PREPARE", "_session": 1}, 95)
    r.report({"gcode_state": "RUNNING", "mc_percent": 0, "stg_cur": 1, "_model": "A1", "_session": 1}, 100)
    folder = r.folder
    r.frame(tl.picture(BLACK), 101)
    r.report({"gcode_state": "RUNNING", "mc_percent": 0, "stg_cur": 1, "_session": 1}, 102)
    r.report({"gcode_state": "PAUSE", "mc_percent": 7, "stg_cur": 0, "_session": 1}, 4000)
    r.frame(tl.picture(WHITE), 4001)
    r.report({"gcode_state": "FAILED", "_session": 1}, 4100)
    r.frame(tl.picture(WHITE), 4101)
    check(sorted(p.name for p in folder.glob("*.jpg")) == ["00-00-01.jpg", "01-05-01.jpg"], "the pictures")
    lines = [json.loads(x) for x in (folder / "reports.jsonl").read_text().splitlines()]
    check(lines == [{"t": 0, "gcode_state": "RUNNING", "mc_percent": 0, "stg_cur": 1},
                    {"t": 3900, "gcode_state": "PAUSE", "mc_percent": 7, "stg_cur": 0},
                    {"t": 4000, "gcode_state": "FAILED"}], f"the reports: {lines}")
    info = json.loads((folder / "info.json").read_text())
    check(info == {"printer": "A1", "from_start": True, "ended": True}, f"the info: {info}")
    check(any("too dark" in text for text in said), "no hint about a dark picture")
    shutil.rmtree(folder)

    r = record.Recorder(tl.TMP / "recordings", said.append)
    r.report({"gcode_state": "RUNNING", "subtask_name": "a", "_session": 1}, 0)
    first = r.folder.rename(tl.TMP / "recordings" / "first")
    r.folder = first
    r.report({"gcode_state": "RUNNING", "subtask_name": "b", "_session": 2}, 50)
    infos = [json.loads((f / "info.json").read_text()) for f in (first, r.folder)]
    check(infos == [{"printer": None, "from_start": False, "ended": False}] * 2, f"another print: {infos}")
    shutil.rmtree(tl.TMP / "recordings")


def test_replay():
    """The time from the labeled start of the failure to the alert decides."""
    for name, args, wanted in (
            ("in time", dict(red=600, visible="00-10-00"), "found after "),
            ("label too late", dict(red=600, visible="00-11-30"), "found after -"),
            ("late", dict(red=900, visible="00-10-00"), "too late, after "),
            ("early", dict(red=300, visible="00-20-00"), "false alarm before the failure"),
            ("missed", dict(visible="00-10-00"), "missed")):
        recording(name, label="spaghetti", **args)
        text = report()[1]
        check(wanted in text, f"{name}: {text}")
    for name, args, wanted in (
            ("good", {}, "| no alarm |"),
            ("alarm", dict(red=600), "| false alarm |"),
            ("one red picture", dict(red=1795), "| no alarm |"),
            ("partial", dict(from_start=False), "does not cover the whole print"),
            ("killed", dict(state=None), "does not cover the whole print"),
            ("hole", dict(hole=range(600, 700)), "105 s without a picture")):
        recording(name, label="good", **args)
        text = report()[1]
        check(wanted in text, f"{name}: {text}")
    recording("short", end=660, red=600, label="spaghetti", visible="00-10-00")
    text = report()[1]
    check("less than 2 minutes after" in text, f"short: {text}")
    recording("no label")
    text = report()[1]
    check("not used, no label" in text and "NO RESULT" in text, f"no label: {text}")


def test_verdict():
    def prints(found, missed, good, alarms):
        for i in range(found + missed):
            recording(f"f{i}", end=900, red=600 if i < found else None, label="spaghetti", visible="00-10-00")
        for i in range(good + alarms):
            recording(f"g{i}", end=900, red=None if i < good else 600, label="good")
        return report()

    for counts, wanted in (((8, 2, 9, 1), "PASS"), ((7, 3, 10, 0), "FAIL"), ((10, 0, 8, 2), "FAIL"),
                           ((9, 0, 10, 0), "NO RESULT")):
        passed, text = prints(*counts)
        check(text.splitlines()[-1].startswith(wanted) and passed == (wanted == "PASS"), f"{counts}: {text}")


def test_record_printer():
    """The recorder as the user runs it, in front of a simulated printer."""
    printer = tl.Printer()
    bambu_cam.save_config({"ip": printer.IP, "access_code": "12345678", "model": "p1"})
    root = tl.TMP / "live"
    code = f"import sys; sys.path.insert(0, {str(HERE / 'detector')!r}); import record; record.GAP = 0.9; sys.exit(record.main())"
    run = subprocess.Popen([sys.executable, "-c", code, str(root)])
    try:
        tl.wait("connection", lambda: printer.cameras == 1)
        time.sleep(1)
        printer.report["gcode_state"] = "RUNNING"
        tl.wait("picture", lambda: len(list(root.glob("*/*.jpg"))) >= 3)
        printer.report["gcode_state"] = "FINISH"
        ended = lambda: any(json.loads(p.read_text() or "{}").get("ended") for p in root.glob("*/info.json"))
        tl.wait("end of the recording", ended)
        check(run.poll() is None, "the recorder stopped after one print")
    finally:
        run.kill()
        run.wait()
    folder, = root.iterdir()
    info = json.loads((folder / "info.json").read_text())
    check(info == {"printer": "P1S", "from_start": True, "ended": True}, f"the info: {info}")


TESTS = [test_confirm, test_repeat, test_pause, test_dismiss, test_state, test_dark, test_stops,
         test_recorder, test_replay, test_verdict, test_record_printer]


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
