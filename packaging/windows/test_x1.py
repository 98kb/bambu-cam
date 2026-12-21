"""Test the X1 camera path of the installed app against a simulated X1.

MediaMTX plays the printer: RTSPS on 127.0.0.1:322 with a self-signed certificate and the
printer's user name, access code and stream path. It sends H.264 video of four colour fields.
The test passes when the app shows the four fields on the screen, and no console window opens.

Usage: test_x1.py <mediamtx> <ffmpeg> <screenshot.png> <app command...>
Needs PySide6 and openssl. On Linux, use it to check the test itself.
"""
import ctypes
import hashlib
import json
import os
import ssl
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtGui import QGuiApplication, QImage

WINDOWS = sys.platform == "win32"
CODE = "12345678"
SIZE = "640x360"  # of one field
# Layout: top left, top right, bottom left, bottom right
FIELDS = {"red": (255, 0, 0), "lime": (0, 255, 0), "magenta": (255, 0, 255), "yellow": (255, 255, 0)}
CONSOLES = ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS")
NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}


def console_windows():
    """Handles of the visible console windows."""
    if not WINDOWS:
        return set()
    from ctypes import wintypes
    user32, found = ctypes.WinDLL("user32"), set()

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(wintypes.HWND(hwnd), name, 256)
        if name.value in CONSOLES and user32.IsWindowVisible(wintypes.HWND(hwnd)):
            found.add(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    return found


def check_console_detection(ffmpeg):
    """The no-console check means nothing if this test cannot see a console window."""
    before = console_windows()
    proc = subprocess.Popen([ffmpeg, "-re", "-f", "lavfi", "-i", "color", "-f", "null", "-"],
                            creationflags=subprocess.CREATE_NEW_CONSOLE)
    try:
        wait("a console window in the control check", lambda: console_windows() - before, 20)
    finally:
        proc.kill()
        proc.wait()
    wait("the control console to close", lambda: not console_windows() - before, 20)


def wait(what, ready, seconds):
    deadline = time.monotonic() + seconds
    while not ready():
        if time.monotonic() > deadline:
            sys.exit(f"FAIL: no {what} in {seconds} s")
        time.sleep(0.2)


def shows_fields(image):
    """True when the four colours are on the screen in the layout that the printer sends."""
    image = image.convertToFormat(QImage.Format_RGB888)
    data, stride, step = bytes(image.constBits()), image.bytesPerLine(), 4
    seen = {name: [0, 0, 0] for name in FIELDS}  # samples, sum of x, sum of y
    for y in range(0, image.height(), step):
        for x in range(0, image.width(), step):
            pixel = data[y * stride + x * 3:y * stride + x * 3 + 3]
            for name, colour in FIELDS.items():
                if all(abs(a - b) < 70 for a, b in zip(pixel, colour)):
                    seen[name][0] += 1
                    seen[name][1] += x
                    seen[name][2] += y
    if any(n < 300 for n, _, _ in seen.values()):  # a field of the 480 px widget has about 2000
        return False
    (rx, ry), (gx, gy), (mx, my), (yx, yy) = ((sx / n, sy / n) for n, sx, sy in seen.values())
    return max(rx, mx) < min(gx, yx) and max(ry, gy) < min(my, yy)


def main(mediamtx, ffmpeg, screenshot, *app):
    qapp = QGuiApplication([])
    tmp = Path(tempfile.mkdtemp())
    cert, key = tmp / "cert.pem", tmp / "key.pem"
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                    "-subj", "/CN=simulated-x1", "-keyout", key, "-out", cert],
                   check=True, stderr=subprocess.DEVNULL)
    # JSON is valid YAML. Port 8554 is only for the video source.
    (tmp / "printer.yml").write_text(json.dumps({
        "rtspEncryption": "optional", "rtspTransports": ["tcp"],
        "rtspAddress": "127.0.0.1:8554", "rtspsAddress": "127.0.0.1:322",
        "rtspServerKey": str(key), "rtspServerCert": str(cert),
        "rtmp": False, "hls": False, "webrtc": False, "srt": False, "moq": False,
        "authInternalUsers": [
            {"user": "source", "pass": "source", "permissions": [{"action": "publish"}]},
            {"user": "bblp", "pass": CODE, "permissions": [{"action": "read"}]}],
        "paths": {"streaming/live/1": {}}}))
    config = tmp / ("bambu-cam" if WINDOWS else ".config/bambu-cam")
    config.mkdir(parents=True)
    pin = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).hexdigest()
    (config / "config.toml").write_text(
        f'ip = "127.0.0.1"\naccess_code = "{CODE}"\nmodel = "x1"\ncert_sha256 = "{pin}"\n')

    env = {**os.environ, "HOME": str(tmp), "APPDATA": str(tmp),
           "XDG_RUNTIME_DIR": str(tmp)}  # apart from the config and instance of the user
    if WINDOWS:
        check_console_detection(ffmpeg)
        env["PATH"] = os.environ["SystemRoot"] + r"\System32"  # only the bundled ffmpeg is left
    inputs = [a for name in FIELDS for a in ("-re", "-f", "lavfi", "-i", f"color={name}:s={SIZE}:r=15")]
    consoles, opened, running = console_windows(), set(), []
    log = open(tmp / "log.txt", "wb")
    out = {"stdout": log, "stderr": log}
    try:
        running.append(subprocess.Popen([mediamtx, tmp / "printer.yml"], **out, **NO_WINDOW))
        time.sleep(2)
        running.append(subprocess.Popen(
            [ffmpeg, "-loglevel", "error", *inputs,
             "-filter_complex", "[0][1]hstack[a];[2][3]hstack[b];[a][b]vstack,format=yuv420p",
             "-c:v", "libopenh264" if WINDOWS else "libx264", "-g", "15", "-b:v", "1M", "-f", "rtsp",
             "-rtsp_transport", "tcp", "rtsp://source:source@127.0.0.1:8554/streaming/live/1"],
            **out, **NO_WINDOW))
        time.sleep(3)
        running.append(subprocess.Popen(app, env=env, **out))

        def ready():
            opened.update(console_windows() - consoles)
            for proc in running:
                if proc.poll() is not None:
                    sys.exit(f"FAIL: {proc.args[0]} stopped with exit code {proc.returncode}")
            image = qapp.primaryScreen().grabWindow(0).toImage()
            image.save(screenshot)
            return shows_fields(image)

        wait("camera picture on the screen", ready, 60)
        print("OK: the app shows the video of the simulated X1")
        if opened:
            sys.exit("FAIL: a console window opened")
        if WINDOWS:
            print("OK: no console window opened")
    finally:
        for proc in reversed(running):
            proc.kill()
            proc.wait()
        log.close()
        print((tmp / "log.txt").read_text(errors="replace"))


if __name__ == "__main__":
    main(*sys.argv[1:])
