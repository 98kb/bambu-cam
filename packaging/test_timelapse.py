"""Test the automatic timelapse: the capture rules, the saved video, and the app with a simulated printer.

The rules run with invented times. The rest needs ffmpeg and openssl. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_timelapse.py
"""
import errno
import json
import os
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TMP = Path(tempfile.mkdtemp())
os.environ.update(HOME=str(TMP), APPDATA=str(TMP), XDG_CONFIG_HOME=str(TMP / "config"),
                  XDG_DATA_HOME=str(TMP / "data"), QT_QPA_PLATFORM="offscreen",
                  DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent")  # a computer without a session bus
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bambu_cam  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QAccessible  # noqa: E402
from PySide6.QtWidgets import QAbstractButton, QComboBox, QLineEdit  # noqa: E402

HOUR = 3600
VIDEOS, FRAMES = TMP / "videos", TMP / "frames"
bambu_cam.videos_folder = lambda: VIDEOS
bambu_cam.frames_folder = lambda: FRAMES
SETTINGS = bambu_cam.QSettings  # on Windows, the app keeps its settings in the registry
bambu_cam.QSettings = lambda *_: SETTINGS(str(TMP / "settings.ini"), SETTINGS.IniFormat)


def check(ok, what):
    if not ok:
        raise SystemExit(f"FAIL: {what}")


# ---------- capture rules ----------

class Print:
    """A printer and a camera in front of the capture rules, with an invented clock."""

    def __init__(self, mode):
        self.now = 1000.0
        self.clips, self.errors, self.made = [], [], 0
        self.report = {"_session": 1, "subtask_name": "Benchy", "mc_percent": 0}
        self.rules = bambu_cam.Timelapse(self.new_clip, self.done)
        self.rules.set_mode(mode)

    def new_clip(self, mode, name):
        self.made += 1
        return bambu_cam.Clip(TMP / "rules" / f"{id(self)}-{self.made}", mode, name, "2026-12-21")

    def done(self, clip, error):
        if error:
            self.errors.append(error)
        else:
            self.clips.append([p.read_bytes().decode() for p in clip.picked()])
            clip.delete()

    def say(self, state=None, **fields):
        self.report.update(fields, **({"gcode_state": state} if state else {}))
        self.rules.report(dict(self.report), self.now)

    def run(self, seconds, camera=True, status=True, text=""):
        """Let time pass. Each picture holds its time, so a test can see which ones are kept."""
        for _ in range(int(seconds)):
            self.now += 1
            self.rules.tick(self.now)
            if status:
                self.say()
            if camera:
                self.rules.frame(f"{text}{self.now}".encode(), self.now)


def test_pause():
    p = Print("longer")
    p.say("PREPARE")
    p.run(600, text="prepare")
    p.say("PAUSE")
    p.run(100, text="pause")
    check(p.rules.clip is None, "capture started before the state Printing")
    for _ in range(3):
        p.say("RUNNING")
        p.run(400)
        p.say("PAUSE")
        p.run(2 * HOUR, text="pause")
    p.say("RUNNING")
    p.run(400)
    p.say("FINISH")
    check(len(p.clips) == 1, f"3 pauses gave {len(p.clips)} videos")
    check(not any("p" in f for f in p.clips[0]), "a pause or the preparation is in the video")
    check(158 <= len(p.clips[0]) <= 162, f"1600 s of printing gave {len(p.clips[0])} frames")

    p = Print("longer")
    p.say("RUNNING")
    p.run(400)
    p.say("PAUSE")
    p.run(60, text="pause")
    p.say("FAILED")
    check(len(p.clips) == 1 and "p" not in "".join(p.clips[0]), "a cancel during a pause")


def test_length():
    for hours in (1, 20):
        p = Print("same")
        p.say("RUNNING")
        start, most = p.now, 0
        for _ in range(hours * 4):
            p.run(HOUR / 4)
            most = max(most, len(list(p.rules.clip.folder.glob("*.jpg"))))
        p.say("FINISH")
        times = [float(t) for t in p.clips[0]]
        gaps = [b - a for a, b in zip(times, times[1:])]
        check(len(times) == 900, f"same length, {hours} h: {len(times)} frames")
        check(times[0] - start < 60 and p.now - times[-1] < hours * 60, "the video misses an end")
        check(max(gaps) <= 2.1 * hours * HOUR / 900, f"same length, {hours} h: gap {max(gaps)} s")
        check(most <= 1800, f"{most} frames on the disk")
    p = Print("longer")
    p.say("RUNNING")
    p.run(HOUR)
    p.say("FAILED")
    check(359 <= len(p.clips[0]) <= 361, f"longer, 1 h: {len(p.clips[0])} frames")


def test_too_short():
    p = Print("longer")
    p.say("RUNNING")
    p.run(40)
    p.say("FAILED")
    check((p.clips, p.errors) == ([], []), "40 s of printing must give nothing")
    p = Print("same")
    p.say("RUNNING")
    p.run(10 * HOUR, camera=False)
    p.say("FINISH")
    check(p.clips == [] and len(p.errors) == 1, "10 h without a picture must give one message")
    check(not any((TMP / "rules").glob("*")), "frames of a dropped video remain")


def test_connection():
    def again(old, new, partial=False):
        """Videos after a lost connection: `old` is the report before it, `new` the one after it."""
        p = Print("longer")
        p.say("RUNNING", **old)
        p.run(400)
        p.run(600, status=False)
        p.report = {"_session": 2}
        if partial:
            p.say("RUNNING")
            p.run(3)
        p.say("RUNNING", **{**old, **new})
        p.run(400)
        p.say("FINISH")
        return len(p.clips)

    base = {"subtask_name": "Benchy", "task_id": "7", "subtask_id": "0", "mc_percent": 40,
            "gcode_start_time": "1700000000"}
    check(again(base, {}) == 1, "the same print gave two videos")
    check(again(base, {"mc_percent": 55, "task_id": "0"}) == 1, "a later percentage split the video")
    for new in ({"task_id": "8"}, {"gcode_start_time": "1700009000"}, {"mc_percent": 3},
                {"subtask_name": "Boat"}, {"subtask_id": "9"}):
        expected = 1 if "subtask_id" in new else 2  # the old subtask_id is not known
        check(again(base, new) == expected, f"after a lost connection, {new}")
        check(again(base, new, partial=True) == expected, f"after a partial report, {new}")

    p = Print("longer")
    p.say("RUNNING", **base)
    p.run(400)
    p.say("PAUSE", gcode_start_time="1700005000")
    p.say("RUNNING", gcode_start_time="1700006000", mc_percent=1)
    p.run(400)
    p.say("FINISH")
    check(len(p.clips) == 1, "a new start time in one connection split the video")

    p = Print("longer")
    p.say("RUNNING")
    p.run(400)
    p.run(600, status=False)
    p.say("IDLE", _session=2)
    check(len(p.clips) == 1 and p.rules.clip is None, "a print that ended while offline")


def test_lost_printer():
    p = Print("longer")
    p.say("RUNNING")
    p.run(400)
    p.now += 8 * HOUR  # the computer sleeps
    p.run(1700, status=False, camera=False)
    check(p.rules.clip is not None, "completed too early: time asleep counts")
    p.run(120, status=False, camera=False)
    check(len(p.clips) == 1 and not p.rules.printing, "30 minutes without the printer")
    p.say("RUNNING")
    check(p.rules.clip is not None, "the printer returned, but no new video started")


def test_modes():
    p = Print("off")
    p.say("RUNNING")
    p.run(400)
    check(p.made == 0, "off captures")
    p.rules.set_mode("longer")
    p.run(400)
    p.rules.set_mode("same")
    p.run(400)
    check(p.rules.clip.mode == "longer", "a change of the mode changed the running video")
    p.say("FINISH")
    p.say("RUNNING")
    check(p.rules.clip.mode == "same", "the next print must use the new mode")
    p.run(400)
    p.rules.set_mode("off")
    check(len(p.clips) == 2 and p.rules.clip is None, "off must complete the video")


# ---------- the saved video ----------

def picture(colour):
    image = bambu_cam.QImage(321, 181, bambu_cam.QImage.Format_RGB888)  # H.264 needs even sizes
    image.fill(bambu_cam.QColor(*colour))
    path = TMP / f"picture-{threading.get_ident()}.jpg"
    image.save(str(path), "JPG", 95)
    return path.read_bytes()


def colours(video):
    """The average colour of each frame of a video."""
    raw = subprocess.run([bambu_cam.ffmpeg_path(), "-loglevel", "error", "-i", str(video), "-vf", "scale=1:1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
    return [tuple(raw[i:i + 3]) for i in range(0, len(raw), 3)]


def close_to(colour, wanted):
    return all(abs(a - b) < 12 for a, b in zip(colour, wanted))


def saved(name, colour=(200, 60, 40), frames=60):
    """Save a clip as the app does. Returns the reason of a failure."""
    clip = bambu_cam.Clip(FRAMES / str(time.time_ns()), "longer", name, "2026-12-21")
    for _ in range(frames):
        clip.offer(picture(colour))
        clip.printed += 10
    saver = bambu_cam.Saver(clip)
    saver.run()
    check(not clip.folder.exists(), "the frames remain after the save")
    return saver.error


def test_video():
    check(saved("Benchy") == "", "the save failed")
    video = VIDEOS / "Benchy 2026-12-21.mp4"
    first, seen = video.read_bytes(), colours(video)
    check(len(seen) == 60 and all(close_to(c, (200, 60, 40)) for c in seen), f"the video shows {seen[:2]}")
    info = subprocess.run([bambu_cam.ffmpeg_path(), "-i", str(video)], capture_output=True, text=True).stderr
    check("h264" in info and "yuv420p" in info and "30 fps" in info, f"the format of the video: {info}")

    check(saved("Benchy", (20, 90, 200)) == "", "the second save failed")
    check(video.read_bytes() == first, "a new video replaced an old one")
    check((VIDEOS / "Benchy 2026-12-21 (2).mp4").exists(), "no second video")
    for job, name in (("a/b:c?", "a_b_c_"), ("", "Print"), ("漢" * 200, "漢" * 60), ("..", "Print")):
        check(saved(job, frames=30) == "" and (VIDEOS / f"{name} 2026-12-21.mp4").exists(), f"job name {job!r}")

    before = sorted(VIDEOS.iterdir())
    blocked = TMP / "file"
    blocked.write_text("")
    bambu_cam.videos_folder = lambda: blocked / "Bambu Cam"
    check(saved("Benchy") != "", "a folder that cannot be written must give a reason")
    bambu_cam.videos_folder = lambda: VIDEOS
    check(sorted(VIDEOS.iterdir()) == before, "a failed save left a file")


def test_killed_copy():
    """The app is killed while it copies a video: no part of it shows, and the next start saves it once."""
    before = sorted(VIDEOS.iterdir())
    clip = bambu_cam.Clip(FRAMES / "copy", "longer", "Copy", "2026-12-21")
    for _ in range(30):
        clip.offer(picture((200, 60, 40)))
        clip.printed += 10

    def killed(src, dst):
        dst.write(src.read(1000))
        raise KeyboardInterrupt

    shutil.copyfileobj, real = killed, shutil.copyfileobj
    try:
        bambu_cam.Saver(clip).run()
        check(False, "the copy was not killed")
    except KeyboardInterrupt:
        pass
    finally:
        shutil.copyfileobj = real
    check(sorted(VIDEOS.glob("*.mp4")) == [p for p in before if p.suffix == ".mp4"], "a partial video remains")
    saver = bambu_cam.Saver(bambu_cam.Clip.load(clip.folder))
    saver.run()
    check(saver.error == "", saver.error)
    check(sorted(VIDEOS.iterdir()) == sorted([*before, VIDEOS / "Copy 2026-12-21.mp4"]), "not one video after the kill")


# ---------- the app with a simulated printer ----------

RED, BLUE = (200, 60, 40), (20, 60, 200)  # the test shows red for printing and blue for a pause


class Printer:
    """A P1S at its own local address: the camera on port 6000 and the status on port 8883."""
    IP = "127.0.0.77"

    def __init__(self):
        self.report = {"gcode_state": "IDLE", "subtask_name": "Benchy", "mc_percent": 5}
        self.colour = RED
        self.cameras = 0
        cert, key = TMP / "cert.pem", TMP / "key.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj",
                        "/O=BBL Technologies/CN=01P00A000000000", "-keyout", key, "-out", cert],
                       check=True, stderr=subprocess.DEVNULL)
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.load_cert_chain(cert, key)
        for port, talk in ((6000, self.camera), (8883, self.status)):
            server = socket.create_server((self.IP, port))
            threading.Thread(target=self.serve, args=(server, talk), daemon=True).start()

    def serve(self, server, talk):
        while True:
            threading.Thread(target=self.client, args=(server.accept()[0], talk), daemon=True).start()

    def client(self, raw, talk):
        try:
            with self.tls.wrap_socket(raw, server_side=True) as s:
                if s.recv(1024):
                    talk(s)
        except OSError:  # the app closed the connection
            pass

    def camera(self, s):
        shown = {colour: picture(colour) for colour in (RED, BLUE)}
        self.cameras += 1
        try:
            while True:
                jpg = shown[self.colour]
                s.sendall(struct.pack("<IIII", len(jpg), 0, 0, 0) + jpg)
                time.sleep(0.02)
        finally:
            self.cameras -= 1

    def status(self, s):
        s.sendall(b"\x20\x02\x00\x00")
        while True:
            body = bambu_cam._mqtt_str(b"device/x/report") + json.dumps({"print": self.report}).encode()
            s.sendall(bambu_cam._mqtt_packet(0x30, body))
            time.sleep(0.05)


def wait(what, ready, seconds=15):
    deadline = time.monotonic() + seconds
    while not ready():
        check(time.monotonic() < deadline, f"no {what} in {seconds} s")
        QAPP.processEvents()
        time.sleep(0.005)


def pause(seconds):
    end = time.monotonic() + seconds
    wait("end of the pause", lambda: time.monotonic() > end)


def start():
    bambu_cam.QSettings("bambu-cam", "widget").setValue("alerts", False)  # only the timelapse
    app = bambu_cam.App(QAPP, {"ip": Printer.IP, "access_code": "12345678", "model": "p1"})
    app.messages = []
    app.tray.showMessage = lambda title, text, icon: app.messages.append((title, text))
    app.show()
    return app


def stop(app):
    """Quit as the menu does, and run the event loop until the app ends."""
    bambu_cam.QTimer.singleShot(0, app.quit)
    bambu_cam.QTimer.singleShot(20000, lambda: QAPP.exit(9))
    check(QAPP.exec() == 0, "the app did not quit")
    QAPP.aboutToQuit.disconnect(app.shutdown)
    app.clock.stop()


def sign(app):
    """The text of the tray, and whether the first layer of its icon is orange."""
    x, y = bambu_cam.TRAY_GRID[24][0] + 5, bambu_cam.TRAY_GRID[24][4] + 2
    layer = app.tray.icon().pixmap(24, 24).toImage().pixelColor(x, y)
    return app.tray.toolTip(), layer.name() == bambu_cam.COLORS["now"]


def videos():
    return sorted(VIDEOS.glob("*.mp4"))


def no_keyboard(page):
    """The visible controls of the page that the Tab key does not reach, or that have no name for a screen reader."""
    controls = [c for kind in (QAbstractButton, QLineEdit, QComboBox) for c in page.findChildren(kind)
                if c.isVisibleTo(page) and c.isEnabled() and not isinstance(c.parent(), QComboBox)]
    check(controls, "a page without controls")
    return [c for c in controls if not c.focusPolicy() & Qt.TabFocus
            or not QAccessible.queryAccessibleInterface(c).text(QAccessible.Name)]


def settings(app, page, view=""):
    """The open page of the settings."""
    app.open_settings(page, view)
    return app.widget.page.pane


def options(choice):
    """{label: (enabled, chosen)} of a row of choices."""
    return {o.text(): (o.isEnabled(), o.isChecked()) for o in choice.options.values()}


def choose(app, label):
    """Choose a timelapse in the settings, and hide the window again."""
    next(o for o in settings(app, "timelapse").mode.options.values() if o.text() == label).click()
    app.hide()


def test_app():
    CAPTURING = ("Bambu Cam · Timelapse is running", True)
    shutil.rmtree(VIDEOS, ignore_errors=True)
    printer = Printer()
    app = start()
    check(options(settings(app, "timelapse").mode) == {"Off": (True, True), "Same length": (True, False),
          "Longer for longer prints": (True, False)}, "the choices at the first start")
    app.close_settings()
    wait("picture", lambda: app.state == "live")
    printer.report["gcode_state"] = "RUNNING"
    pause(0.5)
    check(app.timelapse.clip is None, "the app captures without consent")
    late = threading.Thread(target=app.widget.stream.frame.emit, args=(app.widget.image, picture(RED)))
    late.start()
    late.join()
    app.hide()
    check(app.widget.stream is None and app.widget.status is None, "off: a hidden widget stays connected")
    pause(0.2)
    check(app.state == "unused", "a late picture changed the state of a hidden widget")
    wait("end of the camera connection", lambda: printer.cameras == 0)

    printer.report["gcode_state"] = "IDLE"
    choose(app, "Same length")
    wait("status while hidden", lambda: app.widget.printer.get("gcode_state") == "IDLE")
    pause(0.3)
    check(app.widget.stream is None and printer.cameras == 0, "the camera is connected with no print")
    printer.report["gcode_state"] = "RUNNING"
    wait("sign in the tray", lambda: sign(app) == CAPTURING)
    check(app.awake.on, "the computer can sleep during a print")
    pause(1.5)
    printer.report["gcode_state"] = "PAUSE"
    wait("pause", lambda: not app.timelapse.printing)
    printer.colour = BLUE
    wait("picture of the pause", lambda: close_to(app.widget.image.pixelColor(9, 9).getRgb(), BLUE))
    check(not app.awake.on, "a pause keeps the computer awake")
    stream = app.widget.stream
    app.show()
    pause(0.5)
    check(app.widget.stream is stream, "showing the widget restarted the camera")
    app.hide()
    pause(0.3)
    check(sign(app) == CAPTURING, f"the tray during a pause: {sign(app)}")
    printer.colour = RED
    wait("picture of the print", lambda: close_to(app.widget.image.pixelColor(9, 9).getRgb(), RED))
    printer.report["gcode_state"] = "RUNNING"
    pause(1.5)
    printer.report["gcode_state"] = "FINISH"
    wait("video", lambda: not app.capturing)
    check(len(videos()) == 1, f"one print gave {videos()}")
    seen = colours(videos()[0])
    check(all(close_to(c, RED) for c in seen), "the pause is in the video")
    check(len(seen) >= 40, f"{len(seen)} frames from 3 s")
    check(sign(app)[0] == "Bambu Cam · Hidden, camera not in use" and app.widget.stream is None,
          f"the camera after the print: {sign(app)}, {app.widget.stream}")

    app.show()
    printer.report.update(gcode_state="RUNNING", mc_percent=10)
    wait("start of the second print", lambda: app.timelapse.printing)
    pause(2)
    stop(app)
    check(len(videos()) == 2, "quit did not save the video")
    app = start()
    check(options(settings(app, "timelapse").mode)["Same length"] == (True, True), "the choice is lost after a restart")
    app.close_settings()
    wait("capture after the restart", lambda: app.timelapse.printing)
    pause(2)
    app.quit()
    app.show()  # a launch while the app still saves
    wait("third video", lambda: len(videos()) == 3)
    wait("capture after the quit was taken back", lambda: app.timelapse.printing)
    pause(2)
    other = {**app.widget.cfg, "ip": "127.0.0.78", "cert_sha256": "0"}
    check(bambu_cam.same_printer(app.widget.cfg, {"ip": Printer.IP}), "the same address")
    check(not bambu_cam.same_printer(app.widget.cfg, other), "another certificate")

    def full(path, data):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    Path.write_bytes, real = full, Path.write_bytes
    wait("full disk", lambda: app.timelapse.clip.error)
    Path.write_bytes = real
    printer.report["gcode_state"] = "FAILED"
    wait("incomplete video", lambda: len(videos()) == 4 and not app.capturing)
    check(app.messages == [("Timelapse incomplete", f"Benchy: {os.strerror(errno.ENOSPC)}")],
          f"messages after a full disk: {app.messages}")
    app.messages.clear()
    printer.report["gcode_state"] = "RUNNING"
    wait("print after the full disk", lambda: app.timelapse.printing)
    pause(2)

    blocked = TMP / "file"
    bambu_cam.videos_folder = lambda: blocked / "Bambu Cam"
    printer.report["gcode_state"] = "FAILED"
    wait("notification", lambda: app.messages)
    pause(0.3)
    bambu_cam.videos_folder = lambda: VIDEOS
    check([(title, text[:8]) for title, text in app.messages] == [("Timelapse not saved", "Benchy: ")], f"messages: {app.messages}")
    app.linger = 0  # do not wait for the notification
    stop(app)
    check(list(FRAMES.iterdir()) == [], "frames remain")


def test_next_start():
    """An earlier run was killed: its frames become a video, or are deleted when they are too few."""
    before = len(videos())
    for frames in (60, 10):
        clip = bambu_cam.Clip(FRAMES / str(frames), "longer", "Killed", "2026-12-20")
        for _ in range(frames):
            clip.offer(picture(RED))
            clip.printed += 10
    (FRAMES / "broken").mkdir()
    app = start()
    wait("end of the save", lambda: not app.savers)
    check(len(videos()) == before + 1 and not app.messages, "60 frames of an earlier run")
    check(list(FRAMES.iterdir()) == [], "frames of an earlier run remain")
    stop(app)


def test_no_ffmpeg():
    bambu_cam.QSettings("bambu-cam", "widget").setValue("timelapse", "same")
    bambu_cam.ffmpeg_path, real = lambda: None, bambu_cam.ffmpeg_path
    app = start()
    page = settings(app, "timelapse")
    bambu_cam.ffmpeg_path = real
    check(page.mode_words.said == "Install ffmpeg to use a timelapse.", page.mode_words.said)
    check(options(page.mode) == {"Off": (False, True), "Same length": (False, False),
          "Longer for longer prints": (False, False)}, f"the choices without ffmpeg: {options(page.mode)}")
    stop(app)


TESTS = [test_pause, test_length, test_too_short, test_connection, test_lost_printer, test_modes,
         test_video, test_killed_copy, test_app, test_next_start, test_no_ffmpeg]
QAPP = bambu_cam.QApplication([])
QAPP.setQuitOnLastWindowClosed(False)


def main():
    try:
        for test in TESTS:
            if test is test_app:  # from here on, a print takes seconds
                bambu_cam.MODES["same"], bambu_cam.HIDDEN_GAP = 0.05, 0
                bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
