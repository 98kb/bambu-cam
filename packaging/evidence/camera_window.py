"""Evidence recipe: the camera window with a print, at rest, without a connection, with a possible
failure, and at its smallest size. evidence.py runs it; the camera picture is an example."""
import time

from stage import OLD, bambu_cam, end, grab, live, point, refresh, start

app = start()
w = app.widget


def still(name, pointed=False):
    point(w, pointed)
    grab(name, w.geometry())


def lose(why, keep_picture=True):
    """The connection to the camera and to the printer stops."""
    if not keep_picture:
        w.image = None
    if OLD:
        w.text = {"answer": "Printer not reachable", "code": "Wrong access code"}[why]
    else:
        w.link, w.why, w.data, w.trying, w.next_try = "lost", why, False, False, time.monotonic() + 8.2
    w._rebuild()
    refresh(w)


live(app)
still("1-rest")
still("2-pointer", True)
w.set_failure(bambu_cam.FAILURES["spaghetti"])
still("3-possible-failure")
w.set_width(bambu_cam.MIN_W)
still("4-smallest-failure")
w.set_failure("")
still("5-smallest-pointer", True)
w.set_width(480)
live(app, {**app.widget.printer, "gcode_state": "FAILED"}, "failed-print")
still("6-print-failed")
live(app)
lose("answer")
still("7-connection-lost", True)
lose("code", keep_picture=False)
still("8-code-rejected")
end()
