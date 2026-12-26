"""The stage of the evidence recipes: an app without a printer in its own folders, a camera picture,
and stills of the real screen. A recipe draws the old app (OLD, version 1.11 and earlier) and the new
one under the same names, so that evidence.py can put them side by side.

Import it first, in a checkout of the app. Without evidence.py, a recipe draws on the screen of
now: EVIDENCE_OUT=<folder> python packaging/evidence/<recipe>.py
"""
import ctypes
import os
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(os.environ["EVIDENCE_OUT"]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
TMP = Path(tempfile.mkdtemp())
(TMP / "run").mkdir(mode=0o700)
os.environ.update(HOME=str(TMP), APPDATA=str(TMP), XDG_CONFIG_HOME=str(TMP / "config"),
                  XDG_DATA_HOME=str(TMP / "data"), XDG_RUNTIME_DIR=str(TMP / "run"))
sys.path.insert(0, os.getcwd())
import bambu_cam  # noqa: E402
from PySide6.QtCore import QPoint, QRect  # noqa: E402
from PySide6.QtGui import QCursor, QImage  # noqa: E402

OLD = not hasattr(bambu_cam, "SettingsPage")
PICTURES = Path(__file__).resolve().parents[2] / "internal/prototypes/2026-12-25-design-system-overhaul/pictures"
CFG = {"ip": "192.168.1.50", "access_code": "12345678", "model": "p1"}  # an example; nothing connects
PRINT = {"_session": 1, "_model": "A1", "subtask_name": "Benchy", "gcode_state": "RUNNING", "mc_percent": 58,
         "mc_remaining_time": 65, "layer_num": 88, "total_layer_num": 152, "nozzle_temper": 220, "nozzle_target_temper": 220,
         "bed_temper": 55, "bed_target_temper": 55, "lights_report": [{"node": "chamber_light", "mode": "on"}]}

SETTINGS = bambu_cam.QSettings
bambu_cam.QSettings = lambda *_: SETTINGS(str(TMP / "settings.ini"), SETTINGS.IniFormat)
QAPP = bambu_cam.QApplication([])
QAPP.setQuitOnLastWindowClosed(False)
if not OLD:
    bambu_cam.load_fonts()
for thread in ("Stream", "Status", "Discovery", "Checker"):
    getattr(bambu_cam, thread).start = lambda self: None  # no network
bambu_cam.app_version = lambda folder=None: "1.11.0"
bambu_cam.ffmpeg_path = lambda: "ffmpeg"  # as on a computer that has it


def settle(seconds=0.4):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QAPP.processEvents()
        time.sleep(0.02)


def grab(name, area):
    """A still of a part of the screen."""
    settle()
    QAPP.primaryScreen().grabWindow(0, area.x(), area.y(), area.width(), area.height()).save(str(OUT / f"{name}.png"))


def picture(name="entry-level"):
    return QImage(str(PICTURES / f"{name}.jpg"))


def start(cfg=CFG):
    app = bambu_cam.App(QAPP, cfg)
    app.clock.stop()
    app.model = "A1"
    app.show()
    app.widget.move(120, 120)
    QCursor.setPos(5, 5)
    return app


def live(app, report=PRINT, name="entry-level"):
    """The camera window with a live picture of a print."""
    w = app.widget
    w.image, w.printer = picture(name), dict(report)
    if OLD:
        w.text = ""
    else:
        w.link, w.data = "live", True
    w._rebuild()
    refresh(w)


def refresh(w):
    w.update() if OLD else w.sync()


def point(w, on):
    """The pointer on the picture, or away from it."""
    QCursor.setPos(w.mapToGlobal(QPoint(w.width() // 2, w.height() // 2)) if on else QPoint(5, 5))
    settle(0.5)


def show_menu(name, menu, *path):
    """A still of a menu that opens, down to the submenus in `path`."""
    first = menu  # it owns the submenus
    first.popup(QPoint(40, 40))
    settle()
    area = QRect(first.geometry())
    for label in path:
        action = next(a for a in menu.actions() if a.text() == label)
        menu.setActiveAction(action)
        menu, at = action.menu(), menu.mapToGlobal(menu.actionGeometry(action).topRight())
        menu.popup(at)
        settle()
        area = area.united(menu.geometry())
    grab(name, area)
    while popup := QAPP.activePopupWidget():
        popup.close()
    settle(0.1)


def old_menu(app):
    menu = bambu_cam.QMenu()
    app.fill_menu(menu)
    return menu


def show_window(name, window):
    """A still of a separate window of the old app."""
    window.show()
    settle(0.8)
    grab(name, window.frameGeometry())
    window.close()


def end():
    """Leave without the threads and timers of the app."""
    if sys.platform == "win32":  # os._exit still unloads Qt there, which can abort while a thread runs
        kernel = ctypes.WinDLL("kernel32")
        kernel.TerminateProcess(ctypes.c_void_p(-1), 0)  # -1 is this process
    os._exit(0)
