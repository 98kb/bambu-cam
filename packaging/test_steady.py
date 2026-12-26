"""Test the steady bed timelapse: the bed tracker, the choice of frames, the saved video and the settings.

A drawn camera stands in for an A1: a fixed printer, a textured bed that moves, and a head.
The saved video needs ffmpeg. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_steady.py
"""
import faulthandler
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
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


def chosen(clip, numbers=None):
    """The camera frames that the windows chose, by frame number: all, or those of `numbers`."""
    return {n: (clip.steady_path(clip.folder / f"{n:08}.jpg") if own else clip.folder / f"{n:08}.jpg").read_bytes()
            for n, (outcome, _, own) in clip.outcomes.items() if outcome == "pick" and (numbers is None or n in numbers)}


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


def test_window_halves():
    """A frame at the end of one window is not in the half after the due time of the next one.
    When the first window chooses a frame of the shared half, the next one takes a later frame."""
    first, second = bambu_cam.Window(10, 10), bambu_cam.Window(20, 10)
    for window in (first, second):
        window.offer(0.0, 20, b"", (0, 0))
    check(first.after and second.before and second.after is None, "a frame is in two halves after")
    folder = FRAMES / str(time.time_ns())
    folder.mkdir(parents=True)
    clip = bambu_cam.Clip(folder, "longer", "Benchy", "2026-12-22", "pick")
    first, second = bambu_cam.Window(10, 10), bambu_cam.Window(20, 10)
    for n, window in enumerate((first, second)):
        window.number, window.jpg = n, b"plain"
        (folder / f"{n:08}.jpg").write_bytes(window.jpg)
    for distance, now in ((0.01, 12), (0.02, 15), (0.0, 18), (0.03, 19), (0.1, 25)):
        for window in (first, second):
            window.offer(distance, now, str(now).encode(), (distance, 0.0))
    clip._windows = [first, second]
    clip._close(first)
    clip._close(second)
    check(clip.outcomes[0][1] == (0.0, 0.0) and clip.outcomes[1] == ("pick", (0.03, 0.0), True),
          f"the windows chose {clip.outcomes}")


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
        kinds = outcomes(clip)
        check(kinds.count("pick") >= 0.75 * len(kinds), f"Same length outcomes {kinds}")
        kept = {int(f.stem) for f in clip.frames}
        steady = spread([p.truth[jpg] for jpg in chosen(clip, kept).values()])
        plain = spread([p.truth[f.read_bytes()] for f in clip.frames])
        check(steady < bambu_cam.FAR / 2 and steady < plain / 1.5, f"Same length: the bed spreads {steady:.3f}, plain {plain:.3f}")
    finally:
        bambu_cam.SAME_LENGTH = same


def test_other_model():
    p = Print(wander, model="X1")
    clip = p.run(60)
    check(clip.steady == "off" and not clip.outcomes, "an X1 video was steadied")


# ---------- the saved video ----------

def dot(x, y, colour=(255, 255, 255)):
    """A dark picture with a bright dot at (x, y), in parts of the width from the centre."""
    image = QImage(320, 180, QImage.Format_RGB32)
    image.fill(QColor(20, 20, 20))
    with QPainter(image) as p:
        p.fillRect(QRect(round(160 + x * 320) - 6, round(90 + y * 320) - 6, 12, 12), QColor(*colour))
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "JPG", 95)
    return bytes(data)


def clip_with(steady, windows, name="Benchy"):
    """A clip as the app leaves it: `windows` is a list of (outcome, shift). A plain frame has a red
    dot at the centre. A chosen frame has a white dot moved by its shift."""
    folder = FRAMES / str(time.time_ns())
    folder.mkdir(parents=True)
    (folder / "clip.json").write_text(json.dumps({"mode": "longer", "name": name, "date": "2026-12-22", "steady": steady}))
    lines = []
    for n, (outcome, shift) in enumerate(windows):
        (folder / f"{n:08}.jpg").write_bytes(dot(0, 0, (255, 0, 0)))
        if outcome == "pick":
            (folder / f"{n:08}-steady.jpg").write_bytes(dot(*shift))
        lines.append(json.dumps({"n": n, "o": outcome, "s": shift, "f": outcome == "pick"}))
    (folder / "steady.jsonl").write_text("\n".join(lines) + "\n")
    return bambu_cam.Clip.load(folder)


def frames_of(video):
    """For each frame of a video: where its brightest spot is, in parts of the width from the
    centre, and whether it is red."""
    info = subprocess.run([bambu_cam.ffmpeg_path(), "-i", str(video)], capture_output=True, text=True).stderr
    size = [int(v) for v in re.search(r"Video:.*?, (\d+)x(\d+)", info).groups()]
    raw = subprocess.run([bambu_cam.ffmpeg_path(), "-loglevel", "error", "-i", str(video), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    w, h = size
    out = []
    for i in range(0, len(raw), w * h * 3):
        frame = raw[i:i + w * h * 3]
        bright = [j // 3 for j in range(0, w * h * 3, 3) if sum(frame[j:j + 3]) > 200]
        x, y = sum(j % w for j in bright) / len(bright), sum(j // w for j in bright) / len(bright)
        j = 3 * bright[len(bright) // 2]
        out.append(((x + 0.5 - w / 2) / w, (y + 0.5 - h / 2) / w, frame[j] > 2 * frame[j + 1] + 40, (w, h)))
    return out


def save(clip):
    saver = bambu_cam.Saver(clip)
    saver.run()
    check(saver.error == "", f"the save failed: {saver.error}")
    video = max(VIDEOS.glob("*.mp4"), key=lambda v: v.stat().st_mtime_ns)
    return saver.unsteady, frames_of(video)


def test_move():
    rng = random.Random(5)
    shifts = [(rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)) for _ in range(60)]
    windows = [("pick", s) for s in shifts]
    for n in range(0, 60, 20):
        windows[n] = ("keep", None)  # Covers a few frames where the bed was not found: dropped
    cuts, real = [], bambu_cam.moved
    bambu_cam.moved = lambda jpg, shift, cut: cuts.append(cut) or real(jpg, shift, cut)
    try:
        unsteady, frames = save(clip_with("move", windows))
    finally:
        bambu_cam.moved = real
    check(unsteady == "" and len(frames) == 57, f"{len(frames)} frames, {unsteady!r}")
    check(len(cuts) == 57 and len(set(cuts)) == 1, f"the cut changes in a video: {set(cuts)}")
    check(all(size == (320, 180) for *_, size in frames), "the frame size changed")
    off = max(max(abs(x), abs(y)) for x, y, *_ in frames)
    check(off < 0.02, f"the dot moves {off:.3f} of the width in a moved video")


def test_pick_video():
    windows = [("pick", (0.03, 0.01))] * 40 + [("far", None)] * 10 + [("keep", None)] * 5
    unsteady, frames = save(clip_with("pick", windows))
    check(unsteady == "" and len(frames) == 45, f"{len(frames)} frames, {unsteady!r}")
    check(sum(red for _, _, red, _ in frames) == 5, "the frames without a bed are not the plain ones")
    x, y, *_ = frames[0]
    check(abs(x - 0.03) < 0.01 and abs(y - 0.01) < 0.01, f"a picked frame was moved to {x, y}")


def test_not_steady():
    for steady, windows, reason in (
            ("move", [("keep", None)] * 40 + [("pick", (0, 0))] * 20, "hard to see"),
            ("pick", [("far", None)] * 40 + [("pick", (0, 0))] * 20, "Too few"),
            ("move", [("far", None)] * 600 + [("pick", (0, 0))] * 300 + [("keep", None)] * 140, "")):
        unsteady, frames = save(clip_with(steady, windows))
        check(reason in unsteady and bool(reason) == bool(unsteady), f"{steady}: {unsteady!r}")
        if reason:
            check(len(frames) == len(windows) and all(red for _, _, red, _ in frames), "the plain video was not saved")


# ---------- the app ----------

def app_for(model):
    app = bambu_cam.App(QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
    app.messages = []
    app.notify = lambda title, text, jpg=None, alert=False, kind=None: app.messages.append((title, text))
    app.report = {"_session": 1, "_model": model, "subtask_name": "Benchy", "gcode_state": "IDLE"}
    app.on_report(app.report)
    return app


def close(app):
    app.shutdown()
    app.clock.stop()
    QAPP.aboutToQuit.disconnect(app.shutdown)


def steady_choice(app):
    """{label: (enabled, chosen)} of Steady bed in the settings, or None when it is not there."""
    app.open_settings("timelapse")
    page = app.widget.page.pane
    return None if page.steady_group.isHidden() else {
        o.text(): (o.isEnabled(), o.isChecked()) for o in page.steady.options.values()}


def test_settings():
    app = app_for("P1S")
    check(steady_choice(app) is None, "a P1S has Steady bed")
    close(app)
    app = app_for("A1")
    check(steady_choice(app) == {"Off": (True, False), "Pick frames": (True, True), "Move frames": (True, False)},
          f"Steady bed of an A1: {steady_choice(app)}")
    close(app)
    bambu_cam.ffmpeg_path, real = lambda: None, bambu_cam.ffmpeg_path
    try:
        app = app_for("A1 mini")
        check(not any(enabled for enabled, _ in steady_choice(app).values()), "Steady bed works without ffmpeg")
        close(app)
    finally:
        bambu_cam.ffmpeg_path = real


def test_next_print():
    """A change during a print applies from the next print."""
    app = app_for("A1")
    app.set_timelapse("longer")
    app.set_steady("off")
    app.on_report({**app.report, "gcode_state": "RUNNING"})
    app.set_steady("move")
    check(app.timelapse.clip.steady == "off", "the open video changed its steady mode")
    app.on_report({**app.report, "gcode_state": "FINISH"})
    app.on_report({**app.report, "gcode_state": "RUNNING", "subtask_name": "Boat"})
    check(app.timelapse.clip.steady == "move", "the next video is not steadied")
    app.set_timelapse("off")
    close(app)
    check(bambu_cam.QSettings("bambu-cam", "widget").value("steady") == "move", "the choice is not remembered")


def test_notification():
    app = app_for("A1")
    clip = clip_with("move", [("keep", None)] * 40, name="Benchy")
    clip.error = "No space left on device"
    saver = bambu_cam.Saver(clip)
    saver.run()
    app.on_saved(saver)
    check(app.messages == [("Timelapse not steady", "Benchy: The bed was hard to see in most pictures. "
                            "The video is also incomplete: No space left on device.")], f"{app.messages}")
    close(app)


def test_decode_threads():
    """The camera, the bed tracker and the video work on pictures at the same time, and none blocks the others."""
    jpg, end = bambu_cam.to_jpeg(QImage(W, H, QImage.Format_RGB888), 80), time.monotonic() + 3
    jobs = (lambda: bambu_cam.decode(jpg), lambda: bambu_cam.small_gray(jpg), lambda: bambu_cam.moved(jpg, (0, 0), 0.02))

    def repeat(job):
        while time.monotonic() < end:
            job()

    faulthandler.dump_traceback_later(30, exit=True)  # a deadlock also stops this thread
    threads = [threading.Thread(target=repeat, args=(job,)) for job in jobs]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    faulthandler.cancel_dump_traceback_later()


TESTS = [test_decode_threads, test_tracker, test_anchor, test_pick, test_window_halves, test_hidden_bed, test_working_area, test_thinning_and_load,
         test_other_model, test_move, test_pick_video, test_not_steady,
         test_settings, test_next_print, test_notification]
QAPP = bambu_cam.QApplication([])


def main():
    try:
        for test in TESTS:
            if sys.argv[1:] and test.__name__ not in sys.argv[1:]:  # run some: test_move test_pick
                continue
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
