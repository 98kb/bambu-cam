"""Test the camera window: what it says in each state, its keys, its size and its place.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_window.py
"""
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders and settings)
from PySide6.QtCore import QPoint, QRect, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

bambu_cam, check, pause = tl.bambu_cam, tl.check, tl.pause
PRINTING = {"_model": "P1S", "subtask_name": "Benchy", "gcode_state": "RUNNING", "mc_percent": 58, "mc_remaining_time": 65,
            "nozzle_temper": 220.4, "nozzle_target_temper": 220, "bed_temper": 55, "bed_target_temper": 55,
            "lights_report": [{"node": "chamber_light", "mode": "on"}]}


def window(**report):
    """The window with a live picture and these print data."""
    bambu_cam.Stream.start = bambu_cam.Status.start = lambda self: None  # no printer
    w = bambu_cam.CamWidget({"ip": "127.0.0.1", "access_code": "12345678", "model": "p1"})
    w.show()
    w.activateWindow()
    w.image, w.link = bambu_cam.QImage.fromData(tl.picture((200, 0, 0)), "JPG"), "live"
    w.printer, w.data = {**PRINTING, **report}, True
    w._rebuild()
    w.sync()
    pause(0.05)
    return w


def close(w):
    w.shutdown()
    w.deleteLater()


def painted(w):
    """The tags of the next picture of the window: the texts of each one, and whether it is red."""
    tags, real = [], bambu_cam.draw_tag

    def draw(p, x, y, items, blur=None, right=False, room=0, back=None):
        if p.opacity() > 0:
            tags.append(([i[1] for i in items if i[0] == "text"], back == bambu_cam.color("alert")))
        real(p, x, y, items, blur, right, room or bambu_cam.math.inf, back)

    bambu_cam.draw_tag = draw
    try:
        w.grab()
    finally:
        bambu_cam.draw_tag = real
    return tags


def pixel(w, x, y):
    return w.grab().toImage().pixelColor(bambu_cam.MARGIN.left() + x, bambu_cam.MARGIN.top() + y)


def test_states():
    for code, rest, state, bar in (
            ("RUNNING", "1 h 5 min left", "Printing", 58), ("PREPARE", "Preparing", "Preparing", 0),
            ("PAUSE", "Paused at 58%", "Paused", 58), ("FINISH", "Finished", "Finished", 100),
            ("FAILED", "Failed at 58%", "Failed", 58), ("IDLE", "Idle", "Idle", None)):
        w = window(gcode_state=code)
        failed = code == "FAILED"
        check(painted(w) == [([rest], failed)], f"{code} at rest: {painted(w)}")
        w._set_opened(1.0)
        check(painted(w)[0][0][0] == state and painted(w)[0][1] == failed, f"{code} open: {painted(w)}")
        check(w.accessibleName().startswith(f"Bambu Cam, {state}"), w.accessibleName())
        check(w.facts().bar == bar, f"{code}: the bar at {w.facts().bar}")
        w._set_opened(0.0)
        if bar:
            tip = pixel(w, round(w.cw() * bar / 100) - 8, w.ch() - 3).name()
            wanted = "screen-soft" if code in ("PAUSE", "FAILED") else "now"
            check(tip == bambu_cam.COLORS[wanted], f"{code}: the tip is {tip}")
        close(w)
    w = window()
    w._set_opened(1.0)
    check([t for t, _ in painted(w)] == [["Printing", "Benchy"], ["58%", "1 h 5 min left"], ["220°", "55°"]], f"{painted(w)}")
    close(w)


def test_no_connection():
    w = window()
    w.data = False
    w.sync()
    check(painted(w) == [(["Live"], False)] and w.light.isHidden(), f"no print data: {painted(w)}")
    w.link, w.trying, w.next_try = "lost", False, time.monotonic() + 7.5
    w._rebuild()
    w.sync()
    w._set_opened(1.0)
    check([t for t, _ in painted(w)] == [["No connection"], ["Next try in 8 s"]], f"{painted(w)}")
    w.next_try -= 3
    check(painted(w)[1][0] == ["Next try in 5 s"], f"the time to the next try: {painted(w)}")
    w.trying = True
    check(painted(w)[1][0] == ["Trying again now"], f"{painted(w)}")
    c = pixel(w, 240, 150)
    check(c.red() == c.green() == c.blue() > 0, f"the last picture is not grey: {c.name()}")
    w.image = None
    w._rebuild()
    for why, (wrong, todo) in bambu_cam.REASONS.items():
        w.why = why
        w.sync()
        texts = [words for *_, words in w._nothing()[0]]
        check(texts[:2] == ["No connection", f"{wrong} {todo}"], f"{why}: {texts}")
        check((len(texts) == 3) == (why not in ("code", "cert")), f"{why}: a time to the next try: {texts}")
        for width in (bambu_cam.MIN_W, 320, 480, 960):
            w.set_width(width)
            texts, button = w._nothing()
            check(w.crect().contains(button) and texts[0][0].top() >= 0 and texts[-1][0].bottom() <= button.top() + 1,
                  f"{why} at {width}: {texts[0][0]} {button}")
    check(w.fix_button.isVisible(), "no button to the printer settings")
    close(w)


def test_small():
    w = window()
    w._set_opened(1.0)
    w.set_failure("Possible spaghetti")
    for width in (bambu_cam.MIN_W, 300):
        w.set_width(width)
        check([t for t, _ in painted(w)] == [["Printing"], ["58%", "1 h 5 min left"]], f"at {width}: {painted(w)}")
        box, button = w._failure_rects()
        check(box.height() == 53 and button.top() > box.top() + 20, f"the failure at {width}: {box} {button}")
    w.set_width(320)
    check(w._failure_rects()[0].height() == bambu_cam.ALERT_HEIGHT and len(painted(w)) == 3, "at 320")
    close(w)


def test_keys():
    w = window()
    asked = []
    w.hide_requested.connect(lambda: asked.append("hide"))
    w.settings_requested.connect(lambda: asked.append("settings"))
    w.set_failure("Possible spaghetti")
    w._put(QRect(100, 100, 480, 270))
    w.setFocus()
    pause(0.05)
    check(w.ring.isHidden() and w.ui == 0, "the focus shows without the keyboard")
    order = []
    for _ in range(6):
        QTest.keyClick(tl.QAPP.focusWidget(), Qt.Key_Tab)
        now = tl.QAPP.focusWidget()
        order.append(now.accessibleName() or now.text())
        check(now is w or not w.ring.isHidden(), f"no focus ring at {order[-1]}")
    check(order[:5] == ["Chamber light", "Keep on top", "Make larger", "Hide to tray", "Not a failure"], f"{order}")
    pause(0.3)
    check(w.ui == 1, "the facts do not show with the keyboard focus")
    w.setFocus()
    for key, modifier, move in ((Qt.Key_Left, Qt.NoModifier, (-20, 0)), (Qt.Key_Down, Qt.NoModifier, (0, 20)),
                                (Qt.Key_Right, Qt.ShiftModifier, (1, 0)), (Qt.Key_Up, Qt.ShiftModifier, (0, -1))):
        before = w.spot().topLeft()
        QTest.keyClick(w, key, modifier)
        check(w.spot().topLeft() - before == QPoint(*move), f"{key}: {w.spot()}")
    QTest.keyClick(w.pin, Qt.Key_Left)
    check(w.spot().left() == 61, "an arrow key on a button does not move the window")
    QTest.keyClick(w, Qt.Key_Plus)
    check(w.cw() == 528, f"+: {w.cw()}")
    QTest.keyClick(w, Qt.Key_Minus)
    check(w.cw() == 480, f"-: {w.cw()}")
    QTest.keyClick(w, Qt.Key_F10, Qt.ShiftModifier)
    QTest.keyClick(w, Qt.Key_Escape)
    check(asked == ["settings", "hide"], f"{asked}")
    QTest.mouseClick(w.pin, Qt.LeftButton)
    check(w.ring.isHidden() and not w._on_top() and not w.pin.isChecked(), "a click shows the focus, or has no effect")
    close(w)


def test_place():
    w = window()
    area = tl.QAPP.primaryScreen().availableGeometry()
    corner = QPoint(area.right() - 9, area.bottom() - 9)
    small = QRect(0, 0, 320, 180)
    small.moveBottomRight(corner)
    w._put(small)
    w.toggle_size()  # the test screen is narrower than Large
    check(w.large and w.spot().bottom() == corner.y() and area.contains(w.spot()), f"larger: {w.spot()} {area}")
    w.toggle_size()
    check(w.spot() == small, f"back: {w.spot()} {small}")
    w.set_width(480)
    check(w.spot().bottomRight() == corner, "the wheel moves the corner")

    w.save_state()
    close(w)
    w = window()
    check(w.spot().bottomRight() == corner and w.cw() == 480, f"after a restart: {w.spot()}")
    w.settings.setValue("geometry", QRect(9000, 9000, 480, 270))
    for key in ("shadows", "grain"):
        w.settings.setValue(key, "strong")
    close_settings = w.settings
    w.hide()
    w.settings = bambu_cam.QSettings("bambu-cam", "other")  # shutdown saves its own place
    close(w)
    w = window()
    check(area.contains(w.spot()), f"on a screen that is gone: {w.spot()}")
    check(not close_settings.contains("shadows") and not close_settings.contains("grain"), "old choices stay")
    close(w)


def test_motion():
    w, real = window(), bambu_cam.less_motion
    bambu_cam.less_motion = lambda: True
    w._hover(True)
    check(w.opened == 1 and w.motion.state() == w.motion.State.Stopped, "it moves when the user wants less motion")
    bambu_cam.less_motion = lambda: False
    w._hover(False)
    check(w.opened > 0, "no motion")
    pause(0.3)
    check(w.opened == 0, "the window stays open")
    bambu_cam.less_motion = real
    close(w)


def test_print_head():
    """It stands on the tip of the bar at rest: orange, or grey in a pause. No failed print or idle printer has it."""
    c = bambu_cam.COLORS
    for code, ink in (("RUNNING", c["now"]), ("PAUSE", c["screen-soft"]), ("FAILED", None), ("IDLE", None)):
        w = window(gcode_state=code)
        inks = {pixel(w, round(w.cw() * 0.58) + x, w.ch() - 20).name() for x in range(-20, 12)}
        check((ink in inks) if ink else not inks & {c["now"], c["screen-soft"]}, f"{code}: {inks}")
        close(w)


def test_shown_again():
    """Nothing of the last state stays when a hidden window comes back, and a hidden one runs no timer."""
    w = window()
    w.link, w.image = "lost", None
    w.sync()
    check(not w.fix_button.isHidden() and w.second.isActive(), "the lost connection")
    w.hide()
    check(not w.second.isActive(), "a timer of a hidden window")
    states = []
    w.state_changed.connect(states.append)
    w.show()
    check(states == ["connecting"] and w.fix_button.isHidden() and w.light.isHidden(), f"{states}")
    check(w.accessibleName() == "Bambu Cam, Connecting…", w.accessibleName())
    close(w)


def test_tap_at_rest():
    w, hidden = window(), []
    w.hide_requested.connect(lambda: hidden.append(1))
    w._set_opened(0.0)
    QTest.mouseClick(w.close_button, Qt.LeftButton)
    check(not hidden, "a button that does not show took a tap")
    w._set_opened(1.0)
    QTest.mouseClick(w.close_button, Qt.LeftButton)
    check(hidden == [1], "the close button")
    close(w)


TESTS = [test_states, test_print_head, test_no_connection, test_shown_again, test_tap_at_rest, test_small, test_keys, test_place, test_motion]


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
