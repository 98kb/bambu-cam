"""Test the print watcher: its rules, and the detector test with invented pictures.

The rules run with invented times. The rest needs ffmpeg.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_watch.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "detector")]
import test_timelapse as tl  # noqa: E402  (its folders and simulated printer)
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
        """What each message is about: the failure, or the reason why nobody watches."""
        return [text if title == bambu_cam.NOT_WATCHED else title for _, title, text, _ in self.sent]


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
    check([m[1:] for m in p.sent] == [(ALERT, "Benchy", jpg)], f"a confirmed failure: {p.sent}")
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
    check([m[2] for m in p.sent] == ["Benchy", "Vase"], "another print after a new connection")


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
    p.until_check(BAD)
    p.rules.frame(b"jpg", p.now)
    for _ in range(bambu_cam.QUICK_CHECK):
        p.now += 1
        p.rules.tick(p.now)
    jpg = p.rules.due()
    p.rules.frame(b"next", p.now)
    p.say(stg_cur=4)  # a filament change starts during the second check
    p.rules.result(jpg, BAD, p.now)
    check(jpg and p.sent == [] and p.rules.due() is None, "an alert or a check in a filament change")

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
    check(p.texts() == ["The picture is too dark. Turn on the chamber light."], f"10 dark minutes: {p.texts()}")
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
    check(p.texts() == ["The model does not answer: refused"], f"no answer: {p.texts()}")
    p.until_check(GOOD)
    p.run(119, camera=False)
    check(len(p.sent) == 1, "a short dropout of the camera gave a message")
    p.run(10 * MINUTE, camera=False)
    check(p.texts()[1:] == ["There is no camera picture."], f"no camera: {p.texts()}")
    p.run(MINUTE)
    p.run(10 * MINUTE, status=False, camera=True)
    check(p.texts()[2:] == ["There is no connection to the printer."],
          f"no contact: {p.texts()}")
    n = len(p.checks)
    p.run(MINUTE, status=False)
    check(len(p.checks) == n, "checks without contact")

    for contact_alerts, wanted in ((True, []), (False, ["There is no connection to the printer."])):
        p = Print()
        p.rules.contact_alerts = contact_alerts
        p.run(1, camera=False)  # the camera stops a second before the reports
        p.run(10 * MINUTE, camera=False, status=False)
        check(p.texts() == wanted, f"both connections stop, Print alerts {contact_alerts}: {p.texts()}")
        p.run(119, camera=False)
        check(p.texts() == wanted, "the camera got no time to come back")

    p = Print()
    p.rules.contact_alerts = True
    p.run(10 * MINUTE, status=False)
    p.run(10 * MINUTE, camera=False)
    check(p.texts() == ["There is no camera picture."], f"only the contact came back: {p.texts()}")

    p = Print()
    p.run(MINUTE)
    p.now += HOUR
    p.rules.tick(p.now)
    check(p.sent == [], "a sleep of the computer gave a message")
    n = len(p.checks)
    p.run(MINUTE)
    check(p.sent == [], "the time after a sleep gave a message")
    check(len(p.checks) > n, "no checks after a sleep")


# ---------- detector test ----------

WHITE, RED = tl.picture((250, 250, 250)), tl.picture((200, 0, 0))


def detect(jpg):
    """Red is spaghetti."""
    c = bambu_cam.QImage.fromData(jpg, "JPG").pixelColor(9, 9)
    return BAD if c.red() - c.green() > 100 else GOOD


def clip(red=(), n=100):
    return [(i, RED if i in red else WHITE) for i in range(n)]


def test_judge():
    for label, start, red, wanted in (
            ("spaghetti", 50, range(50, 100), "found, 1 pictures after the start"),
            ("spaghetti", 50, range(39, 100), "found, -10 pictures after the start"),
            ("spaghetti", 50, range(38, 100), "false alarm before the failure"),
            ("spaghetti", 50, (), "missed"),
            ("spaghetti", 50, (60, 70, 80), "missed"),
            ("good", None, (), "no alarm"),
            ("good", None, (99,), "no alarm"),
            ("good", None, (50, 51), "false alarm")):
        shown = clip(red)
        got = replay.judge(replay.Print(label, start, None, "u"), shown, replay.replay(shown, detect))
        check(got[0] == wanted and got[1] == wanted.startswith(("found", "no alarm")), f"{label} {red}: {got}")


def test_verdict():
    for found, missed, good, alarms, wanted in ((8, 2, 9, 1, "PASS"), (7, 3, 10, 0, "FAIL"), (10, 0, 8, 2, "FAIL"),
                                                (9, 0, 10, 0, "NO RESULT"), (10, 0, 9, 0, "NO RESULT")):
        prints = ([replay.Print("spaghetti", 50, None, "a/red")] * found
                  + [replay.Print("spaghetti", 50, None, "a/white")] * missed
                  + [replay.Print("good", None, None, "a/white")] * good
                  + [replay.Print("good", None, None, "a/red")] * alarms)
        lines = []
        passed = replay.test(prints, lambda p: clip(range(50, 60) if "red" in p.url else (), 60), detect, lines.append)
        check(lines[-1].startswith(wanted) and passed == (wanted == "PASS"), f"{found} {missed} {good} {alarms}: {lines[-2:]}")


def test_list():
    prints = replay.read_list(replay.LIST)
    check(all((p.label == "spaghetti") == (p.start is not None) and p.label in ("good", "spaghetti") for p in prints),
          "a wrong label in the list")
    check(len({p.url for p in prints}) == len(prints), "a print is twice in the list")


def test_pictures():
    """A video repeats each picture, and only its part before `end` counts."""
    video = tl.TMP / "clip.mkv"
    folder = tl.TMP / "frames in"
    folder.mkdir()
    for i in range(12):
        (folder / f"{i:03}.jpg").write_bytes(tl.picture((20 * (i // 3) + 40,) * 3))
    subprocess.run(["ffmpeg", "-v", "error", "-i", folder / "%03d.jpg", "-c:v", "mjpeg", "-q:v", "2", video], check=True)
    check([n for n, _ in replay.pictures(video, None, None)] == [0, 3, 6, 9], "repeated pictures")
    check([n for n, _ in replay.pictures(video, 6, None)] == [0, 3], "the end")
    check([n for n, _ in replay.pictures(video, None, 2)] == [0, 6], "the most pictures")


TESTS = [test_confirm, test_repeat, test_pause, test_dismiss, test_state, test_dark, test_stops,
         test_judge, test_verdict, test_list, test_pictures]


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
