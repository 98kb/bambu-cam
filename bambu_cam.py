#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["PySide6-Essentials==6.12.1"]
# ///
"""Floating, draggable, always-on-top camera widget for Bambu Lab printers.

Config: ~/.config/bambu-cam/config.toml, on Windows %APPDATA%\\bambu-cam\\config.toml
(written by the setup window)
    ip = "192.168.1.50"
    access_code = "12345678"
    model = "auto"   # auto | x1 (RTSP :322) | p1 (JPEG :6000, also A1)
    cert_sha256 = "…" # printer TLS certificate, pinned at the first connection

Controls: drag = move, wheel = resize, double-click = toggle size,
hover = glass toolbar (lamp, keep on top, size, close) and printer status (MQTT :8883),
right-click or tray icon = full menu, Esc = hide to tray.
Timelapse: with a mode set in the menu, each print gives a video in the Videos folder.
On the A1 and A1 mini, Steady bed picks (or moves) frames so that the bed stays still.
Print watcher: a downloaded detector, or a model that the user connects, checks the camera
picture during a print (watcher.toml, next to config.toml).
Only one instance runs; launching again shows the widget, or restarts it after an update.
Updates: a release build asks GitHub for the latest release at the start and once a day
(the menu turns this off); on Windows the menu installs it, on Linux apt does.
On Wayland it runs through XWayland; set QT_QPA_PLATFORM=wayland to opt out.
"""

import base64
import collections
import concurrent.futures
import contextlib
import ctypes
import ctypes.util
import errno
import getpass
import hashlib
import http.client
import io
import ipaddress
import itertools
import json
import math
import operator
import os
import platform
import re
import select
import shutil
import socket
import ssl
import statistics
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import shiboken6
from PySide6.QtCore import (QBuffer, QByteArray, QEasingCurve, QIODevice, QMargins, QPointF, QRect,
                            QRectF, QSettings, QSize, QStandardPaths, Qt, QThread, QTimer, QUrl,
                            QVariantAnimation, Signal)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import (QAction, QActionGroup, QColor, QDesktopServices, QFont, QFontMetricsF, QIcon,
                           QImage, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                           QRadialGradient)
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QGraphicsBlurEffect,
                               QGraphicsPixmapItem, QGraphicsScene, QHBoxLayout, QLabel,
                               QLineEdit, QMenu, QMessageBox, QPushButton, QSystemTrayIcon,
                               QVBoxLayout, QWidget)

WINDOWS = sys.platform == "win32"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
# %APPDATA% on Windows: per-user and private, as ~/.config is with mode 0700
USER_CONFIG = Path(os.environ["APPDATA"]) if WINDOWS else Path.home() / ".config"
CONFIG = USER_CONFIG / "bambu-cam/config.toml"
WATCHER = CONFIG.with_name("watcher.toml")
AUTOSTART = USER_CONFIG / "autostart/bambu-cam.desktop"
WINDOWS_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
WINDOWS_THEME_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
SIZES = (("Small", 320), ("Medium", 480), ("Large", 960))
LEVELS = ("Off", "Subtle", "Medium", "Strong")
TIMELAPSE_MENU = (("Off", "off"), ("Same length", "same"), ("Longer for longer prints", "longer"))
# per level: radial falloff start, corner alpha, band alpha, band height
SHADOWS = (None, (0.50, 70, 34, 0.14), (0.42, 110, 55, 0.18), (0.35, 150, 80, 0.22))
GRAIN = (0.0, 0.04, 0.07, 0.10)  # overlay opacity per level
ASPECT = 16 / 9
MIN_W, MAX_W = 240, 1920
HIDDEN_GAP = 1  # seconds between two pictures while the widget is hidden


# ---------- stream sources: each yields JPEG bytes ----------

def port_open(ip, port, timeout=2.0):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


class CertificateChanged(ConnectionError):
    pass


PIN_LOCK = threading.Lock()


def pin_trust(cfg, persist=True):
    """Trust on first use: remember the printer's first certificate in `cfg`, then accept
    only that one. The check runs before the access code is sent."""
    def trust(der):
        fp = hashlib.sha256(der).hexdigest()
        with PIN_LOCK:
            pinned = cfg.get("cert_sha256")
            if not pinned:
                cfg["cert_sha256"] = fp
                if persist:
                    save_config(cfg)
            elif fp != pinned:
                raise CertificateChanged("printer certificate changed, open Printer settings")
    return trust


def printer_tls(ip, port, trust, on_close, timeout=10):
    """TLS socket to the printer whose certificate `trust` accepted."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # printers use their own CA; `trust` pins the certificate
    raw = socket.create_connection((ip, port), timeout=timeout)
    on_close(lambda: raw.shutdown(socket.SHUT_RDWR))
    try:
        s = ctx.wrap_socket(raw, server_hostname=ip)
        trust(s.getpeercert(binary_form=True) or b"")
        return s
    except BaseException:
        raw.close()
        raise


def p1_frames(connect, code, stop, on_close):
    """P1/A1 proprietary stream: TLS on :6000, 80-byte auth, 16-byte header + JPEG."""
    auth = struct.pack("<IIII", 0x40, 0x3000, 0, 0)
    auth += b"bblp".ljust(32, b"\0") + code.encode().ljust(32, b"\0")
    got_frame = False

    with connect(6000) as s:
        def read(n):
            buf = bytearray()
            while len(buf) < n:
                chunk = s.recv(n - len(buf))
                if not chunk:
                    if not got_frame:  # printer drops bad credentials at once
                        raise PermissionError("access code rejected")
                    raise ConnectionError("stream closed")
                buf += chunk
            return bytes(buf)

        s.sendall(auth)
        while not stop():
            size = struct.unpack_from("<I", read(16))[0]
            if not 0 < size < 16_000_000:
                raise ConnectionError(f"bad frame size {size}")
            jpg = read(size)
            got_frame = True
            if jpg[:2] == b"\xff\xd8":
                yield jpg


def relay(a, b):
    """Copy bytes both ways between two sockets until one side closes. One thread
    owns both sockets, because a TLS socket must not be used from two threads."""
    try:
        while True:
            ready = [s for s in (a, b) if getattr(s, "pending", lambda: 0)()]
            ready = ready or select.select([a, b], [], [])[0]
            for src in ready:
                # A readable TLS socket can hold no data for us, only a session ticket (TLS 1.3).
                # A blocking read would then wait for video that ffmpeg has not requested yet.
                src.settimeout(0)
                try:
                    chunk = src.recv(65536)
                except (ssl.SSLWantReadError, BlockingIOError):
                    continue
                finally:
                    src.settimeout(None)
                if not chunk:
                    return
                (b if src is a else a).sendall(chunk)
    except OSError:
        pass
    finally:
        for s in (a, b):
            s.close()


def x1_frames(connect, code, stop, on_close):
    """X1 RTSPS on :322, transcoded to MJPEG by ffmpeg. The app owns the pinned TLS
    connection and relays it on localhost. ffmpeg reads the URL with the access code
    from a private file, so the code is not in its command line."""
    printer = connect(322)
    printer.settimeout(None)
    server = socket.create_server(("127.0.0.1", 0))
    server.settimeout(10)
    proc = None

    def close():
        if proc:
            proc.kill()
        for s in (server, printer):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def remove_playlist():
        if playlist:
            with contextlib.suppress(OSError):  # Windows: ffmpeg still has it open, retried at the end
                os.unlink(playlist)

    on_close(close)
    playlist = None
    try:
        url = f"rtsp://bblp:{code}@127.0.0.1:{server.getsockname()[1]}/streaming/live/1"
        fd, playlist = tempfile.mkstemp(".ffconcat", dir=os.environ.get("XDG_RUNTIME_DIR"))
        try:
            with os.fdopen(fd, "w") as f:  # mode 0600
                f.write("ffconcat version 1.0\nfile '%s'\noption rtsp_transport tcp\n"
                        "option fflags nobuffer\n" % url.replace("'", "'\\''"))
            proc = subprocess.Popen(
                ["ffmpeg", "-loglevel", "error", "-flags", "low_delay", "-f", "concat",
                 "-safe", "0", "-protocol_whitelist", "file,rtsp,tcp,udp", "-i", playlist,
                 "-an", "-c:v", "mjpeg", "-q:v", "4", "-f", "image2pipe", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=NO_WINDOW)
            client, _ = server.accept()  # ffmpeg reads the whole playlist before it connects
        finally:
            server.close()
            remove_playlist()
        client.settimeout(None)
        threading.Thread(target=relay, args=(client, printer), daemon=True).start()
        buf = bytearray()
        while not stop():
            chunk = proc.stdout.read1(65536)
            if not chunk:
                raise ConnectionError("ffmpeg exited")
            buf += chunk
            while True:
                start = buf.find(b"\xff\xd8")
                end = buf.find(b"\xff\xd9", start + 2) if start >= 0 else -1
                if end < 0:
                    break
                yield bytes(buf[start:end + 2])
                del buf[:end + 2]
    finally:
        close()
        if proc:
            proc.wait()
        printer.close()
        remove_playlist()


class Stream(QThread):
    frame = Signal(QImage, object)  # the picture, and its JPEG bytes
    status = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.min_gap = 0  # seconds between two pictures
        self._stop = False
        self._closer = None

    def _set_closer(self, fn):
        self._closer = fn

    def stop(self):
        """Ask the thread to end and unblock any pending read."""
        self._stop = True
        try:
            if self._closer:
                self._closer()
        except OSError:
            pass

    def run(self):
        ip, code = self.cfg["ip"], str(self.cfg["access_code"])
        model = self.cfg.get("model", "auto").lower()
        trust = pin_trust(self.cfg)
        backoff, last = 1, -math.inf
        while not self._stop:
            try:
                if model == "auto":
                    self.status.emit("Detecting printer…")
                    model = "x1" if port_open(ip, 322) else "p1"
                source = x1_frames if model == "x1" else p1_frames
                self.status.emit("Connecting…")
                connect = lambda port: printer_tls(ip, port, trust, self._set_closer)
                for jpg in source(connect, code, lambda: self._stop, self._set_closer):
                    if time.monotonic() - last < self.min_gap:
                        continue
                    img = QImage.fromData(jpg, "JPG")
                    if not img.isNull():
                        last = time.monotonic()
                        self.frame.emit(img, jpg)
                        backoff = 1
            except Exception as e:  # reconnect on any stream failure
                if self._stop:
                    break
                self.status.emit(f"Offline: {e}  · retry in {backoff}s")
                for _ in range(backoff * 10):
                    if self._stop:
                        return
                    time.sleep(0.1)
                backoff = min(backoff * 2, 30)


# ---------- printer status: minimal MQTT 3.1.1 client (QoS 0) ----------

def _mqtt_packet(kind, body):
    n, length = len(body), bytearray()
    while True:
        n, digit = divmod(n, 128)
        length.append(digit | (0x80 if n else 0))
        if not n:
            return bytes([kind]) + bytes(length) + body


def _mqtt_str(b):
    return struct.pack(">H", len(b)) + b


MAX_PACKET = 1 << 20  # a full report is about 10 KB


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _lights(v):
    return isinstance(v, list) and all(isinstance(x, dict) for x in v)


def _text(v):
    return isinstance(v, str)


REPORT_FIELDS = {  # the report fields the app reads, with their checks
    "gcode_state": _text, "subtask_name": _text,
    "task_id": _text, "subtask_id": _text, "gcode_start_time": _text,
    "nozzle_temper": _number, "nozzle_target_temper": _number,
    "bed_temper": _number, "bed_target_temper": _number,
    "mc_percent": _number, "mc_remaining_time": _number, "lights_report": _lights,
    "stg_cur": _number,
}


def clean_report(part):
    """Only the fields the app reads, and only with valid types; the printer is untrusted."""
    return {k: v for k, v in part.items() if k in REPORT_FIELDS and REPORT_FIELDS[k](v)}


def printer_reports(connect, code, serial, stop, outbox, heard, keepalive=30):
    """Yield the `print` dict of each report the printer publishes on :8883.
    Commands queued in `outbox` (deque of dicts) are published from this thread.
    `heard()` is called for each other packet, such as a keepalive reply."""
    with connect(8883) as s:
        last_rx = last_tx = time.monotonic()

        def send(kind, body):
            nonlocal last_tx
            s.sendall(_mqtt_packet(kind, body))
            last_tx = time.monotonic()

        def read(n):
            nonlocal last_rx
            buf = bytearray()
            while len(buf) < n:
                while outbox:
                    send(0x30, request + json.dumps(outbox.popleft()).encode())
                try:
                    chunk = s.recv(n - len(buf))
                except TimeoutError:
                    if stop():
                        raise ConnectionError("stopped")
                    now = time.monotonic()
                    if now - last_rx > keepalive * 2:
                        raise ConnectionError("no reply")
                    if now - last_tx > keepalive:
                        send(0xC0, b"")  # PINGREQ
                    continue
                if not chunk:
                    raise ConnectionError("closed")
                buf += chunk
                last_rx = time.monotonic()
            return bytes(buf)

        def packet():
            kind, size = read(1)[0], 0
            for shift in range(0, 28, 7):  # MQTT: at most 4 length bytes
                b = read(1)[0]
                size |= (b & 0x7F) << shift
                if not b & 0x80:
                    break
            else:
                raise ConnectionError("bad packet length")
            if size > MAX_PACKET:
                raise ConnectionError("packet too large")
            return kind >> 4, read(size)

        request = _mqtt_str(f"device/{serial}/request".encode())
        s.settimeout(0.25)  # also how fast queued commands go out
        send(0x10, _mqtt_str(b"MQTT") + b"\x04\xc2" + struct.pack(">H", keepalive)
             + _mqtt_str(f"bambu-cam-{os.getpid()}".encode())
             + _mqtt_str(b"bblp") + _mqtt_str(code.encode()))
        kind, body = packet()
        if kind != 2 or len(body) < 2 or body[1] != 0:  # CONNACK
            raise PermissionError("access code rejected")
        send(0x82, b"\x00\x01" + _mqtt_str(f"device/{serial}/report".encode()) + b"\x00")
        outbox.appendleft({"pushing": {"sequence_id": "0", "command": "pushall"}})
        while not stop():
            kind, body = packet()
            if kind != 3:  # PUBLISH (QoS 0: topic, then payload)
                heard()
                continue
            topic_len = struct.unpack_from(">H", body)[0]
            try:
                report = json.loads(body[2 + topic_len:])
            except ValueError:
                continue
            if isinstance(report, dict) and isinstance(report.get("print"), dict):
                yield clean_report(report["print"])


class Status(QThread):
    """Keeps the merged printer report; the printer sends partial updates after the first."""
    report = Signal(dict)
    contact = Signal()  # a packet that is not a report, such as a keepalive reply

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self._stop = False
        self._closer = None
        self.outbox = collections.deque()

    def _set_closer(self, fn):
        self._closer = fn

    def stop(self):
        self._stop = True
        try:
            if self._closer:
                self._closer()
        except OSError:
            pass

    def set_light(self, on):
        self.outbox.append({"system": {
            "sequence_id": "0", "command": "ledctrl", "led_node": "chamber_light",
            "led_mode": "on" if on else "off", "led_on_time": 500, "led_off_time": 500,
            "loop_times": 0, "interval_time": 0}})

    def run(self):
        ip, code = self.cfg["ip"], str(self.cfg["access_code"])
        trust = pin_trust(self.cfg)
        serial, backoff = None, 1
        while not self._stop:
            try:
                serial = serial or (printer_identity(ip) or (None,))[0]
                if not serial:
                    raise ConnectionError("no serial")
                state = {"_model": model_name(serial), "_session": time.monotonic()}
                connect = lambda port: printer_tls(ip, port, trust, self._set_closer)
                for part in printer_reports(connect, code, serial, lambda: self._stop, self.outbox,
                                            self.contact.emit):
                    state.update(part)
                    self.report.emit(dict(state))
                    backoff = 1
            except Exception:  # reconnect on any failure; the widget keeps the last report
                if self._stop:
                    break
                for _ in range(backoff * 10):
                    if self._stop:
                        return
                    time.sleep(0.1)
                backoff = min(backoff * 2, 60)


ACTIVE = {"PREPARE", "RUNNING", "PAUSE"}
ENDED = ("FINISH", "FAILED")
STATES = {"IDLE": "Idle", "PREPARE": "Preparing", "RUNNING": "Printing", "PAUSE": "Paused",
          "FINISH": "Finished", "FAILED": "Error"}


def light_on(report):
    """Chamber light state, or None when the printer has not reported it."""
    for light in report.get("lights_report") or ():
        if light.get("node") == "chamber_light":
            return light.get("mode") == "on"
    return None


def temps(report):
    """[(kind, '220°', heating)] for the nozzle and the bed."""
    out = []
    for kind in ("nozzle", "bed"):
        now = report.get(f"{kind}_temper")
        if isinstance(now, (int, float)):
            out.append((kind, f"{round(now)}°", (report.get(f"{kind}_target_temper") or 0) > 0))
    return out


def remaining_text(minutes):
    h, m = divmod(max(0, int(minutes or 0)), 60)
    return f"{h}h {m}m left" if h else f"{m}m left" if m else ""


# ---------- timelapse ----------

FPS = 30
SAME_LENGTH = 30 * FPS  # frames in a "Same length" video
MODES = {"same": 2, "longer": 10}  # seconds of printing between two frames, at the start of a video
STATUS_LIMIT = 30 * 60  # seconds without a report until a video is complete
STEP_LIMIT = 5  # seconds that one tick can count; a longer step is time that the computer slept
# What tells a print from the next one. Not every printer sends all of them.
PRINT_FIELDS = ("subtask_name", "task_id", "subtask_id", "gcode_start_time", "mc_percent")


class PrintIdentity:
    """The print that the app saw last: its PRINT_FIELDS, their connection, and those it did not
    yet compare on this connection."""

    def __init__(self):
        self._known, self._session, self._unchecked = {}, None, set()

    def start(self, report):
        """From now on, the print in this report is the known one."""
        self._known, self._session, self._unchecked = {}, report.get("_session"), set()
        self.same(report)

    def same(self, report):
        """False when a new connection shows another print than the known one. While connected,
        the states show its end. The first reports of a connection can be partial, so each field
        is compared when it first has a value."""
        if report.get("_session") != self._session:
            self._session, self._unchecked = report.get("_session"), set(PRINT_FIELDS)
        for key in PRINT_FIELDS:
            new, old = report.get(key), self._known.get(key)
            if new in (None, "", "0"):  # not known; local prints have the ID "0"
                continue
            if key in self._unchecked and old is not None and (
                    new < old if key == "mc_percent" else new != old):
                return False
            self._unchecked.discard(key)
            self._known[key] = new
        return True


# Steady bed: on the A1 and A1 mini the bed moves front to back, so the object shakes in a video.
STEADY_MENU = (("Off", "off"), ("Pick frames", "pick"), ("Move frames", "move"))
STEADY_MODES = tuple(key for _, key in STEADY_MENU)
STEADY_MODELS = ("A1", "A1 mini")  # the other models move the bed only down
TRACK_WIDTH = 64  # pixels across the small gray picture that the bed tracker reads
AVERAGE = 0.05  # weight of a new picture in the running averages of the picture and its change
WARMUP = 20  # pictures until the running averages are good enough
MOVING = 6  # mean change, in gray levels, of a pixel that shows a moving part
MOVING_PART = (0.05, 0.6)  # least and most part of an anchor picture that moves; more is a change of light
FOUND = 0.7  # the best match must cost less than this part of the median match
ANCHOR_AGE = 5 * 60  # seconds of printing until the tracker takes a newer anchor picture
FAR = 0.06  # part of the frame width: a bed farther than this from the reference is far
RECENT = 2 * 60  # seconds of printing in the median that shows the working area
SWITCH = 3 * 60  # seconds of printing in another working area until the reference moves there


def small_gray(jpg):
    """The JPEG as rows of gray bytes, TRACK_WIDTH wide, or None. libjpeg decodes it at a small size."""
    buffer = QBuffer()
    buffer.setData(QByteArray(jpg))
    buffer.open(QIODevice.ReadOnly)
    reader = QImageReader(buffer, b"JPG")
    size = reader.size()
    if not size.isValid() or size.width() < TRACK_WIDTH:
        return None
    w, h = TRACK_WIDTH, max(8, round(TRACK_WIDTH * size.height() / size.width()))
    reader.setScaledSize(QSize(w, h))
    image = reader.read()
    if image.isNull():
        return None
    image = image.convertToFormat(QImage.Format_Grayscale8)
    data, line = bytes(image.constBits()), image.bytesPerLine()
    return [data[y * line:y * line + w] for y in range(h)]


def halved(rows):
    """Rows of half the width and height: the mean of each 2 x 2 block."""
    out = []
    for a, b in zip(rows[0::2], rows[1::2]):
        pairs = list(map(operator.add, a, b))
        out.append([(p + q) // 4 for p, q in zip(pairs[0::2], pairs[1::2])])
    return out


def runs(mask):
    """For each row of a 0/1 mask, the (start, end) of each run of ones."""
    out = []
    for row in mask:
        edges = [x for x in range(1, len(row)) if row[x] != row[x - 1]]
        cuts = ([0] if row[0] else []) + edges + ([len(row)] if row[-1] else [])
        out.append(list(zip(cuts[0::2], cuts[1::2])))
    return out


def mismatch(rows, anchor, spans, sx, sy):
    """Mean difference between the rows and the anchor moved by (sx, sy), over the moving parts
    of the anchor (its spans). Infinite when they do not overlap."""
    h, w = len(rows), len(rows[0])
    total = weight = 0
    sub = operator.sub
    for y in range(max(0, -sy), min(h, h - sy)):
        row, base = rows[y + sy], anchor[y]
        for a, b in spans[y]:
            a, b = max(a, -sx), min(b, w - sx)
            if a < b:
                total += sum(map(abs, map(sub, row[a + sx:b + sx], base[a:b])))
                weight += b - a
    return total / weight if weight else math.inf


def parabola(left, mid, right):
    """Where a parabola through three equally spaced costs has its least value, from -0.5 to 0.5."""
    bend = left - 2 * mid + right
    return max(-0.5, min(0.5, (left - right) / (2 * bend))) if bend > 0 else 0.0


class BedTracker:
    """Where the bed is in a camera picture. Running averages of each pixel and of its change tell
    the moving parts (the bed, the object, the head) from the fixed printer in an anchor picture.
    The tracker finds the shift that best matches those parts of the anchor to a new picture, so a
    bed that stands still is found too. Positions are parts of the frame width, across and down."""

    def __init__(self):
        self._average = self._change = None
        self._seen = 0
        self._anchor = None  # the picture levels of the anchor, as measure() makes them
        self._offset = (0.0, 0.0)  # the position of the anchor picture
        self._anchored = 0.0

    def measure(self, jpg, now):
        """The bed position in this picture, or None when the bed is not found. `now` is in
        seconds of printing."""
        rows = small_gray(jpg)
        if rows is None:
            return None
        w = len(rows[0])
        pixels = [v for row in rows for v in row]
        if self._average is None or len(self._average) != len(pixels):
            self._average, self._change = [float(v) for v in pixels], [0.0] * len(pixels)
            self._seen, self._anchor = 0, None
        self._change = [c + (abs(v - a) - c) * AVERAGE for v, a, c in zip(pixels, self._average, self._change)]
        self._average = [a + (v - a) * AVERAGE for v, a in zip(pixels, self._average)]
        self._seen += 1
        if self._seen < WARMUP:
            return None
        mask = [int(c >= MOVING) for c in self._change]
        least, most = MOVING_PART
        moving = least * len(mask) <= sum(mask) <= most * len(mask)  # a picture that can be an anchor
        if self._anchor is None and not moving:
            return None
        mask = [mask[i:i + w] for i in range(0, len(mask), w)]
        picture = [(rows, runs(mask))]  # the picture and its moving parts, then at half and quarter size
        for _ in range(2):
            rows, mask = halved(rows), [[int(v > 0) for v in row] for row in halved([[4 * m for m in row] for row in mask])]
            picture.append((rows, runs(mask)))
        if self._anchor is None:
            self._anchor, self._offset, self._anchored = picture, (0.0, 0.0), now
            return self._offset
        shift = self._match(picture)
        if shift is None:
            return None
        sx, sy = shift
        position = (self._offset[0] + sx / w, self._offset[1] + sy / w)
        if moving and round(sx) == round(sy) == 0 and now - self._anchored >= ANCHOR_AGE:
            self._anchor, self._offset, self._anchored = picture, position, now
        return position

    def _match(self, picture):
        """The shift in pixels of the full size, or None when no shift matches clearly. A search
        over a large reach at quarter size, refined at half and full size."""
        small = picture[-1][0]
        anchor, spans = self._anchor[-1]
        h, w = len(small), len(small[0])
        reach_x, reach_y = w * 4 // 10, h * 4 // 10
        costs = {(sx, sy): mismatch(small, anchor, spans, sx, sy)
                 for sx in range(-reach_x, reach_x + 1) for sy in range(-reach_y, reach_y + 1)}
        bx, by = min(costs, key=costs.get)
        if costs[(bx, by)] >= FOUND * statistics.median_high(costs.values()):
            return None
        for level in (1, 0):
            near = 2 if level == 0 else 1  # the last search also gives the neighbours for the sub-pixel step
            (rows, _), (anchor, spans) = picture[level], self._anchor[level]
            costs = {(sx, sy): mismatch(rows, anchor, spans, sx, sy)
                     for sx in range(2 * bx - near, 2 * bx + near + 1) for sy in range(2 * by - near, 2 * by + near + 1)}
            cx, cy = 2 * bx, 2 * by
            bx, by = min(costs, key=costs.get)
        mid = costs[(bx, by)]
        dx = parabola(costs[(bx - 1, by)], mid, costs[(bx + 1, by)]) if abs(bx - cx) < 2 else 0.0
        dy = parabola(costs[(bx, by - 1)], mid, costs[(bx, by + 1)]) if abs(by - cy) < 2 else 0.0
        return bx + dx, by + dy


class Window:
    """The camera frames that can stand in for one video frame: those of two capture intervals
    around the time when the frame of a plain video is due."""

    def __init__(self, due, interval):
        self.due, self.end = due, due + interval
        self.number = self.jpg = None  # the frame of a plain video, when it is taken
        # Candidates are (distance, time, JPEG, shift from the reference). The half before the due
        # time is also the half after it of the window before, which can choose one of its frames.
        # A frame of this window must come later than that one, so the half before keeps each near
        # frame that is nearer than all later ones, in time order. The half after it starts after
        # the window before has ended, so it keeps only its nearest frame.
        self.before, self.after = [], None
        self.found = False

    def offer(self, distance, now, jpg, shift):
        self.found = True
        if now > self.due:
            if self.after is None or distance < self.after[0]:
                self.after = (distance, now, jpg, shift)
        elif distance <= FAR:
            while self.before and self.before[-1][0] > distance:
                self.before.pop()
            self.before.append((distance, now, jpg, shift))

    def nearest(self, after):
        """The nearest frame within FAR that comes later than `after`, or None."""
        later = next((c for c in self.before if c[1] > after), None)
        near = [c for c in (later, self.after) if c and c[0] <= FAR]
        return min(near, key=lambda c: c[:2], default=None)


class Clip:
    """The frames of one video: JPEG files in a folder of their own, until the video is saved.
    With a steady mode, each frame of a plain video can have a steadier frame from its window."""

    def __init__(self, folder, mode, name, date, steady="off"):
        self.folder, self.mode, self.name, self.date = folder, mode, name, date
        self.steady = steady  # "off", "pick" or "move"
        self.frames = []
        self.outcomes = {}  # frame number -> (outcome, shift from the reference, has a steady file)
        self.error = ""  # why a frame could not be written
        self.printed = 0.0  # seconds of printing
        self.interval = MODES[mode]
        self._due = 0.0
        self._number = itertools.count()
        self._tracker = BedTracker()
        self._measured = -math.inf  # seconds of printing at the last measurement
        self._recent = collections.deque()  # (seconds of printing, bed position) of the last RECENT seconds
        self.reference = None  # the bed position that the video keeps
        self._away = None  # since when the working area is far from the reference
        self._windows = []
        self._chosen = -math.inf  # the time of the last chosen frame: a frame is used once

    @classmethod
    def load(cls, folder):
        """The clip that an earlier run of the app left, or None."""
        try:
            info = json.loads((folder / "clip.json").read_text(encoding="utf-8"))
            clip = cls(folder, info["mode"], info["name"], info["date"], info.get("steady", "off"))
        except (OSError, ValueError, KeyError, TypeError):
            return None
        clip.frames = sorted(p for p in folder.glob("*.jpg") if p.stem.isdigit())
        with contextlib.suppress(OSError):
            for line in (folder / "steady.jsonl").read_text(encoding="utf-8").splitlines():
                with contextlib.suppress(ValueError, KeyError, TypeError):
                    entry = json.loads(line)
                    clip.outcomes[int(entry["n"])] = (entry["o"], tuple(entry["s"]) if entry["s"] else None, bool(entry["f"]))
        return clip

    def offer(self, jpg):
        """Keep this frame if it is time for the next one. With a steady mode, also look for the bed."""
        if self.steady != "off":
            self._watch(jpg)
        if self.printed < self._due:
            return
        if self.mode == "same" and len(self.frames) == 2 * SAME_LENGTH:
            for path in self.frames[1::2]:
                path.unlink(missing_ok=True)
                self.steady_path(path).unlink(missing_ok=True)
            self.frames = self.frames[::2]
            self.interval *= 2
        due = self._due
        late = self.printed - self._due >= self.interval  # no picture for a while
        self._due = (self.printed if late else self._due) + self.interval
        number = next(self._number)
        path = self.folder / f"{number:08}.jpg"
        try:
            if not self.frames:
                self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
                (self.folder / "clip.json").write_text(json.dumps(
                    {"mode": self.mode, "name": self.name, "date": self.date, "steady": self.steady}),
                    encoding="utf-8")
            path.write_bytes(jpg)
        except OSError as e:
            self.error = error_text(e)
            with contextlib.suppress(OSError):
                path.unlink(missing_ok=True)
            return
        self.frames.append(path)
        for window in self._windows:
            if window.due == due:
                window.number, window.jpg = number, jpg

    def steady_path(self, path):
        return path.with_name(f"{path.stem}-steady.jpg")

    def _watch(self, jpg):
        """Measure the bed at most once a second, and give the frame to the open windows."""
        now = self.printed
        for window in [w for w in self._windows if now > w.end]:
            self._close(window)
        if now >= self._due - self.interval and not any(w.due == self._due for w in self._windows):
            self._windows.append(Window(self._due, self.interval))
        if now - self._measured < 1:
            return
        self._measured = now
        position = self._tracker.measure(jpg, now)
        if position is None or not self._follow(now, position):
            return
        shift = (position[0] - self.reference[0], position[1] - self.reference[1])
        for window in self._windows:
            window.offer(math.hypot(*shift), now, jpg, shift)

    def _follow(self, now, position):
        """Update the reference with a found bed position. False while there is no reference yet.
        The reference moves only when the bed works in another area for SWITCH seconds."""
        self._recent.append((now, position))
        while self._recent[0][0] < now - RECENT:
            self._recent.popleft()
        middle = tuple(statistics.median_high(p[i] for _, p in self._recent) for i in (0, 1))
        if self.reference is None:
            if len(self._recent) >= 10:
                self.reference = middle
            return self.reference is not None
        if math.dist(middle, self.reference) <= FAR:
            self._away = None
        elif self._away is None:
            self._away = now
        elif now - self._away >= SWITCH:
            self.reference, self._away = middle, None
        return True

    def _close(self, window):
        """Decide the frame of a window: the nearest bed, a far bed (drop it) or none found."""
        self._windows.remove(window)
        if window.number is None:
            return
        path = self.folder / f"{window.number:08}.jpg"
        if not path.exists():  # thinned out
            return
        near = window.nearest(self._chosen)
        outcome, shift, own = ("far" if window.found else "keep"), None, False
        if near:
            _, self._chosen, jpg, shift = near
            outcome, own = "pick", jpg is not window.jpg
        try:
            if own:
                self.steady_path(path).write_bytes(jpg)
            with open(self.folder / "steady.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"n": window.number, "o": outcome, "s": shift, "f": own}) + "\n")
        except OSError as e:
            self.error = error_text(e)
            return
        self.outcomes[window.number] = (outcome, shift, own)

    def end(self):
        """Decide the open windows with the frames they have."""
        for window in list(self._windows):
            self._close(window)

    def video(self):
        """The frames of the video as (path, shift from the reference or None), and why the video
        is not steady: "" when it is. A video that cannot be steadied is the plain video."""
        plain = self.picked()
        if self.steady == "off":
            return [(path, None) for path in plain], ""
        frames, lost, chosen = [], 0, 0
        for path in plain:
            outcome, shift, own = self.outcomes.get(int(path.stem), ("keep", None, False))
            if outcome == "far":  # the bed works elsewhere for a short time
                continue
            chosen += 1
            if outcome == "keep" and self.steady == "move":
                lost += 1
            elif outcome == "keep":
                frames.append((path, None))
            else:
                frames.append((self.steady_path(path) if own else path, shift if self.steady == "move" else None))
        if 2 * lost > chosen:
            reason = "The bed was hard to see in most pictures."
        elif len(frames) < FPS:
            reason = "Too few steady pictures for a video."
        else:
            return frames, ""
        return [(path, None) for path in plain], reason

    def picked(self):
        """The frames of a plain video."""
        n = len(self.frames)
        if self.mode == "same" and n > SAME_LENGTH:
            return [self.frames[i * n // SAME_LENGTH] for i in range(SAME_LENGTH)]
        return self.frames

    def delete(self):
        shutil.rmtree(self.folder, ignore_errors=True)


class Timelapse:
    """The capture rules: which frame belongs to which video. The caller gives the time, in seconds."""

    def __init__(self, new_clip, done):
        self.new_clip = new_clip  # (mode, name) -> Clip
        self.done = done  # (clip, error): save this clip, or tell the user why there is no video
        self.mode = "off"
        self.steady = "off"  # for a new video of an A1 or A1 mini
        self.clip = None
        self.printing = False
        self._now = 0.0
        self._silent = 0.0  # seconds since the last report
        self._print = PrintIdentity()  # the print of the open video

    def set_mode(self, mode):
        """An open video keeps its mode."""
        self.mode = mode
        if mode == "off":
            self.finish()

    def report(self, report, now):
        self.tick(now)
        self._silent = 0.0
        state = report.get("gcode_state")
        if self.clip and (not self._print.same(report)
                          or state in STATES and state not in ("RUNNING", "PAUSE")):
            self.finish()
        if not self.clip and self.mode != "off" and state == "RUNNING":
            self.clip = self.new_clip(self.mode, report.get("subtask_name", ""))
            if report.get("_model") in STEADY_MODELS:
                self.clip.steady = self.steady
            self._print.start(report)
        if self.clip and state in ("RUNNING", "PAUSE"):
            self.printing = state == "RUNNING"

    def frame(self, jpg, now):
        self.tick(now)
        if self.printing:
            self.clip.offer(jpg)

    def tick(self, now):
        """Call this each second. A longer step is time that the computer slept, and does not count."""
        step, self._now = min(now - self._now, STEP_LIMIT), now
        if not self.clip:
            return
        self._silent += step
        if self.printing:
            self.clip.printed += step
        if self._silent >= STATUS_LIMIT:
            self.finish()

    def finish(self):
        """Complete the open video. One shorter than a second is dropped; that is an error only
        when the print was long enough for more."""
        clip, self.clip, self.printing = self.clip, None, False
        if clip is None:
            return
        clip.end()
        if len(clip.frames) >= FPS:
            self.done(clip, "")
            return
        clip.delete()
        if clip.printed >= FPS * MODES[clip.mode]:
            self.done(clip, clip.error or "The camera gave too few pictures.")


SILENCE_LIMIT = 2 * 60  # seconds without a packet from the printer until contact is lost


class Alerts:
    """The print alert rules: which change of a print the user hears about. The caller gives the
    time, in seconds."""

    def __init__(self, send):
        self.send = send  # (title, text, JPEG or None)
        self._now = 0.0
        self.forget()

    def forget(self):
        """Know no print, as at the start."""
        self.state = None  # the last state of the known print
        self.jpg = None
        self._print = PrintIdentity()
        self._name, self._percent = "", 0
        self._silent = 0.0  # seconds since the last packet
        self._lost = False

    @property
    def active(self):
        return self.state in ACTIVE

    def frame(self, jpg):
        self.jpg = jpg

    def contact(self, now):
        """A packet from the printer, also a keepalive reply."""
        self.tick(now)
        self._silent = 0.0

    def tick(self, now):
        """Call this each second. A longer step is time that the computer slept, and does not count."""
        step, self._now = min(now - self._now, STEP_LIMIT), now
        if not self.active or self._lost:
            return
        self._silent += step
        if self._silent >= SILENCE_LIMIT:
            self._lost = True
            self._alert(self._name, f"Lost contact at {self._percent}%")

    def report(self, report, now):
        self.contact(now)
        state = report.get("gcode_state")
        if state not in STATES:  # a partial first report of a connection
            return
        same = self.state is not None and self._print.same(report)
        if not same:
            self._print.start(report)
        name, percent = self._name, round(report.get("mc_percent") or 0)
        if self._lost:
            self._lost = False
            if same and state in ENDED:
                self._ended(state, percent)
            else:
                self._alert(name, f"Back in contact: {STATES[state]} at {percent}%")
        elif same and state != self.state:
            if state in ENDED and self.active:
                self._ended(state, percent)
            elif state == "PAUSE" and self.active:
                self._alert(name, f"Paused at {percent}%")
        self.state, self._name, self._percent = state, report.get("subtask_name") or "", percent

    def _ended(self, state, percent):
        self._alert(self._name, f"{'Finished' if state == 'FINISH' else 'Failed'} at {percent}%")

    def _alert(self, name, text):
        self.send(name or "Print", text, self.jpg)


# ---------- print watcher ----------

GOOD, DARK = "good", "dark"  # check results that are not a failure
FAILURES = {"spaghetti": "Possible spaghetti", "detached": "Possible detached part"}
QUICK_CHECK = 10  # seconds from a suspect result to the check that confirms it
ALERT_GAP = 5 * 60  # shortest time in seconds between two failure alerts in one print
GOOD_CHECKS = 3  # good checks in a row that end a failure
RETRY = 30  # seconds from a check without an answer to the next one
FAILED_CHECKS = 2  # checks in a row without an answer until the user hears about it
DARK_LEVEL = 20  # a picture with a lower mean, of 255, is too dark to check
PRINTING_STAGES = (None, 0, -1, 255)  # `stg_cur` while the printer prints; others are steps such as a filament change


def is_dark(jpg):
    """Whether the picture is too dark to check."""
    rows = small_gray(jpg)
    return rows is not None and sum(map(sum, rows)) < DARK_LEVEL * len(rows) * len(rows[0])


class Watch:
    """The print watcher rules: when to check a picture, and what the user hears about the results.
    The caller gives the time, in seconds, and runs the checks."""

    def __init__(self, send, interval):
        self.send = send  # (title, text, JPEG or None)
        self.interval = interval  # seconds between two checks
        self.contact_alerts = False  # Print alerts tell the user about a lost contact
        self._now = 0.0
        self._awake = 0.0  # seconds that the computer was awake; all other times count in these
        self.forget()

    def forget(self):
        """Know no print, as at the start."""
        self.state = None
        self._stage = None
        self._print = PrintIdentity()
        self._name, self._percent = "", 0
        self._heard = self._awake  # the last packet from the printer
        self._new_print()

    def _new_print(self):
        self.failure = None  # the kind of the failure that the user sees now
        self.dismissed = False  # the user selected Not a failure
        self._alerted = -math.inf
        self._stopped = self._dark = False  # the user knows about it
        self._no_answer = 0  # checks in a row
        self._next = self._awake
        self._pause()

    def _pause(self):
        """No checks for now. A failure stays until the user or later checks end it."""
        self._picture = self._check = None
        self._suspect = False
        self._good = 0
        self._seen = self._awake  # the last picture

    @property
    def _watching(self):
        return self.state == "RUNNING" and not self.dismissed

    @property
    def _in_contact(self):
        return self._awake - self._heard < SILENCE_LIMIT

    @property
    def active(self):
        """Whether the watcher needs the camera."""
        return self.state in ACTIVE and not self.dismissed

    def dismiss(self):
        """Not a failure: no checks and no messages for the rest of this print."""
        self.failure, self.dismissed = None, True
        self._pause()

    def contact(self, now):
        """A packet from the printer, also a keepalive reply."""
        self.tick(now)
        if not self._in_contact:  # the camera gets time to come back too
            self._seen = self._awake
        self._heard = self._awake

    def report(self, report, now):
        self.contact(now)
        state = report.get("gcode_state")
        if state not in STATES:  # a partial first report of a connection
            return
        if self.state is None or not self._print.same(report):
            self._print.start(report)
            self._new_print()
        elif state not in ACTIVE:
            self._new_print()
        elif state != self.state:
            self._pause()
        self.state, self._stage = state, report.get("stg_cur")
        if self._stage not in PRINTING_STAGES:
            self._picture = self._check = None
            self._suspect = False
        self._name, self._percent = report.get("subtask_name") or "", round(report.get("mc_percent") or 0)

    def frame(self, jpg, now):
        self.tick(now)
        self._seen = self._awake
        self._picture = jpg if self._watching and self._stage in PRINTING_STAGES else None

    def tick(self, now):
        """Call this each second. A longer step is time that the computer slept, and does not count."""
        self._awake += min(now - self._now, STEP_LIMIT)
        self._now = now
        if not self._watching:
            return
        if not self._in_contact:
            if not self.contact_alerts:
                self._stop("There is no contact with the printer.")
        elif self._heard - self._seen >= SILENCE_LIMIT:  # heard later than seen: only the camera stopped
            self._stop("There is no camera picture.")

    def due(self):
        """The JPEG to check now, or None. Give its result to `result` or `no_answer`."""
        if (self._check is not None or self._picture is None or self._awake < self._next
                or not self._watching or not self._in_contact):
            return None
        self._check, self._picture = self._picture, None
        return self._check

    def result(self, jpg, kind, now):
        """The result for a JPEG from `due`: GOOD, DARK or one of FAILURES."""
        self.tick(now)
        if jpg is not self._check:  # the print paused or ended, or the user dismissed the failure
            return
        self._check = None
        self._next = self._awake + self.interval
        if kind == DARK:
            if not self._dark:
                self._dark = True
                self._say("Too dark to check the print. Turn on the printer light.", jpg)
            return
        self._stopped, self._dark, self._no_answer = False, False, 0
        if kind == GOOD:
            self._suspect = False
            self._good += 1
            if self._good >= GOOD_CHECKS:
                self.failure = None
            return
        self._good = 0
        if not self._suspect and not self.failure:
            self._suspect = True
            self._next = self._awake + min(QUICK_CHECK, self.interval)
            return
        self.failure = kind
        if self._awake - self._alerted >= ALERT_GAP:
            self._alerted = self._awake
            self._say(f"{FAILURES[kind]} at {self._percent}%", jpg)

    def no_answer(self, jpg, reason, now):
        """The check of a JPEG from `due` gave no result."""
        self.tick(now)
        if jpg is not self._check:
            return
        self._check = None
        self._no_answer += 1
        self._next = self._awake + (min(RETRY, self.interval) if self._no_answer < FAILED_CHECKS else self.interval)
        if self._no_answer >= FAILED_CHECKS:
            self._stop(f"The model does not answer: {reason}")

    def _stop(self, reason):
        """Checks do not work. The user hears it once, until a check works again."""
        if not self._stopped:
            self._stopped = True
            self._say(f"The print is not watched. {reason}")

    def _say(self, text, jpg=None):
        self.send(self._name or "Print", text, jpg)


class NoAnswer(Exception):
    """Why a check gave no result, in words for the user."""


class Unconfirmed(NoAnswer):
    """The model is on an internet host that the user did not confirm."""

    def __init__(self, host):
        super().__init__(f"{host} is on the internet, and you did not allow it. Open Print watcher settings.")
        self.host = host


ANSWER_LIMIT = 2 * 60  # seconds for one answer; a server can load a large model first
ANSWER_SIZE = 1 << 20  # most bytes of an answer
HOME = [ipaddress.ip_network(net) for net in (
    "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10")]
PROMPT = ("This picture is from the camera of a 3D printer that is printing. Answer with one word only.\n"
          "SPAGHETTI: loose, tangled strands of plastic are where the print must be.\n"
          "DETACHED: a printed part came off the print bed or fell over.\n"
          "NONE: neither of these is clearly visible.")
WORDS = {"NONE": GOOD, "SPAGHETTI": "spaghetti", "DETACHED": "detached"}


def at_home(ip):
    """Whether the address is this computer or on the home network."""
    ip = ipaddress.ip_address(ip.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return any(ip in net for net in HOME)


def parse_answer(text):
    """The result in the answer of a model: the whole answer must be one of WORDS."""
    word = re.sub(r"^[\W_]+|[\W_]+$", "", text) if isinstance(text, str) else ""
    if word.upper() not in WORDS:
        raise NoAnswer(f"it answered “{word[:60]}” and not one of the words {', '.join(WORDS)}." if word
                       else "its answer is empty.")
    return WORDS[word.upper()]


class PatientSocket(io.RawIOBase):
    """A socket for http.client. Its wait for an answer ends at a deadline, or when `stopped()` is
    true: on Windows, another thread cannot end a read."""

    def __init__(self, sock, stopped):
        self._sock, self._stopped = sock, stopped
        self._deadline = time.monotonic() + ANSWER_LIMIT

    def sendall(self, data):
        self._sock.settimeout(30)
        self._sock.sendall(data)

    def makefile(self, *_):
        return io.BufferedReader(self)

    def readable(self):
        return True

    def readinto(self, buffer):
        self._sock.settimeout(0.25)
        while True:
            if self._stopped():
                raise NoAnswer("the check was stopped.")
            if time.monotonic() > self._deadline:
                raise TimeoutError
            with contextlib.suppress(TimeoutError):
                return self._sock.recv_into(buffer)

    def close(self):
        """http.client closes this before it reads the body. The caller closes the real socket."""


class OwnModel:
    """The user's own vision model, through the OpenAI-compatible chat API. It connects only to an
    address that it checked: a proxy, a redirect or a second name lookup could lead elsewhere."""

    def __init__(self, address, model, key="", hosts=()):
        self.model, self.key, self.hosts = model, key, hosts  # hosts: internet hosts that the user confirmed
        if not address or not model:
            raise NoAnswer("Enter the address and the name of the model.")
        if not (key.isascii() and key.isprintable()):
            raise NoAnswer("The key has a character that is not valid.")
        try:
            url = urllib.parse.urlsplit(address if "://" in address else f"http://{address}")
            self.secure, self.host = url.scheme == "https", url.hostname
            self.port = url.port or (443 if self.secure else 80)
            path = url.path.rstrip("/").removesuffix("/chat/completions") or "/v1"
            valid = (url.scheme in ("http", "https") and self.host and not (url.username or url.query or url.fragment)
                     and re.fullmatch(r"[!-~]+", self.host + path))
        except ValueError:
            valid = False
        if not valid:
            raise NoAnswer("The address is not valid.")
        self.path = path + "/chat/completions"
        self._extra = {"reasoning_effort": "none"}  # reasoning takes minutes on a home computer
        self._stopped = False

    def stop(self):
        """End a check that runs, for good."""
        self._stopped = True

    def _connect(self):
        try:
            found = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError):
            raise NoAnswer(f"{self.host} was not found.") from None
        if self.host == "localhost":  # can resolve only to ::1, where Ollama does not listen
            found.append((socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", self.port)))
        if not all(at_home(address[0]) for *_, address in found):
            if not self.secure:
                raise NoAnswer(f"{self.host} is on the internet, so the address must start with https://.")
            if self.host not in self.hosts:
                raise Unconfirmed(self.host)
        for family, kind, protocol, _, address in found:
            if self._stopped:
                raise NoAnswer("the check was stopped.")
            s = socket.socket(family, kind, protocol)
            s.settimeout(10)
            try:
                s.connect(address)
            except OSError as e:
                s.close()
                error = e
                continue
            if self.secure:
                try:
                    s = ssl.create_default_context().wrap_socket(s, server_hostname=self.host)
                except BaseException:
                    s.close()
                    raise
            return s
        raise error

    def __call__(self, jpg):
        """The result for a JPEG. NoAnswer when there is none."""
        status, data = self._ask(jpg)
        if status == 400 and self._extra:  # not every server knows this field
            self._extra = {}
            status, data = self._ask(jpg)
        return self._result(status, data)

    def _ask(self, jpg):
        """The HTTP status and the body of the answer."""
        body = json.dumps({"model": self.model, **self._extra, "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()}},
        ]}]}).encode()
        headers = {"Content-Type": "application/json", "User-Agent": "bambu-cam",
                   **({"Authorization": f"Bearer {self.key}"} if self.key else {})}
        kind = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
        connection = kind(self.host, self.port)
        try:
            with self._connect() as s:
                connection.sock = PatientSocket(s, lambda: self._stopped)
                connection.request("POST", self.path, body, headers)
                answer = connection.getresponse()
                return answer.status, answer.read(ANSWER_SIZE)
        except ssl.SSLCertVerificationError as e:
            raise NoAnswer(f"the certificate of {self.host} is not valid: {e.verify_message}.") from None
        except (OSError, http.client.HTTPException) as e:
            if isinstance(e, TimeoutError):
                raise NoAnswer(f"{self.host} did not answer in time.") from None
            reason = error_text(e) if isinstance(e, OSError) else ""
            raise NoAnswer(f"no connection to {self.host}{f' ({reason})' if reason else ''}.") from None

    def _result(self, status, data):
        if 300 <= status < 400:
            raise NoAnswer(f"{self.host} points to another address. Enter that address.")
        try:
            data = json.loads(data)
        except (ValueError, RecursionError):
            data = None
        if status != 200:
            error = data.get("error") if isinstance(data, dict) else None
            text = error.get("message") if isinstance(error, dict) else error
            text = text if isinstance(text, str) and text else f"error {status}"
            if self.key:
                text = text.replace(self.key, "…")
            raise NoAnswer(f"{self.host} says: {' '.join(text.split())[:200]}")
        try:
            text = data["choices"][0]["message"]["content"]
        except (TypeError, KeyError, IndexError):
            raise NoAnswer(f"{self.host} did not answer like the OpenAI API.") from None
        return parse_answer(text)


Download = collections.namedtuple("Download", "url sha256 size")
Detector = collections.namedtuple("Detector", "name maker license finds model limit")
OBICO = Detector("Obico", "Obico", "AGPL-3.0", "spaghetti", Download(
    "https://github.com/TheSpaghettiDetective/obico-server/releases/download/ml-models-2026-11-23/"
    "model-weights-5a6b1be1fa.onnx", "0a6ebd8e30dbf6a450c50f9c0a5406f04ba7eb1c99fd5996e888c78bb383b9aa", 202223918),
    0.3)  # the limit is the score from which a picture is suspect
# onnxruntime 1.32.0 and numpy 2.5.5 for the bundled Python, from PyPI
WHEELS = "https://files.pythonhosted.org/packages/"
RUNTIMES = {
    ("linux", "x86_64", (3, 12)): (
        Download(WHEELS + "a3/81/55845186c20cba59f614991f4065dea148e48eeb9749893768c85ce64327/"
                 "onnxruntime-1.32.0-cp312-cp312-manylinux_2_28_x86_64.whl",
                 "99e1074c4b2197accd5073052a465361be17b89c093b8ffb6e6bd8f986c52df8", 27780211),
        Download(WHEELS + "99/61/522b973ba38987b22a4a71beaed2ea6ac9fd4f687baaa2bc9a45100625e0/"
                 "numpy-2.5.5-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl",
                 "704d819265e5d1064d932968e9ee85fff2103ccc78c05b878c06943ba27b8507", 15720599)),
    ("win32", "AMD64", (3, 12)): (
        Download(WHEELS + "a9/3e/27039badc39a1b01628b6b40b1ff1bf4a886e6dfb2f311c483606b7c86f7/"
                 "onnxruntime-1.32.0-cp312-cp312-win_amd64.whl",
                 "efe7456952c243a05a53d5b8732953625144642c2f3989094277f6217f0c0c40", 16698767),
        Download(WHEELS + "d1/71/b1ce51834c21020d189332979d38ba7350eb6cd7ca8c8ec424a663b0ca6f/"
                 "numpy-2.5.5-cp312-cp312-win_amd64.whl",
                 "919eb420662b0b4ba34889df503f3d5329775b0c1d5f7e5f5af4fba8315b1e30", 12580189)),
}


def detector_downloads():
    """The files of the detector for this Python and system: the model, then the runtime. Empty when
    the runtime does not fit."""
    runtime = RUNTIMES.get((sys.platform, platform.machine(), sys.version_info[:2]))
    return (OBICO.model, *runtime) if runtime else ()


def detectors_folder():
    return Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)) / "detector"


def installed_detector():
    """The folder of the installed detector, or None. The file `complete` is made last and deleted first."""
    return next((path.parent for path in detectors_folder().glob("*/complete")), None)


def remove_detector():
    """Windows locks the files of a loaded runtime; clean_detectors deletes those at the next start."""
    for path in detectors_folder().glob("*/complete"):
        path.unlink()
    clean_detectors()


def clean_detectors():
    """Delete what a removal or a stopped download left."""
    for folder in detectors_folder().glob("*"):
        if not (folder / "complete").exists():
            shutil.rmtree(folder, ignore_errors=True)


class LocalDetector:
    """An ONNX detector that runs on this computer: the best score of its boxes against a limit."""

    def __init__(self, model, limit, runtime=None):
        """`runtime` is the folder with onnxruntime and numpy, when they are not installed."""
        self.model, self.limit, self.runtime = model, limit, runtime
        self._session = None

    def stop(self):
        """A check takes less than a second."""

    def __call__(self, jpg):
        if self.runtime and str(self.runtime) not in sys.path:
            sys.path.append(str(self.runtime))
        import numpy
        if self._session is None:
            import onnxruntime
            onnxruntime.disable_telemetry_events()  # the Windows build sends usage data by default
            self._session = onnxruntime.InferenceSession(str(self.model), providers=["CPUExecutionProvider"])
        image = QImage.fromData(jpg, "JPG")
        if image.isNull():
            raise NoAnswer("the picture is damaged.")
        entry = self._session.get_inputs()[0]
        h, w = entry.shape[2:]
        # smooth, unlike Obico: thin strands stay visible, and spaghetti scores higher
        image = image.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGB888)
        rows = numpy.frombuffer(image.constBits(), numpy.uint8).reshape(h, image.bytesPerLine())
        pixels = rows[:, :w * 3].reshape(h, w, 3).transpose(2, 0, 1)[None].astype(numpy.float32) / 255
        scores = self._session.run(None, {entry.name: pixels})[1]
        return "spaghetti" if scores.max() >= self.limit else GOOD


class Check(QThread):
    """One check of one picture by a source: a function from a JPEG to a result."""
    done = Signal(object)  # the result, or the NoAnswer

    def __init__(self, source, jpg):
        super().__init__()
        self.source, self.jpg = source, jpg

    def run(self):
        try:
            self.done.emit(DARK if is_dark(self.jpg) else self.source(self.jpg))
        except NoAnswer as e:
            self.done.emit(e)
        except Exception as e:  # a runtime that does not load, or its own errors
            self.done.emit(NoAnswer(f"{type(e).__name__}: {e}"[:200]))


RETIRED = set()  # threads that nobody waits for, until they end


def retire(thread):
    """Let a stopped thread end by itself: a connection attempt can hold it for some seconds."""
    RETIRED.add(thread)
    thread.finished.connect(lambda: RETIRED.discard(thread))
    if thread.isFinished():
        RETIRED.discard(thread)


# ---------- print watcher settings ----------

INTERVALS = {"detector": 30, "own": 2 * 60}  # default seconds between two checks, for each source
INTERVAL_MENU = (("10 seconds", 10), ("20 seconds", 20), ("30 seconds", 30), ("1 minute", 60),
                 ("2 minutes", 120), ("3 minutes", 180), ("5 minutes", 300))


def load_watcher():
    """The watcher settings. Each value that is missing or not valid has its default."""
    try:
        saved = tomllib.loads(WATCHER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    out = {key: saved[key] if isinstance(saved.get(key), str) else "" for key in ("source", "address", "model", "key")}
    if out["source"] not in INTERVALS:
        out["source"] = ""
    for source, default in INTERVALS.items():
        value = saved.get(f"{source}_interval")
        out[f"{source}_interval"] = value if value in dict(INTERVAL_MENU).values() else default
    hosts = saved.get("hosts")
    out["hosts"] = [h for h in hosts if isinstance(h, str)] if isinstance(hosts, list) else []
    return out


def save_watcher(settings):
    write_private(WATCHER, "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in settings.items()))


def make_source(settings):
    """The source of the settings, or None when it is not set up."""
    if settings["source"] == "own":
        with contextlib.suppress(NoAnswer):
            return OwnModel(*(settings[k] for k in ("address", "model", "key", "hosts")))
    folder = installed_detector() if settings["source"] == "detector" else None
    return LocalDetector(folder / "model.onnx", OBICO.limit, folder / "runtime") if folder else None


def error_text(e):
    """The reason of an OSError, without its number."""
    text = e.strerror or str(e)
    return f"{text}: {e.filename}" if e.filename else text


def ffmpeg_path():
    if WINDOWS:
        bundled = Path(sys.executable).with_name("ffmpeg.exe")
        if bundled.exists():
            return str(bundled)
    return shutil.which("ffmpeg")


def frames_folder():
    """Not the temporary folder, which can be in memory."""
    return Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)) / "timelapse"


def videos_folder():
    return Path(QStandardPaths.writableLocation(QStandardPaths.MoviesLocation)) / "Bambu Cam"


def move_video(part, folder, job, date):
    """Give a complete video a name that did not exist before: "job date.mp4", "job date (2).mp4", …"""
    job = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", job)
    job = job.encode(errors="ignore")[:180].decode(errors="ignore").strip(" .") or "Print"
    for n in itertools.count(1):
        video = folder / f"{job} {date}{f' ({n})' if n > 1 else ''}.mp4"
        try:
            open(video, "xb").close()  # reserve the name: a rename can replace a file
        except FileExistsError:
            continue
        try:
            os.replace(part, video)
        except OSError:
            video.unlink()
            raise
        return


def to_jpeg(image, quality):
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "JPG", quality)
    return bytes(data)


def moved(jpg, shift, cut):
    """The picture moved by `shift` (parts of its width) and zoomed so that a move of up to `cut`
    leaves no empty edge. The zoom is the same for each frame of a video, so its edges stay still."""
    image = QImage.fromData(jpg, "JPG")
    if image.isNull():
        return jpg
    w, h = image.width(), image.height()
    zoom = max(w / (w - 2 * cut * w), h / (h - 2 * cut * w))
    cw, ch = w / zoom, h / zoom
    area = QRectF((w - cw) / 2 + shift[0] * w, (h - ch) / 2 + shift[1] * w, cw, ch).toRect().intersected(image.rect())
    out = image.copy(area).scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return to_jpeg(out, 95)


class Saver(QThread):
    """Makes the video of a clip and deletes its frames. After stop(), they stay for the next start."""

    def __init__(self, clip):
        super().__init__()
        self.clip = clip
        self.error = ""
        self.unsteady = ""  # why the video is not steady
        self._stop = False
        self._proc = None

    def stop(self):
        self._stop = True
        if self._proc:
            self._proc.kill()

    def run(self):
        video = self.clip.folder / "video.mp4"
        try:
            self._encode(video)
            self._publish(video)
        except OSError as e:
            if self._stop:
                return
            self.error = error_text(e)
        self.clip.delete()

    def _encode(self, video):
        ffmpeg = ffmpeg_path()
        if not ffmpeg:
            raise OSError("ffmpeg is missing.")
        encoders = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], stdin=subprocess.DEVNULL,
                                  capture_output=True, creationflags=NO_WINDOW).stdout
        # An LGPL build, as in the Windows installer, has no libx264.
        codec = "libx264" if b" libx264 " in encoders else "libopenh264"
        self._proc = proc = subprocess.Popen(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
             "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
             "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2:out_range=tv:out_color_matrix=bt709,format=yuv420p",
             "-c:v", codec, "-b:v", "8M", "-colorspace", "bt709", "-color_primaries", "bt709",
             "-color_trc", "bt709", str(video)],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
        errors = []
        reader = threading.Thread(target=lambda: errors.append(proc.stderr.read()), daemon=True)
        reader.start()
        frames, self.unsteady = self.clip.video()
        cut = max((abs(c) for _, shift in frames if shift for c in shift), default=None)
        try:
            for path, shift in frames:
                jpg = path.read_bytes()
                if cut is not None:
                    jpg = moved(jpg, shift or (0.0, 0.0), cut)
                if self._stop:
                    proc.kill()
                try:
                    proc.stdin.write(jpg)
                except OSError:  # ffmpeg stopped; its last message says why
                    break
        finally:
            with contextlib.suppress(OSError):
                proc.stdin.close()
            code = proc.wait()
            reader.join()
        if code:
            text, full = errors[0].decode(errors="replace").strip(), os.strerror(errno.ENOSPC)
            raise OSError(full if full in text else (text.splitlines() or ["ffmpeg failed."])[-1])

    def _publish(self, video):
        folder = videos_folder()
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f".{self.clip.folder.name}.part"  # after a kill, the next start writes it again
        try:
            with open(video, "rb") as src, open(part, "wb") as dst:
                shutil.copyfileobj(src, dst)
            move_video(part, folder, self.clip.name, self.clip.date)
        except OSError:
            with contextlib.suppress(OSError):
                part.unlink()
            raise


def inhibit_sleep():
    """Linux: ask the desktop not to suspend an idle computer. The request holds until the returned
    connection closes. None when no desktop answers. Qt's Python binding cannot send unsigned
    numbers, which this call needs."""
    try:
        dbus = ctypes.CDLL(ctypes.util.find_library("dbus-1") or "libdbus-1.so.3")
    except OSError:
        return None
    pointer, text, uint = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32
    dbus.dbus_bus_get_private.restype = pointer
    dbus.dbus_message_new_method_call.restype = pointer
    dbus.dbus_message_new_method_call.argtypes = [text] * 4
    dbus.dbus_message_unref.argtypes = [pointer]
    dbus.dbus_connection_send_with_reply_and_block.restype = pointer
    dbus.dbus_connection_send_with_reply_and_block.argtypes = [pointer, pointer, ctypes.c_int, pointer]
    dbus.dbus_connection_set_exit_on_disconnect.argtypes = [pointer, uint]
    dbus.dbus_connection_close.argtypes = [pointer]
    dbus.dbus_connection_unref.argtypes = [pointer]
    connection = dbus.dbus_bus_get_private(0, None)  # the session bus
    if not connection:
        return None
    dbus.dbus_connection_set_exit_on_disconnect(connection, 0)

    def close():
        dbus.dbus_connection_close(connection)
        dbus.dbus_connection_unref(connection)

    app, why = (text, b"bambu-cam"), (text, b"Capturing timelapse")
    for name, path, interface, args in (
            (b"org.gnome.SessionManager", b"/org/gnome/SessionManager", b"org.gnome.SessionManager",
             (app, (uint, 0), why, (uint, 4))),  # no window; 4: suspend, not the screen
            (b"org.freedesktop.PowerManagement", b"/org/freedesktop/PowerManagement/Inhibit",
             b"org.freedesktop.PowerManagement.Inhibit", (app, why))):
        message = dbus.dbus_message_new_method_call(name, path, interface, b"Inhibit")
        values = []
        for kind, value in args:
            values += [ctypes.c_int(ord("s" if kind is text else "u")), ctypes.byref(kind(value))]
        dbus.dbus_message_append_args(pointer(message), *values, ctypes.c_int(0))
        reply = dbus.dbus_connection_send_with_reply_and_block(connection, message, 1000, None)
        dbus.dbus_message_unref(message)
        if reply:
            dbus.dbus_message_unref(reply)
            return close
    close()
    return None


class Awake:
    """Keeps an idle computer awake. The screen can turn off, and the user can still suspend."""

    def __init__(self):
        self.on = False
        self._release = None

    def set(self, on):
        if on == self.on:
            return
        self.on = on
        if WINDOWS:  # ES_CONTINUOUS, and ES_SYSTEM_REQUIRED while on
            ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000000 | on))
        elif on:
            self._release = inhibit_sleep()
        elif self._release:
            self._release()
            self._release = None


# ---------- updates ----------

RELEASES_URL = "https://api.github.com/repos/98kb/bambu-cam/releases/latest"
RELEASES_PAGE = "https://github.com/98kb/bambu-cam/releases"
INSTALLER = "bambu-cam-setup.exe"  # the name in every release (RELEASING.md)
APT_COMMAND = "sudo apt update && sudo apt upgrade"
CHECK_EVERY = 24 * 3600  # seconds between two automatic checks


def parse_version(text):
    """(1, 12, 0) for "1.12.0" or "v1.12.0", else None."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", text) if isinstance(text, str) else None
    return tuple(map(int, m.groups())) if m else None


def newer(version, than):
    return parse_version(version) > parse_version(than)


def app_version(folder=None):
    """The version that the build wrote next to the app. None for a run from source."""
    try:
        text = ((folder or APP_DIR) / "version").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text if parse_version(text) else None


Release = collections.namedtuple("Release", "version page installer notes")


def release_from_json(data):
    """The release in GitHub's answer, or None when it is not a normal release with a version."""
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    if not parse_version(data.get("tag_name")):
        return None
    page = data.get("html_url")
    page = page if isinstance(page, str) and page.startswith(RELEASES_PAGE + "/") else RELEASES_PAGE
    installer = next((a.get("browser_download_url") for a in data.get("assets") or ()
                      if isinstance(a, dict) and a.get("name") == INSTALLER), None)
    notes = data.get("body")
    return Release(data["tag_name"].removeprefix("v"), page, installer if isinstance(installer, str) else None,
                   notes if isinstance(notes, str) else "")


def installer_digest(notes):
    """The SHA-256 of the installer in the release notes, in the format of sha256sum."""
    m = re.search(r"^([0-9a-fA-F]{64}) [ *]" + re.escape(INSTALLER) + r"\s*$", notes, re.M)
    return m.group(1).lower() if m else None


def http_get(url, accept=None):
    """Only the request: no version, no account, no other identifier."""
    headers = {"User-Agent": "bambu-cam", **({"Accept": accept} if accept else {})}
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30,
                                  context=ssl.create_default_context())


def fetch(thread, url, path, before=0, whole=0):
    """Download to a file, and give its SHA-256. The thread emits `progress` in percent of `whole`, or
    of this file, after `before` bytes of other files. Its interruption stops the download."""
    sha, got, shown = hashlib.sha256(), before, -1
    with http_get(url) as answer, open(path, "wb") as f:
        whole = whole or int(answer.headers.get("Content-Length") or 0)
        while chunk := answer.read(65536):
            stop_if_interrupted(thread)
            f.write(chunk)
            sha.update(chunk)
            got += len(chunk)
            percent = min(100, got * 100 // whole) if whole else 0
            if percent != shown:
                shown = percent
                thread.progress.emit(percent)
    return sha.hexdigest()


def stop_if_interrupted(thread):
    if thread.isInterruptionRequested():
        raise ValueError("The download was stopped.")


class Updates:
    """The update rules: the newest release, the state of its update, and when the user gets a
    notification. `notified` is the last version that got one, also before a restart."""

    def __init__(self, version, notified):
        self.version, self.notified = version, notified
        self.release = None  # the newest release, newer than this version
        self.target = None  # the release that downloads or installs
        self.state = "none"  # none | available | downloading | waiting | installing
        self.percent = 0

    def checked(self, release):
        """A check found this release. True when the user gets a notification for it."""
        if not newer(release.version, self.version):
            return False
        self.release = release
        if self.state == "none":
            self.state = "available"
        if self.notified and not newer(release.version, self.notified):
            return False
        self.notified = release.version
        return True

    def menu_text(self):
        """The text of the update menu item and whether it can be selected, or None."""
        if self.state == "available":
            return f"Update to {self.release.version}…", True
        if self.state == "waiting":
            return f"Update to {self.release.version} after this print…", True
        if self.state == "downloading":
            return f"Downloading {self.target.version}… {self.percent}%", False
        if self.state == "installing":
            return f"Installing {self.target.version} when the video is saved…", False
        return None


class Checker(QThread):
    done = Signal(object, str)  # the release, or None and why

    def run(self):
        try:
            with http_get(RELEASES_URL, "application/vnd.github+json") as answer:
                release = release_from_json(json.loads(answer.read(1 << 20)))
            if release is None:
                raise ValueError("no normal release")
            self.done.emit(release, "")
        except (OSError, ValueError, http.client.HTTPException) as e:
            self.done.emit(None, str(e) or type(e).__name__)


class Downloader(QThread):
    """Downloads the installer of a release into a private folder and compares its SHA-256
    with the release notes. A failure leaves no file."""
    progress = Signal(int)  # percent
    done = Signal(str, str)  # the installer, or "" and why

    def __init__(self, release):
        super().__init__()
        self.release = release

    def run(self):
        folder = Path(tempfile.mkdtemp(prefix="bambu-cam-update-"))
        try:
            digest = installer_digest(self.release.notes)
            if not digest:
                raise ValueError("The release notes give no SHA-256 for the installer.")
            if not self.release.installer:
                raise ValueError("The release has no installer.")
            path = folder / INSTALLER
            if fetch(self, self.release.installer, path) != digest:
                raise ValueError("The installer differs from its SHA-256 in the release notes.")
            self.done.emit(str(path), "")
        except (OSError, ValueError, http.client.HTTPException) as e:
            shutil.rmtree(folder, ignore_errors=True)
            self.done.emit("", str(e) or type(e).__name__)


class DetectorInstaller(QThread):
    """Downloads the detector and its runtime, and checks each file against its known SHA-256 before
    use. A failure leaves nothing."""
    progress = Signal(int)  # percent
    done = Signal(str)  # "" or why it failed

    def run(self):
        files = detector_downloads()
        folder = detectors_folder() / str(time.time_ns())  # never one that Windows still locks
        whole, before = sum(f.size for f in files), 0
        try:
            folder.mkdir(mode=0o700, parents=True)
            for file in files:
                wheel = file.url.endswith(".whl")
                path = folder / ("wheel.zip" if wheel else "model.onnx")
                if fetch(self, file.url, path, before, whole) != file.sha256:
                    raise ValueError(f"{file.url.rsplit('/', 1)[1]} differs from its known SHA-256.")
                before += file.size
                if wheel:
                    with zipfile.ZipFile(path) as z:
                        z.extractall(folder / "runtime")
                    path.unlink()
            stop_if_interrupted(self)
            (folder / "complete").touch()
            self.done.emit("")
        except (OSError, ValueError, http.client.HTTPException, zipfile.BadZipFile) as e:
            shutil.rmtree(folder, ignore_errors=True)
            self.done.emit((error_text(e) if isinstance(e, OSError) else str(e)) or type(e).__name__)


def installer_command(path, app):
    """The Windows command line that runs the installer, and starts `app` again when it fails."""
    return f'cmd /s /c ""{path}" /SILENT /SUPPRESSMSGBOXES /NORESTART /update=1 || start "" "{app}""'


def run_installer(path):
    """Windows: run the installer after this app has ended. It shows only its progress window
    and starts the new version. When it fails or the user cancels it, the old version starts again."""
    subprocess.Popen(installer_command(path, Path(sys.executable)),
                     creationflags=NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP, close_fds=True)


# ---------- widget ----------

RADIUS = 16
MARGIN = QMargins(22, 14, 22, 34)  # room for the drop shadow; deeper below (light from above)
SHADOW_LAYERS = ((0, 1, 110), (3, 5, 110), (12, 16, 170))  # (y offset, blur, alpha): contact, key, ambient
BTN, PAD = 28, 4
ICON_PEN = QColor(255, 255, 255, 235)
BAMBU_GREEN = QColor(0x00, 0xAE, 0x42)   # Bambu Studio: lamp on
HEATING = QColor(0xFF, 0x6F, 0x00)       # Bambu Studio: heater active
NOT_A_FAILURE = "Not a failure"


class _XRect(ctypes.Structure):
    _fields_ = [("x", ctypes.c_short), ("y", ctypes.c_short),
                ("width", ctypes.c_ushort), ("height", ctypes.c_ushort)]


_x11 = None


def set_input_region(win_id, x, y, w, h):
    """X11/XWayland: accept clicks only inside the given rect (device pixels), so
    the transparent shadow margin passes clicks to the windows below.
    Uses the XShape input region, which Qt does not expose. No-op without X11."""
    global _x11
    if _x11 is None:
        try:
            xlib = ctypes.CDLL(ctypes.util.find_library("X11") or "libX11.so.6")
            xext = ctypes.CDLL(ctypes.util.find_library("Xext") or "libXext.so.6")
            xlib.XOpenDisplay.restype = ctypes.c_void_p
            xlib.XOpenDisplay.argtypes = [ctypes.c_char_p]
            xlib.XFlush.argtypes = [ctypes.c_void_p]
            xext.XShapeCombineRectangles.argtypes = [
                ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                ctypes.POINTER(_XRect), ctypes.c_int, ctypes.c_int, ctypes.c_int]
            display = xlib.XOpenDisplay(None)
            _x11 = (xlib, xext, display) if display else False
        except OSError:
            _x11 = False
    if not _x11:
        return
    xlib, xext, display = _x11
    rect = _XRect(x, y, w, h)
    SHAPE_INPUT, SHAPE_SET, UNSORTED = 2, 0, 0
    xext.XShapeCombineRectangles(display, win_id, SHAPE_INPUT, 0, 0,
                                 ctypes.byref(rect), 1, SHAPE_SET, UNSORTED)
    xlib.XFlush(display)


def blurred(img, radius):
    """Gaussian-like blur through Qt's QGraphicsBlurEffect (runs in C++)."""
    src = QImage(img)
    src.setDevicePixelRatio(1)  # blur in device pixels
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(QPixmap.fromImage(src))
    effect = QGraphicsBlurEffect(blurRadius=radius, blurHints=QGraphicsBlurEffect.QualityHint)
    item.setGraphicsEffect(effect)
    scene.addItem(item)
    out = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    scene.render(p, QRectF(out.rect()), QRectF(0, 0, img.width(), img.height()))
    p.end()
    out.setDevicePixelRatio(img.devicePixelRatio())
    return out


def rounded(rect, r):
    path = QPainterPath()
    path.addRoundedRect(QRectF(rect), r, r)
    return path


class CamWidget(QWidget):
    state_changed = Signal(str)  # live | offline | paused
    menu_requested = Signal(QMenu)
    hide_requested = Signal()
    framed = Signal(object)  # JPEG bytes
    reported = Signal(dict)
    contacted = Signal()  # a packet from the printer that is not a report
    dismissed = Signal()  # the user selected Not a failure

    def __init__(self, cfg):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setWindowTitle("Bambu Cam")
        self.setMinimumSize(MIN_W + MARGIN.left() + MARGIN.right(),
                            int(MIN_W / ASPECT) + MARGIN.top() + MARGIN.bottom())
        self.shadow = None
        self.image = self.cover = self.blur = None
        self.aspect = ASPECT
        self.text = "Starting…"
        self.failure = ""  # the message of the print watcher
        self.hovered = None
        self.pressed = None
        self.ui = 0.0  # toolbar opacity
        self.fade = QVariantAnimation(self, duration=180, easingCurve=QEasingCurve.OutCubic)
        self.fade.valueChanged.connect(self._set_ui)

        self.settings = QSettings("bambu-cam", "widget")
        self.shadows = self.settings.value("shadows", 1, type=int)
        self.grain = self.settings.value("grain", 1, type=int)
        if not self.restoreGeometry(self.settings.value("geometry", b"")):
            self.set_width(480)
            scr = QApplication.primaryScreen().availableGeometry()
            self.move(scr.right() - self.frameGeometry().width() - 4,
                      scr.bottom() - self.frameGeometry().height() - 4)

        self.cfg = cfg
        self.stream = None
        self.status = None
        self.printer = {}  # merged printer report
        self.retired = set()  # stopped streams still finishing a blocking read

        self.shown = False
        self.keep_camera = self.keep_status = False

    # --- stream lifecycle ---

    def keep(self, camera, status):
        """Which connections stay open while the widget is hidden."""
        self.keep_camera, self.keep_status = camera, status
        self._connect_needed()

    def _connect_needed(self):
        camera, status = self.shown or self.keep_camera, self.shown or self.keep_status
        if camera and self.stream is None:
            self.stream = Stream(self.cfg)
            self.stream.frame.connect(self.on_frame)
            self.stream.status.connect(self.on_status)
            self.stream.start()
        elif not camera and self.stream is not None:
            self._stop_camera()
            self.text = "Paused"
            self.state_changed.emit("paused")
        if self.stream is not None:
            self.stream.min_gap = 0 if self.shown else HIDDEN_GAP
        if status and self.status is None:
            self.status = Status(self.cfg)
            self.status.report.connect(self.on_report)
            self.status.contact.connect(self.on_contact)
            self.status.start()
        elif not status:
            self._stop_status()

    def _stop_camera(self):
        old, self.stream = self.stream, None
        if old is not None:
            old.frame.disconnect(self.on_frame)
            old.status.disconnect(self.on_status)
            self._retire(old)

    def _stop_status(self):
        old, self.status = self.status, None
        if old is not None:
            old.report.disconnect(self.on_report)
            old.contact.disconnect(self.on_contact)
            self._retire(old)

    def _current(self, thread):
        """False for a signal that was still queued when its connection stopped."""
        return thread is not None and self.sender() is thread

    def _retire(self, thread):
        thread.stop()
        self.retired.add(thread)
        thread.finished.connect(lambda: self.retired.discard(thread))

    def reconnect(self):
        self._stop_camera()
        self._stop_status()
        self._connect_needed()

    def showEvent(self, e):
        self.shown = True
        self._rebuild()  # a hidden widget only keeps the last picture
        self._connect_needed()
        super().showEvent(e)
        # the native window is (re)created and mapped after showEvent; apply then
        QTimer.singleShot(0, self._update_input_region)

    def _update_input_region(self):
        """Clicks on the shadow margin go to the windows below (X11/XWayland only)."""
        handle = self.windowHandle()
        if QApplication.platformName() != "xcb" or not self.isVisible() or handle is None:
            return
        dpr = self.devicePixelRatioF()
        set_input_region(int(handle.winId()), round(MARGIN.left() * dpr), round(MARGIN.top() * dpr),
                         round(self.cw() * dpr), round(self.ch() * dpr))

    def hideEvent(self, e):
        self.shown = False
        self._connect_needed()
        super().hideEvent(e)

    # --- geometry: the window is the content plus a transparent shadow margin ---

    def crect(self):
        return QRect(0, 0, self.cw(), self.ch())

    def cw(self):
        return self.width() - MARGIN.left() - MARGIN.right()

    def ch(self):
        return self.height() - MARGIN.top() - MARGIN.bottom()

    def csize(self):
        return QSize(self.cw(), self.ch())

    def _build_shadow(self):
        """Two-layer drop shadow (tight key + wide ambient), blurred once per size."""
        dpr = self.devicePixelRatioF()
        img = QImage(self.size() * dpr, QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.transparent)
        origin = QPointF(MARGIN.left(), MARGIN.top())
        for dy, blur, alpha in SHADOW_LAYERS:
            layer = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
            layer.setDevicePixelRatio(dpr)
            layer.fill(Qt.transparent)
            lp = QPainter(layer)
            lp.setRenderHint(QPainter.Antialiasing)
            lp.fillPath(rounded(QRectF(self.crect()).translated(origin + QPointF(0, dy)), RADIUS),
                        QColor(0, 0, 0, alpha))
            lp.end()
            img_p = QPainter(img)
            img_p.drawImage(0, 0, blurred(layer, blur * dpr))
            img_p.end()
        self.shadow = img


    def on_frame(self, img, jpg):
        if not self._current(self.stream):
            return
        if self.text:
            self.state_changed.emit("live")
        self.image, self.text = img, ""
        self.framed.emit(jpg)
        if not self.shown:
            return
        aspect = img.width() / img.height()
        if abs(aspect - self.aspect) > 0.01:
            self.aspect = aspect
            self.set_width(self.cw())
        self._rebuild()
        self.update()

    def on_report(self, report):
        if not self._current(self.status):
            return
        self.printer = report
        self.reported.emit(report)
        if self.ui > 0.01:
            self.update()

    def on_contact(self):
        if self._current(self.status):
            self.contacted.emit()

    def toggle_light(self):
        on = not light_on(self.printer)
        if self.status is not None:
            self.status.set_light(on)
            # show the new state now; the printer confirms in its next report
            self.printer = dict(self.printer, lights_report=[{"node": "chamber_light",
                                                              "mode": "on" if on else "off"}])
            self.update()

    def on_status(self, text):
        if not self._current(self.stream):
            return
        self.text = text
        self.state_changed.emit("offline")
        self.update()

    def _set_ui(self, v):
        self.ui = v
        self.update()

    def _animate_ui(self, target):
        self.fade.stop()
        self.fade.setStartValue(self.ui)
        self.fade.setEndValue(target)
        self.fade.start()

    def _rebuild(self):
        """Cache the frame scaled to fill the window, plus a blurred copy for glass."""
        if self.image is None:
            return
        dpr = self.devicePixelRatioF()
        size = self.csize() * dpr
        img = self.image.scaled(size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x, y = (img.width() - size.width()) // 2, (img.height() - size.height()) // 2
        self.cover = img.copy(x, y, size.width(), size.height())
        self.cover.setDevicePixelRatio(dpr)
        small = self.cover.scaled(max(1, size.width() // 8), max(1, size.height() // 8),
                                  Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur = small.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur.setDevicePixelRatio(dpr)

    def resizeEvent(self, e):
        self._rebuild()
        self._build_shadow()
        self._update_input_region()
        super().resizeEvent(e)

    # --- layout ---

    def _buttons(self):
        """Toolbar buttons, right to left: close, size, pin, and lamp once the printer reports it."""
        top = 10
        x = self.cw() - 10 - PAD - BTN
        out = {}
        names = ("close", "size", "pin") + (("lamp",) if light_on(self.printer) is not None else ())
        for name in names:
            out[name] = QRectF(x, top + PAD, BTN, BTN)
            x -= BTN
        return out

    def _toolbar_rect(self):
        b = list(self._buttons().values())
        return QRectF(b[-1].left() - PAD, b[-1].top() - PAD,
                      len(b) * BTN + 2 * PAD, BTN + 2 * PAD)

    def _on_top(self):
        return bool(self.windowFlags() & Qt.WindowStaysOnTopHint)

    # --- painting ---

    def _glass(self, p, rect, r, opacity=1.0):
        path = rounded(rect, r)
        p.save()
        p.setOpacity(opacity)
        p.setClipPath(path)
        if self.blur is not None:
            p.drawImage(QPointF(0, 0), self.blur)
            # liquid glass: the rim bends the frame like a lens edge
            e = min(7.0, rect.height() / 4)
            p.setClipPath(path.subtracted(rounded(rect.adjusted(e, e, -e, -e), max(0.0, r - e))),
                          Qt.IntersectClip)
            c = rect.center()
            p.save()
            p.translate(c)
            p.scale(1.18, 1.18)
            p.translate(-c)
            p.drawImage(QPointF(0, 0), self.blur)
            p.restore()
            p.setClipPath(path)
        p.fillPath(path, QColor(12, 12, 16, 70))   # keeps white text legible
        sheen = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        sheen.setColorAt(0, QColor(255, 255, 255, 46))
        sheen.setColorAt(0.5, QColor(255, 255, 255, 10))
        sheen.setColorAt(1, QColor(255, 255, 255, 18))
        p.fillPath(path, sheen)
        p.setClipping(False)
        # specular rim: light from the top left, a soft reflection at the bottom right
        rim = QLinearGradient(rect.topLeft(), rect.bottomRight())
        rim.setColorAt(0, QColor(255, 255, 255, 170))
        rim.setColorAt(0.4, QColor(255, 255, 255, 35))
        rim.setColorAt(0.7, QColor(255, 255, 255, 25))
        rim.setColorAt(1, QColor(255, 255, 255, 110))
        p.setPen(QPen(rim, 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(rounded(rect.adjusted(0.5, 0.5, -0.5, -0.5), r))
        p.restore()

    @staticmethod
    def _temp_icon(p, kind, r, color):
        """Nozzle over heat waves, or heat waves over a bed plate (Bambu Studio motifs)."""
        s = r.width() / 16

        def pt(x, y):
            return QPointF(r.left() + x * s, r.top() + y * s)

        def wave(x, y0, y1, n):
            path = QPainterPath(pt(x, y0))
            for i in range(n):
                ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                path.quadTo(pt(x + (2 if i % 2 == 0 else -2), (ya + yb) / 2), pt(x, yb))
            return path

        p.save()
        p.setOpacity(p.opacity())
        for dark in (True, False):  # soft shadow first, like the text labels
            p.setPen(QPen(QColor(0, 0, 0, 90) if dark else color, 1.2, Qt.SolidLine,
                          Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            if dark:
                p.translate(0, 1)
            if kind == "nozzle":
                p.drawPolygon([pt(5.5, 1), pt(10.5, 1), pt(10.5, 5), pt(14, 6.5), pt(8, 10.5),
                               pt(2, 6.5), pt(5.5, 5)])
                p.drawPath(wave(4, 11.5, 15.5, 2))
                p.drawPath(wave(12, 11.5, 15.5, 2))
            else:
                for x in (3.5, 8, 12.5):
                    p.drawPath(wave(x, 1.5, 10, 3))
                p.drawRoundedRect(QRectF(pt(1.5, 12.5), pt(14.5, 14.5)), s, s)
            if dark:
                p.translate(0, -1)
        p.restore()

    @staticmethod
    def _label(p, rect, font, color, text):
        """Text without glass: a soft dark shadow keeps it legible on a bright frame."""
        p.setFont(font)
        p.setPen(QColor(0, 0, 0, 110))
        p.drawText(rect.translated(0, 1), Qt.AlignVCenter | Qt.AlignLeft, text)
        p.setPen(color)
        p.drawText(rect, Qt.AlignVCenter | Qt.AlignLeft, text)

    def _icon(self, p, name, r):
        c = r.center()
        p.save()
        p.setPen(QPen(ICON_PEN, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        if name == "close":
            d = 4.5
            p.drawLine(QPointF(c.x() - d, c.y() - d), QPointF(c.x() + d, c.y() + d))
            p.drawLine(QPointF(c.x() + d, c.y() - d), QPointF(c.x() - d, c.y() + d))
        elif name == "size":
            d, k = 5.0, 3.2
            grow = self.cw() < 700
            for sx, sy in ((1, -1), (-1, 1)):
                tip = QPointF(c.x() + sx * d, c.y() + sy * d)
                if not grow:
                    tip = QPointF(c.x() + sx * 1.2, c.y() + sy * 1.2)
                kx, ky = (-sx * k, -sy * k) if grow else (sx * k, sy * k)
                p.drawPolyline([QPointF(tip.x() + kx, tip.y()), tip, QPointF(tip.x(), tip.y() + ky)])
        elif name == "lamp":
            # bulb with a two-line base; Bambu green when on, as in Bambu Studio
            if light_on(self.printer):
                p.setPen(QPen(BAMBU_GREEN, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.setBrush(BAMBU_GREEN)
            p.drawEllipse(QPointF(c.x(), c.y() - 1.6), 4.4, 4.4)
            p.drawLine(QPointF(c.x() - 2.2, c.y() + 4.6), QPointF(c.x() + 2.2, c.y() + 4.6))
            p.drawLine(QPointF(c.x() - 1.2, c.y() + 6.6), QPointF(c.x() + 1.2, c.y() + 6.6))
        elif name == "pin":
            # bar with an upward arrow: "keep on top"
            p.drawLine(QPointF(c.x() - 5, c.y() - 5), QPointF(c.x() + 5, c.y() - 5))
            p.drawLine(QPointF(c.x(), c.y() - 1.5), QPointF(c.x(), c.y() + 5.5))
            p.drawPolyline([QPointF(c.x() - 3.2, c.y() + 1.6), QPointF(c.x(), c.y() - 1.6),
                            QPointF(c.x() + 3.2, c.y() + 1.6)])
        p.restore()

    @staticmethod
    def _eased(gradient, start, peak, steps=16):
        """Fill gradient stops with a smoothstep ramp from 0 (at `start`) to `peak` alpha."""
        gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
        for i in range(steps + 1):
            t = i / steps
            f = t * t * (3 - 2 * t)
            gradient.setColorAt(start + (1 - start) * t, QColor(0, 0, 0, round(peak * f)))

    def _grain_tile(self):
        """128 px tile of random grey, one texel per device pixel."""
        if getattr(self, "_grain", None) is None:
            n = 128
            img = QImage(os.urandom(n * n), n, n, n, QImage.Format_Grayscale8).copy()
            self._grain = QPixmap.fromImage(img)
        self._grain.setDevicePixelRatio(self.devicePixelRatioF())
        return self._grain

    def _paint_look(self, p):
        """Cinema look: smooth edge shadows and pixel grain, each at its own level."""
        w, h = self.cw(), self.ch()
        shadow = SHADOWS[self.shadows]
        if shadow:
            start, corner, edge, height = shadow
            radial = QRadialGradient(QPointF(w / 2, h / 2), math.hypot(w, h) / 2)
            self._eased(radial, start, corner)
            p.fillRect(self.crect(), radial)
            band = h * height
            for y0, y1 in ((0, band), (h, h - band)):
                g = QLinearGradient(0, y1, 0, y0)  # clear at the inner edge, dark at the rim
                self._eased(g, 0.0, edge)
                p.fillRect(QRectF(0, min(y0, y1), w, band), g)
        if GRAIN[self.grain]:  # also breaks gradient banding
            p.save()
            p.setRenderHint(QPainter.SmoothPixmapTransform, False)
            p.setCompositionMode(QPainter.CompositionMode_Overlay)
            p.setOpacity(GRAIN[self.grain])
            p.drawTiledPixmap(self.crect(), self._grain_tile())
            p.restore()

    def set_failure(self, text):
        self.failure = text
        if not text and self.hovered == "dismiss":
            self.hovered = None
            self.setCursor(Qt.ArrowCursor)
        self.update()

    def _failure_font(self, weight):
        font = QFont(self.font())
        font.setPixelSize(11)
        font.setWeight(weight)
        return font

    def _failure_rects(self):
        """The failure message above the status chip, and its button."""
        label = QFontMetricsF(self._failure_font(QFont.DemiBold)).horizontalAdvance(self.failure)
        button = QFontMetricsF(self._failure_font(QFont.Medium)).horizontalAdvance(NOT_A_FAILURE) + 20
        w = min(self.cw() - 20, 14 + label + 10 + button + 4)
        box = QRectF(10, self.ch() - 10 - 24 - 8 - 32, w, 32)
        return box, QRectF(box.right() - 4 - button, box.top() + 4, button, 24)

    def _paint_failure(self, p):
        box, button = self._failure_rects()
        self._glass(p, box, 16)
        p.fillPath(rounded(box, 16), QColor(150, 20, 16, 150))
        bold = self._failure_font(QFont.DemiBold)
        room = QRectF(box.left() + 14, box.top(), button.left() - 8 - box.left() - 14, box.height())
        p.setFont(bold)
        p.setPen(ICON_PEN)
        p.drawText(room, Qt.AlignVCenter | Qt.AlignLeft,
                   QFontMetricsF(bold).elidedText(self.failure, Qt.ElideRight, room.width()))
        alpha = 110 if self.pressed == "dismiss" else 80 if self.hovered == "dismiss" else 50
        p.fillPath(rounded(button, 12), QColor(255, 255, 255, alpha))
        p.setFont(self._failure_font(QFont.Medium))
        p.drawText(button, Qt.AlignCenter, NOT_A_FAILURE)

    def set_look(self, key, level):
        setattr(self, key, level)
        self.settings.setValue(key, level)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        if self.shadow is not None:
            p.drawImage(0, 0, self.shadow)
        p.translate(MARGIN.left(), MARGIN.top())
        frame = rounded(self.crect(), RADIUS)

        p.setClipPath(frame)
        if self.cover is not None:
            p.drawImage(QPointF(0, 0), self.cover)
            self._paint_look(p)
        else:
            g = QLinearGradient(0, 0, 0, self.ch())
            g.setColorAt(0, QColor(38, 40, 46))
            g.setColorAt(1, QColor(18, 19, 22))
            p.fillRect(self.crect(), g)
        p.setClipping(False)

        # status chip, bottom-left
        live = not self.text
        font = QFont(self.font())
        font.setPixelSize(11)
        font.setWeight(QFont.DemiBold)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 0.6 if live else 0)
        p.setFont(font)
        label = "LIVE" if live else self.text
        fm = QFontMetricsF(font)
        max_w = self.cw() - 20 - 30
        label = fm.elidedText(label, Qt.ElideRight, max_w)
        chip = QRectF(10, self.ch() - 10 - 24, 24 + fm.horizontalAdvance(label) + 10, 24)
        self._glass(p, chip, 12, 0.55 + 0.45 * self.ui if live else 1.0)
        dot = QColor(52, 211, 120) if live else QColor(245, 180, 60)
        p.setPen(Qt.NoPen)
        p.setBrush(dot)
        p.drawEllipse(QPointF(chip.left() + 13, chip.center().y()), 3.5, 3.5)
        p.setPen(ICON_PEN)
        p.drawText(chip.adjusted(23, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, label)

        if self.ui > 0.01 and self.printer:
            self._paint_printer(p, chip.right() + 6)
        if self.failure:
            self._paint_failure(p)

        # toolbar, top-right, fades in on hover
        if self.ui > 0.01:
            self._glass(p, self._toolbar_rect(), (BTN + 2 * PAD) / 2, self.ui)
            p.setOpacity(self.ui)
            for name, r in self._buttons().items():
                active = name == "pin" and self._on_top()
                if name == self.hovered or active:
                    alpha = 70 if name == self.pressed else 45 if name == self.hovered else 30
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, alpha))
                    p.drawEllipse(r.adjusted(2, 2, -2, -2))
                self._icon(p, name, r)
            p.setOpacity(1)

        # hairline edge
        p.setPen(QPen(QColor(255, 255, 255, 38), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(rounded(QRectF(self.crect()).adjusted(0.5, 0.5, -0.5, -0.5), RADIUS))

    def _paint_printer(self, p, job_left):
        """Hover info: printer and state as plain text at top left; the job beside the status chip."""
        info = self.printer
        code = info.get("gcode_state", "")
        state = STATES.get(code, "")
        tone = {"PAUSE": QColor(245, 180, 60), "FAILED": QColor(255, 105, 97)}.get(
            code, QColor(255, 255, 255, 165))
        bold, plain = QFont(self.font()), QFont(self.font())
        for f in (bold, plain):
            f.setPixelSize(11)
        bold.setWeight(QFont.DemiBold)
        fb, fp = QFontMetricsF(bold), QFontMetricsF(plain)

        # printer label, centred on the toolbar row
        h = BTN + 2 * PAD
        name = info.get("_model", "")
        gap = 6 if state else 0
        avail = self._toolbar_rect().left() - 12 - 16
        name_w = min(fb.horizontalAdvance(name), avail)
        state_w = min(fp.horizontalAdvance(state), max(0.0, avail - name_w - gap))
        if name_w > 0:
            p.setOpacity(self.ui)
            self._label(p, QRectF(16, 10, name_w, h), bold, ICON_PEN,
                        fb.elidedText(name, Qt.ElideRight, name_w))
            if state_w > 0:
                self._label(p, QRectF(16 + name_w + gap, 10, state_w, h), plain, tone,
                            fp.elidedText(state, Qt.ElideRight, state_w))
            items = temps(info)
            ICON, SP, GAP = 16, 3, 10
            total = sum(ICON + SP + fp.horizontalAdvance(t) for _, t, _ in items) + GAP * len(items)
            x = 16 + name_w + gap + state_w
            if items and x - 16 + total <= avail:  # whole or not at all
                for kind, text, heating in items:
                    x += GAP
                    self._temp_icon(p, kind, QRectF(x, 10 + (h - ICON) / 2, ICON, ICON),
                                    HEATING if heating else QColor(255, 255, 255, 150))
                    x += ICON + SP
                    tw = fp.horizontalAdvance(text)
                    self._label(p, QRectF(x, 10, tw, h), plain, QColor(255, 255, 255, 200), text)
                    x += tw
            p.setOpacity(1)

        if code not in ACTIVE:
            return
        # job pill: name, percent and time left; its fill is the progress bar
        small, small_bold = QFont(plain), QFont(bold)
        small.setPixelSize(11)
        small_bold.setPixelSize(11)
        fs, fsb = QFontMetricsF(small), QFontMetricsF(small_bold)
        pct = max(0, min(100, int(info.get("mc_percent") or 0)))
        left = remaining_text(info.get("mc_remaining_time"))
        figures = f"{pct}%" + (f"  ·  {left}" if left else "")
        job = QRectF(job_left, self.ch() - 10 - 24, self.cw() - 10 - job_left, 24)
        fig_w = fsb.horizontalAdvance(figures)
        if job.width() < 12 + fig_w + 12:
            return
        self._glass(p, job, 12, 0.7 * self.ui)
        p.save()
        p.setOpacity(self.ui)
        path = rounded(job, 12)
        p.setClipPath(path)
        p.fillRect(QRectF(job.left(), job.top(), job.width() * pct / 100, job.height()),
                   QColor(255, 255, 255, 30) if code != "PAUSE" else QColor(245, 180, 60, 40))
        p.setClipping(False)
        inner = job.adjusted(12, 0, -12, 0)
        p.setFont(small_bold)
        p.setPen(ICON_PEN)
        p.drawText(inner, Qt.AlignVCenter | Qt.AlignRight, figures)
        name_w = inner.width() - fig_w - 12
        title = info.get("subtask_name", "")
        if name_w > 24 and title:
            p.setFont(small)
            p.setPen(QColor(255, 255, 255, 200))
            p.drawText(QRectF(inner.left(), inner.top(), name_w, inner.height()),
                       Qt.AlignVCenter | Qt.AlignLeft, fs.elidedText(title, Qt.ElideRight, name_w))
        p.restore()

    # --- input ---

    def _hit(self, pos):
        pos = QPointF(pos) - QPointF(MARGIN.left(), MARGIN.top())
        if self.failure and self._failure_rects()[1].contains(pos):  # visible without the toolbar
            return "dismiss"
        if self.ui < 0.5:
            return None
        for name, r in self._buttons().items():
            if r.contains(pos):
                return name
        return None

    def enterEvent(self, e):
        self._animate_ui(1.0)

    def leaveEvent(self, e):
        self.hovered = None
        self._animate_ui(0.0)

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        if h != self.hovered:
            self.hovered = h
            self.setCursor(Qt.PointingHandCursor if h else Qt.ArrowCursor)
            self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        self.pressed = self._hit(e.position())
        if self.pressed:
            self.update()
        else:
            self.windowHandle().startSystemMove()

    def mouseReleaseEvent(self, e):
        name, self.pressed = self.pressed, None
        if name and name == self._hit(e.position()):
            if name == "close":
                self.hide_requested.emit()
            elif name == "size":
                self.toggle_size()
            elif name == "lamp":
                self.toggle_light()
            elif name == "pin":
                self.set_on_top(not self._on_top())
            elif name == "dismiss":
                self.dismissed.emit()
        self.update()

    def mouseDoubleClickEvent(self, e):
        if not self._hit(e.position()):
            self.toggle_size()

    def toggle_size(self):
        self.set_width(960 if self.cw() < 700 else 480)

    def set_width(self, w):
        w = max(MIN_W, min(MAX_W, int(w)))
        self.resize(QSize(w + MARGIN.left() + MARGIN.right(),
                          int(w / self.aspect) + MARGIN.top() + MARGIN.bottom()))

    def wheelEvent(self, e):
        self.set_width(self.cw() * (1.1 if e.angleDelta().y() > 0 else 1 / 1.1))

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.hide_requested.emit()

    def contextMenuEvent(self, e):
        m = QMenu(self)
        self.menu_requested.emit(m)
        m.exec(e.globalPos())

    def set_on_top(self, on):
        visible = self.isVisible()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        if visible:
            self.show()

    def reset_position(self):
        self.set_width(480)
        scr = self.screen().availableGeometry()
        self.move(scr.right() - self.width() - 4, scr.bottom() - self.height() - 4)

    def save_state(self):
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("on_top", self._on_top())

    def shutdown(self):
        self.save_state()
        self.settings.sync()  # a restart runs no destructor
        self.hide()
        self.keep(False, False)
        for t in [*self.retired]:
            t.wait(11000)  # at most one pending connect timeout


# ---------- tray + app ----------

def taskbar_is_light():
    """True on a light Windows taskbar. Its colour mode is apart from the one for apps, which Qt reports."""
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_THEME_KEY) as key:
            return winreg.QueryValueEx(key, "SystemUsesLightTheme")[0] == 1
    except OSError:  # not set: dark
        return False


def tray_icon(state, light_taskbar):
    """The logo's layered camera with a status dot. Edges sit on a 16 px grid for crisp panels."""
    pale, dark = QColor(240, 240, 240), QColor(30, 30, 30)
    glyph, ring = (dark, pale) if light_taskbar else (pale, dark)
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(glyph)
    for y in (8, 24, 40):
        p.drawRoundedRect(QRectF(4, y, 36, 12), 6, 6)
    p.drawPolygon([QPointF(44, 22), QPointF(60, 12), QPointF(60, 48), QPointF(44, 38)])
    dot = {"live": QColor(52, 211, 120), "offline": QColor(245, 180, 60),
           "capturing": QColor(235, 64, 52)}.get(state)
    if dot:
        p.setPen(QPen(ring, 3))
        p.setBrush(dot)
        p.drawEllipse(QPointF(50, 50), 10, 10)
    p.end()
    return QIcon(pm)


def launch_command():
    """Command line that starts this app, for autostart."""
    if WINDOWS:
        if getattr(sys, "frozen", False):  # packaged .exe
            return f'"{sys.executable}"'
        pythonw = Path(sys.executable).with_name("pythonw.exe")  # no console window
        return f'"{pythonw}" "{Path(__file__).resolve()}"'
    system = Path("/usr/bin/bambu-cam")
    return str(system) if system.exists() else (
        f"{Path.home() / '.local/bin/uv'} run --quiet --script {Path(__file__).resolve()}")


def autostart_enabled():
    if WINDOWS:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY) as key:
                winreg.QueryValueEx(key, "Bambu Cam")
            return True
        except OSError:
            return False
    return AUTOSTART.exists()


def set_autostart(on):
    if WINDOWS:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY) as key:
            if on:
                winreg.SetValueEx(key, "Bambu Cam", 0, winreg.REG_SZ, launch_command())
            else:
                with contextlib.suppress(FileNotFoundError):
                    winreg.DeleteValue(key, "Bambu Cam")
        return
    if not on:
        AUTOSTART.unlink(missing_ok=True)
        return
    AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
    AUTOSTART.write_text(
        "[Desktop Entry]\nType=Application\nName=Bambu Cam\n"
        "Comment=Floating camera view for Bambu Lab printer\n"
        f"Exec={launch_command()}\nIcon=bambu-cam\n"
        "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n")


def same_printer(a, b):
    """Two configs of one printer: the same certificate, or the same address when one has none."""
    key = "cert_sha256" if a.get("cert_sha256") and b.get("cert_sha256") else "ip"
    return a.get(key) == b.get(key)


class App:
    def __init__(self, qapp, cfg):
        self.qapp = qapp
        self.state = "offline"
        self.capturing = False  # from the start of a video until it is saved
        self.quitting = self.restart = False
        self.linger = 0.0  # Windows removes a notification with its tray icon
        self.savers = set()
        self.awake = Awake()
        self.timelapse = Timelapse(self.new_clip, self.on_clip)
        self.model = None  # the printer model of the last status report
        self.alerts = Alerts(lambda title, text, jpg: self.notify(title, text, jpg, alert=True))
        clean_detectors()
        self.watcher = load_watcher()
        self.watch = Watch(lambda title, text, jpg: self.notify(title, text, jpg, alert=True), 0)
        self.source = None  # the model that checks; only during a print, because it can need much memory
        self.checking = None  # the check that runs
        self.message = None  # the kind of the last notification: alert, update, failed or None
        self.widget = CamWidget(cfg)
        settings = self.widget.settings
        self.alerting = settings.value("alerts", True, type=bool)
        self.watching = settings.value("watcher", False, type=bool) and make_source(self.watcher) is not None
        self.reset_interval()
        version = app_version()  # None for a run from source: no checks, no menu items
        self.updates = Updates(version, settings.value("update/notified", "", type=str)) if version else None
        self.auto_check = settings.value("update/auto", True, type=bool)
        self.installs = WINDOWS  # on Linux, apt installs the update
        self.checker = self.downloader = None
        self.manual_check = False
        self.last_check = -math.inf  # wall-clock time of the last check
        self.installer = None  # the verified installer that runs when the app has ended
        self.now_chosen = False  # the user chose Update now during a print
        self.failed_page = RELEASES_PAGE
        self.update_actions = []
        self.apt_window = None
        self.ask = ask
        self.print_state, self.print_silent, self._print_tick = None, 0.0, time.monotonic()
        self.widget.set_on_top(self.widget.settings.value("on_top", True, type=bool))
        self.widget.menu_requested.connect(self.fill_menu)
        self.widget.hide_requested.connect(self.hide)
        self.widget.state_changed.connect(self.on_state)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.light_taskbar = taskbar_is_light()
            self.tray = QSystemTrayIcon(tray_icon(self.state, self.light_taskbar))
            self.tray_menu = QMenu()
            self.tray_menu.aboutToShow.connect(self._rebuild_menu)
            self.tray.setContextMenu(self.tray_menu)
            self.tray.activated.connect(self.on_tray_click)
            self.tray.messageClicked.connect(self.on_message_click)
            self._rebuild_menu()
            self.tray.show()
            if WINDOWS:  # Qt does not report a change of the taskbar colour
                self.taskbar_timer = QTimer(interval=2000, timeout=self.follow_taskbar)
                self.taskbar_timer.start()
        self.on_state(self.state)
        qapp.aboutToQuit.connect(self.shutdown)

        self.widget.framed.connect(self.on_frame)
        self.widget.reported.connect(self.on_report)
        self.widget.contacted.connect(self.on_contact)
        self.widget.dismissed.connect(self.dismiss)
        for folder in frames_folder().glob("*"):  # an earlier run was killed
            clip = Clip.load(folder)
            if clip and len(clip.frames) >= FPS:
                self.save(clip)
            else:
                shutil.rmtree(folder, ignore_errors=True)
        mode = self.widget.settings.value("timelapse", "off")
        self.timelapse.set_mode(mode if mode in MODES and ffmpeg_path() else "off")
        steady = self.widget.settings.value("steady", "pick")
        self.timelapse.steady = steady if steady in STEADY_MODES else "pick"
        self.clock = QTimer(interval=1000, timeout=self.on_tick)
        self.clock.start()
        if self.updates:
            self.update_timer = QTimer(interval=3600 * 1000, timeout=self.check_daily)
            self.update_timer.start()
            if self.auto_check:
                self.check_updates()
        self.follow()

    def on_state(self, state):
        self.state = state
        capturing = self.capturing and state != "offline"
        if self.tray:
            self.tray.setIcon(tray_icon("capturing" if capturing else state, self.light_taskbar))
            self.tray.setToolTip(f"Bambu Cam · {'Capturing timelapse' if capturing else state.capitalize()}")

    # --- timelapse, print alerts and print watcher ---

    def on_frame(self, jpg):
        self.timelapse.frame(jpg, time.monotonic())
        self.alerts.frame(jpg)
        if self.watching:
            self.watch.frame(jpg, time.monotonic())
            self.check_picture()

    def on_report(self, report):
        now = time.monotonic()
        if report.get("gcode_state") in STATES:
            self.print_state, self.print_silent = report["gcode_state"], 0.0
        self.model = report.get("_model")
        self.timelapse.report(report, now)
        if self.alerting:
            self.alerts.report(report, now)
        if self.watching:
            self.watch.report(report, now)
        self.follow()

    def on_contact(self):
        if self.alerting:
            self.alerts.contact(time.monotonic())
        if self.watching:
            self.watch.contact(time.monotonic())

    def on_tick(self):
        now = time.monotonic()
        step, self._print_tick = min(now - self._print_tick, STEP_LIMIT), now
        self.print_silent += step
        if self.print_silent >= STATUS_LIMIT:  # as long as an open video waits for the printer
            self.print_state = None
        self.timelapse.tick(now)
        if self.alerting:
            self.alerts.tick(now)
        if self.watching:
            self.watch.contact_alerts = self.alerting and self.alerts.active
            self.watch.tick(now)
        self.follow()

    def set_timelapse(self, mode):
        self.widget.settings.setValue("timelapse", mode)
        self.timelapse.set_mode(mode)
        self.follow()

    def set_steady(self, steady):
        """An open video keeps its steady mode."""
        self.widget.settings.setValue("steady", steady)
        self.timelapse.steady = steady

    def set_alerts(self, on):
        self.widget.settings.setValue("alerts", on)
        self.alerting = on
        self.alerts.forget()
        self.follow()

    def check_picture(self):
        """Start the check that is due. One runs at a time."""
        jpg = None if self.checking else self.watch.due()
        if jpg is None:
            return
        self.source = self.source or make_source(self.watcher)
        if self.source is None:  # the files of the detector are gone
            self.watch.no_answer(jpg, "it is not installed.", time.monotonic())
            return
        self.checking = Check(self.source, jpg)
        self.checking.done.connect(self.on_checked_picture, Qt.QueuedConnection)
        self.checking.start()

    def on_checked_picture(self, result):
        check, self.checking = self.checking, None
        check.wait()
        if isinstance(result, NoAnswer):
            self.watch.no_answer(check.jpg, str(result), time.monotonic())
        else:
            self.watch.result(check.jpg, result, time.monotonic())
        self.follow()

    def set_watching(self, on):
        """The menu toggle. The watcher needs a source first, so without one it opens the setup."""
        if on and make_source(self.watcher) is None:
            self.refresh_menu()  # the item is not checked
            self.edit_watcher()
            return
        self.widget.settings.setValue("watcher", on)
        self.watching = on
        self.reset_watch()

    def reset_watch(self):
        """Start again with the settings of now. The result of a running check does not count."""
        self.watch.forget()
        self.reset_interval()
        self.drop_source()
        self.follow()
        self.refresh_menu()

    def reset_interval(self):
        self.watch.interval = self.watcher.get(f"{self.watcher['source']}_interval", 0)

    def drop_source(self):
        if self.source:
            self.source.stop()
            self.source = None

    def dismiss(self):
        self.watch.dismiss()
        self.follow()

    def edit_watcher(self):
        dlg = WatcherDialog(self.watcher)
        dlg.removed.connect(self.on_detector_removed)
        if dlg.exec() == QDialog.Accepted:
            self.watcher = dlg.settings
            save_watcher(self.watcher)
            self.set_watching(True)
        dlg.deleteLater()

    def on_detector_removed(self):
        """The user removes the detector in the setup window."""
        if self.watcher["source"] == "detector":
            self.set_watching(False)
        if self.checking and isinstance(self.checking.source, LocalDetector):
            self.checking.wait()  # it holds the files open, for less than a second
        remove_detector()

    def follow(self):
        """Bring the connections, the sleep of the computer, the tray and a pending quit in line."""
        is_open = self.timelapse.clip is not None
        alerts = self.alerting and not self.quitting
        watching = self.watching and not self.quitting
        updating = self.installs and self.updates is not None and self.updates.state != "none"  # needs the print state
        self.widget.keep(camera=is_open or (alerts and self.alerts.active) or (watching and self.watch.active),
                         status=(self.timelapse.mode != "off" or alerts or watching or updating) and not self.quitting)
        if not (watching and self.watch.active):
            self.drop_source()
        failure = FAILURES.get(self.watch.failure, "")
        if failure != self.widget.failure:
            self.widget.set_failure(failure)
            self.refresh_menu()
        if (updating and self.updates.state == "waiting" and not self.printing() and not is_open
                and not self.savers and not self.quitting):
            self.download()
        self.awake.set(self.timelapse.printing)
        if self.capturing != (is_open or bool(self.savers)):
            self.capturing = not self.capturing
            self.on_state(self.state)
        if self.quitting and not self.savers and time.monotonic() >= self.linger:
            self.qapp.quit()

    def new_clip(self, mode, name):
        return Clip(frames_folder() / str(time.time_ns()), mode, name, time.strftime("%Y-%m-%d"))

    def on_clip(self, clip, error):
        if error:
            self.notify_timelapse("Timelapse not saved", clip, error)
        else:
            self.save(clip)

    def save(self, clip):
        saver = Saver(clip)
        self.savers.add(saver)
        saver.finished.connect(lambda: self.on_saved(saver), Qt.QueuedConnection)
        saver.start()

    def on_saved(self, saver):
        self.savers.discard(saver)
        if saver.error:
            self.notify_timelapse("Timelapse not saved", saver.clip, saver.error)
        elif saver.unsteady:
            also = f" The video is also incomplete: {saver.clip.error.rstrip('.')}." if saver.clip.error else ""
            self.notify_timelapse("Timelapse not steady", saver.clip, saver.unsteady + also)
        elif saver.clip.error:
            self.notify_timelapse("Timelapse incomplete", saver.clip, saver.clip.error)
        self.follow()

    def notify_timelapse(self, title, clip, reason):
        self.notify(title, f"{clip.name or 'Print'}: {reason}")

    def notify(self, title, text, jpg=None, alert=False, kind=None):
        """A desktop notification. A print alert shows the frame where the system can show an image.
        `kind` tells what a click on it does: update or failed."""
        self.message = "alert" if alert else kind
        if self.tray:
            picture = QPixmap()
            if jpg and picture.loadFromData(jpg, "JPG"):
                icon = QIcon(picture)
            else:
                icon = QSystemTrayIcon.Information if self.message in ("alert", "update") else QSystemTrayIcon.Warning
            self.tray.showMessage(title, text, icon)
            self.linger = time.monotonic() + 10
            return
        image = []
        if jpg:
            path = runtime_dir() / "bambu-cam-alert.jpg"
            with contextlib.suppress(OSError):
                path.write_bytes(jpg)
                image = ["-i", str(path)]
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            subprocess.run(["notify-send", "--app-name=Bambu Cam", *image, "--", title, text], timeout=5)

    def on_message_click(self):
        if self.message == "alert":
            self.show()
        elif self.message == "failed":
            QDesktopServices.openUrl(QUrl(self.failed_page))
        elif self.message == "update":
            self.update_from_message()

    # --- updates ---

    def check_daily(self):
        if self.auto_check and time.time() - self.last_check >= CHECK_EVERY:
            self.check_updates()

    def set_auto_check(self, on):
        self.widget.settings.setValue("update/auto", on)
        self.auto_check = on

    def check_updates(self, manual=False):
        self.manual_check |= manual
        if self.checker:
            return
        self.last_check = time.time()
        self.checker = Checker()
        self.checker.done.connect(self.on_checked, Qt.QueuedConnection)
        self.checker.start()

    def on_checked(self, release, error):
        self.checker.wait()
        self.checker = None
        manual, self.manual_check = self.manual_check, False
        u = self.updates
        if release and u.checked(release):
            self.widget.settings.setValue("update/notified", release.version)
            self.notify(f"Bambu Cam {release.version} is available",
                        f"Select Update to {release.version}… in the menu." if self.installs
                        else f"Run {APT_COMMAND}.", kind="update")
        self.update_changed()
        if not manual:
            return  # an automatic check that fails waits for the next one
        if error:
            self.ask("Could not check for updates", ["OK"])
        elif newer(release.version, u.version):
            label = f"Update to {release.version}…"
            if self.ask(f"Bambu Cam {release.version} is available.", [label, "Close"], escape="Close") == label:
                self.update_clicked()
        else:
            self.ask(f"You have the latest version ({u.version})", ["OK"])

    def printing(self):
        return self.print_state in ACTIVE

    def ask_print(self):
        """After this print, Update now, or None to change nothing."""
        text = ("A print is running. Updating now ends its timelapse early." if self.timelapse.clip
                else "A print is running. Bambu Cam closes while it updates.")
        return self.ask(text, ["After this print", "Update now"], default="After this print")

    def update_clicked(self):
        """The update menu item."""
        u = self.updates
        if u.state == "available" and not self.installs:
            self.show_apt_window()
            return
        if u.state == "available" and not self.printing():
            self.download()
        elif u.state in ("available", "waiting"):
            before = u.state
            choice = (self.ask_print() if before == "available" else
                      self.ask(f"Bambu Cam {u.release.version} installs after this print.",
                               ["Update now", "Cancel the waiting update"]))
            if u.state != before:
                pass  # the print ended while the question was open, and the download started
            elif choice == "After this print":
                u.state = "waiting"
            elif choice == "Update now":
                self.download(now=True)
            elif choice == "Cancel the waiting update":
                u.state = "available"
        self.update_changed()

    def update_from_message(self):
        """A click on the update notification does what the menu item does. On Windows it asks
        first, unless the print warning asks."""
        u = self.updates
        if u.state == "available" and self.installs and not self.printing():
            version = u.release.version
            if self.ask(f"Update Bambu Cam to {version}?", ["Update", "Later"], escape="Later") != "Update":
                return
        if u.state in ("available", "waiting"):
            self.update_clicked()

    def download(self, now=False):
        """`now`: the user chose Update now during a print, so the print check before the install
        does not ask again."""
        self.now_chosen = now
        u = self.updates
        u.state, u.target, u.percent = "downloading", u.release, 0
        self.notify(f"Downloading Bambu Cam {u.target.version}", "It installs when the download is done.")
        self.downloader = Downloader(u.target)
        self.downloader.progress.connect(self.on_progress, Qt.QueuedConnection)
        self.downloader.done.connect(self.on_downloaded, Qt.QueuedConnection)
        self.downloader.start()
        self.refresh_menu()

    def on_progress(self, percent):
        self.updates.percent = percent
        self.show_update_text()

    def on_downloaded(self, path, error):
        self.downloader.wait()
        self.downloader = None
        u = self.updates
        if not error and self.printing() and not self.now_chosen:  # a print started during the download
            choice = self.ask_print()
            if choice != "Update now":
                shutil.rmtree(Path(path).parent, ignore_errors=True)
                u.state = "waiting" if choice == "After this print" else "available"
                self.update_changed()
                return
        if error:
            u.state, self.failed_page = "available", u.target.page
            self.notify("Update failed", f"Bambu Cam {u.target.version} was not installed. "
                        "Click to open the release page.", kind="failed")
            self.update_changed()
            return
        self.installer, u.state = path, "installing"
        self.quit()  # main() runs the installer when the open video is saved

    def drop_installer(self):
        """The user took the quit back: the update is offered again."""
        if self.installer:
            shutil.rmtree(Path(self.installer).parent, ignore_errors=True)
            self.installer, self.updates.state = None, "available"

    def update_changed(self):
        self.refresh_menu()
        self.follow()

    def show_update_text(self):
        item = self.updates.menu_text()
        for a in self.update_actions:
            if shiboken6.isValid(a):
                a.setText(item[0])
                a.setEnabled(item[1])

    def show_apt_window(self):
        self.apt_window = AptDialog(self.updates.release.version)
        self.apt_window.show()
        self.apt_window.raise_()
        self.apt_window.activateWindow()

    def follow_taskbar(self):
        light = taskbar_is_light()
        if light != self.light_taskbar:
            self.light_taskbar = light
            self.on_state(self.state)

    def refresh_menu(self):
        # deferred: the triggering action may belong to the menu being rebuilt
        QTimer.singleShot(0, self._rebuild_menu)

    def _rebuild_menu(self):
        if self.tray:
            self.tray_menu.clear()
            self.fill_menu(self.tray_menu)

    def on_tray_click(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.toggle()

    def show(self):
        self.quitting = self.restart = False
        self.drop_installer()
        self.widget.show()
        self.widget.raise_()
        self.widget.activateWindow()
        self.refresh_menu()

    def quit(self, restart=False):
        """End the app when the open video is saved. Until then, show() takes it back."""
        self.quitting, self.restart = True, restart
        self.widget.save_state()
        self.widget.hide()
        self.timelapse.finish()
        self.alerts.forget()
        self.watch.forget()
        self.refresh_menu()
        self.follow()

    def shutdown(self):
        """The end of the process, also at a logout. Frames that are not saved wait for the next start."""
        self.awake.set(False)
        self.drop_source()
        for thread in [*RETIRED, *filter(None, [self.checking])]:
            thread.wait()  # at most one pending connect timeout
        for saver in self.savers:
            saver.stop()
            saver.wait()
        for worker in (self.checker, self.downloader):  # a running QThread must not be deleted
            if worker:
                worker.requestInterruption()
                worker.wait()
        self.widget.shutdown()

    def hide(self):
        if self.tray is None:  # no tray: hiding would strand the app
            self.quit()
            return
        self.widget.save_state()
        self.widget.hide()
        self.refresh_menu()

    def toggle(self):
        self.hide() if self.widget.isVisible() else self.show()

    def edit_printer(self):
        dlg = SetupDialog(self.widget.cfg)
        if dlg.exec() == QDialog.Accepted:
            if not same_printer(self.widget.cfg, dlg.config):
                self.timelapse.finish()
            if dlg.config != self.widget.cfg:
                self.alerts.forget()
                self.watch.forget()
            self.widget.cfg = dlg.config
            self.widget.reconnect()
            self.follow()

    def fill_menu(self, m):
        w = self.widget
        if self.watch.failure:
            m.addAction(NOT_A_FAILURE, self.dismiss)
            m.addSeparator()
        item = self.updates.menu_text() if self.updates else None
        if item:
            self.update_actions = [a for a in self.update_actions if shiboken6.isValid(a)]
            update = m.addAction(item[0], self.update_clicked)
            update.setEnabled(item[1])
            self.update_actions.append(update)
            m.addSeparator()
        m.addAction("Hide widget" if w.isVisible() else "Show widget", self.toggle)
        top = m.addAction("Keep on top")
        top.setCheckable(True)
        top.setChecked(w._on_top())
        top.toggled.connect(lambda on: (w.set_on_top(on), self.refresh_menu()))
        for title, key in (("Shadows", "shadows"), ("Texture", "grain")):
            sub = m.addMenu(title)
            group = QActionGroup(sub)
            for level, label in enumerate(LEVELS):
                a = sub.addAction(label)
                a.setCheckable(True)
                a.setChecked(getattr(w, key) == level)
                group.addAction(a)
                a.triggered.connect(lambda _=False, k=key, lv=level: w.set_look(k, lv))
        size = m.addMenu("Size")
        group = QActionGroup(size)
        for label, px in SIZES:
            a = size.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(w.cw() - px) < 20)
            group.addAction(a)
            a.triggered.connect(lambda _=False, px=px: w.set_width(px))
        sub = m.addMenu("Timelapse")
        group = QActionGroup(sub)
        ready = ffmpeg_path() is not None
        if not ready:
            sub.addAction("Install ffmpeg to use a timelapse").setEnabled(False)
        for label, mode in TIMELAPSE_MENU:
            a = sub.addAction(label)
            a.setCheckable(True)
            a.setChecked(self.timelapse.mode == mode)
            a.setEnabled(ready or mode == "off")
            group.addAction(a)
            a.triggered.connect(lambda _=False, mode=mode: self.set_timelapse(mode))
        if self.model in STEADY_MODELS:
            sub.addSeparator()
            steady = sub.addMenu("Steady bed")
            steady.setEnabled(ready)
            group = QActionGroup(steady)
            for label, key in STEADY_MENU:
                a = steady.addAction(label)
                a.setCheckable(True)
                a.setChecked(self.timelapse.steady == key)
                group.addAction(a)
                a.triggered.connect(lambda _=False, key=key: self.set_steady(key))
        alerts = m.addAction("Print alerts")
        alerts.setCheckable(True)
        alerts.setChecked(self.alerting)
        alerts.toggled.connect(self.set_alerts)
        watcher = m.addAction("Print watcher (experimental)")
        watcher.setCheckable(True)
        watcher.setChecked(self.watching)
        watcher.toggled.connect(self.set_watching)
        m.addAction("Print watcher settings…", self.edit_watcher)
        m.addAction("Reset position", w.reset_position)
        m.addAction("Reconnect", w.reconnect).setEnabled(w.isVisible())
        m.addAction("Printer settings…", self.edit_printer)
        m.addSeparator()
        auto = m.addAction("Start at login")
        auto.setCheckable(True)
        auto.setChecked(autostart_enabled())
        auto.toggled.connect(set_autostart)
        if self.updates:
            check = m.addAction("Check for updates automatically")
            check.setCheckable(True)
            check.setChecked(self.auto_check)
            check.toggled.connect(self.set_auto_check)
            m.addAction("Check for updates now", lambda: self.check_updates(manual=True))
        m.addSeparator()
        m.addAction("Quit Bambu Cam", self.quit)


# ---------- config, discovery, setup ----------

MODELS = {"00M": "X1 Carbon", "00W": "X1", "03W": "X1E", "01S": "P1P", "01P": "P1S",
          "030": "A1 mini", "039": "A1", "094": "H2D"}
SLICER_CONFIGS = [  # in order of preference: the first saved code for a serial wins
    USER_CONFIG / "BambuStudio/BambuStudio.conf",
    USER_CONFIG / "OrcaSlicer/OrcaSlicer.conf",
] if WINDOWS else [Path.home() / rel for rel in (
    ".var/app/com.bambulab.BambuStudio/config/BambuStudio/BambuStudio.conf",
    ".config/BambuStudio/BambuStudio.conf",
    ".var/app/io.github.softfever.OrcaSlicer/config/OrcaSlicer/OrcaSlicer.conf",
    ".config/OrcaSlicer/OrcaSlicer.conf",
)]


def load_config():
    """Return the config dict, or None when it is missing or incomplete."""
    try:
        cfg = tomllib.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return cfg if cfg.get("ip") and cfg.get("access_code") else None


def write_private(path, body):
    """Write a settings file that only the user can read."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not WINDOWS:  # POSIX modes; on Windows the %APPDATA% ACL already limits access to the user
        os.chmod(path.parent, 0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    if not WINDOWS:
        os.fchmod(fd, 0o600)  # O_CREAT sets the mode only for a new file
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(body)


def save_config(cfg):
    write_private(CONFIG, "".join(f"{k} = {json.dumps(str(cfg[k]))}\n"
                                  for k in ("ip", "access_code", "model", "cert_sha256") if k in cfg))


def model_name(serial):
    return MODELS.get((serial or "")[:3], "Bambu Lab printer")


def slicer_access_codes():
    """Access codes that Bambu Studio / OrcaSlicer saved, keyed by printer serial."""
    codes = {}
    for path in SLICER_CONFIGS:
        try:
            text = path.read_text(encoding="utf-8")
            data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        for key in ("access_code", "user_access_code"):
            saved = data.get(key)
            if not isinstance(saved, dict):
                continue
            for serial, code in saved.items():
                if code and isinstance(code, str):
                    codes.setdefault(serial, code)
    return codes


def local_prefix():
    """First three octets of this machine's LAN address (no packets are sent)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.254.254.254", 1))
        return s.getsockname()[0].rsplit(".", 1)[0]


# Data files: next to this script, or in the PyInstaller bundle
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
BAMBU_CA = APP_DIR / "bambu_ca.pem"


def subject_cn(der):
    """Subject CN of a DER certificate, read without a parser: the last CN is the subject's."""
    i = der.rfind(b"\x06\x03\x55\x04\x03")
    if i < 0 or i + 7 > len(der):
        return None
    n = der[i + 6]
    cn = der[i + 7:i + 7 + n]
    if len(cn) != n:
        return None
    return cn.decode(errors="ignore") or None


def printer_identity(ip):
    """(serial, verified) from the printer's TLS certificate, or None. `verified` is True
    when the certificate chains to Bambu Lab's printer CA, so the host is a real printer
    and not one that copied a printer's serial. The serial is the certificate's CN."""
    verify = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    verify.check_hostname = False
    try:
        verify.load_verify_locations(BAMBU_CA)
    except OSError:
        verify = None
    insecure = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    insecure.check_hostname = False
    insecure.verify_mode = ssl.CERT_NONE
    for port in (8883, 6000):  # slow printers can take ~1 s per handshake
        for ctx in filter(None, (verify, insecure)):
            try:
                with socket.create_connection((ip, port), timeout=5) as raw, \
                        ctx.wrap_socket(raw, server_hostname=ip) as s:
                    der = s.getpeercert(binary_form=True) or b""
            except ssl.SSLCertVerificationError:
                continue  # not Bambu-issued: read the serial without trust
            except OSError:
                break  # port closed: try the next one
            serial = subject_cn(der)
            if ctx is verify:
                return (serial, True) if serial else None
            return (serial, False) if serial and b"BBL" in der else None
    return None


class Discovery(QThread):
    found = Signal(dict)

    def run(self):
        try:
            prefix = local_prefix()
        except OSError:
            return
        ips = [f"{prefix}.{i}" for i in range(1, 255)]
        with concurrent.futures.ThreadPoolExecutor(64) as ex:
            hits = [ip for ip, ok in zip(ips, ex.map(lambda ip: port_open(ip, 8883, 0.4), ips)) if ok]
            for ip, ident in zip(hits, ex.map(printer_identity, hits)):
                if ident and ident[1]:  # only real printers: the slicer's code is filled in for them
                    serial = ident[0]
                    self.found.emit({"ip": ip, "serial": serial, "name": model_name(serial)})


class Probe(QThread):
    """Try to fetch one camera frame with the given settings."""
    done = Signal(bool, str, QImage, str)  # ok, message, frame, model

    def __init__(self, ip, code):
        super().__init__()
        self.ip, self.code = ip, code
        self.pin = {}  # the certificate seen while testing, saved with the config
        self._stop = False
        self._closer = None

    def _set_closer(self, fn):
        self._closer = fn

    def cancel(self):
        self._stop = True
        try:
            if self._closer:
                self._closer()
        except OSError:
            pass

    def run(self):
        model = "x1" if port_open(self.ip, 322, 1.5) else "p1" if port_open(self.ip, 6000, 1.5) else ""
        if not model:
            self.done.emit(False, "No printer answered at this address.", QImage(), "")
            return
        source = x1_frames if model == "x1" else p1_frames
        trust = pin_trust(self.pin, persist=False)
        connect = lambda port: printer_tls(self.ip, port, trust, self._set_closer)
        try:
            for jpg in source(connect, self.code, lambda: self._stop, self._set_closer):
                img = QImage.fromData(jpg, "JPG")
                if not img.isNull():
                    self.done.emit(True, "Connected.", img, model)
                    return
        except PermissionError:
            self.done.emit(False, "The printer rejected this access code.", QImage(), model)
            return
        except Exception as e:
            if self._stop:
                return
            msg = ("Could not open the camera. Check the access code and turn on "
                   "LAN Mode Liveview on the printer." if model == "x1"
                   else f"Could not connect: {e}")
            self.done.emit(False, msg, QImage(), model)


SETUP_STYLE = """
QDialog { background: #17181c; }
QLabel { color: #e8e8ea; font-size: 13px; }
QLabel:disabled { color: #8a8c93; }
QLabel#title { font-size: 18px; font-weight: 600; }
QLabel#muted, QLabel#hint { color: #9a9ca3; font-size: 12px; }
QLabel#preview { background: #0f1013; border: 1px solid #2c2e34; border-radius: 12px;
                 color: #9a9ca3; }
QComboBox, QLineEdit { background: #23252b; color: #f2f2f3; border: 1px solid #34363d;
                       border-radius: 8px; padding: 7px 10px; font-size: 13px; }
QComboBox:focus, QLineEdit:focus { border-color: #34d378; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: #23252b; color: #f2f2f3;
                              selection-background-color: #2f3d35; }
QPushButton { background: #2a2c33; color: #f2f2f3; border: 1px solid #3a3c44;
              border-radius: 8px; padding: 7px 16px; font-size: 13px; }
QPushButton:hover { background: #33363e; }
QPushButton#primary { background: #34d378; color: #0e1a13; border: none; font-weight: 600; }
QPushButton#primary:hover { background: #4be08a; }
QPushButton:disabled { color: #6b6d74; }
QPushButton#primary:disabled { background: #2a4a37; color: #6f8a79; }
"""


def glyph_icon(kind):
    """Small line icons drawn in code, so they work without an icon theme."""
    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(200, 202, 208), 3.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "arrow":
        p.setPen(QPen(QColor(200, 202, 208), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPointF(8, 16), QPointF(24, 32), QPointF(40, 16)])
    else:
        eye = QPainterPath(QPointF(6, 24))
        eye.quadTo(24, 6, 42, 24)
        eye.quadTo(24, 42, 6, 24)
        p.drawPath(eye)
        p.drawEllipse(QPointF(24, 24), 5.5, 5.5)
        if kind == "eye-off":
            p.drawLine(QPointF(10, 38), QPointF(38, 10))
    p.end()
    return QIcon(pm)


def setup_style():
    arrow = runtime_dir() / "bambu-cam-arrow.png"
    glyph_icon("arrow").pixmap(24, 24).save(str(arrow))
    return SETUP_STYLE + ("QComboBox::down-arrow { image: url(%s); width: 12px; height: 12px; }" % arrow.as_posix())


class SetupDialog(QDialog):
    """First-run (and 'Printer settings…') window: find printer, enter code, test, save."""

    def __init__(self, cfg=None):
        super().__init__()
        self.setWindowTitle("Connect your printer")
        self.setStyleSheet(setup_style())
        self.setMinimumWidth(440)
        self.config = None
        self.codes = slicer_access_codes()
        self.probe = None
        self.discovery = None
        self.saved_unverified = False

        title = QLabel("Connect your printer", objectName="title")
        sub = QLabel("Your printer and this computer must be on the same network.",
                     objectName="muted", wordWrap=True)

        self.printer = QComboBox(editable=True)
        self.printer.lineEdit().setPlaceholderText("Searching the network…")
        self.printer.currentIndexChanged.connect(self.on_printer_picked)
        self.printer.editTextChanged.connect(self.on_input_changed)
        self.rescan = QPushButton("Search again")
        self.rescan.clicked.connect(self.scan)
        row = QHBoxLayout()
        row.addWidget(self.printer, 1)
        row.addWidget(self.rescan)

        self.code = QLineEdit(echoMode=QLineEdit.Password, placeholderText="8 characters")
        self.code.textEdited.connect(self.on_input_changed)
        self.reveal = self.code.addAction(glyph_icon("eye"), QLineEdit.TrailingPosition)
        self.reveal.setToolTip("Show access code")
        self.reveal.triggered.connect(self.toggle_reveal)
        self.code_hint = QLabel("On the printer screen: Settings → Network (WLAN) → Access Code.",
                                objectName="hint", wordWrap=True)

        self.preview = QLabel("Pick your printer and enter its access code.",
                              objectName="preview", alignment=Qt.AlignCenter, wordWrap=True)
        self.preview.setFixedHeight(230)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        self.connect_btn = QPushButton("Connect", objectName="primary", default=True)
        self.connect_btn.clicked.connect(self.on_connect)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(self.cancel_btn)
        buttons.addWidget(self.connect_btn)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(6)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(12)
        lay.addWidget(QLabel("Printer"))
        lay.addLayout(row)
        lay.addSpacing(10)
        lay.addWidget(QLabel("Access code"))
        lay.addWidget(self.code)
        lay.addWidget(self.code_hint)
        lay.addSpacing(12)
        lay.addWidget(self.preview)
        lay.addSpacing(10)
        lay.addLayout(buttons)

        self.timeout = QTimer(self, singleShot=True, interval=20000)
        self.timeout.timeout.connect(self.on_timeout)

        if cfg:
            self.printer.setEditText(cfg.get("ip", ""))
            self.code.setText(str(cfg.get("access_code", "")))
        self.scan()

    # --- discovery ---

    def scan(self):
        if self.discovery and self.discovery.isRunning():
            return
        self.rescan.setEnabled(False)
        self.rescan.setText("Searching…")
        self.discovery = Discovery()
        self.discovery.found.connect(self.on_found)
        self.discovery.finished.connect(self.on_scan_done)
        self.discovery.start()

    def on_found(self, d):
        for i in range(self.printer.count()):
            if self.printer.itemData(i)["ip"] == d["ip"]:
                return
        typed = self.printer.currentText().strip()
        self.printer.addItem(f"{d['name']}  ·  {d['ip']}", d)
        if not typed or typed == d["ip"]:
            self.printer.setCurrentIndex(self.printer.count() - 1)

    def on_scan_done(self):
        self.rescan.setEnabled(True)
        self.rescan.setText("Search again")
        self.printer.lineEdit().setPlaceholderText(
            "Printer IP address, e.g. 192.168.1.50" if self.printer.count() == 0
            else "Pick a printer or type its IP address")

    def selected_ip(self):
        text = self.printer.currentText().strip()
        i = self.printer.currentIndex()
        if i >= 0 and self.printer.itemText(i) == text:
            return self.printer.itemData(i)["ip"]
        return text.split("·")[-1].strip()

    def on_printer_picked(self, i):
        if i < 0:
            return
        d = self.printer.itemData(i)
        code = self.codes.get(d["serial"])
        autofilled = bool(code) and self.code.text() in ("", code)
        if autofilled:
            self.code.setText(code)
        hint = ("Filled in from your Bambu Studio settings." if autofilled
                else "On the printer screen: Settings → Network (WLAN) → Access Code.")
        if d["serial"][:3] in ("00M", "00W", "03W"):
            hint += " On X1 printers, also turn on LAN Mode Liveview."
        self.code_hint.setText(hint)
        self.on_input_changed()

    def toggle_reveal(self):
        hidden = self.code.echoMode() == QLineEdit.Password
        self.code.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
        self.reveal.setIcon(glyph_icon("eye-off" if hidden else "eye"))
        self.reveal.setToolTip("Hide access code" if hidden else "Show access code")

    def on_input_changed(self, *_):
        if self.saved_unverified:
            self.saved_unverified = False
            self.connect_btn.setText("Connect")

    # --- test + save ---

    def on_connect(self):
        ip, code = self.selected_ip(), self.code.text().strip()
        if self.saved_unverified:
            self.finish({"ip": ip, "access_code": code, "model": "auto"})
            return
        if not ip or not code:
            self.show_message("Pick a printer and enter its access code.")
            return
        self.set_busy(True)
        self.show_message("Connecting to the camera…")
        self.probe = Probe(ip, code)
        self.probe.done.connect(self.on_probe_done)
        self.probe.start()
        self.timeout.start()

    def on_probe_done(self, ok, msg, img, model):
        self.timeout.stop()
        self.set_busy(False)
        if ok:
            self.preview.setPixmap(QPixmap.fromImage(img).scaled(
                self.preview.size() - QSize(2, 2), Qt.KeepAspectRatio, Qt.SmoothTransformation))
            cfg = {"ip": self.selected_ip(), "access_code": self.code.text().strip(),
                   "model": model, **self.probe.pin}
            QTimer.singleShot(700, lambda: self.finish(cfg))
        else:
            self.show_message(msg)
            self.saved_unverified = True
            self.connect_btn.setText("Save anyway")

    def on_timeout(self):
        if self.probe:
            self.probe.done.disconnect(self.on_probe_done)
            self.probe.cancel()
        self.set_busy(False)
        self.show_message("The printer did not send a picture in 20 seconds.")
        self.saved_unverified = True
        self.connect_btn.setText("Save anyway")

    def finish(self, cfg):
        save_config(cfg)
        self.config = cfg
        self.accept()

    def set_busy(self, busy):
        self.connect_btn.setEnabled(not busy)
        self.printer.setEnabled(not busy)
        self.code.setEnabled(not busy)

    def show_message(self, text):
        self.preview.setPixmap(QPixmap())
        self.preview.setText(text)

    def done(self, r):
        for t in (self.probe, self.discovery):
            if t and t.isRunning():
                if t is self.probe:
                    t.cancel()
                t.wait(3000)
        super().done(r)


def test_picture():
    """A drawn JPEG of a print, for the test of a model in the setup."""
    image = QImage(640, 360, QImage.Format_RGB32)
    image.fill(QColor(96, 98, 104))
    p = QPainter(image)
    p.fillRect(0, 250, 640, 110, QColor(52, 54, 58))  # the bed
    p.fillRect(260, 150, 120, 120, QColor(230, 120, 40))  # the print
    p.end()
    return to_jpeg(image, 90)


class WatcherDialog(QDialog):
    """The setup of the print watcher: choose a source, then download or test it, and turn it on."""
    removed = Signal()  # the user removes the downloaded detector

    def __init__(self, settings):
        super().__init__()
        self.settings = {**settings, "hosts": list(settings["hosts"])}
        self.worker = None  # the download, or the test of the user's own model
        self.ask = ask
        self.setWindowTitle("Print watcher")
        self.setStyleSheet(setup_style())

        self.source = QComboBox()
        self.source.addItem("Download a detector", "detector")
        self.source.addItem("Use my own model", "own")
        self.interval = QComboBox()
        for label, seconds in INTERVAL_MENU:
            self.interval.addItem(label, seconds)

        files = detector_downloads()
        self.available = bool(files)
        size = f"Download: {round(sum(f.size for f in files) / 1e6)} MB. " if files else ""
        facts = QLabel(f"{OBICO.name} finds {OBICO.finds}. {size}Maker: {OBICO.maker}. License: {OBICO.license}.\n"
                       "It runs on this computer and sends no pictures." if files else
                       f"{OBICO.name} does not run on this system. Use the Bambu Cam package or your own model.",
                       wordWrap=True)
        self.remove_btn = QPushButton("Remove")
        self.remove_btn.clicked.connect(self.on_remove)
        self.detector_view = QWidget()
        row = QHBoxLayout(self.detector_view)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(facts, 1)
        row.addWidget(self.remove_btn, 0, Qt.AlignTop)

        self.address = QLineEdit(settings["address"], placeholderText="http://localhost:11434")
        self.model = QLineEdit(settings["model"], placeholderText="qwen3.5:4b")
        self.key = QLineEdit(settings["key"], echoMode=QLineEdit.Password, placeholderText="Only if the server needs one")
        self.own_view = QWidget()
        own = QVBoxLayout(self.own_view)
        own.setContentsMargins(0, 0, 0, 0)
        own.setSpacing(6)
        for label, field in (("Address", self.address), ("Model", self.model), ("Key", self.key)):
            own.addWidget(QLabel(label))
            own.addWidget(field)
        own.addWidget(QLabel(
            "It finds spaghetti and detached parts. The server needs the OpenAI chat API, and the model must see "
            "pictures. For Ollama: install it, run “ollama pull qwen3.5:4b”, then enter the address and the model "
            "as shown above. How well it finds failures depends on the model.", objectName="hint", wordWrap=True))

        self.message = QLabel(objectName="message", wordWrap=True, textFormat=Qt.PlainText)  # can hold text of a server
        self.message.setMinimumHeight(34)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        self.go = QPushButton(objectName="primary", default=True)
        self.go.clicked.connect(self.on_go)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(cancel)
        buttons.addWidget(self.go)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(6)
        lay.addWidget(QLabel("Print watcher (experimental)", objectName="title"))
        lay.addWidget(QLabel("A model checks the camera picture during a print and alerts you to a possible failure. "
                             "It can miss failures and give false alarms.", objectName="muted", wordWrap=True))
        lay.addSpacing(12)
        lay.addWidget(self.source)
        lay.addSpacing(4)
        lay.addWidget(self.detector_view)
        lay.addWidget(self.own_view)
        lay.addSpacing(10)
        lay.addWidget(QLabel("Check every"))
        lay.addWidget(self.interval)
        lay.addWidget(QLabel("The watcher stops while the computer sleeps.", objectName="hint"))
        lay.addSpacing(6)
        lay.addWidget(self.message)
        lay.addStretch(1)
        lay.addLayout(buttons)

        self.interval.activated.connect(lambda _: self.settings.update(
            {f"{self.source.currentData()}_interval": self.interval.currentData()}))
        self.source.currentIndexChanged.connect(self.show_source)
        self.source.setCurrentIndex(max(0, self.source.findData(settings["source"] or "detector")))
        self.show_source()

    def show_source(self, *_):
        source, installed = self.source.currentData(), installed_detector() is not None
        self.detector_view.setVisible(source == "detector")
        self.own_view.setVisible(source == "own")
        self.remove_btn.setVisible(installed)
        self.interval.setCurrentIndex(self.interval.findData(self.settings[f"{source}_interval"]))
        self.go.setText("Test and turn on" if source == "own" else "Turn on" if installed else "Download and turn on")
        self.go.setEnabled(source == "own" or self.available)
        self.say("")

    def say(self, text):
        """Show a message, and fit the window to its wrapped texts."""
        self.message.setText(text)
        self.layout().activate()
        self.setFixedSize(460, self.layout().totalHeightForWidth(460))

    def set_busy(self, text):
        """While the worker runs, only Cancel works."""
        for w in (self.source, self.detector_view, self.own_view, self.interval, self.go):
            w.setEnabled(not text)
        self.say(text)

    def on_remove(self):
        self.removed.emit()
        self.show_source()

    def on_go(self):
        self.settings["source"] = self.source.currentData()
        if self.settings["source"] == "own":
            self.settings.update(address=self.address.text().strip(), model=self.model.text().strip(),
                                 key=self.key.text().strip())
            self.test()
        elif installed_detector():
            self.accept()
        else:
            self.worker = DetectorInstaller()
            self.worker.progress.connect(lambda percent: self.say(f"Downloading… {percent}%"))
            self.worker.done.connect(self.on_installed, Qt.QueuedConnection)
            self.set_busy("Downloading…")
            self.worker.start()

    def on_installed(self, error):
        self.worker.wait()
        self.worker = None
        self.set_busy("")
        if error:
            self.say(f"The detector is not installed. {error}")
        else:
            self.accept()

    def test(self):
        try:
            source = OwnModel(*(self.settings[k] for k in ("address", "model", "key", "hosts")))
        except NoAnswer as e:
            self.say(str(e))
            return
        self.worker = Check(source, test_picture())
        self.worker.done.connect(self.on_tested, Qt.QueuedConnection)
        self.set_busy("Testing the model. The first answer can take a minute or two…")
        self.worker.start()

    def on_tested(self, result):
        self.worker.wait()
        self.worker = None
        self.set_busy("")
        if isinstance(result, Unconfirmed):
            send = "Send pictures"
            if self.ask(f"{result.host} is on the internet. Bambu Cam will send camera pictures to it during each print.",
                        [send, "Cancel"], default="Cancel", escape="Cancel") == send:
                self.settings["hosts"].append(result.host)
                self.test()
        elif isinstance(result, NoAnswer):
            self.say(f"The test failed: {result}")
        else:
            self.accept()

    def done(self, r):
        worker, self.worker = self.worker, None
        if worker:
            worker.done.disconnect()
            worker.requestInterruption()
            if isinstance(worker, Check):
                worker.source.stop()
            retire(worker)
        super().done(r)


def ask(text, buttons, default=None, escape=None):
    """A question with named buttons: the label of the chosen one. Esc chooses `escape`, or
    closes the question with None."""
    box = QMessageBox(QMessageBox.Question, "Bambu Cam", text)
    made = {label: box.addButton(label, QMessageBox.AcceptRole) for label in buttons}
    if default:
        box.setDefaultButton(made[default])
    if escape is None:
        made[None] = box.addButton(QMessageBox.Cancel)
        made[None].hide()
    box.setEscapeButton(made[escape])
    box.exec()
    return next((label for label, button in made.items() if button is box.clickedButton()), None)


class AptDialog(QDialog):
    """Linux: apt installs the update. The window shows the command, with a Copy button."""

    def __init__(self, version):
        super().__init__()
        self.setWindowTitle("Update Bambu Cam")
        self.setStyleSheet(SETUP_STYLE)
        self.setMinimumWidth(440)
        title = QLabel(f"Bambu Cam {version} is available", objectName="title")
        sub = QLabel("Your package manager installs it. Run this in a terminal:", objectName="muted",
                     wordWrap=True)
        self.command = QLineEdit(APT_COMMAND, readOnly=True)
        self.copy = QPushButton("Copy", objectName="primary", default=True)
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(APT_COMMAND))
        row = QHBoxLayout()
        row.addWidget(self.command, 1)
        row.addWidget(self.copy)
        close = QPushButton("Close")
        close.clicked.connect(self.close)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        buttons.addWidget(close)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(6)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(10)
        lay.addLayout(row)
        lay.addSpacing(12)
        lay.addLayout(buttons)


def prefer_xwayland(env):
    """On Wayland, run through XWayland: Wayland lets no app keep itself on top
    or restore its position. A user-set QT_QPA_PLATFORM always wins."""
    if env.get("WAYLAND_DISPLAY") and env.get("DISPLAY") and "QT_QPA_PLATFORM" not in env:
        env["QT_QPA_PLATFORM"] = "xcb"


def runtime_dir():
    """The user's private runtime directory (0700); Qt checks its owner and mode.
    On Windows, %TEMP%, which is per-user."""
    if WINDOWS:
        return Path(tempfile.gettempdir())
    path = QStandardPaths.writableLocation(QStandardPaths.RuntimeLocation)
    return Path(path or tempfile.mkdtemp(prefix="bambu-cam-"))


def script_stamp():
    """Identifies the installed file of this app: a package update replaces it.
    None while the file is missing, and on Windows, where setup cannot replace a running app."""
    if WINDOWS:
        return None
    try:
        st = os.stat(__file__)
    except OSError:
        return None
    return st.st_ino, st.st_mtime_ns


def main():
    started_from = script_stamp()
    prefer_xwayland(os.environ)
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("bambu-cam")
    qapp.setApplicationDisplayName("Bambu Cam")
    qapp.setDesktopFileName("bambu-cam")
    qapp.setWindowIcon(QIcon(str(APP_DIR / "bambu-cam.ico")) if WINDOWS else QIcon.fromTheme("bambu-cam"))
    qapp.setQuitOnLastWindowClosed(False)

    # single instance: a second launch asks the first to show itself
    # a private directory: no other user can take it. Windows: a named pipe, with an ACL
    # for this user only (UserAccessOption below)
    name = f"bambu-cam-{getpass.getuser()}" if WINDOWS else str(runtime_dir() / "bambu-cam.sock")
    probe = QLocalSocket()
    probe.connectToServer(name)
    if probe.waitForConnected(300):
        probe.write(b"show")
        probe.waitForBytesWritten(300)
        return
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.UserAccessOption)
    if not server.listen(name):
        print(f"bambu-cam: single-instance socket: {server.errorString()}", file=sys.stderr)

    cfg = load_config()
    if cfg is None:
        dlg = SetupDialog()
        if dlg.exec() != QDialog.Accepted:
            return
        cfg = dlg.config
    app = App(qapp, cfg)

    def on_launch():
        while server.hasPendingConnections():
            conn = server.nextPendingConnection()
            conn.disconnected.connect(conn.deleteLater)
            conn.disconnectFromServer()
        if script_stamp() not in (None, started_from):
            app.quit(restart=True)
        else:
            app.show()

    server.newConnection.connect(on_launch)
    app.show()
    code = qapp.exec()
    if app.installer:
        run_installer(app.installer)
    elif app.restart:  # become the new version
        os.execv(sys.executable, sys.orig_argv)
    sys.exit(code)


if __name__ == "__main__":
    main()
