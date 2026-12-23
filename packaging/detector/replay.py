"""Test a detector on timelapses from Bambu cameras, with the watcher rules of the app.

prints.csv lists the prints with their labels. `start` is the first video frame with clearly visible
spaghetti, and `end` is the first frame after the failure when the video goes on. A timelapse has no
times, so each new picture counts as one check, and the test does not measure how fast an alert comes.

The videos are not in the repository. They download into FOLDER; YouTube needs yt-dlp. The model is
model-weights.onnx from the release of Obico (its URL is in ml_api/model of obico-server):
  uv run --no-project --with PySide6-Essentials==6.12.1 --with onnxruntime==1.32.0 --with numpy==2.5.5 \\
      --with yt-dlp packaging/detector/replay.py --model model-weights.onnx FOLDER

The output is a Markdown table and the result against the Success Criteria of the print watcher plan.
The exit code is 0 only for a pass.
"""
import argparse
import collections
import csv
import hashlib
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bambu_cam  # noqa: E402

LIST = Path(__file__).with_name("prints.csv")
INTERVAL = 30  # seconds between two checks: the default of a downloaded detector
PICTURES = 300  # most pictures from one good print, evenly spaced
EARLY = 10  # pictures: an alert this long before the labeled start still finds the failure
SAME = 1  # mean difference, in gray levels, up to which a video repeats a picture
PRINTS = 10  # least number of failed and of good prints
OBICO_SHA256 = "0a6ebd8e30dbf6a450c50f9c0a5406f04ba7eb1c99fd5996e888c78bb383b9aa"
LIMIT = 0.3  # score from which a picture is suspect; from the pre-check in the plan, on other prints

Print = collections.namedtuple("Print", "label start end url")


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
        # smooth, unlike Obico: thin strands stay visible, and spaghetti scores higher
        image = image.scaled(w, h, bambu_cam.Qt.IgnoreAspectRatio, bambu_cam.Qt.SmoothTransformation)
        image = image.convertToFormat(bambu_cam.QImage.Format_RGB888)
        rows = self.np.frombuffer(image.constBits(), self.np.uint8).reshape(h, image.bytesPerLine())
        pixels = rows[:, :w * 3].reshape(h, w, 3).transpose(2, 0, 1)[None].astype(self.np.float32) / 255
        scores = self.session.run(None, {self.input.name: pixels})[1]
        return "spaghetti" if scores.max() >= self.limit else bambu_cam.GOOD


def read_list(path):
    number = lambda text: int(text) if text else None
    with open(path, encoding="utf-8", newline="") as f:
        return [Print(r["label"], number(r["start"]), number(r["end"]), r["url"]) for r in csv.DictReader(f)]


def video_file(folder, url):
    """The video of a print, downloaded when it is not there."""
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    name = query["v"][0] if "v" in query else url.rsplit("/", 1)[1]
    found = sorted(folder.glob(f"{name}.*") if "v" in query else folder.glob(name))
    if found:
        return found[0]
    if "v" in query:
        subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "-f", "bv*[height<=720]/b", "-o",
                        str(folder / "%(id)s.%(ext)s"), url], check=True)
        return next(folder.glob(f"{name}.*"))
    part = folder / f"{name}.part"
    with bambu_cam.http_get(url) as answer:
        part.write_bytes(answer.read())
    return part.rename(folder / name)


def different(a, b):
    """Whether two small gray pictures show another moment, and not a repeated video frame."""
    total = sum(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q))
    return total > SAME * len(a) * len(a[0])


def pictures(video, end, most):
    """[(frame number, JPEG)] of the different pictures before the frame `end`, at most `most`."""
    with tempfile.TemporaryDirectory() as folder:
        limit = ["-frames:v", str(end)] if end else []
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(video), "-fps_mode", "passthrough", *limit,
                        "-q:v", "2", "-start_number", "0", str(Path(folder) / "%06d.jpg")], check=True)
        frames = sorted(Path(folder).iterdir())
        if most and len(frames) > most:
            frames = [frames[i * len(frames) // most] for i in range(most)]
        out, last = [], None
        for path in frames:
            jpg = path.read_bytes()
            gray = bambu_cam.small_gray(jpg)
            if last is None or different(gray, last):
                out.append((int(path.stem), jpg))
                last = gray
        return out


def replay(shown, detect):
    """The frame numbers of the failure alerts. Each picture is one check."""
    alerts, now, frame = [], 0, 0
    failures = tuple(bambu_cam.FAILURES.values())
    watch = bambu_cam.Watch(lambda _, text, __: text.startswith(failures) and alerts.append(frame), INTERVAL)
    watch.report({"gcode_state": "RUNNING"}, now)
    for frame, jpg in shown:
        for _ in range(INTERVAL):  # a step of the clock is short, or it counts as sleep
            now += 1
            watch.contact(now)
        watch.frame(jpg, now)
        picture = watch.due()
        watch.result(picture, bambu_cam.DARK if bambu_cam.is_dark(jpg) else detect(jpg), now)
    return alerts


def judge(p, shown, alerts):
    """(text, passed)"""
    if p.label == "good":
        return ("false alarm", False) if alerts else ("no alarm", True)
    if not alerts:
        return "missed", False
    numbers = [n for n, _ in shown]
    start = next((i for i, n in enumerate(numbers) if n >= p.start), len(numbers))
    after = numbers.index(alerts[0]) - start
    if after < -EARLY:
        return "false alarm before the failure", False
    return f"found, {after} pictures after the start", True


def test(prints, load, detect, say=print):
    """Print the report. True for a pass."""
    count = collections.Counter()
    say("| Print | Label | Start | Pictures | First alert | Result |")
    say("|---|---|---|---|---|---|")
    for p in prints:
        shown = load(p)
        alerts = replay(shown, detect)
        text, passed = judge(p, shown, alerts)
        count[p.label] += 1
        count[p.label, passed] += 1
        name = urllib.parse.unquote(p.url.rsplit("/", 1)[1]).removeprefix("watch?v=")
        say(f"| [{name}]({p.url}) | {p.label} | {'' if p.start is None else p.start} | {len(shown)} "
            f"| {alerts[0] if alerts else ''} | {text} |")
    failed, good = count["spaghetti"], count["good"]
    found, false = count["spaghetti", True], count["good", False]
    say(f"\nFailed prints found: {found} of {failed}. Good prints with a false alarm: {false} of {good}.\n")
    if failed < PRINTS or good < PRINTS:
        say(f"NO RESULT: the test needs at least {PRINTS} failed and {PRINTS} good prints.")
        return False
    passed = found >= 0.8 * failed and false <= 0.1 * good
    say("PASS" if passed else "FAIL")
    return passed


def main():
    p = argparse.ArgumentParser(description="Test the Obico detector on timelapses from Bambu cameras.")
    p.add_argument("folder", type=Path, help="where the videos are, or go")
    p.add_argument("--model", type=Path, required=True)
    p.add_argument("--limit", type=float, default=LIMIT, help=f"score of a suspect picture ({LIMIT})")
    a = p.parse_args()
    a.folder.mkdir(parents=True, exist_ok=True)
    detect = Obico(a.model, a.limit)
    print(f"Obico {OBICO_SHA256[:12]}, score limit {a.limit}\n")

    def load(item):
        return pictures(video_file(a.folder, item.url), item.end, PICTURES if item.label == "good" else None)

    return 0 if test(read_list(LIST), load, detect, lambda text: print(text, flush=True)) else 1


if __name__ == "__main__":
    sys.exit(main())
