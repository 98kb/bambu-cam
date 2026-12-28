"""Test the settings: how they open and close, each page, the tray menu, and what needs the user.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_settings.py
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders and settings)
from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtGui import QContextMenuEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

bambu_cam, check, pause, settings = tl.bambu_cam, tl.check, tl.pause, tl.settings
CFG = {"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"}
REPORT = {"_session": 1, "_model": "A1", "subtask_name": "Benchy", "gcode_state": "RUNNING"}


def start():
    bambu_cam.Stream.start = bambu_cam.Status.start = lambda self: None  # no printer
    app = bambu_cam.App(tl.QAPP, CFG)
    app.clock.stop()
    app.show()
    return app


def stop(app):
    app.shutdown()
    tl.QAPP.aboutToQuit.disconnect(app.shutdown)


def is_open(app):
    return isinstance(app.widget.page, bambu_cam.SettingsPage)


def test_open_and_close():
    app = start()
    w, place = app.widget, QRect(200, 150, 320, 180)
    w._put(place)
    centre = w.rect().center()
    for reason in (QContextMenuEvent.Mouse, QContextMenuEvent.Keyboard):
        tl.QAPP.sendEvent(w, QContextMenuEvent(reason, centre, w.mapToGlobal(centre)))
        check(is_open(app) and w.crect().size() == w.page.size(), "a right-click or the Menu key")
        QTest.keyClick(w.page, Qt.Key_Escape)
        check(w.page is None and w.spot() == place, f"Esc: {w.spot()}")
    QTest.keyClick(w, Qt.Key_F10, Qt.ShiftModifier)
    check(is_open(app), "Shift+F10")
    w.move(w.pos() + bambu_cam.QPoint(30, 0))  # the user drags the settings
    w.page.thumb.click()
    check(w.spot() == place.translated(30, 0), f"after a drag: {w.spot()}")

    app.hide()
    app.open_settings("alerts")
    check(w.isVisible() and w.page.rows["alerts"].isChecked(), "the settings from the tray")
    app.close_settings()
    check(not w.isVisible(), "Done shows a window that was hidden")
    app.open_settings()
    w.close()  # the desktop closes the window
    check(not w.isVisible() and w.page is None and not app.quitting, "a close by the desktop")
    app.show()
    app.open_settings()
    app.hide()
    check(w.spot().width() == 320 and w.settings.value("geometry").width() == 320, "Hide saved the size of the settings")
    app.open_settings()
    app.quit(restart=True)
    check(w.settings.value("geometry").width() == 320, "a restart saved the size of the settings")
    stop(app)


def test_window_page():
    app = start()
    page, w = settings(app, "window"), app.widget
    for (label, px), option in zip(bambu_cam.SIZES, page.size_choice.options.values()):
        option.click()
        wanted = min(px, tl.QAPP.primaryScreen().availableGeometry().width())
        check(w.cw() == wanted and w.crect().size() == w.page.size(), f"{label}: {w.cw()} {w.crect()}")
    first = next(iter(page.size_choice.options.values()))
    first.click()
    first.setFocus()
    pause(0.05)  # until the window is active
    QTest.keyClick(first, Qt.Key_Right)
    check(w.cw() == 480, f"an arrow key on the choice: {w.cw()}")
    page.pin.click()
    check(not w._on_top() and is_open(app) and w.isVisible(), "Keep on top")
    app.close_settings()
    check(w.cw() == 480, "the new size after Done")
    stop(app)
    check(bambu_cam.QSettings("bambu-cam", "widget").value("on_top", True, type=bool) is False,
          "Keep on top is not saved")


def test_timelapse_page():
    bambu_cam.ffmpeg_path, real = lambda: "ffmpeg", bambu_cam.ffmpeg_path
    app = start()
    app.on_report(dict(REPORT))
    page = settings(app, "timelapse")
    mode, steady = page.mode.options, page.steady.options
    mode["same"].click()
    app.on_report(dict(REPORT))
    check(app.timelapse.clip.mode == "same" and page.mode_words.said.startswith("About 30 seconds"), page.mode_words.said)
    check(page.mode_words.said.endswith("Off ends the video now."), page.mode_words.said)
    mode["longer"].click()
    check("stays “Same length”. The change starts with the next print." in page.mode_words.said, page.mode_words.said)
    steady["move"].click()
    check(page.steady_words.said.startswith("The video of this print stays “Pick frames”."), page.steady_words.said)
    mode["off"].click()
    check(app.timelapse.clip is None and page.mode_words.said == "No videos.", page.mode_words.said)
    stop(app)
    bambu_cam.ffmpeg_path = real


def test_needs():
    app = start()
    w = app.widget
    quiet = ["Hide camera window", "Settings…", "Printer settings…", None, "Quit Bambu Cam"]
    texts = lambda: [row and row[0] for row in app.menu_rows()]
    check(texts() == quiet, f"the menu at rest: {texts()}")
    app.watch.failure, w.link = "spaghetti", "lost"
    check(texts() == ["Not a failure", "Try again now", None, *quiet], f"the menu: {texts()}")
    keys = lambda page: [key for key, *_ in settings(app, page).shown_strips]
    check(keys("window") == ["failure", "connection"] and keys("timelapse") == ["failure"], "the strips")
    failure = app.needs()[0]
    failure[3]()
    check(texts()[0] == "Try again now" and app.widget.page.pane.shown_strips == [], "after Not a failure")
    app.needs()[0][3]()
    check(w.page is None and w.link == "connecting" and texts() == quiet, "Try again now")
    stop(app)


def test_without_tray():
    bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: False)
    app = start()
    page = settings(app, "window")
    check(not [b for b in page.findChildren(bambu_cam.Button) if b.text() == "Hide to tray"], "Hide to tray")
    check(app.widget.close_button.accessibleName() == "Quit Bambu Cam", app.widget.close_button.accessibleName())
    stop(app)


def test_tray_icons():
    """Four drawings on whole pixels, for a dark and a light bar."""
    now, dark = bambu_cam.COLORS["now"], bambu_cam.COLORS["outline"]
    for size, (x, w, h, gap, y, *_) in bambu_cam.TRAY_GRID.items():
        seen = set()
        for light in (False, True):
            for state in bambu_cam.TRAY_WORDS:
                image = bambu_cam.tray_picture(state, size, light).toImage()
                seen.add(bytes(image.constBits()))
                if state == "timelapse":
                    check(image.pixelColor(x + 1, y + 1).name() == now, f"{size} px: no orange layer")
                    check((image.pixelColor(x + 1, y - 1).name() == dark) == light, f"{size} px: the edge of the orange")
        check(len(seen) == 8, f"{size} px: {len(seen)} drawings")
    real = bambu_cam.os.environ.get("XDG_CURRENT_DESKTOP")
    bambu_cam.os.environ["XDG_CURRENT_DESKTOP"] = "GNOME"
    if not bambu_cam.WINDOWS:
        class Hints:
            colorScheme = staticmethod(lambda: Qt.ColorScheme.Light)

        class LightDesktop:
            styleHints = Hints

        real_application, bambu_cam.QApplication = bambu_cam.QApplication, LightDesktop
        gnome = bambu_cam.bar_is_light()
        bambu_cam.os.environ["XDG_CURRENT_DESKTOP"] = "KDE"
        kde = bambu_cam.bar_is_light()
        bambu_cam.QApplication = real_application
        check(kde and not gnome, "only KDE gives its bar the light colours")
    if real is None:
        del bambu_cam.os.environ["XDG_CURRENT_DESKTOP"]
    else:
        bambu_cam.os.environ["XDG_CURRENT_DESKTOP"] = real


def test_keyboard():
    """The keyboard reaches each control of each page, and each one has a name."""
    app = start()
    for page, view in (("window", ""), ("timelapse", ""), ("alerts", ""), ("program", ""), ("alerts", "watcher")):
        settings(app, page, view)
        left_out = tl.no_keyboard(app.widget.page)
        check(not left_out, f"{page} {view}: {left_out}")
    settings(app, "alerts", "watcher").cards["own"].click()
    check(not tl.no_keyboard(app.widget.page), f"the own model: {tl.no_keyboard(app.widget.page)}")
    stop(app)


def test_mouse():
    """A real press on each kind of control. `click()` skips the press, so it cannot find an error there."""
    app = start()
    w = app.widget
    app.open_settings("alerts")
    click = lambda control: QTest.mouseClick(control, Qt.LeftButton, pos=control.rect().center())
    on = app.alerting
    click(w.page.pane.alerts)
    check(app.alerting != on, "a check box")
    click(w.page.pane.setup)
    cards = w.page.pane.cards
    for key in ("own", "detector"):
        click(cards[key])
        check(cards[key].isChecked(), f"the card {key}")
    click(w.page.rows["timelapse"])
    click(w.page.pane.mode.options["same"])
    check(app.timelapse.mode == "same", "a choice in a row")
    click(w.page.thumb)
    check(w.page is None, "the small picture")
    stop(app)


def test_program_page():
    """The beta tag and Updates: Stable / Nightly, with the command for the nightly apt source on Linux."""
    real = bambu_cam.app_version, bambu_cam.RELEASES_URL, bambu_cam.NIGHTLY_URL
    bambu_cam.app_version = lambda folder=None: "1.14.0"
    bambu_cam.RELEASES_URL = bambu_cam.NIGHTLY_URL = "http://127.0.0.1:9/no-server"  # a check fails at once
    bambu_cam.NIGHTLY_SOURCE = tl.TMP / "bambu-cam-nightly.list"
    bambu_cam.QSettings("bambu-cam", "widget").remove("update/channel")
    app = start()
    app.installs = True  # Windows
    page = settings(app, "program")
    tags = [w for w in app.widget.page.findChildren(bambu_cam.QLabel) if w.text() == "Beta" and w.isVisibleTo(page)]
    check(len(tags) == 1 and tags[0].height() == 18, f"the beta tag: {[t.height() for t in tags]}")
    check(tl.options(page.channel) == {"Stable": (True, True), "Nightly": (True, False)}, f"{tl.options(page.channel)}")
    check(page.channel_words.said == ("Tested releases only.", ""), f"stable: {page.channel_words.said}")
    page.channel.options["nightly"].click()
    check(app.channel == "nightly" and bambu_cam.QSettings("bambu-cam", "widget").value("update/channel") == "nightly",
          "the choice is not saved")
    check(page.channel_words.said == ("A new build each night that the code changed. It is not tested.", ""),
          f"nightly: {page.channel_words.said}")
    page.channel.options["stable"].click()
    app.updates.version = "1.14.0+nightly.20261228"
    app.refresh()
    check(page.channel_words.said == ("Tested releases only.",
                                      "You keep 1.14.0+nightly.20261228 until a newer stable release is out."),
          f"on a nightly build: {page.channel_words.said}")
    check(not page.command.isVisible(), "a command on Windows")

    app.installs = False  # Linux
    page.channel.options["nightly"].click()
    check(page.command.isVisible() and page.command.text() == bambu_cam.NIGHTLY_ADD
          and page.command_words.said == "Run this once, so that apt gets nightly builds:"
          and not page.channel_words.isVisible(), "no add command")
    check(page.command.accessibleName() == "Add the nightly apt source", page.command.accessibleName())
    page.copy.click()
    check(bambu_cam.QApplication.clipboard().text() == bambu_cam.NIGHTLY_ADD and page.copy.text() == "Copied",
          "Copy does not copy the add command")
    check(not tl.no_keyboard(app.widget.page), f"controls without keyboard or name: {tl.no_keyboard(app.widget.page)}")
    bambu_cam.NIGHTLY_SOURCE.write_text("deb …\n")  # the user ran the command in a terminal
    tl.QAPP.sendEvent(app.widget, bambu_cam.QEvent(bambu_cam.QEvent.WindowActivate))
    check(not page.command.isVisible() and page.channel_words.said == (
        "A new build each night that the code changed. It is not tested.", "The nightly apt source is in use."),
        f"with the source: {page.channel_words.said}")
    page.channel.options["stable"].click()
    check(page.command.isVisible() and page.command.text() == bambu_cam.NIGHTLY_REMOVE
          and page.command_words.said == "Run this once, so that apt stops nightly builds:"
          and page.copy.text() == "Copy" and page.command.accessibleName() == "Remove the nightly apt source",
          "no remove command")
    if sys.platform != "win32":  # the command shows only on Linux; Windows CI draws all text wider, also the list
        body = page.body.parentWidget()
        need = body.layout().totalHeightForWidth(body.width())  # a wrapped label's sizeHint guesses its width
        check(need <= body.height() + 1 and page.copy.height() == page.command.height() == 28,
              f"the page does not fit: {need} > {body.height()}, or the command row is not 28 px high")
    bambu_cam.NIGHTLY_SOURCE.unlink()
    settings(app, "window")
    check(not [w for w in app.widget.page.findChildren(bambu_cam.QLabel) if w.text() == "Beta" and w.isVisible()],
          "the beta tag on another page")
    stop(app)
    bambu_cam.QSettings("bambu-cam", "widget").remove("update/channel")
    bambu_cam.app_version, bambu_cam.RELEASES_URL, bambu_cam.NIGHTLY_URL = real


TESTS = [test_open_and_close, test_keyboard, test_mouse, test_window_page, test_timelapse_page, test_program_page, test_needs, test_without_tray, test_tray_icons]


def main():
    bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
