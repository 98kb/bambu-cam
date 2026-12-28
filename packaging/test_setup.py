"""Test the first start and the printer settings, with a simulated printer.

It needs openssl. It uses its own folders.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_setup.py
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders, settings and simulated printer)
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

bambu_cam, check, wait, pause = tl.bambu_cam, tl.check, tl.wait, tl.pause
CODE = "12345678"
P1S = {"ip": tl.Printer.IP, "serial": "01P00A000000001", "name": "P1S"}
X1 = {"ip": "127.0.0.90", "serial": "00M00A000000002", "name": "X1 Carbon"}
A1 = {"ip": "127.0.0.91", "serial": "03900A000000003", "name": "A1"}
CODES = {P1S["serial"]: (CODE, "Bambu Studio"), X1["serial"]: ("87654321", "OrcaSlicer")}


def start(cfg=None, codes=CODES):
    """The app with an open setup. The search finds nothing until the test calls on_found."""
    bambu_cam.Discovery.run = lambda self: None
    bambu_cam.slicer_access_codes = lambda: codes
    app = bambu_cam.App(tl.QAPP, cfg)
    app.clock.stop()
    if cfg:
        app.edit_printer()
    else:
        app.show()
    setup = app.widget.page
    wait("the end of the search", lambda: not setup.searching)
    return app, setup


def stop(app):
    app.shutdown()
    tl.QAPP.aboutToQuit.disconnect(app.shutdown)


def focus(setup):
    now = tl.QAPP.focusWidget()
    return {setup.printer: "printer", setup.printer.lineEdit(): "printer", setup.code: "code", setup.go: "go",
            setup: "page"}.get(now, now)


def test_slicer_codes():
    folder = tl.TMP / "slicers"
    folder.mkdir()
    files = folder / "BambuStudio.conf", folder / "OrcaSlicer.conf"
    files[0].write_text(json.dumps({"access_code": {"A": "1"}}) + "\n# md5")
    files[1].write_text(json.dumps({"access_code": {"A": "2"}, "user_access_code": {"B": "3"}}))
    real, bambu_cam.SLICER_CONFIGS = bambu_cam.SLICER_CONFIGS, files
    codes = bambu_cam.slicer_access_codes()
    bambu_cam.SLICER_CONFIGS = real
    check(codes == {"A": ("1", "Bambu Studio"), "B": ("3", "OrcaSlicer")}, f"{codes}")


def test_first_start():
    """From the start without a printer to the picture. Nothing connects before that."""
    printer = tl.Printer()
    app, setup = start()
    w = app.widget
    check(w.stream is None and w.status is None and not app.tray.isVisible(), "it connects without a printer")
    check(w.windowTitle() == "Connect your printer" and setup.cancel_button.text() == "Quit", "the first page")
    check(focus(setup) == "printer" and "No printer found" in setup.find_words.said, setup.find_words.said)
    app.open_settings()
    app.edit_printer()
    app.show()
    check(w.page is setup, "a second way opens another page before the first printer")

    setup.go.click()
    check(focus(setup) == "printer" and setup.phase == "idle", "a start without an address")
    setup.on_found(P1S)
    check(setup.printer.currentText() == f"P1S · {P1S['ip']}" and setup.ip() == P1S["ip"], "the found printer")
    check(setup.code.text() == CODE and setup.hint.said == "Filled in from Bambu Studio.", setup.hint.said)
    check(setup.code.echoMode() == bambu_cam.QLineEdit.Password, "the code shows")
    setup.go.click()
    check(setup.phase == "busy" and not setup.form.isVisible() and focus(setup) == "page", "the test of the connection")
    wait("the first picture", lambda: setup.phase == "done")
    wait("the camera window", lambda: w.page is None)
    check(w.image is not None and w.stream is not None and app.tray.isVisible(), "no picture, camera or tray icon")
    cfg = bambu_cam.load_config()
    check((cfg["ip"], cfg["access_code"], cfg["model"], len(cfg["cert_sha256"])) == (P1S["ip"], CODE, "p1", 64), f"{cfg}")
    stop(app)
    return printer


def test_codes():
    app, setup = start()
    setup.on_found(X1)
    check(setup.code.text() == "87654321" and "LAN Mode Liveview" in setup.hint.said, setup.hint.said)
    setup.on_found(P1S)
    check(setup.ip() == X1["ip"] and "2 printers found" in setup.find_words.said, "the second printer took the field")
    pick(setup, 1)
    check(setup.code.text() == CODE, "the code of the other printer stays")
    setup.on_found(A1)
    pick(setup, 2)
    check(setup.code.text() == "" and "Settings → Network" in setup.hint.said, "a printer without a saved code")
    QTest.keyClicks(setup.code, "typed")
    pick(setup, 0)
    check(setup.code.text() == "typed", "a slicer code replaces the typed one")
    setup.code.clear()
    QTest.keyClick(setup.code, Qt.Key_Return)
    check(focus(setup) == "code" and setup.hint.said.startswith("Enter the access code."), setup.hint.said)
    stop(app)

    app, setup = start()
    QTest.keyClicks(setup.printer.lineEdit(), "192.168.1.2")
    setup.on_found(P1S)
    check(setup.printer.currentText() == "192.168.1.2" and setup.code.text() == "", "the search replaced a typed address")
    setup.printer.setEditText(X1["ip"])
    setup.on_found(X1)
    check(setup.code.text() == "87654321", "a typed address that the search finds gets no code")
    setup.printer.lineEdit().selectAll()
    QTest.keyClicks(setup.printer.lineEdit(), "127.0.0.99")
    check(setup.code.text() == "" and not setup.filled, "the code of one printer goes to another address")
    stop(app)

    app, setup = start()
    app.widget.close()  # the desktop closes the window: there is no tray icon yet
    check(app.quitting, "the app stays without a window or a tray icon")
    stop(app)


def test_show_code():
    """The keyboard reaches the button in the field of the access code, and uses it."""
    app, setup = start()
    setup.on_found(P1S)
    check(not tl.no_keyboard(setup), f"{tl.no_keyboard(setup)}")
    setup.code.setFocus()
    for mode, name in ((bambu_cam.QLineEdit.Normal, "Hide access code"), (bambu_cam.QLineEdit.Password, "Show access code")):
        if focus(setup) == "code":
            QTest.keyClick(setup.code, Qt.Key_Tab)
        check(focus(setup) is setup.eye, "Tab skips the button")
        QTest.keyClick(setup.eye, Qt.Key_Space)
        check(setup.code.echoMode() == mode and setup.eye.accessibleName() == name, setup.eye.accessibleName())
    QTest.keyClick(setup.eye, Qt.Key_Tab)
    check(focus(setup) is setup.search_button, "the control after the button")
    stop(app)


def pick(setup, index):
    setup.printer.setCurrentIndex(index)
    setup.printer.activated.emit(index)


def test_errors():
    cfg = {"ip": P1S["ip"], "access_code": CODE, "model": "p1"}
    app, setup = start(cfg)
    check(setup.cancel_button.text() == "Cancel" and focus(setup) == "code", "a later visit")
    for error, at, wrong in (("code", "code", "The printer rejected this access code."),
                             ("answer", "printer", f"No printer answered at {P1S['ip']}."),
                             ("camera", "go", "The camera did not open."),
                             ("broke", "go", "The connection to the printer stopped."),
                             ("slow", "go", "No picture came in 20 seconds."),
                             ("cert", "go", "The printer’s certificate has changed.")):
        setup.fail(error, "Connection reset")
        check(setup.wrong.said == wrong and setup.todo.said and focus(setup) == at, f"{error}: {setup.wrong.said} {focus(setup)}")
        check(setup.save_button.isHidden() == (error == "cert") == (not setup.later.said), f"{error}: save without a picture")
        check(setup.go.text() == ("Trust and connect" if error == "cert" else "Try again"), setup.go.text())
    QTest.keyClicks(setup.code, "9")
    check(setup.phase == "idle" and not setup.wrong.said and not setup.trusted, "the error stays after a correction")
    QTest.keyClick(setup, Qt.Key_Escape)
    check(app.widget.page is None and app.widget.cfg == cfg, "Esc changed the printer")
    stop(app)


def test_certificate(printer):
    """A changed certificate needs the user, and Trust and connect trusts only the one of the warning."""
    now = bambu_cam.load_config()
    old, seen = {**now, "cert_sha256": "0" * 64}, now["cert_sha256"]
    bambu_cam.save_config(old)
    app, setup = start(old)
    setup.go.click()
    wait("the warning", lambda: setup.phase == "failed")
    check(setup.error == "cert" and setup.trusted == seen, f"{setup.error} {setup.trusted}")
    setup.cancel_button.click()
    check(bambu_cam.load_config() == old, "Cancel changed the certificate")

    app.edit_printer()
    setup = app.widget.page
    setup.fail("cert", "1" * 64)  # the warning was about another certificate
    setup.go.click()
    wait("the second warning", lambda: setup.phase == "failed")
    check(setup.error == "cert" and setup.trusted == seen, "it trusts a certificate that nobody saw")
    setup.go.click()
    wait("the camera window", lambda: app.widget.page is None)
    check(bambu_cam.load_config()["cert_sha256"] == seen, "the certificate is not saved")

    app.edit_printer()
    setup = app.widget.page
    setup.fail("slow")
    setup.save_button.click()
    check(bambu_cam.load_config()["cert_sha256"] == seen and app.widget.page is None, "the save lost the certificate")
    app.edit_printer()
    setup = app.widget.page
    setup.fail("cert", "3" * 64)
    setup.go.click()  # the user trusts it, and then the test stops for another reason
    setup.on_timeout()
    check(setup.known_certificate() == "3" * 64, "Trust and connect is forgotten")
    setup.printer.setEditText("127.0.0.92")
    check(setup.known_certificate() == "", "another address must keep a certificate")
    setup.fail("answer")
    setup.save_button.click()
    check("cert_sha256" not in bambu_cam.load_config(), "another address keeps the certificate")
    stop(app)


def test_broken_from_camera():
    """The button on the camera window opens the setup at the thing to correct."""
    cfg = {"ip": "127.0.0.93", "access_code": CODE, "model": "p1"}
    app = bambu_cam.App(tl.QAPP, cfg)
    app.clock.stop()
    app.show()
    pause(0.05)  # until the window is active
    w = app.widget
    w._stop_camera()
    w.stream = bambu_cam.Stream(cfg)  # it does not run
    w.link, w.why = "lost", "code"
    w.sync()
    w.fix_button.click()
    check(w.page.error == "code" and focus(w.page) == "code", f"{w.page.error}")
    w.close_page()
    w.why, w.seen_certificate = "cert", "2" * 64
    w.fix_button.click()
    check(w.page.trusted == "2" * 64 and w.page.go.text() == "Trust and connect", w.page.go.text())
    w.stream = None
    stop(app)


def test_a1_model():
    """The a1 setting opens the camera stream of the A1 series, and the setup saves it for an A1."""
    stream = bambu_cam.Stream({"ip": P1S["ip"], "access_code": CODE, "model": "a1"})
    frames = []
    stream.frame.connect(lambda img, jpg: frames.append(jpg))
    stream.start()
    wait("a picture from the a1 setting", lambda: frames)
    stream.stop()
    stream.wait()

    subject_cn = bambu_cam.subject_cn
    bambu_cam.subject_cn = lambda der: A1["serial"]  # the simulated printer has the certificate of a P1S
    try:
        app, setup = start({"ip": P1S["ip"], "access_code": CODE, "model": "p1"})
        setup.go.click()
        wait("the camera window", lambda: app.widget.page is None)
        check(bambu_cam.load_config()["model"] == "a1", f"the setup saved {bambu_cam.load_config()['model']}")
        stop(app)
    finally:
        bambu_cam.subject_cn = subject_cn


def main():
    bambu_cam.QSystemTrayIcon.isSystemTrayAvailable = staticmethod(lambda: True)
    try:
        printer = None
        for test in (test_slicer_codes, test_first_start, test_codes, test_show_code, test_errors, test_certificate, test_broken_from_camera, test_a1_model):
            printer = test(printer) if test is test_certificate else test() or printer
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
