"""Evidence recipe: the app icon, the tray icon in each state, the tray menu, and the notifications as
a Linux desktop shows them. evidence.py runs it. The notifications go through the rules of the app."""
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from stage import OLD, OUT, PICTURES, QAPP, QRect, bambu_cam, end, live, old_menu, settle, show_menu, start

BARS = (("#1b2023", False), ("#f3f3f3", True))  # colour, light
STATES = ("live", "capturing", "offline", "paused") if OLD else ("live", "timelapse", "lost", "hidden")


def icons():
    """The icons at 16 to 32 px, 4 times as large, for a dark and a light bar."""
    sheet = QImage(4 * 160, 2 * 320, QImage.Format_RGB32)
    p = QPainter(sheet)
    for row, (bar, light) in enumerate(BARS):
        p.fillRect(0, 320 * row, sheet.width(), 320, QColor(bar))
        for column, state in enumerate(STATES):
            for size, y in ((16, 16), (22, 96), (32, 178)):
                image = bambu_cam.tray_icon(state, light).pixmap(size, size).toImage()
                p.drawImage(QRect(160 * column + 80 - 2 * size, 320 * row + y, 4 * size, 4 * size), image)
    p.end()
    sheet.save(str(OUT / "1-tray-icon.png"))
    app_icon = QImage(256 + 48, 256, QImage.Format_RGB32)
    app_icon.fill(QColor("#8a969c"))
    p = QPainter(app_icon)
    QSvgRenderer("packaging/bambu-cam.svg").render(p, QRect(0, 0, 256, 256))
    QSvgRenderer("packaging/bambu-cam-small.svg").render(p, QRect(256, 104, 48, 48))
    p.end()
    app_icon.save(str(OUT / "2-app-icon.png"))


def notifications():
    app.tray = None  # the path through notify-send
    app.updates.checked(bambu_cam.Release("1.12.0", bambu_cam.RELEASES_PAGE, "", ""))
    for state, percent, name in (("RUNNING", 40, "entry-level"), ("PAUSE", 40, "entry-level"), ("RUNNING", 58, "failed-print"),
                                 ("FAILED", 58, "failed-print")):
        app.alerts.frame((PICTURES / f"{name}.jpg").read_bytes())
        notifications.now += 1
        app.alerts.report({"_session": 1, "subtask_name": "Benchy", "gcode_state": state, "mc_percent": percent}, notifications.now)
        settle(0.5)
    app.watch.interval, now = 30, 0.0
    app.watch.report({"_session": 1, "subtask_name": "Benchy", "gcode_state": "RUNNING", "mc_percent": 58}, now)
    jpg = (PICTURES / "failed-print.jpg").read_bytes()
    for _ in range(2):  # a suspect check, and the one that confirms it
        for _ in range(3):
            now += 5
            app.watch.contact(now)
        app.watch.frame(jpg, now)
        app.watch.result(app.watch.due(), "spaghetti", now)
    settle(0.5)
    app.notify("Update failed", "Bambu Cam 1.12.0 was not installed. " + (
        "Click to open the release page." if OLD else "Try again in the settings."), kind="failed")
    settle(1.5)
    screen = QAPP.primaryScreen().geometry()
    QAPP.primaryScreen().grabWindow(0, screen.width() - 480, 0, 480, 640).save(str(OUT / "5-notifications.png"))


notifications.now = 0.0


def rebuilt_menu():
    app.menu_items = None
    app.tray_menu = bambu_cam.QMenu()
    app.tray, tray = app.tray or object(), app.tray
    app._rebuild_menu()
    app.tray = tray
    return app.tray_menu


icons()
app = start()
live(app)
menu = old_menu if OLD else lambda app: rebuilt_menu()
show_menu("3-tray-menu", menu(app))
app.watch.failure = "spaghetti"
app.updates.checked(bambu_cam.Release("1.12.0", bambu_cam.RELEASES_PAGE, "", ""))
show_menu("4-tray-menu-needs-you", menu(app))
app.watch.failure = None
notifications()
end()
