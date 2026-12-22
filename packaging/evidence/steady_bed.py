"""Evidence recipe: the Steady bed menu of an A1, and the notification of a video that is not steady.

packaging/evidence/evidence.py runs it in a checkout, under Xvfb with dunst. The menu is the
app's own, opened down to Timelapse > Steady bed. The notification comes from the app's Saver
and its notify-send path, for a Move frames video where the bed was never found. A test pattern
stands in for the camera frames.
"""
import json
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
    QAPP.primaryScreen().grabWindow(0, x, y, w, h).save(str(OUT / f"{name}.png"))


def opened(menu, label):
    """Open the submenu `label` of a shown menu, beside its item, and return it."""
    action = next(a for a in menu.actions() if a.text() == label)
    menu.setActiveAction(action)
    sub = action.menu()
    sub.popup(menu.mapToGlobal(menu.actionGeometry(action).topRight()))
    settle(0.5)
    return sub


app = bambu_cam.App(QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
app.hide()
app.model = "A1"  # as the status report of an A1 says
settle(1)

menu = bambu_cam.QMenu()
app.fill_menu(menu)
menu.popup(QPoint(20, 20))
settle(0.5)
shown = [menu, opened(menu, "Timelapse")]
if any(a.text() == "Steady bed" for a in shown[1].actions()):
    shown.append(opened(shown[1], "Steady bed"))
area = shown[0].geometry()
for m in shown[1:]:
    area = area.united(m.geometry())
grab("menu", area.x(), area.y(), area.width(), area.height())
for m in reversed(shown):
    m.close()

if not hasattr(bambu_cam, "STEADY_MENU"):
    (OUT / "skip.txt").write_text("this commit has no steady bed")
    os._exit(0)

frame = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360",
                        "-frames:v", "1", "-f", "mjpeg", "-"], capture_output=True, check=True).stdout
folder = TMP / "frames"
folder.mkdir()
(folder / "clip.json").write_text(json.dumps({"mode": "longer", "name": "Benchy.3mf", "date": "2026-12-22",
                                              "steady": "move"}))
with open(folder / "steady.jsonl", "w") as f:
    for n in range(60):
        (folder / f"{n:08}.jpg").write_bytes(frame)
        f.write(json.dumps({"n": n, "o": "keep", "s": None, "f": False}) + "\n")
saver = bambu_cam.Saver(bambu_cam.Clip.load(folder))
saver.run()
app.on_saved(saver)
settle(1.5)
screen = QAPP.primaryScreen().geometry()
grab("notification", screen.width() - 480, 0, 480, 160)
os._exit(0)
