"""Evidence recipe: the print watcher in the menu, its setup window, the failure message in the
camera window and the notification.

packaging/evidence/evidence.py runs it in a checkout, under Xvfb with dunst. The app's own rules
turn invented check results into the message and the notification. A drawn tangle stands in for the
camera picture.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(os.environ["EVIDENCE_OUT"])
TMP = Path(tempfile.mkdtemp())
(TMP / "run").mkdir(mode=0o700)
os.environ.update(HOME=str(TMP), XDG_CONFIG_HOME=str(TMP / "config"), XDG_DATA_HOME=str(TMP / "data"),
                  XDG_RUNTIME_DIR=str(TMP / "run"))
sys.path[:0] = [os.getcwd(), str(Path(__file__).resolve().parents[1])]
import bambu_cam  # noqa: E402
import tangle  # noqa: E402
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtGui import QCursor  # noqa: E402

SETTINGS = bambu_cam.QSettings
bambu_cam.QSettings = lambda *_: SETTINGS(str(TMP / "settings.ini"), SETTINGS.IniFormat)
QAPP = bambu_cam.QApplication([])


def settle(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QAPP.processEvents()
        time.sleep(0.02)


def grab(name, area):
    QAPP.primaryScreen().grabWindow(0, area.x(), area.y(), area.width(), area.height()).save(str(OUT / f"{name}.png"))


def show_menu(name):
    menu = bambu_cam.QMenu()
    app.fill_menu(menu)
    menu.popup(QPoint(40, 40))
    settle(0.5)
    grab(name, menu.geometry())
    menu.close()


bambu_cam.Stream.start = bambu_cam.Status.start = lambda self: None  # no printer
app = bambu_cam.App(QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
picture = tangle.tangle()
app.show()
app.widget.move(300, 200)
app.widget.image, app.widget.text = bambu_cam.QImage.fromData(picture, "JPG"), ""
app.widget._rebuild()
QCursor.setPos(5, 5)  # no toolbar
settle(0.5)
show_menu("1-menu")
grab("4-camera", app.widget.geometry())

if not hasattr(bambu_cam, "WatcherDialog"):
    (OUT / "skip.txt").write_text("this commit has no print watcher")
    os._exit(0)

app.hide()
app.clock.stop()
bambu_cam.detector_downloads = lambda: (bambu_cam.OBICO.model, *bambu_cam.RUNTIMES["linux", "x86_64", (3, 12)])
for number, source in ((2, "detector"), (3, "own")):
    window = bambu_cam.WatcherDialog({**bambu_cam.load_watcher(), "source": source})
    window.move(200, 60)
    window.show()
    settle(0.5)
    grab(f"{number}-setup-{source}", window.geometry())
    window.reject()

app.show()
app.widget.text, app.watching = "", True
app.watch.interval, now = 30, time.monotonic()
app.watch.report({"_session": 1, "subtask_name": "Benchy.3mf", "gcode_state": "RUNNING", "mc_percent": 42}, now)
for _ in range(2):  # a suspect check, and the one that confirms it
    for _ in range(3):
        now += 5
        app.watch.contact(now)
    app.watch.frame(picture, now)
    app.watch.result(app.watch.due(), "spaghetti", now)
app.widget.set_failure(bambu_cam.FAILURES[app.watch.failure])
settle(1)
grab("4-camera", app.widget.geometry())
screen = QAPP.primaryScreen().geometry()
grab("5-alert", bambu_cam.QRect(screen.width() - 480, 0, 480, 160))
app.widget.set_width(bambu_cam.MIN_W)
settle(0.5)
grab("6-camera-smallest", app.widget.geometry())
show_menu("7-menu-failure")
os._exit(0)
