"""Test a detector on recorded prints, with the watcher rules of the app.

Each labeled recording of record.py runs through `Watch` at the default interval. The output is a
Markdown table and the result against the Success Criteria of the print watcher plan. The exit
code is 0 only for a pass.

The model is model-weights.onnx from the release of Obico (its URL is in ml_api/model of obico-server):
  uv run --no-project --with PySide6-Essentials==6.12.1 --with onnxruntime==1.32.0 --with numpy==2.5.5 \\
      packaging/detector/replay.py --model model-weights.onnx [FOLDER]
"""
import argparse
import bisect
import collections
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record import FOLDER, bambu_cam, clock, seconds  # noqa: E402

INTERVAL = 30  # seconds: the default of a downloaded detector
IN_TIME = 2 * 60  # seconds after the spaghetti is clearly visible in which the alert must come
MAX_GAP = 60  # seconds without a picture that make a recording unsuitable
PRINTS = 10  # least number of failed and of good prints
OBICO_SHA256 = "0a6ebd8e30dbf6a450c50f9c0a5406f04ba7eb1c99fd5996e888c78bb383b9aa"
LIMIT = 0.3  # score from which a picture is suspect; from the pre-check in the plan, before the first test

Result = collections.namedtuple("Result", "text passed")


class Obico:
    """Obico's spaghetti detector: the best score of its boxes against a limit."""

    def __init__(self, path, limit):
        import numpy
        import onnxruntime
        if hashlib.sha256(path.read_bytes()).hexdigest() != OBICO_SHA256:
            raise SystemExit(f"{path} is not the tested Obico model.")
        self.np, self.limit = numpy, limit
        self.session = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        self.input = self.session.get_inputs()[0]

    def __call__(self, jpg):
        h, w = self.input.shape[2:]
        image = bambu_cam.QImage.fromData(jpg, "JPG")
        if image.isNull():
            raise ValueError("a broken picture")
        # smooth, unlike Obico: thin strands stay visible, and spaghetti scores higher
        image = image.scaled(w, h, bambu_cam.Qt.IgnoreAspectRatio, bambu_cam.Qt.SmoothTransformation)
        image = image.convertToFormat(bambu_cam.QImage.Format_RGB888)
        rows = self.np.frombuffer(image.constBits(), self.np.uint8).reshape(h, image.bytesPerLine())
        pixels = rows[:, :w * 3].reshape(h, w, 3).transpose(2, 0, 1)[None].astype(self.np.float32) / 255
        scores = self.session.run(None, {self.input.name: pixels})[1]
        return "spaghetti" if scores.max() >= self.limit else bambu_cam.GOOD


class Recording:
    def __init__(self, folder):
        self.name = folder.name
        self.info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
        self.label = self.info.get("label")
        self.visible = seconds(self.info["visible"]) if "visible" in self.info else None
        self.pictures = sorted((seconds(p.stem), p) for p in folder.glob("*.jpg"))
        lines = (folder / "reports.jsonl").read_text(encoding="utf-8").splitlines()
        self.reports = [json.loads(line) for line in lines]
        self.end = max([t for t, _ in self.pictures] + [r["t"] for r in self.reports])

    def unsuitable(self):
        """Why the test cannot use this recording, or None."""
        times = [0, *(t for t, _ in self.pictures), self.end]
        gap = max(b - a for a, b in zip(times, times[1:]))
        if gap > MAX_GAP:
            return f"{round(gap)} s without a picture"
        if self.label == "good" and not (self.info["from_start"] and self.info["ended"]):
            return "does not cover the whole print"
        if self.label == "spaghetti" and self.visible < INTERVAL:
            return "starts too late before the spaghetti"
        if self.label == "spaghetti" and self.printed_until() - self.visible < IN_TIME:
            return "the print stops less than 2 minutes after the spaghetti"
        return None

    def printed_until(self):
        """The end of the last Printing state."""
        end = 0
        for report, after in zip(self.reports, [*(r["t"] for r in self.reports[1:]), self.end]):
            if report.get("gcode_state") == "RUNNING":
                end = after
        return end


def replay(recording, detect):
    """(the time of each failure alert, the number of checks, the other messages)"""
    alerts, others, checks, now = [], [], 0, 0
    failures = tuple(bambu_cam.FAILURES.values())

    def send(_, text, __):
        if text.startswith(failures):
            alerts.append(now)
        else:
            others.append(f"{clock(now)} {text}")

    watch = bambu_cam.Watch(send, INTERVAL)
    times = [t for t, _ in recording.pictures]
    reports, shown = collections.deque(recording.reports), -1
    for now in range(int(recording.end) + 1):
        while reports and reports[0]["t"] <= now:
            watch.report(reports.popleft(), now)
        watch.contact(now)  # reports.jsonl holds only changes
        latest = bisect.bisect_right(times, now) - 1
        if latest > shown:
            shown = latest
            watch.frame(recording.pictures[latest][1].read_bytes(), now)
        jpg = watch.due()
        if jpg is None:
            continue
        checks += 1
        try:
            watch.result(jpg, bambu_cam.DARK if bambu_cam.is_dark(jpg) else detect(jpg), now)
        except ValueError as e:
            watch.no_answer(jpg, str(e), now)
    return alerts, checks, others


def judge(recording, alerts):
    """An alert up to IN_TIME before the labeled time also finds the failure: the label can be late."""
    if recording.label == "good":
        return Result("false alarm" if alerts else "no alarm", not alerts)
    if not alerts:
        return Result("missed", False)
    delay = alerts[0] - recording.visible
    if delay < -IN_TIME:
        return Result("false alarm before the failure", False)
    return Result(f"found after {delay} s" if delay <= IN_TIME else f"too late, after {delay} s", delay <= IN_TIME)


def test(folder, detect, say=print):
    """Print the report. True for a pass."""
    count = collections.Counter()
    say("| Recording | Printer | Label | Visible | Checks | Alerts | Result |")
    say("|---|---|---|---|---|---|---|")
    notes = []
    for path in sorted(p.parent for p in folder.glob("*/info.json")):
        try:
            r = Recording(path)
            why = "no label" if r.label is None else r.unsuitable()
        except (OSError, ValueError, KeyError) as e:
            notes.append(f"- {path.name}: not used, unreadable ({type(e).__name__}: {e})")
            continue
        if why:
            notes.append(f"- {r.name}: not used, {why}")
            continue
        alerts, checks, others = replay(r, detect)
        result = judge(r, alerts)
        count[r.label] += 1
        count[r.label, result.passed] += 1
        label = r.label + (", on purpose" if r.info.get("staged") else "")
        visible = clock(r.visible) if r.visible is not None else ""
        say(f"| {r.name} | {r.info.get('printer') or 'unknown'} | {label} | {visible} | {checks} "
            f"| {', '.join(map(clock, alerts))} | {result.text} |")
        notes += [f"- {r.name}: {text}" for text in others]
    failed, good = count["spaghetti"], count["good"]
    found, false = count["spaghetti", True], count["good", False]
    say("")
    for note in notes:
        say(note)
    say(f"\nFailed prints found in time: {found} of {failed}. Good prints with a false alarm: {false} of {good}.")
    if failed < PRINTS or good < PRINTS:
        say(f"NO RESULT: the test needs at least {PRINTS} failed and {PRINTS} good prints.")
        return False
    passed = found >= 0.8 * failed and false <= 0.1 * good
    say("PASS" if passed else "FAIL")
    return passed


def main():
    p = argparse.ArgumentParser(description="Test the Obico detector on recorded prints.")
    p.add_argument("folder", nargs="?", type=Path, default=FOLDER, help=f"the recordings ({FOLDER})")
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--limit", type=float, default=LIMIT, help=f"score of a suspect picture ({LIMIT})")
    a = p.parse_args()
    detect = Obico(a.model, a.limit)
    print(f"Obico {OBICO_SHA256[:12]}, score limit {a.limit}, a check each {INTERVAL} s\n")
    return 0 if test(a.folder, detect) else 1


if __name__ == "__main__":
    sys.exit(main())
