"""Evidence recipe: the first start and the printer settings: the search, a found printer, the test,
and the errors. evidence.py runs it. The printer and its address are examples."""
from stage import CFG, OLD, bambu_cam, end, grab, picture, show_window, start

FOUND = {"ip": CFG["ip"], "serial": "01P00A000000000", "name": "P1S"}
bambu_cam.slicer_access_codes = lambda: {FOUND["serial"]: CFG["access_code"] if OLD else (CFG["access_code"], "Bambu Studio")}

if OLD:
    show_window("1-first-start", bambu_cam.SetupDialog())
    setup = bambu_cam.SetupDialog()
    setup.on_found(FOUND)
    show_window("2-found", setup)
    setup = bambu_cam.SetupDialog(CFG)
    setup.on_probe_done(False, "The printer rejected this access code.", bambu_cam.QImage(), "p1")
    show_window("5-code-rejected", setup)
    end()

app = start(None)
w = app.widget


def still(name):
    grab(name, w.geometry())


setup = w.page
still("1-first-start")
setup.on_found(FOUND)
setup.on_searched()
still("2-found")
setup.phase = "busy"
setup.sync()
still("3-connecting")
setup.phase, setup.image = "done", picture()
setup.sync()
still("4-connected")
w.close_page()
w.cfg = CFG
app.edit_printer()
setup = w.page
setup.on_searched()
setup.fail("code")
still("5-code-rejected")
setup.fail("cert", "0" * 64)
still("6-certificate-changed")
end()
