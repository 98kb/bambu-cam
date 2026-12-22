"""Evidence recipe: the update menu items in each state, the update questions, the Linux window, and
the update notifications as a Linux desktop shows them.

packaging/evidence/evidence.py runs it in a checkout, under Xvfb with dunst. The app thinks it is
1.11.0 and that 1.12.0 is out; it makes no request to GitHub.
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


def grab_window(name, window):
    window.show()
    settle(1)
    area = window.frameGeometry()
    grab(name, area.x(), area.y(), area.width(), area.height())


def grab_menu(name):
    menu = bambu_cam.QMenu()
    app.fill_menu(menu)
    menu.popup(QPoint(40, 40))
    settle(1)
    area = menu.geometry()
    grab(name, area.x(), area.y(), area.width(), area.height())
    menu.close()


if hasattr(bambu_cam, "Updates"):
    bambu_cam.app_version = lambda folder=None: "1.11.0"
    bambu_cam.RELEASES_URL = "http://127.0.0.1:9/"  # no request to GitHub: the start check fails silently
app = bambu_cam.App(QAPP, {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
app.hide()
settle(1)
grab_menu("menu")
if not hasattr(bambu_cam, "Updates"):
    (OUT / "skip.txt").write_text("this commit has no update check")
    os._exit(0)

release = bambu_cam.Release("1.12.0", bambu_cam.RELEASES_PAGE, "", "")
u = app.updates
u.checked(release)
grab_menu("menu-available")
u.state, u.target, u.percent = "downloading", release, 42
grab_menu("menu-downloading")
u.state = "waiting"
grab_menu("menu-waiting")
u.state = "available"


def show_box(box):
    grab_window(f"question-{len(list(OUT.glob('question-*')))}", box)
    box.close()
    return 0


bambu_cam.QMessageBox.exec = show_box
app.installs = True  # the Windows questions
app.update_from_message()  # Windows, no print: "Update Bambu Cam to 1.12.0?"
app.print_state, app.timelapse.clip = "RUNNING", object()
app.update_clicked()  # the print warning while a timelapse records
app.timelapse.clip = None
u.state = "waiting"
app.update_clicked()  # the waiting update
u.state = "available"
for answer in (release, bambu_cam.Release("1.11.0", "", "", ""), None):  # Check for updates now
    app.manual_check = True
    app.checker = bambu_cam.Checker()
    app.on_checked(answer, "" if answer else "no network")

app.installs = False
app.print_state = None
app.update_clicked()
grab_window("linux-window", app.apt_window)
app.apt_window.close()

app.installs = True
app.notify("Bambu Cam 1.12.0 is available", "Select Update to 1.12.0… in the menu.", kind="update")
app.notify("Downloading Bambu Cam 1.12.0", "It installs when the download is done.")
app.notify("Update failed", "Bambu Cam 1.12.0 was not installed. Click to open the release page.", kind="failed")
app.notify("Bambu Cam 1.12.0 is available", f"Run {bambu_cam.APT_COMMAND}.", kind="update")
settle(1.5)
screen = QAPP.primaryScreen().geometry()
grab("notifications", screen.width() - 480, 0, 480, screen.height())
os._exit(0)
