"""Test the steady bed timelapse: the bed tracker, the choice of frames, the saved video and the menu.

A drawn camera stands in for an A1: a fixed printer, a textured bed that moves, and a head.
The saved video needs ffmpeg. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_steady.py
"""
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp())
os.environ.update(HOME=str(TMP), APPDATA=str(TMP), XDG_CONFIG_HOME=str(TMP / "config"),
                  XDG_DATA_HOME=str(TMP / "data"), QT_QPA_PLATFORM="offscreen",
                  DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bambu_cam  # noqa: E402
from bambu_cam import QBuffer, QByteArray, QColor, QImage, QIODevice, QPainter, QRect  # noqa: E402

VIDEOS, FRAMES = TMP / "videos", TMP / "frames"
bambu_cam.videos_folder = lambda: VIDEOS
bambu_cam.frames_folder = lambda: FRAMES
SETTINGS = bambu_cam.QSettings
bambu_cam.QSettings = lambda *_: SETTINGS(str(TMP / "settings.ini"), SETTINGS.IniFormat)
W, H = 640, 360
TRAVEL = (40, 90)  # pixels that the bed moves across and down from the front to the back


def check(ok, what):
    if not ok:
        raise SystemExit(f"FAIL: {what}")


def textured(w, h, seed, base):
    image = QImage(w, h, QImage.Format_RGB32)
    image.fill(QColor(*base))
    rng = random.Random(seed)
    with QPainter(image) as p:
        for _ in range(w * h // 300):
            g = rng.randrange(256)
            p.fillRect(rng.randrange(w), rng.randrange(h), rng.randrange(4, 24), rng.randrange(4, 24),
                       QColor(g, g, rng.randrange(256)))
    return image


class Camera:
    """An A1 seen from the front: `place` is the bed position from 0 (front) to 1 (back)."""
    PRINTER, BED, HEAD = textured(W, H, 1, (70, 70, 80)), textured(320, 160, 2, (40, 40, 40)), textured(40, 50, 3, (20, 20, 20))

    def __init__(self):
        self.light = True
        self.count = 0

    @staticmethod
    def shift(place):
        """Where the bed is, in parts of the frame width, as the tracker gives it."""
        return place * TRAVEL[0] / W, place * TRAVEL[1] / W

    def picture(self, place, head=0.5):
        image = QImage(self.PRINTER)
        with QPainter(image) as p:
            p.fillRect(QRect(150, 40, 340, 320), QColor(30, 30, 35))  # the dark inside of the printer
            p.drawImage(160 + round(place * TRAVEL[0]), 50 + round(place * TRAVEL[1]), self.BED)
            p.drawImage(160 + round(head * 300), 45, self.HEAD)
            if not self.light:
                p.fillRect(image.rect(), QColor(0, 0, 0))
            self.count += 1  # each picture differs, as a real camera's do
            for bit in range(20):
                p.fillRect(bit, H - 1, 1, 1, QColor(*(3 * [255 if self.count >> bit & 1 else 0])))
        data = QByteArray()
        buffer = QBuffer(data)
        buffer.open(QIODevice.WriteOnly)
        image.save(buffer, "JPG", 85)
        return bytes(data)


def wander(t, centre=0.5, spread=0.25):
    """The bed of a print: back and forth over the object, a new place each second."""
    return centre + spread * math.sin(t * 1.7) * math.cos(t * 0.31)


# ---------- the bed tracker ----------

def test_tracker():
    camera, tracker = Camera(), bambu_cam.BedTracker()
    seen = {}
    for t in range(200):
        place = wander(t)
        start = time.perf_counter()
        position = tracker.measure(camera.picture(place, head=(t * 0.37) % 1), t)
        took = time.perf_counter() - start
        if position is not None:
            seen[t] = (place, position, took)
    check(len(seen) > 150, f"the bed was found in {len(seen)} of 200 pictures")
    first = min(seen)
    zero = [p - s for p, s in zip(seen[first][1], Camera.shift(seen[first][0]))]
    errors = [max(abs(p - s - z) for p, s, z in zip(position, Camera.shift(place), zero))
              for place, position, _ in seen.values()]
    check(max(errors) < 0.015, f"the tracker is off by {max(errors):.3f} of the frame width")
    slow = sorted(took for *_, took in seen.values())[len(seen) // 2]  # the median: a busy computer slows some
    check(slow < 0.04, f"one measurement takes {slow * 1000:.0f} ms")

    camera.light = False
    check(all(tracker.measure(camera.picture(wander(t)), 200 + t) is None for t in range(10)),
          "the bed was found in a dark chamber")
    camera.light, still = True, bambu_cam.BedTracker()
    check(all(still.measure(camera.picture(0.4), t) is None for t in range(40)),
          "a bed that does not move was found")


def test_anchor():
    """Four hours of new anchors do not move the coordinates."""
    camera, tracker = Camera(), bambu_cam.BedTracker()
    still = []
    for i in range(4 * 3600 // 20):
        place = 0.5 if i % 2 == 0 else wander(i)
        position = tracker.measure(camera.picture(place, head=(i * 0.37) % 1), i * 20)
        if position is not None and place == 0.5:
            still.append(position)
    drift = max(abs(a - b) for p in still for a, b in zip(p, still[0]))
    check(len(still) > 300 and drift < 0.015, f"{len(still)} pictures, the coordinates moved by {drift:.3f}")


# ---------- the choice of frames ----------

class Print:
    """An A1 print in front of the capture rules, one camera picture each second. `place` gives
    the bed position at a second of printing, None for a dark chamber."""

    def __init__(self, place, steady="pick", mode="longer", model="A1"):
        self.place, self.camera, self.now = place, Camera(), 1000.0
        self.truth = {}  # JPEG -> bed position
        self.clips = []
        self.rules = bambu_cam.Timelapse(self.new_clip, lambda clip, error: self.clips.append(clip))
        self.rules.set_mode(mode)
        self.rules.steady = steady
        self.report = {"_session": 1, "_model": model, "subtask_name": "Benchy", "gcode_state": "RUNNING"}
        self.rules.report(dict(self.report), self.now)

    def new_clip(self, mode, name):
        return bambu_cam.Clip(TMP / "rules" / str(time.time_ns()), mode, name, "2026-12-22")

    def run(self, seconds):
        clip = self.rules.clip
        for _ in range(seconds):
            self.now += 1
            self.rules.tick(self.now)
            place = self.place(round(clip.printed))
            self.camera.light = place is not None
            jpg = self.camera.picture(place or 0.0, head=(self.now * 0.37) % 1)
            self.truth[jpg] = place
            self.rules.frame(jpg, self.now)
        return clip

    def finish(self):
        self.rules.report({**self.report, "gcode_state": "FINISH"}, self.now)
        return self.clips[-1]


def outcomes(clip):
    return [clip.outcomes.get(int(p.stem), ("none",))[0] for p in clip.frames]


def chosen(clip):
    """The camera frames that the windows chose, by frame number."""
    return {n: (clip.steady_path(clip.folder / f"{n:08}.jpg") if own else clip.folder / f"{n:08}.jpg").read_bytes()
            for n, (outcome, _, own) in clip.outcomes.items() if outcome == "pick"}


def spread(places):
    shifts = [Camera.shift(p) for p in places]
    mid = [sorted(s[i] for s in shifts)[len(shifts) // 2] for i in (0, 1)]
    return sorted(math.dist(s, mid) for s in shifts)[len(shifts) * 9 // 10]


def test_pick():
    p = Print(wander)
    p.run(600)
    clip = p.finish()
    kinds = outcomes(clip)
    check(kinds.count("pick") >= 0.85 * len(kinds), f"outcomes {kinds}")
    picks = chosen(clip)
    check(len(set(picks.values())) == len(picks), "a camera frame was chosen twice")
    check(all(jpg in p.truth for jpg in picks.values()), "a chosen frame is not a camera frame")
    steady = spread([p.truth[jpg] for jpg in picks.values()])
    plain = spread([p.truth[f.read_bytes()] for f in clip.frames])
    check(steady < bambu_cam.FAR / 2 and steady < plain / 3, f"the bed spreads {steady:.3f}, plain {plain:.3f}")


def test_hidden_bed():
    """The bed is not seen for a full window: the plain frame stays, and a far move is dropped."""
    def place(t):
        if 300 <= t < 340:
            return None
        if 400 <= t < 500:  # a filament change at the back
            return 1.3
        return wander(t)
    p = Print(place)
    p.run(600)
    clip = p.finish()
    by_time = dict(zip(range(0, 600, 10), outcomes(clip)))
    check(by_time[320] == "keep", f"a dark window gave {by_time[320]}")
    check(all(by_time[t] == "far" for t in range(420, 490, 10)), f"the move away gave {[by_time[t] for t in range(400, 500, 10)]}")
    check(by_time[550] == "pick", f"after the move away: {by_time[550]}")


def test_working_area():
    """Covers a print in "by object" order: one jump to the second object."""
    p = Print(lambda t: wander(t, 0.4, 0.1) if t < 300 else wander(t, 1.3, 0.1))
    p.run(300)
    first = p.rules.clip.reference
    p.run(600)
    clip = p.finish()
    check(math.dist(first, clip.reference) > bambu_cam.FAR, "the reference did not move to the second object")
    kinds = outcomes(clip)
    check(kinds[-30:].count("pick") >= 27, f"at the second object: {kinds[-30:]}")
    check(kinds[:30].count("pick") >= 26, f"at the first object: {kinds[:30]}")


def test_thinning_and_load():
    bambu_cam.SAME_LENGTH, same = 20, bambu_cam.SAME_LENGTH
    try:
        p = Print(wander, mode="same")
        p.run(200)
        clip = p.rules.clip
        loaded = bambu_cam.Clip.load(clip.folder)
        check(loaded.frames == clip.frames and loaded.outcomes == clip.outcomes and loaded.steady == "pick",
              "a loaded clip differs")
        for path in clip.folder.glob("*-steady.jpg"):
            check(path.with_name(path.name.replace("-steady", "")).exists(), f"{path.name} remains after thinning")
        check(len(clip.frames) <= 40, f"{len(clip.frames)} frames after thinning")
    finally:
        bambu_cam.SAME_LENGTH = same


def test_other_model():
    p = Print(wander, model="X1")
    clip = p.run(60)
    check(clip.steady == "off" and not clip.outcomes, "an X1 video was steadied")


TESTS = [test_tracker, test_anchor, test_pick, test_hidden_bed, test_working_area, test_thinning_and_load,
         test_other_model]
QAPP = bambu_cam.QApplication([])


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
