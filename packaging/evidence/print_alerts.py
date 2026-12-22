"""Evidence recipe: the Print alerts menu item, and the print alerts as a Linux desktop shows them.

packaging/evidence/evidence.py runs it in a checkout, under Xvfb with dunst. The alerts go
through the app's own rules and its notify-send path. A test pattern stands in for the
camera frame.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(os.environ["EVIDENCE_OUT"])
TMP = Path(tempfile.mkdtemp())
(TMP / "run").mkdir(mode=0o700)
os.environ.update(HOME=str(TMP), XDG_CONFIG_HOME=str(TMP / "config"), XDG_DATA_HOME=str(TMP / "data"),
                  XDG_RUNTIME_DIR=str(TMP / "run"))
sys.path.insert(0, os.getcwd())
import bambu_cam  # noqa: E402
from PySide6.QtCore import QPoint  # noqa: E402

SETTINGS = bambu_cam.QSettings
bambu_cam.QSettings = lambda *_: SETTINGS(str(TMP / "settings.ini"), SETTINGS.IniFormat)
QAPP = bambu_cam.QApplication([])


def settle(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QAPP.processEvents()
        time.sleep(0.02)


def grab(name, x, y, w, h):
    picture = QAPP.primaryScreen().grabWindow(0, x, y, w, h).toImage()
    bottom = picture.height()  # cut the empty screen below the content
    while bottom > 1 and not any(picture.pixelColor(px, bottom - 1).value() for px in range(0, picture.width(), 4)):
        bottom -= 1
    picture.copy(0, 0, picture.width(), bottom).save(str(OUT / f"{name}.png"))


app = bambu_cam.App(QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
app.hide()
settle(1)

menu = bambu_cam.QMenu()
app.fill_menu(menu)
menu.popup(QPoint(40, 40))
settle(1)
area = menu.geometry()
grab("menu", area.x(), area.y(), area.width(), area.height())
menu.close()

if not hasattr(bambu_cam, "Alerts"):
    (OUT / "skip.txt").write_text("this commit has no print alerts")
    os._exit(0)

app.alerting = False  # this recipe gives the rules their reports and time
frame = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360",
                        "-frames:v", "1", "-f", "mjpeg", "-"], capture_output=True, check=True).stdout
now = 0.0


def say(rules, name, state, percent):
    global now
    now += 1
    rules.report({"_session": 1, "subtask_name": name, "gcode_state": state, "mc_percent": percent}, now)
    settle(0.5)


def send(title, text, jpg):
    app.notify(title, text, jpg, alert=True)


benchy = bambu_cam.Alerts(send)
benchy.frame(frame)
say(benchy, "Benchy.3mf", "RUNNING", 40)
say(benchy, "Benchy.3mf", "PAUSE", 40)
say(benchy, "Benchy.3mf", "RUNNING", 63)
for _ in range(30):  # 2.5 minutes without a packet from the printer
    now += 5
    benchy.tick(now)
settle(0.5)
say(benchy, "Benchy.3mf", "RUNNING", 65)
say(benchy, "Benchy.3mf", "FINISH", 100)
boat = bambu_cam.Alerts(send)
boat.frame(frame)
say(boat, "Boat.3mf", "RUNNING", 12)
say(boat, "Boat.3mf", "FAILED", 12)
settle(1.5)
screen = QAPP.primaryScreen().geometry()
grab("alerts", screen.width() - 480, 0, 480, screen.height())
os._exit(0)
