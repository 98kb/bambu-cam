#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["PySide6-Essentials==6.12.1"]
# ///
"""Live camera window for Bambu Lab printers. It floats on top of other windows.

Config: ~/.config/bambu-cam/config.toml, on Windows %APPDATA%\\bambu-cam\\config.toml
(written by the first start)
    ip = "192.168.1.50"
    access_code = "12345678"
    model = "auto"   # auto | x1 (RTSP :322) | p1 (JPEG :6000) | a1 (JPEG :6000)
    cert_sha256 = "…" # printer TLS certificate, pinned at the first connection

Controls: drag or the arrow keys = move, wheel or + and - = resize, double-click = large or back,
pointer or Tab = buttons and print facts (MQTT :8883), right-click = settings, Esc = hide to tray.
The first start, the settings and the updates are pages in the same window. DESIGN.md has the look.
Timelapse: with a mode set in the settings, each print gives a video in the Videos folder.
On the A1 and A1 mini, Steady bed picks (or moves) frames so that the bed stays still.
Print watcher: a downloaded detector, or a model that the user connects, checks the camera
picture during a print (watcher.toml, next to config.toml).
Agent connection: with it on in the settings, `bambu-cam --mcp` is a read-only MCP server for an AI
agent on this computer, such as Claude Code. It reaches the running app over a user-only local socket.
Only one instance runs; launching again shows the window, or restarts it after an update.
Updates: a release build asks GitHub for the latest release at the start and once a day
(the settings turn this off); on Windows the app installs it, on Linux apt does.
On Wayland it runs through XWayland; set QT_QPA_PLATFORM=wayland to opt out.
"""

import base64
import collections
import concurrent.futures
import contextlib
import ctypes
import ctypes.util
import errno
import functools
import getpass
import hashlib
import html
import http.client
import io
import ipaddress
import itertools
import json
import math
import operator
import os
import platform
import queue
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
from PySide6.QtCore import (QBuffer, QByteArray, QCoreApplication, QEvent, QIODevice, QMargins, QPoint, QPointF,
                            QRect, QRectF, QSettings, QSize, QStandardPaths, Qt, QThread, QTimer, QUrl,
                            QVariantAnimation, Signal)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import (QColor, QContextMenuEvent, QDesktopServices, QFont, QFontDatabase,
                           QFontMetrics, QFontMetricsF, QIcon, QImage, QImageReader, QPainter,
                           QPainterPath, QPen, QPixmap, QPolygonF)
from PySide6.QtWidgets import (QAbstractButton, QApplication, QCheckBox, QComboBox, QFrame, QGraphicsBlurEffect,
                               QGraphicsPixmapItem, QGraphicsScene, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMenu, QProgressBar, QPushButton, QRadioButton, QSizePolicy,
                               QSystemTrayIcon, QToolTip, QVBoxLayout, QWidget)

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
TIMELAPSE_CHOICES = (("Off", "off"), ("Same length", "same"), ("Longer for longer prints", "longer"))
ASPECT = 16 / 9
MIN_W, MAX_W = 240, 1920
HIDDEN_GAP = 1  # seconds between two pictures while the window is hidden
# Data files: next to this script, or in the PyInstaller bundle
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))


# ---------- stream sources: each yields JPEG bytes ----------

def port_open(ip, port, timeout=2.0):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


class CertificateChanged(ConnectionError):
    """The printer shows another certificate than the saved one. `seen` is its SHA-256."""

    def __init__(self, seen):
        super().__init__("the printer's certificate has changed")
        self.seen = seen


class CameraFailed(ConnectionError):
    """The printer answers, but its camera gives no video."""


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
                raise CertificateChanged(fp)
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
        except OSError as e:
            raise CameraFailed(f"ffmpeg did not start: {e}") from e
        finally:
            server.close()
            remove_playlist()
        client.settimeout(None)
        threading.Thread(target=relay, args=(client, printer), daemon=True).start()
        buf = bytearray()
        while not stop():
            chunk = proc.stdout.read1(65536)
            if not chunk:
                raise CameraFailed("ffmpeg exited")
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


CAMERAS = {"x1": x1_frames, "p1": p1_frames, "a1": p1_frames}  # the `model` setting: its camera stream


class Stream(QThread):
    frame = Signal(QImage, object)  # the picture, and its JPEG bytes
    trying = Signal()
    failed = Signal(str, int, str)  # why (a key of REASONS), seconds to the next try, a new certificate or ""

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
                self.trying.emit()
                if model not in CAMERAS:  # "auto"
                    model = "x1" if port_open(ip, 322) else "p1"
                source = CAMERAS[model]
                connect = lambda port: printer_tls(ip, port, trust, self._set_closer)
                for jpg in source(connect, code, lambda: self._stop, self._set_closer):
                    if time.monotonic() - last < self.min_gap:
                        continue
                    img = decode(jpg)
                    if not img.isNull():
                        last = time.monotonic()
                        self.frame.emit(img, jpg)
                        backoff = 1
            except Exception as e:  # reconnect on any stream failure
                if self._stop:
                    break
                why = ("cert" if isinstance(e, CertificateChanged) else "code" if isinstance(e, PermissionError)
                       else "camera" if isinstance(e, CameraFailed) else "answer")
                self.failed.emit(why, backoff, getattr(e, "seen", ""))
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
    lost = Signal()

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
            except Exception:  # reconnect on any failure
                if self._stop:
                    break
                self.lost.emit()
                for _ in range(backoff * 10):
                    if self._stop:
                        return
                    time.sleep(0.1)
                backoff = min(backoff * 2, 60)


ACTIVE = {"PREPARE", "RUNNING", "PAUSE"}
ENDED = ("FINISH", "FAILED")
STATES = {"IDLE": "Idle", "PREPARE": "Preparing", "RUNNING": "Printing", "PAUSE": "Paused",
          "FINISH": "Finished", "FAILED": "Failed"}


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


def time_left(minutes):
    h, m = divmod(max(0, int(minutes or 0)), 60)
    return " ".join([*([f"{h} h"] if h else []), *([f"{m} min"] if m else []), "left"]) if h or m else ""


Facts = collections.namedtuple("Facts", "code state glance about percent left bar")


def print_facts(report):
    """What the camera window says about the print: the one name of its state, the short text at
    rest, the job or else the printer, the percent, the time, and how far the bar is (None: no bar)."""
    code = report.get("gcode_state")
    state = STATES.get(code, "Live")
    percent = {"PREPARE": 0, "FINISH": 100}.get(code, max(0, min(100, int(report.get("mc_percent") or 0))))
    left = time_left(report.get("mc_remaining_time")) if code in ("RUNNING", "PAUSE") else ""
    glance = left if code == "RUNNING" and left else f"{state} at {percent}%" if code in ("PAUSE", "FAILED") else state
    printing = code in STATES and code != "IDLE"
    return Facts(code, state, glance, (printing and report.get("subtask_name")) or report.get("_model", ""),
                 f"{percent}%" if printing and code != "FINISH" else "", "done" if code == "FAILED" else left,
                 percent if printing else None)


# ---------- agent connection ----------
# An agent on this computer, such as Claude Code, starts `bambu-cam --mcp`: an MCP server on its stdin
# and stdout. That relay forwards each tool call to the running app over a local socket that only
# this user can open, and the app answers. Nothing here can change the printer or the settings.

AGENT_HISTORY = 50  # alerts that an agent can read back
AGENT_LINE = 64 * 1024  # most bytes of one request from a relay
AGENT_RETRY = 5  # seconds between two tries of the relay to reach the app
AGENT_WAIT = 10  # seconds that the relay waits for an answer of the app
AGENT_OFF = ("Bambu Cam is not running, or its agent connection is off. Ask the user to open Bambu Cam "
             "and turn on Settings → Agent → Agent connection.")
AGENT_SLOW = f"Bambu Cam did not answer in {AGENT_WAIT} seconds. Try again."
PICTURES_OFF = ("Camera pictures is off, so agents get no pictures. The user can turn it on in Bambu Cam: "
                "Settings → Agent → Camera pictures.")
PRINTER_GONE = "The printer is not connected. Bambu Cam has no current facts about the print."
NO_PICTURE = "There is no camera picture now: the camera is not connected."
VIDEO_NAME = re.compile(r"(.*) (\d{4}-\d{2}-\d{2})(?: \(\d+\))?\.mp4")  # as move_video names them
MCP_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")  # the newest first
NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}
AGENT_TOOLS = [
    {"name": "print_status", "title": "Print status",
     "description": "How the print is going now: the printer model, its state, the job name, the progress, the "
                    "time left, and the nozzle and bed temperatures in °C. When the printer is not connected, it "
                    "says so and gives no old facts.",
     "inputSchema": NO_ARGUMENTS},
    {"name": "print_alerts", "title": "Print alerts",
     "description": "The print alerts that Bambu Cam found (finished, failed, paused, the printer went silent, a "
                    "possible failure that the print watcher saw), oldest first, with their number and time. Give "
                    "`after`, the number of the last alert you saw, to get only newer ones. `latest` is the number "
                    "of the newest alert so far, also when the list is empty. Bambu Cam keeps the "
                    "last 50. Ask again from time to time: Bambu Cam does not send them by itself. With camera "
                    "pictures on, an alert includes its picture.",
     "inputSchema": {"type": "object", "properties": {"after": {"type": "integer", "minimum": 0}},
                     "additionalProperties": False}},
    {"name": "timelapses", "title": "Timelapses",
     "description": "The timelapse videos that Bambu Cam saved, newest first, with the print name and date. The "
                    "path of each video is included only while camera pictures are on.",
     "inputSchema": NO_ARGUMENTS},
    {"name": "camera_picture", "title": "Camera picture",
     "description": "The newest camera picture of the printer, as a JPEG, while camera pictures are on.",
     "inputSchema": NO_ARGUMENTS},
]
for _tool in AGENT_TOOLS:
    _tool["annotations"] = {"readOnlyHint": True, "openWorldHint": False}
MCP_INSTRUCTIONS = ("Bambu Cam shows a Bambu Lab 3D printer. These tools only read: no tool can start, pause or "
                    "stop a print, switch the light or change a setting. The user does every printer action. "
                    "When something goes wrong, tell the user.")


class AgentLog:
    """The last alerts for agents. Each one has a number, so an agent asks only for newer ones. The
    numbers start from the clock, so they do not restart when Bambu Cam restarts under an agent."""
    Alert = collections.namedtuple("Alert", "number time title text jpg")

    def __init__(self, size=AGENT_HISTORY):
        self.alerts = collections.deque(maxlen=size)
        self.count = int(time.time())

    def add(self, title, text, jpg, when):
        self.count += 1
        self.alerts.append(self.Alert(self.count, when, title, text, jpg))

    def after(self, number):
        return [a for a in self.alerts if a.number > number]

    def clear(self):
        self.alerts.clear()


# What an agent can read now: the printer report while it is current, else None; whether camera pictures
# are on; the newest camera picture while the camera is connected; the alerts; the videos folder.
AgentView = collections.namedtuple("AgentView", "report pictures jpg log videos")


def agent_status(report):
    if report is None:
        return {"connected": False, "text": PRINTER_GONE}
    f = print_facts(report)
    out = {"connected": True, "printer": report.get("_model", ""), "state": f.state}
    if f.bar is not None:
        out.update(job=report.get("subtask_name") or "", progress=f"{f.bar}%")
        if f.left and f.code != "FAILED":
            out["time_left"] = f.left
    for kind in ("nozzle", "bed"):
        now = report.get(f"{kind}_temper")
        if isinstance(now, (int, float)):
            out[kind] = {"now": round(now), "target": round(report.get(f"{kind}_target_temper") or 0)}
    return out


def agent_timelapses(folder, pictures):
    try:
        videos = sorted(folder.glob("*.mp4"), key=lambda v: v.stat().st_mtime, reverse=True)
    except OSError:
        videos = []
    out = []
    for video in videos:
        name = VIDEO_NAME.fullmatch(video.name)
        if name:
            out.append({"print": name[1], "date": name[2], **({"path": str(video)} if pictures else {})})
    return out


def text_content(value):
    return {"type": "text", "text": value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)}


def image_content(jpg):
    return {"type": "image", "data": base64.b64encode(jpg).decode(), "mimeType": "image/jpeg"}


def pictures_state(view):
    return {"pictures": "on"} if view.pictures else {"pictures": "off", "note": PICTURES_OFF}


def agent_answer(tool, args, view):
    """The answer to one tool call, as MCP content."""
    if tool == "print_status":
        return {"content": [text_content(agent_status(view.report))]}
    if tool == "print_alerts":
        after = args.get("after") if isinstance(args, dict) else 0
        alerts = view.log.after(after if isinstance(after, int) and not isinstance(after, bool) else 0)
        content = [text_content({"alerts": [{"number": a.number, "time": time.strftime("%Y-%m-%dT%H:%M:%S%z",
                                                                                      time.localtime(a.time)),
                                             "title": a.title, "text": a.text} for a in alerts],
                                 "latest": view.log.count, **pictures_state(view)})]
        for a in alerts:
            if view.pictures and a.jpg:
                content += [text_content(f"The picture of alert {a.number}:"), image_content(a.jpg)]
        return {"content": content}
    if tool == "timelapses":
        return {"content": [text_content({"timelapses": agent_timelapses(view.videos, view.pictures),
                                          **pictures_state(view)})]}
    if tool == "camera_picture":
        if not view.pictures:
            return {"content": [text_content(PICTURES_OFF)]}
        return {"content": [image_content(view.jpg) if view.jpg else text_content(NO_PICTURE)]}
    return {"content": [text_content(f"There is no tool named {tool!r}. The agent connection can only read.")],
            "isError": True}


def mcp_reply(message, call):
    """The answer of the relay to one MCP message, or None for a notification. `call(name, arguments)`
    asks the app."""
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Send one message at a time."}}
    if "id" not in message:
        return None
    method, params = message.get("method"), message.get("params")
    params = params if isinstance(params, dict) else {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {"protocolVersion": asked if asked in MCP_VERSIONS else MCP_VERSIONS[0],
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "bambu-cam", "title": "Bambu Cam", "version": app_version() or "source"},
                  "instructions": MCP_INSTRUCTIONS}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": AGENT_TOOLS}
    elif method == "tools/call":
        arguments = params.get("arguments")
        result = call(str(params.get("name")), arguments if isinstance(arguments, dict) else {})
    else:
        return {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": f"No method {method!r}."}}
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


def local_socket_name(stem):
    """Only this user can open it: a socket in a private directory, or on Windows a named pipe with an
    ACL for this user only (UserAccessOption)."""
    return f"{stem}-{getpass.getuser()}" if WINDOWS else str(runtime_dir() / f"{stem}.sock")


def agent_socket_name():
    return local_socket_name("bambu-cam-agent")


class AgentLink:
    """The relay's connection to the app. While it is open, the app counts one agent session."""

    def __init__(self, name):
        self.name, self.socket, self.got = name, None, b""

    def connected(self):
        """Keep the connection, or try to open it again."""
        if self.socket is not None:
            self.socket.waitForReadyRead(0)  # notices a connection that the app closed
            if self.socket.state() == QLocalSocket.ConnectedState:
                return True
            self.socket = None
        socket = QLocalSocket()
        socket.connectToServer(self.name)
        if socket.waitForConnected(500):
            self.socket, self.got = socket, b""
            return True
        return False

    def call(self, name, arguments):
        off = {"content": [text_content(AGENT_OFF)]}
        if not self.connected():
            return off
        self.socket.write(json.dumps({"tool": name, "args": arguments}).encode() + b"\n")
        end = time.monotonic() + AGENT_WAIT
        while b"\n" not in self.got:
            left = end - time.monotonic()
            if left <= 0 or not self.socket.waitForReadyRead(int(left * 1000)):
                slow = self.socket.state() == QLocalSocket.ConnectedState  # else the app closed it
                self.socket.abort()
                self.socket = None  # the next call connects again
                return {"content": [text_content(AGENT_SLOW)], "isError": True} if slow else off
            self.got += bytes(self.socket.readAll())
        line, self.got = self.got.split(b"\n", 1)
        return json.loads(line)


def std_pipe(stream, number):
    """The binary stdin or stdout. The Windows build has no console, so Python can leave them None,
    although the agent gave the process its pipes."""
    if stream is not None:
        return stream.buffer
    import msvcrt
    get = ctypes.windll.kernel32.GetStdHandle
    get.restype = ctypes.c_void_p
    return os.fdopen(msvcrt.open_osfhandle(get(-10 - number), 0), "wb" if number else "rb")


def relay_mcp():
    """`bambu-cam --mcp`: an MCP server on stdin and stdout, for an agent on this computer."""
    QCoreApplication(sys.argv)
    link = AgentLink(agent_socket_name())
    lines = queue.Queue()
    stdin, stdout = std_pipe(sys.stdin, 0), std_pipe(sys.stdout, 1)

    def read():
        for line in stdin:
            lines.put(line)
        lines.put(None)

    threading.Thread(target=read, daemon=True).start()
    link.connected()
    while True:
        try:
            line = lines.get(timeout=AGENT_RETRY)
        except queue.Empty:
            link.connected()  # so the sign shows also when Bambu Cam starts after the agent
            continue
        if line is None:
            return
        if not line.strip():
            continue
        try:
            reply = mcp_reply(json.loads(line), link.call)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Not JSON."}}
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False).encode() + b"\n")
            stdout.flush()


class AgentServer(QLocalServer):
    """The app's side: one connection for each relay, one JSON line for each request and answer."""
    sessions = Signal(int)

    def __init__(self, answer):
        super().__init__()
        self.answer = answer  # (tool, arguments) -> MCP content
        self.links = {}  # each open connection, with the bytes of its next request
        self.setSocketOptions(QLocalServer.UserAccessOption)
        self.newConnection.connect(self._take)

    def start(self):
        if self.isListening():
            return
        QLocalServer.removeServer(agent_socket_name())  # left by a run that was killed
        if not self.listen(agent_socket_name()):
            print(f"bambu-cam: agent socket: {self.errorString()}", file=sys.stderr)

    def stop(self):
        self.close()
        links, self.links = self.links, {}
        for link in links:
            link.abort()
            link.deleteLater()
        if links:
            self.sessions.emit(0)

    def _take(self):
        while self.hasPendingConnections():
            link = self.nextPendingConnection()
            self.links[link] = b""
            link.readyRead.connect(lambda link=link: self._read(link))
            link.disconnected.connect(lambda link=link: self._drop(link))
        self.sessions.emit(len(self.links))

    def _read(self, link):
        if link not in self.links:
            return
        got = self.links[link] + bytes(link.readAll())
        while b"\n" in got:
            line, got = got.split(b"\n", 1)
            try:
                request = json.loads(line)
                reply = self.answer(str(request["tool"]), request.get("args") or {})
            except (ValueError, KeyError, TypeError, AttributeError):
                reply = {"content": [text_content("Bambu Cam did not understand the request.")], "isError": True}
            link.write(json.dumps(reply, ensure_ascii=False).encode() + b"\n")
        if len(got) > AGENT_LINE:
            link.abort()
            return
        self.links[link] = got

    def _drop(self, link):
        if self.links.pop(link, None) is not None:
            link.deleteLater()
            self.sessions.emit(len(self.links))


def agents_words(n):
    """For the tray tooltip."""
    return "Agent connected" if n == 1 else f"{n} agents connected"


def agent_sign_words(n, pictures):
    """The name and tooltip of the sign. "Connected" means that a session keeps the connection open."""
    return f"{'An agent is' if n == 1 else f'{n} agents are'} connected" + (
        ". It can see the camera pictures" if pictures else "")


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
STEADY_CHOICES = (("Off", "off"), ("Pick frames", "pick"), ("Move frames", "move"))
STEADY_MODES = tuple(key for _, key in STEADY_CHOICES)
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


def decode(jpg, width=None):
    """The JPEG as a QImage: null if it is damaged, or narrower than `width`. libjpeg scales it to `width`.

    Use this in all threads, and not QImage.fromData or QPixmap.loadFromData. These wait for a lock of Qt
    while they hold the lock of Python; a reader in another thread takes the two locks in the other order,
    and the app stops for ever."""
    buffer = QBuffer()
    buffer.setData(QByteArray(jpg))
    buffer.open(QIODevice.ReadOnly)
    reader = QImageReader(buffer, b"JPG")
    if width:
        size = reader.size()
        if not size.isValid() or size.width() < width:
            return QImage()
        reader.setScaledSize(QSize(width, max(8, round(width * size.height() / size.width()))))
    return reader.read()


def small_gray(jpg):
    """The JPEG as rows of gray bytes, TRACK_WIDTH wide, or None."""
    image = decode(jpg, TRACK_WIDTH)
    if image.isNull():
        return None
    image = image.convertToFormat(QImage.Format_Grayscale8)
    data, line = bytes(image.constBits()), image.bytesPerLine()
    return [data[y * line:y * line + image.width()] for y in range(image.height())]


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
            self._alert(f"No connection since {self._percent}%", self._name)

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
                self._alert("Connected again", f"{name or 'Print'}, {STATES[state].lower()}, {percent}%")
        elif same and state != self.state:
            if state in ENDED and self.active:
                self._ended(state, percent)
            elif state == "PAUSE" and self.active:
                self._alert(f"Paused at {percent}%", name)
        self.state, self._name, self._percent = state, report.get("subtask_name") or "", percent

    def _ended(self, state, percent):
        self._alert(STATES[state] if state == "FINISH" else f"{STATES[state]} at {percent}%", self._name)

    def _alert(self, event, name):
        self.send(event, name or "Print", self.jpg)


# ---------- print watcher ----------

GOOD, DARK = "good", "dark"  # check results that are not a failure
FAILURES = {"spaghetti": "Possible spaghetti", "detached": "Possible detached part"}
NOT_WATCHED = "The print is not watched"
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
                self._stop("There is no connection to the printer.")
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
                self.send(NOT_WATCHED, "The picture is too dark. Turn on the chamber light.", jpg)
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
            self.send(f"{FAILURES[kind]} at {self._percent}%", self._name or "Print", jpg)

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
            self.send(NOT_WATCHED, reason, None)


class NoAnswer(Exception):
    """Why a check gave no result, in words for the user."""


class Unconfirmed(NoAnswer):
    """The model is on an internet host that the user did not confirm."""

    def __init__(self, host):
        super().__init__(f"{host} is on the internet, and you did not allow it. Open the print watcher in the settings.")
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
        image = decode(jpg)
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
INTERVAL_CHOICES = (("10 seconds", 10), ("20 seconds", 20), ("30 seconds", 30), ("1 minute", 60),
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
        out[f"{source}_interval"] = value if value in dict(INTERVAL_CHOICES).values() else default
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
    image = decode(jpg)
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

    app, why = (text, b"bambu-cam"), (text, b"Timelapse is running")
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
NIGHTLY_URL = "https://api.github.com/repos/98kb/bambu-cam/releases/tags/nightly"  # one rolling pre-release
NIGHTLY_SOURCE = Path("/etc/apt/sources.list.d/bambu-cam-nightly.list")  # the app only reads it
CHANNELS = (("Stable", "stable"), ("Nightly", "nightly"))
NIGHTLY_KEY = "/etc/apt/keyrings/bambu-cam-nightly.gpg"
NIGHTLY_ADD = (f"sudo wget -qO {NIGHTLY_KEY} https://bambu-cam.98kb.dev/bambu-cam-nightly.gpg"
               f' && echo "deb [arch=amd64 signed-by={NIGHTLY_KEY}] https://github.com/98kb/bambu-cam/releases/download/nightly /"'
               f" | sudo tee {NIGHTLY_SOURCE.as_posix()} && sudo apt update && sudo apt upgrade")
NIGHTLY_REMOVE = f"sudo rm {NIGHTLY_SOURCE.as_posix()} {NIGHTLY_KEY} && sudo apt update"
RELEASES_PAGE = "https://github.com/98kb/bambu-cam/releases"
INSTALLER = "bambu-cam-setup.exe"  # the name in every release (RELEASING.md)
APT_COMMAND = "sudo apt update && sudo apt upgrade"
CHECK_EVERY = 24 * 3600  # seconds between two automatic checks


def parse_version(text):
    """(1, 12, 0, 0) for "1.12.0" or "v1.12.0", and (1, 12, 0, 20261228) for the nightly build
    "1.12.0+nightly.20261228", which sorts above 1.12.0 and below the next version. Else None."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:\+nightly\.(\d{8}))?", text) if isinstance(text, str) else None
    return tuple(int(part or 0) for part in m.groups()) if m else None


def newer(version, than):
    return parse_version(version) > parse_version(than)


def nightly(version):
    return "+nightly." in version


def nightly_source():
    """Linux: apt gets nightly builds."""
    return NIGHTLY_SOURCE.exists()


def app_version(folder=None):
    """The version that the build wrote next to the app. None for a run from source."""
    try:
        text = ((folder or APP_DIR) / "version").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text if parse_version(text) else None


Release = collections.namedtuple("Release", "version page installer notes")


def release_from_json(data):
    """The release in GitHub's answer, or None when it is not a normal release with a version, or the
    nightly pre-release. Its tag is always "nightly", so its title has the version: "Bambu Cam 1.14.0+nightly.20261228 beta"."""
    if not isinstance(data, dict) or data.get("draft"):
        return None
    if data.get("prerelease"):
        m = re.match(r"Bambu Cam (\S+)", data.get("name") or "") if data.get("tag_name") == "nightly" else None
        version = m and m.group(1)
        if not version or not parse_version(version) or not nightly(version):
            return None
    elif parse_version(data.get("tag_name")):
        version = data["tag_name"].removeprefix("v")
    else:
        return None
    page = data.get("html_url")
    page = page if isinstance(page, str) and page.startswith(RELEASES_PAGE + "/") else RELEASES_PAGE
    installer = next((a.get("browser_download_url") for a in data.get("assets") or ()
                      if isinstance(a, dict) and a.get("name") == INSTALLER), None)
    notes = data.get("body")
    return Release(version, page, installer if isinstance(installer, str) else None, notes if isinstance(notes, str) else "")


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
        self.failed = False  # the last download did not work

    def checked(self, release):
        """A check found this release. True when the user gets a notification for it."""
        if not newer(release.version, self.version):
            return False
        if self.release and newer(release.version, self.release.version):
            self.failed = False  # nobody tried this one
        self.release = release
        if self.state == "none":
            self.state = "available"
        if self.notified and not newer(release.version, self.notified):
            return False
        self.notified = release.version
        return True

    def words(self):
        """What the tray menu and the settings say about the update, and whether the user can select
        it, or None."""
        if self.state == "available":
            return f"Update to {self.release.version}…", True
        if self.state == "waiting":
            return f"Update to {self.release.version} after this print…", True
        if self.state == "downloading":
            return f"Downloading {self.target.version}… {self.percent}%", False
        if self.state == "installing":
            return f"Installing {self.target.version} when the video is saved…", False
        return None


def read_release(url):
    with http_get(url, "application/vnd.github+json") as answer:
        return release_from_json(json.loads(answer.read(1 << 20)))


class Checker(QThread):
    """Reads the latest release and, with `nightly`, also the nightly build. Gives the newer of the two."""
    done = Signal(object, str)  # the release, or None and why

    def __init__(self, nightly=False):
        super().__init__()
        self.nightly = nightly

    def run(self):
        try:
            release = read_release(RELEASES_URL)
            if release is None:
                raise ValueError("no normal release")
        except (OSError, ValueError, http.client.HTTPException) as e:
            self.done.emit(None, str(e) or type(e).__name__)
            return
        if self.nightly:
            try:
                build = read_release(NIGHTLY_URL)
            except (OSError, ValueError, http.client.HTTPException):
                build = None  # no nightly build yet: the stable release is the answer
            if build and newer(build.version, release.version):
                release = build
        self.done.emit(release, "")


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
            if nightly(self.release.version):  # its files change each night under the same names
                build = read_release(NIGHTLY_URL)
                if build is None:
                    raise ValueError("The nightly build is not available now.")
                self.release = build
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


# ---------- look: DESIGN.md has the values and the rules; test_design.py compares the values ----------

COLORS = {
    "now": "#ff7a1f", "now-hover": "#ff9147", "on-now": "#1f0e03", "alert": "#b3170e", "on-alert": "#ffffff",
    "tape": "#e8dcc0", "ink-light": "#14181a", "glass": "#0c0f10b3", "track": "#0c0f10cc", "outline": "#0c0f10", "edge-line": "#ffffff2e",
    "on-picture": "#ffffff", "on-picture-soft": "#ffffffd9", "screen": "#0a0c0d", "screen-soft": "#a7b1b5",
    "sheet-dark": "#14181a", "ink-dark": "#eef1f2", "soft-dark": "#a7b1b5", "well-dark": "#0a0c0d", "edge-dark": "#6f7a7f",
}
TYPE = {"title": (18, True), "body": (13, False), "small": (12, False), "figures": (12, False)}  # px, bold
TRACKING = -0.03  # letter spacing of the figures, in em
ROUNDED = {"inner": 2, "control": 3, "window": 6}
INSET, TAG_PAD = 8, 9
FIELD_GAP, SECTION, SHEET = 10, 14, 16  # between fields, between groups, at the sides of a page
TAG_HEIGHT, ALERT_HEIGHT, BUTTON_HEIGHT = 24, 30, 34
SHADOW_LAYERS = ((1, 3, 0, 0x55), (12, 28, -4, 0x77))  # y offset, blur, spread, alpha
MARGIN = QMargins(24, 14, 24, 36)  # room for the shadow
FADE, GROW = 120, 140  # ms: the tags, the progress bar
NARROW, SMALL = 300, 400  # widths of the camera window with fewer facts, and with smaller text
LARGE = 700  # from this width, the size button makes the window smaller
NOT_A_FAILURE = "Not a failure"
PRINTER_SETTINGS = "Printer settings…"
REASONS = {  # why there is no picture: what went wrong, and what to do next
    "answer": ("The printer does not answer.", "Check that it is on, and on the same network."),
    "code": ("The printer rejected the access code.", "Enter the code that its screen shows now."),
    "cert": ("The printer’s certificate has changed.", "It can be a different printer. No access code was sent."),
    "camera": ("The camera did not open.", "Check the access code, and turn on LAN Mode Liveview on the printer."),
}
ICONS = {  # (SVG path, whether it fills when the function is on), on a 24-unit grid
    "light": (("M12 3a6 6 0 0 0-3.7 10.7c.7.6 1 1.3 1 2.1h5.4c0-.8.3-1.5 1-2.1A6 6 0 0 0 12 3Z", True),
              ("M9.6 19h4.8M10.6 21.5h2.8", False)),
    "pin": (("M9 3.5h6l-.8 6.2 3.3 3v1.8h-11v-1.8l3.3-3Z", True), ("M12 14.5v6", False)),
    "grow": (("M14 4.5h5.5V10M19.5 4.5l-6 6M10 19.5H4.5V14M4.5 19.5l6-6", False),),
    "shrink": (("M13.5 5v5.5H19M13.5 10.5l6-6M10.5 19v-5.5H5M10.5 13.5l-6 6", False),),
    "close": (("M6.5 6.5l11 11M17.5 6.5l-11 11", False),),
    "nozzle": (("M8 3h8v6l3 2.5-7 5.5-7-5.5L8 9Z", True), ("M12 19.5v2", False)),
    "bed": (("M3 17.5h18v3H3Z", True),
            ("M7 13.5c-2-2 2-4 0-6.5M12 13.5c-2-2 2-4 0-6.5M17 13.5c-2-2 2-4 0-6.5", False)),
    "eye": (("M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z", False),
            ("M9.2 12a2.8 2.8 0 1 1 5.6 0a2.8 2.8 0 1 1-5.6 0", False)),
    "down": (("M6 9.5l6 6 6-6", False),),
    "prompt": (("M4.5 7 9.5 12l-5 5M12 17.5h7.5", False),),
}
HEAD_EDGE = "M6 2h10a2 2 0 0 1 2 2v9h-3v2l-3 5h-2l-3-5v-2H4V4a2 2 0 0 1 2-2Z"
HEAD = "M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"


def color(name):
    """A colour of DESIGN.md. There, the alpha is at the end, as in CSS."""
    value = COLORS[name]
    c = QColor(value[:7])
    if len(value) > 7:
        c.setAlpha(int(value[7:], 16))
    return c


HOVER = QColor(255, 255, 255, 26)  # the faint background on hover


def load_fonts():
    """B612 and B612 Mono. Without the files, the app uses the font of the system."""
    for path in sorted((APP_DIR / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(path))


@functools.lru_cache(maxsize=None)
def font(kind="body", bold=None):
    px, heavy = TYPE[kind]
    f = QFont("B612 Mono" if kind == "figures" else "B612")
    f.setStyleHint(QFont.Monospace if kind == "figures" else QFont.SansSerif)
    f.setPixelSize(px)
    f.setBold(heavy if bold is None else bold)
    f.setHintingPreference(QFont.PreferNoHinting)
    if kind == "figures":
        f.setLetterSpacing(QFont.AbsoluteSpacing, TRACKING * px)
    return f


@functools.lru_cache(maxsize=None)
def outline(d):
    """An SVG path as a QPainterPath. It knows the commands that the icons use."""
    path = QPainterPath()
    x = y = sx = sy = cx = cy = 0.0
    last = ""
    size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "A": 7, "Z": 1}
    for cmd, body in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        up, rel = cmd.upper(), cmd.islower()
        n = [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", body)]
        for i in range(0, max(len(n), 1), size[up]):
            v = n[i:i + size[up]]
            ox, oy = (x, y) if rel else (0, 0)
            if up == "Z":
                path.closeSubpath()
                x, y = sx, sy
            elif up == "M" and i == 0:
                x, y = sx, sy = ox + v[0], oy + v[1]
                path.moveTo(x, y)
            elif up in "ML":
                x, y = ox + v[0], oy + v[1]
                path.lineTo(x, y)
            elif up == "H":
                x = ox + v[0]
                path.lineTo(x, y)
            elif up == "V":
                y = oy + v[0]
                path.lineTo(x, y)
            elif up in "CS":
                start = (ox + v[0], oy + v[1]) if up == "C" else (2 * x - cx, 2 * y - cy) if last in ("C", "S") else (x, y)
                cx, cy = ox + v[-4], oy + v[-3]
                x, y = ox + v[-2], oy + v[-1]
                path.cubicTo(*start, cx, cy, x, y)
            elif up == "A":  # a circle, not turned
                r, large, sweep, ex, ey = v[0], v[3], v[4], ox + v[5], oy + v[6]
                dx, dy = ex - x, ey - y
                chord = math.hypot(dx, dy)
                r = max(r, chord / 2)
                h = math.sqrt(max(0, r * r - chord * chord / 4)) * (1 if large != sweep else -1)
                mx, my = (x + ex) / 2 - h * dy / chord, (y + ey) / 2 + h * dx / chord
                a0 = math.degrees(math.atan2(my - y, x - mx))
                a1 = math.degrees(math.atan2(my - ey, ex - mx))
                path.arcTo(QRectF(mx - r, my - r, 2 * r, 2 * r), a0, -((a0 - a1) % 360) if sweep else (a1 - a0) % 360)
                x, y = ex, ey
            last = up
    return path


def draw_icon(p, name, x, y, size, ink, on=False):
    p.save()
    p.translate(x, y)
    p.scale(size / 24, size / 24)
    p.setPen(QPen(ink, 1.5, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
    for d, fills in ICONS[name]:
        p.setBrush(ink if on and fills else Qt.NoBrush)
        p.drawPath(outline(d))
    p.restore()


def icon_picture(name, ink, size=16):
    pm = QPixmap(size * 4, size * 4)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    draw_icon(p, name, 0, 0, size * 4, ink)
    p.end()
    return QIcon(pm)


def rounded(rect, r):
    path = QPainterPath()
    path.addRoundedRect(QRectF(rect), r, r)
    return path


def draw_outline(p, rect, r, ink, wide=1):
    """A line inside the edge of a rounded box."""
    half = wide / 2
    p.setPen(QPen(color(ink), wide))
    p.drawPath(rounded(QRectF(rect).adjusted(half, half, -half, -half), r - half))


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


def cover(img, size, ratio=1.0):
    """The image scaled to fill `size`, with the parts outside it cut off."""
    w, h = round(size.width() * ratio), round(size.height() * ratio)
    big = img.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    out = big.copy((big.width() - w) // 2, (big.height() - h) // 2, w, h)
    out.setDevicePixelRatio(ratio)
    return out


def draw_lamp(p, x, y, live):
    """The live light: orange when the picture is live, else a white outline."""
    if live:
        p.fillRect(QRectF(x - 1, y - 1, 9, 9), color("outline"))
        p.fillRect(QRectF(x, y, 7, 7), color("now"))
    else:
        p.setPen(QPen(color("on-picture"), 1.5, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(x + 0.75, y + 0.75, 5.5, 5.5))


def draw_tag(p, x, y, items, blur=None, right=False, room=math.inf, back=None):
    """A tag on the picture. `items` are ("lamp", live), ("icon", name, on) and ("text", words, font,
    colour name, gap before it). When there is no room, the last text ends with three dots.
    Returns the rectangle of the tag."""
    widths = []
    for i, (kind, *rest) in enumerate(items):
        gap = 0 if i == 0 else rest[3] if kind == "text" else 7
        widths.append(gap + {"lamp": 7, "icon": 13}.get(kind, 0) + (
            math.ceil(QFontMetricsF(rest[1]).horizontalAdvance(rest[0])) if kind == "text" else 0))
    over = 2 * TAG_PAD + sum(widths) - room
    last = max((i for i, item in enumerate(items) if item[0] == "text"), default=None)
    if over > 0 and last is not None:
        kind, words, f, ink, gap = items[last]
        widths[last] -= over
        items = [*items[:last], (kind, QFontMetricsF(f).elidedText(words, Qt.ElideRight, widths[last] - gap), f, ink, gap),
                 *items[last + 1:]]
    w = 2 * TAG_PAD + sum(widths)
    x -= w if right else 0
    tag = QRectF(x, y, w, TAG_HEIGHT)
    path = rounded(tag, ROUNDED["control"])
    if blur is not None and back is None:
        p.save()
        p.setClipPath(path, Qt.IntersectClip)
        p.drawImage(QPointF(0, 0), blur)
        p.restore()
    p.fillPath(path, back or color("glass"))
    x += TAG_PAD
    for i, ((kind, *rest), width) in enumerate(zip(items, widths)):
        if kind == "lamp":
            draw_lamp(p, x + width - 7, y + 8.5, rest[0])
        elif kind == "icon":
            draw_icon(p, rest[0], x + width - 13, y + 5.5, 13, color("on-picture"), rest[1])
        else:
            words, f, ink, gap = rest
            gap = gap if i else 0
            p.setFont(f)
            p.setPen(color(ink))
            p.drawText(QRectF(x + gap, y, width - gap + 2, TAG_HEIGHT), Qt.AlignVCenter | Qt.AlignLeft, words)
        x += width
    return tag


def less_motion():
    hints = QApplication.styleHints()  # PySide deletes the accessibility hints together with this object
    return hints.accessibility().motionPreference() == Qt.MotionPreference.ReducedMotion


# ---------- controls: real Qt controls in the look of DESIGN.md ----------

def uses(widget, keys):
    window = widget.window()
    if getattr(window, "keys", keys) != keys:
        window.keys = keys
        window.focus_changed()


class Clickable:
    """A control that takes a click on all of its area. A click hides the keyboard ring."""

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def mousePressEvent(self, e):
        uses(self, False)
        super().mousePressEvent(e)


class Button(Clickable, QPushButton):
    KINDS = {  # height, side padding, text size, bold, text, background, background on hover
        "main": (BUTTON_HEIGHT, 20, "body", True, "on-now", "now", "now-hover"),
        "fix": (30, 14, "small", True, "on-now", "now", "now-hover"),
        "plain": (BUTTON_HEIGHT, 12, "body", False, "ink-dark", None, None),
        "answer": (BUTTON_HEIGHT, 14, "body", False, "ink-dark", None, None),  # with an outline
        "side": (26, 9, "small", False, "ink-dark", None, None),  # with an outline
        "command": (28, 9, "small", False, "ink-dark", None, None),  # with an outline, beside a command field
        "row": (28, 9, "small", False, "ink-dark", None, None),
        "white": (24, 10, "small", True, "alert", "on-alert", "on-picture-soft"),
        "tool": (TAG_HEIGHT, 6, "small", False, "on-picture-soft", None, None),
    }

    def __init__(self, text, kind, run=None, parent=None):
        super().__init__(text, parent)
        self.kind = kind
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(font(self.KINDS[kind][2], self.KINDS[kind][3]))
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAutoDefault(True)  # Enter works, as in a form
        if run:
            self.clicked.connect(lambda: run())

    def sizeHint(self):
        height, pad = self.KINDS[self.kind][:2]
        return QSize(math.ceil(self.fontMetrics().horizontalAdvance(self.text())) + 2 * pad, height)

    minimumSizeHint = sizeHint

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):  # they move the window
            e.ignore()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        _, pad, _, _, ink, back, over = self.KINDS[self.kind]
        hover = self.isEnabled() and (self.underMouse() or self.isDown())
        r = QRectF(self.rect())
        fill = color(over if hover else back) if back else HOVER if hover else None
        if not self.isEnabled():
            fill, ink = HOVER if back else None, "soft-dark"
        if self.kind == "row" and self.isChecked():
            fill, ink = color("ink-dark"), "sheet-dark"
        if fill:
            p.fillPath(rounded(r, ROUNDED["inner" if self.kind == "white" else "control"]), fill)
        if self.kind in ("side", "answer", "command"):
            draw_outline(p, r, ROUNDED["control"], "edge-dark")
        p.setFont(self.font())
        p.setPen(color(ink))
        p.drawText(r.adjusted(pad, 0, 0, 0) if self.kind == "row" else r,
                   Qt.AlignVCenter | (Qt.AlignLeft if self.kind == "row" else Qt.AlignHCenter), self.text())


class Tool(Button):
    """A button with an icon in the tag at the top right of the picture."""

    def __init__(self, icon, name, run, parent, keys=""):
        super().__init__("", "tool", run, parent)
        self.icon_name = icon
        self.say(name, keys)

    def say(self, name, keys=""):
        self.setAccessibleName(name)
        self.setToolTip(f"{name} ({keys})" if keys else name)

    def mousePressEvent(self, e):
        if self.window().ui < 0.5:  # a tap at a place where nothing shows yet
            e.ignore()
        else:
            super().mousePressEvent(e)

    def sizeHint(self):
        return QSize(28, TAG_HEIGHT)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self.window().ui)
        hover = self.underMouse() or self.isDown()
        if hover:
            p.fillRect(self.rect(), QColor(255, 255, 255, 51))
        draw_icon(p, self.icon_name, 6, 4, 16, color("on-picture" if hover else "on-picture-soft"), self.isChecked())


class CheckBox(Clickable, QCheckBox):
    def __init__(self, text, changed):
        super().__init__(text)
        self.setFont(font())
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(changed)  # only the user, not a refresh

    def sizeHint(self):
        return QSize(16 + 8 + math.ceil(self.fontMetrics().horizontalAdvance(self.text())) + 2, 26)

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        box = QRectF(0, (self.height() - 16) / 2, 16, 16)
        if self.isChecked():
            p.fillPath(rounded(box, ROUNDED["inner"]), color("ink-dark"))
            p.setPen(QPen(color("sheet-dark"), 2, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
            p.drawPolyline([box.topLeft() + QPointF(*at) for at in ((4, 8.3), (6.8, 11), (12, 5.3))])
        elif self.isEnabled():
            p.fillPath(rounded(box, ROUNDED["inner"]), color("well-dark"))
            draw_outline(p, box, ROUNDED["inner"], "edge-dark")
        else:  # not available: a soft edge and soft words
            draw_outline(p, box, ROUNDED["inner"], "soft-dark")
        p.setPen(color("ink-dark" if self.isEnabled() else "soft-dark"))
        p.setFont(self.font())
        p.drawText(QRectF(self.rect()).adjusted(24, 0, 0, 0), Qt.AlignVCenter | Qt.AlignLeft, self.text())


class Option(Clickable, QRadioButton):
    """One of the choices in a row."""

    def __init__(self, text):
        super().__init__(text)
        self.setFont(font("small"))
        self.setAttribute(Qt.WA_Hover)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        return QSize(math.ceil(self.fontMetrics().horizontalAdvance(self.text())) + 18, 28)

    minimumSizeHint = sizeHint

    def keyPressEvent(self, e):
        uses(self, True)
        super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r, on = QRectF(self.rect()), self.isEnabled()
        if self.isChecked() and on:
            p.fillPath(rounded(r, ROUNDED["control"]), color("ink-dark"))
        elif self.isChecked():
            draw_outline(p, r, ROUNDED["control"], "soft-dark")
        elif on and self.underMouse():
            p.fillPath(rounded(r, ROUNDED["control"]), HOVER)
        p.setPen(color("soft-dark" if not on else "sheet-dark" if self.isChecked() else "ink-dark"))
        p.setFont(self.font())
        p.drawText(r, Qt.AlignCenter, self.text())


class Choice(QWidget):
    """Two to four short choices in one row."""

    def __init__(self, name, choices, chosen):
        super().__init__()
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        self.options = {}
        for label, key in choices:
            self.options[key] = option = Option(label)
            option.clicked.connect(lambda _=False, key=key: chosen(key))
            row.addWidget(option)

    def select(self, key):
        """Show this choice. None shows no choice."""
        for k, option in self.options.items():
            if option.isChecked() != (k == key):
                option.setAutoExclusive(False)
                option.setChecked(k == key)
                option.setAutoExclusive(True)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillPath(rounded(self.rect(), ROUNDED["control"]), color("well-dark"))
        draw_outline(p, self.rect(), ROUNDED["control"], "edge-dark")


class Card(Option):
    """One of two sources, with some lines about it."""
    LINES = 4

    def __init__(self, title, lines):
        super().__init__(title)
        self.lines, self.short = lines, False
        self.setAccessibleDescription(" ".join(lines))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_short(self, short):
        self.short = short
        self.updateGeometry()

    def sizeHint(self):
        return QSize(150, 13 + 19 + (0 if self.short else 17 * self.LINES))

    minimumSizeHint = sizeHint

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        p.fillPath(rounded(r, ROUNDED["control"]), color("well-dark"))
        if self.isEnabled() and self.underMouse():
            p.fillPath(rounded(r, ROUNDED["control"]), HOVER)
        line = "ink-dark" if self.isChecked() else "edge-dark"
        draw_outline(p, r, ROUNDED["control"], line, 2 if self.isChecked() else 1)
        mark = QRectF(r.right() - 20, 9, 12, 12)
        draw_outline(p, mark, ROUNDED["inner"], line)
        if self.isChecked():
            p.fillRect(mark.adjusted(3, 3, -3, -3), color("ink-dark"))
        p.setFont(font(bold=True))
        p.setPen(color("ink-dark" if self.isEnabled() else "soft-dark"))
        p.drawText(QRectF(9, 6, r.width() - 32, 19), Qt.AlignVCenter | Qt.AlignLeft, self.text())
        p.setFont(font("small"))
        p.setPen(color("soft-dark"))
        for i, line in enumerate(() if self.short else self.lines):
            p.drawText(QRectF(9, 25 + 17 * i, r.width() - 16, 17), Qt.AlignVCenter | Qt.AlignLeft, line)


class Words(QLabel):
    """Text with the line height of DESIGN.md. It can hold text of a server, so it never reads markup."""

    def __init__(self, text="", kind="body", ink="ink-dark", bold=None, style="", lines=1.45):
        super().__init__(wordWrap=True, textFormat=Qt.RichText)
        self.said = None
        self.setIndent(0)
        self.setFont(font(kind, bold))
        self.percent = round(100 * TYPE[kind][0] * lines / QFontMetricsF(self.font()).height())
        self.setStyleSheet(f"color: {COLORS[ink]}; {style}")
        self.say(text)

    def say(self, text, strong=""):
        """Show the text. Without one, the label takes no room. `strong` is a part of it in bold."""
        if text == self.said:
            return
        self.said = text
        body = html.escape(text).replace("\n", "<br>")
        if strong:
            body = body.replace(html.escape(strong), f"<b>{html.escape(strong)}</b>")
        self.setText(f'<p style="line-height:{self.percent}%">{body}</p>' if text else "")
        self.setAccessibleName(text)
        if self.parentWidget() or not text:  # alone, it would open as a window
            self.setVisible(bool(text))


class StateWords(Words):
    """A soft line about a setting, then the present state in ink."""

    def __init__(self):
        super().__init__("", "small", "soft-dark")

    def say(self, text, state=""):
        if (text, state) == self.said:
            return
        self.said = (text, state)
        more = f' <span style="color:{COLORS["ink-dark"]}">{html.escape(state)}</span>' if state else ""
        self.setText(f'<p style="line-height:{self.percent}%">{html.escape(text)}{more}</p>')
        self.setAccessibleName(f"{text} {state}".strip())
        self.setVisible(True)


def beta_tag():
    """"Beta" on a piece of tape, after the name: quieter than the name, and flat in the app."""
    tag = QLabel("Beta")
    tag.setFont(font("small", False))
    tag.setFixedHeight(18)
    tag.setStyleSheet(f"background: {COLORS['tape']}; color: {COLORS['ink-light']}; border-radius: {ROUNDED['inner']}px;"
                      " padding: 0 6px;")
    return tag


def red_words():
    """An error, in words on red."""
    return Words("", "small", "on-alert", True,
                 f"background: {COLORS['alert']}; border-radius: {ROUNDED['control']}px; padding: 5px 10px;")


class Heading(QLabel):
    def __init__(self, text):
        super().__init__(text)
        self.setFont(font("title"))
        self.setStyleSheet(f"color: {COLORS['ink-dark']};")
        self.setWordWrap(True)


class Dropdown(QComboBox):
    """A combo box with the arrow of the look. The wheel does not change it by accident."""

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        draw_icon(p, "down", self.width() - 25, (self.height() - 16) / 2, 16, color("soft-dark"))

    def wheelEvent(self, e):
        e.ignore()


class Load(QProgressBar):
    """The progress of a download, like the bar on the picture."""

    def __init__(self):
        super().__init__(textVisible=False)
        self.setFixedHeight(5)
        self.setAccessibleName("Download")

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), HOVER)
        w = max(12.0, self.width() * self.value() / 100)
        p.fillRect(QRectF(0, 0, w, 5), color("ink-dark"))
        p.fillRect(QRectF(w - 12, 0, 2, 5), color("sheet-dark"))
        p.fillRect(QRectF(w - 10, 0, 10, 5), color("now"))


class Ring(QWidget):
    """The outline around the control with the keyboard focus. Fields show the focus themselves."""

    def __init__(self, window):
        super().__init__(window)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.ink, self.inside = None, False
        self.around = None  # the control that it follows when a page changes its layout
        self.hide()

    def eventFilter(self, control, e):
        if e.type() in (QEvent.Move, QEvent.Resize) and control is QApplication.focusWidget():
            self.follow()
        return False

    def follow(self):
        window, now = self.parentWidget(), QApplication.focusWidget()
        if now is not self.around:
            if self.around is not None and shiboken6.isValid(self.around):
                self.around.removeEventFilter(self)
            self.around = now
            if now is not None:
                now.installEventFilter(self)
        if (not window.keys or now is None or now is window or not window.isAncestorOf(now) or not now.isVisible()
                or isinstance(now, (QLineEdit, QComboBox, Page))):
            self.hide()
            return
        self.inside = window.page is None
        on_white = isinstance(now, Button) and now.kind in ("white", "fix")
        self.ink = color("outline" if self.inside and on_white else "on-picture" if self.inside else "now")
        rect = QRect(now.mapTo(window, now.rect().topLeft()), now.size())
        self.setGeometry(rect if self.inside else rect.adjusted(-4, -4, 4, 4))
        self.raise_()
        self.show()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.ink, 2))
        r = ROUNDED["control"]
        p.drawPath(rounded(QRectF(self.rect()).adjusted(1, 1, -1, -1), r if self.inside else r + 3))


def field_name(text, field, width):
    """The name at the left of a field."""
    name = QLabel(text)
    name.setFont(font())
    name.setFixedWidth(width)
    name.setStyleSheet(f"color: {COLORS['ink-dark']};")
    name.setBuddy(field)
    field.setAccessibleName(text)
    field.setFont(font())
    return name


def field_style(height):
    """The style of the fields on a page. With the focus, the line is 2 px and orange."""
    c = COLORS
    return f"""
QLineEdit, QComboBox {{ background: {c['well-dark']}; color: {c['ink-dark']}; border: 1px solid {c['edge-dark']};
    border-radius: {ROUNDED['control']}px; padding: 0 7px; min-height: {height - 2}px; max-height: {height - 2}px;
    placeholder-text-color: {c['soft-dark']}; selection-background-color: {c['now']}; selection-color: {c['on-now']}; }}
QLineEdit:focus, QComboBox:focus {{ border: 2px solid {c['now']}; padding: 0 6px;
    min-height: {height - 4}px; max-height: {height - 4}px; }}
QLineEdit:read-only, QLineEdit:disabled, QComboBox:disabled {{ color: {c['soft-dark']}; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QLineEdit, QComboBox QLineEdit:focus {{ background: transparent; border: none; padding: 0; min-height: 0; }}
QComboBox QAbstractItemView {{ background: {c['sheet-dark']}; color: {c['ink-dark']}; border: 1px solid {c['edge-dark']};
    outline: none; selection-background-color: rgba(255, 255, 255, 26); selection-color: {c['ink-dark']}; }}
QComboBox QAbstractItemView::item {{ min-height: 28px; padding: 0 7px; }}
"""


class Page(QWidget):
    """A page in the place of the camera picture: the setup or the settings."""
    title = "Settings"

    def __init__(self, width, height, field):
        super().__init__()
        self.setFixedSize(width, height)
        self.setFont(font())
        self.setFocusPolicy(Qt.StrongFocus)
        self.setStyleSheet(field_style(field))

    def first(self):
        """What gets the focus when the page opens."""
        return self

    def leave(self):
        """Esc, or a button that goes back."""

    def stop(self):
        """The page goes away: end what runs for it."""

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.leave()
        else:
            e.accept()  # the keys of the camera window do nothing here


# ---------- camera window ----------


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


class CamWidget(QWidget):
    """The one window of the app. It shows the camera picture, or a page in its place."""
    state_changed = Signal(str)  # connecting | live | lost | unused
    settings_requested = Signal()
    printer_requested = Signal()
    hide_requested = Signal()
    framed = Signal(object)  # JPEG bytes
    reported = Signal(dict)
    contacted = Signal()  # a packet from the printer that is not a report
    dismissed = Signal()  # the user selected Not a failure

    def __init__(self, cfg):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFont(font())
        self.cfg = cfg
        self.stream = None
        self.status = None
        self.printer = {}  # merged printer report
        self.retired = set()  # stopped streams still finishing a blocking read
        self.shown = self._flagging = False
        self.keep_camera = self.keep_status = False

        self.link = "connecting"  # connecting | live | lost: the camera connection
        self.why = "answer"  # a key of REASONS, for a connection without a picture
        self.seen_certificate = ""  # the new one, when the printer's certificate changed
        self.data = False  # the print data are of now
        self.next_try = 0.0  # when the next try starts, while the connection is lost
        self.trying = True
        self.failure = ""  # the message of the print watcher
        self.agents, self.agent_pictures = 0, False  # agent sessions, and whether they can see pictures
        self.agent_place = QRectF()  # where the agent sign is, for its tooltip

        self.shadow = None
        self.image = self.cover = self.blur = None
        self.aspect = ASPECT
        self.page = None
        self._spot = None  # the place and size of the camera picture while a page is open
        self._page_at = None  # where that page opened
        self._home = None  # Make larger: the place before it, and after it
        self.over = False  # the pointer is over the picture
        self.keys = False  # the user works with the keyboard, so the focus shows
        self.opened = 0.0  # 0: at rest, 1: all facts and controls
        self.motion = QVariantAnimation(self)
        self.motion.valueChanged.connect(self._set_opened)

        self.light = Tool("light", "Chamber light", self.toggle_light, self)
        self.pin = Tool("pin", "Keep on top", lambda: self.set_on_top(not self._on_top()), self)
        self.size_button = Tool("grow", "Make larger", self.toggle_size, self)
        self.close_button = Tool("close", "Hide to tray", self.hide_requested.emit, self)
        self.dismiss_button = Button(NOT_A_FAILURE, "white", self.dismissed.emit, self)
        self.fix_button = Button(PRINTER_SETTINGS, "fix", self.printer_requested.emit, self)
        for b in (self.light, self.pin):
            b.setCheckable(True)
        self.ring = Ring(self)
        QApplication.instance().focusChanged.connect(self.focus_changed)
        self.second = QTimer(self, interval=1000, timeout=self.update)  # the time to the next try

        self.settings = QSettings("bambu-cam", "widget")
        for key in ("shadows", "grain"):  # choices of version 1.11 and earlier
            self.settings.remove(key)
        self._open_at(self.settings.value("geometry"))
        self.setWindowTitle("Bambu Cam")
        self.sync()

    # --- connections ---

    def keep(self, camera, status):
        """Which connections stay open while the window is hidden."""
        self.keep_camera, self.keep_status = camera, status
        self._connect_needed()

    def _connect_needed(self):
        shown = self.shown and bool(self.cfg)  # before the first printer, there is nothing to connect to
        camera, status = shown or self.keep_camera and bool(self.cfg), shown or self.keep_status and bool(self.cfg)
        if camera and self.stream is None:
            self.stream = Stream(self.cfg)
            self.stream.frame.connect(self.on_frame)
            self.stream.trying.connect(self.on_trying)
            self.stream.failed.connect(self.on_failed)
            self.stream.start()
            self.state_changed.emit("connecting")
        elif not camera and self.stream is not None:
            self._stop_camera()
            self.link = "connecting"
            self.state_changed.emit("unused")
        if self.stream is not None:
            self.stream.min_gap = 0 if self.shown else HIDDEN_GAP
        if status and self.status is None:
            self.status = Status(self.cfg)
            self.status.report.connect(self.on_report)
            self.status.contact.connect(self.on_contact)
            self.status.lost.connect(self.on_data_lost)
            self.status.start()
        elif not status:
            self._stop_status()

    def _stop_camera(self):
        old, self.stream = self.stream, None
        if old is not None:
            old.frame.disconnect(self.on_frame)
            old.trying.disconnect(self.on_trying)
            old.failed.disconnect(self.on_failed)
            self._retire(old)

    def _stop_status(self):
        old, self.status = self.status, None
        self.data = False
        if old is not None:
            old.report.disconnect(self.on_report)
            old.contact.disconnect(self.on_contact)
            old.lost.disconnect(self.on_data_lost)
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
        self.link, self.trying = "connecting", True
        self._connect_needed()
        self.sync()

    def set_printer(self, cfg, image=None):
        """Connect to this printer. The picture of another one goes; `image` is the first of the new one."""
        if image is not None or not self.cfg or not same_printer(self.cfg, cfg):
            self.image, self.printer = image, {}
        self.cfg = cfg
        self.reconnect()

    def showEvent(self, e):
        self.shown = True
        self._rebuild()  # a hidden window only keeps the last picture
        self._connect_needed()
        super().showEvent(e)
        self.sync()
        # the native window is (re)created and mapped after showEvent; apply then
        QTimer.singleShot(0, self._update_input_region)

    def _update_input_region(self):
        """Clicks on the shadow margin go to the windows below (X11/XWayland only)."""
        handle = self.windowHandle()
        if QApplication.platformName() != "xcb" or not self.isVisible() or handle is None:
            return
        dpr = self.devicePixelRatioF()
        r = self.crect()
        set_input_region(int(handle.winId()), round(MARGIN.left() * dpr), round(MARGIN.top() * dpr),
                         round(r.width() * dpr), round(r.height() * dpr))

    def hideEvent(self, e):
        super().hideEvent(e)
        if self._flagging:
            return
        self.shown = self.over = False
        self.keys = False
        self._open_or_close()
        self._connect_needed()
        self.sync()

    def closeEvent(self, e):
        """The desktop closes the window, for example with Alt+F4: the same as the close button."""
        super().closeEvent(e)
        self.hide_requested.emit()

    def on_frame(self, img, jpg):
        if not self._current(self.stream):
            return
        self.image = img
        if self.link != "live":
            self.link = "live"
            self.sync()
            self.state_changed.emit("live")
        self.framed.emit(jpg)
        if not self.shown:
            return
        aspect = img.width() / img.height()
        if abs(aspect - self.aspect) > 0.01:
            self.aspect = aspect
            self.set_width(self.cw())
        self._rebuild()
        self.update()
        if self.page:
            self.page.update()

    def on_trying(self):
        if self._current(self.stream):
            self.trying = True
            self.update()

    def on_failed(self, why, seconds, certificate):
        if not self._current(self.stream):
            return
        self.why, self.seen_certificate = why, certificate
        self.trying, self.next_try = False, time.monotonic() + seconds
        before, self.link = self.link, "lost"
        self.sync()
        if before != "lost":
            self._rebuild()
            self.state_changed.emit("lost")

    def on_report(self, report):
        if not self._current(self.status):
            return
        self.printer, self.data = report, "gcode_state" in report
        self.reported.emit(report)
        self.sync()

    def on_data_lost(self):
        if self._current(self.status):
            self.data = False
            self.sync()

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
        self.sync()

    # --- place and size: the window is the picture or a page, plus a transparent margin for the shadow ---

    def spot(self):
        """The place and size of the camera picture on the screen, also while a page is open."""
        if self.page is None:
            return self.geometry().marginsRemoved(MARGIN)
        moved = self.geometry().marginsRemoved(MARGIN).topLeft() - self._page_at
        return self._keep_in(self._spot.translated(moved)) if not moved.isNull() else QRect(self._spot)

    def crect(self):
        """What the window shows, inside its margin."""
        return QRect(0, 0, self.width() - MARGIN.left() - MARGIN.right(), self.height() - MARGIN.top() - MARGIN.bottom())

    def cw(self):
        return self.spot().width()

    def ch(self):
        return self.spot().height()

    def _area(self, rect):
        screen = QApplication.screenAt(rect.center()) or self.screen() or QApplication.primaryScreen()
        return screen.availableGeometry()

    def _keep_in(self, rect):
        area = self._area(rect)
        return QRect(max(area.left(), min(rect.x(), area.right() + 1 - rect.width())),
                     max(area.top(), min(rect.y(), area.bottom() + 1 - rect.height())), rect.width(), rect.height())

    def _anchored(self, old, size):
        """A rectangle of this size whose corner nearest to the edge of the screen is that of `old`."""
        middle = self._area(old).center()
        x = old.right() + 1 - size.width() if old.center().x() > middle.x() else old.x()
        y = old.bottom() + 1 - size.height() if old.center().y() > middle.y() else old.y()
        return self._keep_in(QRect(QPoint(x, y), size))

    def _put(self, rect):
        """Move the camera picture. Behind a page, only its place changes."""
        if self.page is None:
            self.setGeometry(rect.marginsAdded(MARGIN))
        else:
            self._spot = rect
            self._page_at = self.geometry().marginsRemoved(MARGIN).topLeft()

    def _open_at(self, saved):
        """The saved place. A window that is on no screen now opens at the bottom right of the main one."""
        if isinstance(saved, QByteArray):  # version 1.11 and earlier, with another margin
            saved = self.geometry().marginsRemoved(QMargins(22, 14, 22, 34)) if self.restoreGeometry(saved) else None
        rect = saved if isinstance(saved, QRect) and saved.width() >= MIN_W and saved.height() > 0 else QRect(0, 0, 480, 270)
        seen = [s.availableGeometry().intersected(rect) for s in QApplication.screens()]
        if rect is not saved or not any(s.width() >= 40 and s.height() >= 40 for s in seen):
            area = QApplication.primaryScreen().availableGeometry()
            width = min(rect.width(), area.width())
            size = QSize(width, round(width * rect.height() / rect.width()))
            rect = QRect(QPoint(area.right() + 1 - size.width() - 24, area.bottom() + 1 - size.height() - 24), size)
        self.aspect = rect.width() / rect.height()
        self._put(rect)

    def set_width(self, w):
        old = self.spot()
        w = round(max(MIN_W, min(MAX_W, self._area(old).width(), w)))
        self._put(self._anchored(old, QSize(w, round(w / self.aspect))))
        self.sync()

    @property
    def large(self):
        return self.cw() >= LARGE

    def toggle_size(self):
        """Large, and back to the place and size of before when nobody moved the window."""
        if not self.large:
            before = self.spot()
            self.set_width(SIZES[-1][1])
            self._home = before, self.spot()
            return
        before, after = self._home or (None, None)
        self._home = None
        if before and after == self.spot():
            self._put(before)
            self.sync()
        else:
            self.set_width(480)

    def move_by(self, dx, dy):
        self._put(self._keep_in(self.spot().translated(dx, dy)))

    def save_state(self):
        self.settings.setValue("geometry", self.spot())
        self.settings.setValue("on_top", self._on_top())

    def _on_top(self):
        return bool(self.windowFlags() & Qt.WindowStaysOnTopHint)

    def set_on_top(self, on):
        self._flagging = self.isVisible()  # Qt hides the window for this; the connections stay
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        if self._flagging:
            self.show()
        self._flagging = False
        self.sync()

    # --- pages ---

    def open_page(self, page):
        """Show a page in the place of the picture. It opens from the same corner of the screen."""
        spot, old = self.spot(), self.page
        self.page, self._spot = page, spot
        page.setParent(self)
        page.move(MARGIN.left(), MARGIN.top())
        rect = self._anchored(spot, page.size())
        self._page_at = rect.topLeft()
        self.setGeometry(rect.marginsAdded(MARGIN))
        self.setWindowTitle(page.title)
        if old:
            self._drop(old)
        self.over = False
        self.sync()
        page.show()
        page.first().setFocus()

    def close_page(self):
        if self.page is None:
            return
        spot, old = self.spot(), self.page
        self.page = None
        self._put(spot)
        self.setWindowTitle("Bambu Cam")
        self._drop(old)
        self._rebuild()
        self.sync()
        self.setFocus()

    def _drop(self, page):
        page.stop()
        page.hide()
        page.deleteLater()

    # --- what the window says ---

    def facts(self):
        """The facts of the print, or None without print data."""
        return print_facts(self.printer) if self.data else None

    def state_words(self):
        """(the state, the short text at rest) of the camera picture and the print."""
        facts = self.facts()
        if self.link == "lost":
            return "No connection", "No connection"
        if self.link == "connecting":
            return "Connecting…", "Connecting…"
        return (facts.state, facts.glance) if facts else ("Live", "Live")

    def retry_words(self):
        wait = math.ceil(self.next_try - time.monotonic())
        return "Trying again now" if self.trying or wait < 1 else f"Next try in {wait} s"

    def set_failure(self, text):
        self.failure = text
        self.sync()

    def set_agent(self, n, pictures):
        self.agents, self.agent_pictures = n, pictures
        self.sync()

    def agent_items(self):
        """The agent sign, as items of a tag: none while no agent is connected."""
        if not self.agents:
            return []
        return [("icon", "prompt", False), *([("icon", "eye", False)] if self.agent_pictures else [])]

    def set_close_words(self, name):
        self.close_button.say(name, "Esc")

    def sync(self):
        """Bring the controls and the accessible name in line with the state."""
        facts, camera = self.facts(), self.page is None
        light = light_on(self.printer) if self.data else None
        self.light.setVisible(camera and light is not None)
        self.light.setChecked(bool(light))
        self.pin.setChecked(self._on_top())
        self.size_button.icon_name = "shrink" if self.large else "grow"
        self.size_button.say("Make smaller" if self.large else "Make larger", "+ and −")
        for b in (self.pin, self.size_button, self.close_button):
            b.setVisible(camera)
        self.dismiss_button.setVisible(camera and bool(self.failure))
        self.fix_button.setVisible(camera and self.link == "lost" and self.image is None)
        state = self.state_words()[0]
        left = facts.left if facts and self.link == "live" and facts.code != "FAILED" else ""
        agent = agent_sign_words(self.agents, self.agent_pictures) if self.agents else ""
        self.setAccessibleName(", ".join(filter(None, ("Bambu Cam", state, left, agent))))
        waiting = self.link == "lost" and self.isVisible()
        if waiting != self.second.isActive():
            self.second.start() if waiting else self.second.stop()
        self._arrange()
        self.update()

    def _tools(self):
        return [b for b in (self.light, self.pin, self.size_button, self.close_button) if not b.isHidden()]

    def _arrange(self):
        """Put the controls in their places."""
        if self.page:
            return
        origin = QPoint(MARGIN.left(), MARGIN.top())
        tools = self._tools()
        for i, b in enumerate(tools):
            b.setGeometry(QRect(origin + QPoint(self.cw() - INSET - 28 * (len(tools) - i), INSET), b.sizeHint()))
        self.dismiss_button.setGeometry(self._failure_rects()[1].translated(origin))
        self.fix_button.setGeometry(self._nothing()[1].translated(origin))
        self.ring.follow()

    # --- painting ---

    @property
    def ui(self):
        """The opacity of the tags that show only when the window is open."""
        return min(1.0, self.opened * GROW / FADE)

    def _set_opened(self, v):
        self.opened = v
        self.update()

    def focus_changed(self, *_):
        self.ring.follow()
        self._open_or_close()
        self.update()

    def _open_or_close(self):
        now = QApplication.focusWidget()
        focus = self.keys and now is not None and (now is self or self.isAncestorOf(now))
        goal = 1.0 if self.page is None and (self.over or focus) else 0.0
        if goal == (self.motion.endValue() if self.motion.state() == QVariantAnimation.Running else self.opened):
            return
        self.motion.stop()
        if less_motion() or not self.isVisible():
            self._set_opened(goal)
            return
        self.motion.setStartValue(self.opened)
        self.motion.setEndValue(goal)
        self.motion.setDuration(GROW)
        self.motion.start()

    def _build_shadow(self):
        """The shadow of the window, blurred once per size."""
        dpr = self.devicePixelRatioF()
        img = QImage(self.size() * dpr, QImage.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.transparent)
        box = QRectF(self.crect()).translated(MARGIN.left(), MARGIN.top())
        for dy, blur, spread, alpha in SHADOW_LAYERS:
            layer = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
            layer.setDevicePixelRatio(dpr)
            layer.fill(Qt.transparent)
            lp = QPainter(layer)
            lp.setRenderHint(QPainter.Antialiasing)
            lp.fillPath(rounded(box.adjusted(-spread, dy - spread, spread, dy + spread), ROUNDED["window"]),
                        QColor(0, 0, 0, alpha))
            lp.end()
            img_p = QPainter(img)
            img_p.drawImage(0, 0, blurred(layer, blur * dpr))
            img_p.end()
        self.shadow = img

    def _rebuild(self):
        """Cache the picture scaled to fill the window, plus a blurred copy for the glass. A lost
        connection leaves the last picture, in dark grey."""
        if self.image is None or self.page:
            self.cover = self.blur = None
            return
        dpr = self.devicePixelRatioF()
        self.cover = cover(self.image, self.crect().size(), dpr)
        if self.link == "lost":
            self.cover = greyed(self.cover)
        size = self.cover.size()
        small = self.cover.scaled(max(1, size.width() // 12), max(1, size.height() // 12),
                                  Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur = small.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur.setDevicePixelRatio(dpr)

    def resizeEvent(self, e):
        self._rebuild()
        self._build_shadow()
        self._update_input_region()
        self._arrange()
        super().resizeEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        if self.shadow is not None:
            p.drawImage(0, 0, self.shadow)
        p.translate(MARGIN.left(), MARGIN.top())
        frame = rounded(self.crect(), ROUNDED["window"])
        self.agent_place = QRectF()  # set again while the sign is painted
        if self.page:
            p.fillPath(frame, color("sheet-dark"))
        else:
            p.fillPath(frame, color("screen"))
            p.setClipPath(frame)
            if self.cover is not None:
                p.drawImage(QPointF(0, 0), self.cover)
            self._paint_facts(p)
            p.setClipping(False)
        draw_edge(p, self.crect())
        if self.page is None and self.keys and self.hasFocus():
            r = QRectF(self.crect())
            p.setBrush(Qt.NoBrush)
            for ink, at in (("outline", 3), ("on-picture", 1)):
                p.setPen(QPen(color(ink), 2))
                p.drawPath(rounded(r.adjusted(at, at, -at, -at), ROUNDED["window"] - at))

    def _paint_facts(self, p):
        w, h, facts, ui = self.cw(), self.ch(), self.facts(), self.ui
        small, bold = font("small"), font("small", True)
        figures, percent = font("figures"), font("figures", True)
        state, glance = self.state_words()
        live, narrow = self.link == "live", w <= NARROW
        empty, sign = self.image is None, self.agent_items()
        tags = []
        if empty:
            self._paint_nothing(p)
            if sign:  # the state tag is not there, so the sign has its own
                tags.append(draw_tag(p, INSET, INSET, sign, self.blur))
        else:
            failed = live and facts and facts.code == "FAILED"
            back, soft = (color("alert"), "on-alert") if failed else (None, "on-picture-soft")
            p.setOpacity(1 - ui)
            if ui < 1:
                tags.append(draw_tag(p, INSET, INSET, [("lamp", live), ("text", glance, figures, "on-picture", 8), *sign],
                                     self.blur, back=back))
            p.setOpacity(ui)
            about = facts.about if live and facts and not narrow else ""
            if ui:
                tags.append(draw_tag(p, INSET, INSET,
                                     [("lamp", live), ("text", state, bold, "on-picture", 8),
                                      *([("text", about, small, soft, 8)] if about else []), *sign],
                                     self.blur, room=w - 28 * len(self._tools()) - 22, back=back))
        if sign:  # the sign is at the end of the tag that shows most
            tag, wide = tags[-1] if ui > 0.5 else tags[0], 20 * len(sign) - 7 + TAG_PAD
            self.agent_place = QRectF(tag.right() - wide, tag.top(), wide, tag.height()).translated(
                MARGIN.left(), MARGIN.top())
        p.setOpacity(ui)
        if ui:  # the glass under the buttons
            wide = 28 * len(self._tools())
            path = rounded(QRectF(w - INSET - wide, INSET, wide, TAG_HEIGHT), ROUNDED["control"])
            if self.blur is not None:
                p.save()
                p.setClipPath(path, Qt.IntersectClip)
                p.drawImage(QPointF(0, 0), self.blur)
                p.restore()
            p.fillPath(path, color("glass"))

        bar = facts.bar if facts else None
        low = h - TAG_HEIGHT - (INSET if bar is None else 19)
        if ui and not (empty and narrow):
            left = [(facts.percent, percent), (facts.left if live else "", figures)] if facts else []
            left += [(self.retry_words(), figures)] if self.link == "lost" and not empty else []
            left = [("text", words, f, "on-picture", 11) for words, f in left if words]
            if left:
                draw_tag(p, INSET, low, left, self.blur)
            heat = [item for kind, words, hot in (temps(self.printer) if facts and not narrow else [])
                    for item in (("icon", kind, hot), ("text", words, figures, "on-picture", 4))]
            if heat:
                draw_tag(p, w - INSET, low, heat, self.blur, right=True)
        p.setOpacity(1)
        if self.failure:
            self._paint_failure(p)
        if bar is not None:
            self._paint_bar(p, w, h, bar, facts.code)

    def _paint_bar(self, p, w, h, percent, code):
        high, at = 5 + 6 * self.opened, max(12.0, w * percent / 100)
        tip = color("screen-soft" if code in ("PAUSE", "FAILED") else "now")
        p.fillRect(QRectF(0, h - high, w, high), color("track"))
        p.fillRect(QRectF(0, h - high, at, high), color("on-picture"))
        p.fillRect(QRectF(at - 12, h - high, 2, high), color("outline"))
        p.fillRect(QRectF(at - 10, h - high, 10, high), tip)
        if self.ui == 1 or code == "FAILED" or self.link != "live":
            return
        p.save()  # the print head stands on the tip
        p.setOpacity(1 - self.ui)
        p.translate(max(-1.0, min(w * percent / 100 - 16, w - 21)), h - 25 + 6 * self.opened)
        dark = color("outline")
        p.setPen(QPen(dark, 3, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
        p.setBrush(dark)
        p.drawPath(outline(HEAD_EDGE))
        p.setPen(Qt.NoPen)
        p.setBrush(tip)
        p.drawPath(outline(HEAD))
        p.setBrush(dark)
        p.drawEllipse(QPointF(11, 7), 3.5, 3.5)
        p.setBrush(tip)
        p.drawEllipse(QPointF(11, 7), 1.2, 1.2)
        p.restore()

    def _failure_rects(self):
        """The failure message, and its button. A narrow window has them in two lines."""
        label = math.ceil(QFontMetricsF(font("small", True)).horizontalAdvance(self.failure))
        button = self.dismiss_button.sizeHint()
        top = self.ch() - 49
        if self.cw() > NARROW:
            box = QRect(INSET, top - ALERT_HEIGHT, 11 + label + 14 + button.width() + 3, ALERT_HEIGHT)
            return box, QRect(QPoint(box.right() + 1 - 3 - button.width(), box.top() + 3), button)
        box = QRect(INSET, top - 53, max(label + 16, button.width()) + 6, 53)
        return box, QRect(box.left() + 3, box.bottom() + 1 - 27, box.width() - 6, 24)

    def _paint_failure(self, p):
        box = self._failure_rects()[0]
        p.fillPath(rounded(box, ROUNDED["control"]), color("alert"))
        p.setFont(font("small", True))
        p.setPen(color("on-alert"))
        room = QRect(box.left() + 11, box.top(), box.width() - 11, 26 if self.cw() <= NARROW else ALERT_HEIGHT)
        p.drawText(room, Qt.AlignVCenter | Qt.AlignLeft, self.failure)

    def _nothing(self):
        """Without a picture: the texts as (rectangle, font, colour, words), and the place of the
        button to the printer settings."""
        w, h = self.cw(), self.ch()
        kind, gap = ("small", 4) if w <= SMALL else ("body", 6)
        lost = self.link == "lost"
        wrong, todo = REASONS[self.why] if lost else ("", "")
        if w <= NARROW:  # the button takes the place of the advice
            todo, gap = "", 2
        rows = [(self.state_words()[0], font(kind, True), "on-picture")]
        if lost:
            rows.append((f"{wrong} {todo}".strip(), font(kind), "screen-soft"))
            if self.why not in ("code", "cert"):
                rows.append((self.retry_words(), font("figures"), "screen-soft"))
        pad = 16 if w > SMALL else 10
        texts, y = [], 0
        for words, f, ink in rows:
            box = QFontMetrics(f).boundingRect(QRect(0, 0, w - 2 * pad, h), Qt.AlignHCenter | Qt.TextWordWrap, words)
            texts.append((y, box.height(), f, ink, words))
            y += box.height() + gap
        button = self.fix_button.sizeHint()
        y += gap if lost else -gap
        total = y + (button.height() if lost else 0)
        top = max(h - total, 0) // 2 + (14 if w <= NARROW else 0)  # clear of the buttons at the top
        return ([(QRect(pad, top + at, w - 2 * pad, high + 1), f, ink, words) for at, high, f, ink, words in texts],
                QRect(QPoint((w - button.width()) // 2, top + y), button))

    def _paint_nothing(self, p):
        for rect, f, ink, words in self._nothing()[0]:
            p.setFont(f)
            p.setPen(color(ink))
            p.drawText(rect, Qt.AlignHCenter | Qt.TextWordWrap, words)

    # --- input ---

    def _hover(self, over):
        if over != self.over:
            self.over = over
            self._open_or_close()

    def enterEvent(self, e):
        self._hover(self.crect().translated(MARGIN.left(), MARGIN.top()).contains(e.position().toPoint()))

    def leaveEvent(self, e):
        self._hover(False)

    def mouseMoveEvent(self, e):
        self.enterEvent(e)

    def mousePressEvent(self, e):
        uses(self, False)
        if e.button() == Qt.LeftButton:
            self.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton and self.page is None:
            self.toggle_size()

    def wheelEvent(self, e):
        if self.page is None and e.angleDelta().y():
            self.set_width(self.cw() * (1.1 if e.angleDelta().y() > 0 else 1 / 1.1))

    def event(self, e):
        if e.type() == QEvent.ToolTip and self.agent_place.contains(QPointF(e.pos())):
            QToolTip.showText(e.globalPos(), agent_sign_words(self.agents, self.agent_pictures), self)
            return True
        if e.type() == QEvent.WindowActivate and isinstance(self.page, SettingsPage):
            self.page.refresh()  # the user can come back from a terminal, after a command of the settings
        # also comes here from a control with the focus, before that control gets the key
        if e.type() == QEvent.ShortcutOverride and e.key() in (Qt.Key_Tab, Qt.Key_Backtab):
            uses(self, True)
        return super().event(e)

    def keyPressEvent(self, e):
        if self.page:
            return
        step = 1 if e.modifiers() & Qt.ShiftModifier else 20
        moves = {Qt.Key_Left: (-step, 0), Qt.Key_Right: (step, 0), Qt.Key_Up: (0, -step), Qt.Key_Down: (0, step)}
        if e.key() == Qt.Key_Escape:
            self.hide_requested.emit()
        elif e.key() == Qt.Key_F10 and e.modifiers() & Qt.ShiftModifier:
            uses(self, True)
            self.settings_requested.emit()
        elif e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            super().keyPressEvent(e)
        elif e.key() in moves:
            uses(self, True)
            self.move_by(*moves[e.key()])
        elif e.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.set_width(self.cw() * 1.1)
        elif e.key() == Qt.Key_Minus:
            self.set_width(self.cw() / 1.1)
        else:
            super().keyPressEvent(e)

    def contextMenuEvent(self, e):
        if self.page is None:
            uses(self, e.reason() == QContextMenuEvent.Keyboard)
            self.settings_requested.emit()

    def shutdown(self):
        self.save_state()
        self.settings.sync()  # a restart runs no destructor
        self.hide()
        self.keep(False, False)
        for t in [*self.retired]:
            t.wait(11000)  # at most one pending connect timeout


def greyed(img):
    """The last picture after a lost connection: grey, and darker."""
    out = img.convertToFormat(QImage.Format_Grayscale8).convertToFormat(QImage.Format_RGB32)
    out.setDevicePixelRatio(1)
    p = QPainter(out)
    p.fillRect(out.rect(), QColor(0, 0, 0, 115))
    p.end()
    out.setDevicePixelRatio(img.devicePixelRatio())
    return out


def draw_edge(p, rect):
    """The line that separates a dark picture from a dark desktop."""
    p.setBrush(Qt.NoBrush)
    draw_outline(p, rect, ROUNDED["window"], "edge-line")


# ---------- tray + app ----------

def bar_is_light():
    """Whether the bar with the tray icon is light. Windows has a colour mode for it, apart from the one
    for apps. On Linux, KDE gives its panel the colours of the desktop; the bar of GNOME is always dark,
    and the others do not tell."""
    if not WINDOWS:
        return ("KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")
                and QApplication.styleHints().colorScheme() == Qt.ColorScheme.Light)
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_THEME_KEY) as key:
            return winreg.QueryValueEx(key, "SystemUsesLightTheme")[0] == 1
    except OSError:  # not set: dark
        return False


# for each size in px: x, width and height of a layer, the gap, the first y, x and width of the lens
TRAY_GRID = {16: (1, 9, 3, 1, 2, 11, 4), 20: (1, 11, 4, 1, 3, 13, 6), 22: (1, 13, 4, 1, 4, 15, 6),
             24: (2, 13, 4, 2, 4, 16, 6), 32: (2, 18, 6, 2, 5, 22, 8)}
TRAY_WORDS = {"live": "Live", "timelapse": "Timelapse is running", "lost": "No connection",
              "hidden": "Hidden, camera not in use"}


def tray_picture(state, size, light_bar):
    """The camera of the app icon with three layers, on whole pixels. The layers show the state."""
    x, w, h, gap, y, lens_x, lens_w = TRAY_GRID[size]
    ink = QColor("#1e1e1e" if light_bar else "#f0f0f0")
    line = 1.5 if size >= 24 else 1.0
    layers = [QRectF(x, y + i * (h + gap), w, h) for i in range(3)]
    high = 3 * h + 2 * gap
    middle, a = y + high / 2, round(high * 0.2)

    def lens(d=0.0):
        return QPolygonF([QPointF(lens_x + d, middle - a + d * 0.6), QPointF(lens_x + lens_w - d, y + d * 1.8),
                          QPointF(lens_x + lens_w - d, y + high - d * 1.8), QPointF(lens_x + d, middle + a - d * 0.6)])

    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(ink, line, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
    if state == "lost":
        for r in layers:
            p.drawRect(r.adjusted(line / 2, line / 2, -line / 2, -line / 2))
    if state in ("lost", "hidden"):
        p.drawPolygon(lens(line / 2))
    p.setPen(Qt.NoPen)
    p.setBrush(ink)
    if state != "lost":
        for r in layers[1:] if state == "timelapse" else layers:
            p.drawRect(r)
    if state in ("live", "timelapse"):
        p.drawPolygon(lens())
    if state == "timelapse":
        if light_bar:  # orange alone is too weak there
            p.fillRect(layers[0].adjusted(-1, -1, 1, 1), color("outline"))
        p.fillRect(layers[0], color("now"))
    p.end()
    return pm


def tray_icon(state, light_bar):
    icon = QIcon()
    for size in TRAY_GRID:
        icon.addPixmap(tray_picture(state, size, light_bar))
    return icon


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
        "Comment=Live camera window for Bambu Lab printers\n"
        f"Exec={launch_command()}\nIcon=bambu-cam\n"
        "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n")


def same_printer(a, b):
    """Two configs of one printer: the same certificate, or the same address when one has none."""
    key = "cert_sha256" if a.get("cert_sha256") and b.get("cert_sha256") else "ip"
    return a.get(key) == b.get(key)


class App:
    def __init__(self, qapp, cfg):
        self.qapp = qapp
        self.state = "unused"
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
        self.watch = Watch(self.on_watch_alert, 0)
        self.source = None  # the model that checks; only during a print, because it can need much memory
        self.checking = None  # the check that runs
        self.message = None  # the kind of the last notification: alert, update, failed or None
        self.widget = CamWidget(cfg)
        settings = self.widget.settings
        self.alerting = settings.value("alerts", True, type=bool)
        self.watching = settings.value("watcher", False, type=bool) and make_source(self.watcher) is not None
        self.agent_on = settings.value("agent", False, type=bool)
        self.agent_pictures = self.agent_on and settings.value("agent/pictures", False, type=bool)
        self.agent_sessions = 0
        self.agent_log = AgentLog()
        self.agent_alerts = Alerts(lambda title, text, jpg: self.agent_log.add(title, text, jpg, time.time()))
        self.jpg = None  # the newest camera picture
        self.agent = AgentServer(lambda tool, args: agent_answer(tool, args, self.agent_view()))
        self.agent.sessions.connect(self.on_agent_sessions)
        if self.agent_on:
            self.agent.start()
        self.reset_interval()
        version = app_version()  # None for a run from source: no checks
        self.updates = Updates(version, settings.value("update/notified", "", type=str)) if version else None
        self.auto_check = settings.value("update/auto", True, type=bool)
        channel = settings.value("update/channel", "stable", type=str)
        self.channel = channel if channel in dict(CHANNELS).values() else "stable"
        self.installs = WINDOWS  # on Linux, apt installs the update
        self.checker = self.downloader = None
        self.manual_check = False
        self.checked = ""  # the answer to Check now: "" | busy | latest | new | failed
        self.last_check = -math.inf  # wall-clock time of the last check
        self.installer = None  # the verified installer that runs when the app has ended
        self.now_chosen = False  # the user chose Update now during a print
        self.failed_page = RELEASES_PAGE
        self.print_state, self.print_silent, self._print_tick = None, 0.0, time.monotonic()
        self.back_to_tray = False  # the settings opened while the window was hidden
        self.widget.set_on_top(settings.value("on_top", True, type=bool))
        self.widget.settings_requested.connect(self.open_settings)
        self.widget.printer_requested.connect(self.edit_printer)
        self.widget.hide_requested.connect(self.hide)
        self.widget.state_changed.connect(self.on_state)

        self.tray, self.menu_items = None, None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.light_bar = bar_is_light()
            self.tray = QSystemTrayIcon(tray_icon("hidden", self.light_bar))
            self.tray_menu = QMenu()
            self.tray_menu.aboutToShow.connect(self._rebuild_menu)
            self.tray.setContextMenu(self.tray_menu)
            self.tray.activated.connect(self.on_tray_click)
            self.tray.messageClicked.connect(self.on_message_click)
            if WINDOWS:  # Qt does not report a change of the taskbar colour
                self.bar_timer = QTimer(interval=2000, timeout=self.follow_bar)
                self.bar_timer.start()
            else:
                qapp.styleHints().colorSchemeChanged.connect(self.follow_bar)
        else:
            self.widget.set_close_words("Quit Bambu Cam")  # there is nothing to hide to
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
        mode = settings.value("timelapse", "off")
        self.timelapse.set_mode(mode if mode in MODES and ffmpeg_path() else "off")
        steady = settings.value("steady", "pick")
        self.timelapse.steady = steady if steady in STEADY_MODES else "pick"
        self.clock = QTimer(interval=1000, timeout=self.on_tick)
        self.clock.start()
        self.on_state(self.state)
        if cfg:
            self.begin()

    def begin(self):
        """There is a printer: show the tray icon, look for updates and connect."""
        if self.tray:
            self.show_sign()
            self._rebuild_menu()
            self.tray.show()
        if self.updates:
            self.update_timer = QTimer(interval=3600 * 1000, timeout=self.check_daily)
            self.update_timer.start()
            if self.auto_check:
                self.check_updates()
        self.follow()

    def on_state(self, state):
        self.state = state
        self.show_sign()
        self.refresh()

    def sign(self):
        """What the tray icon shows: a key of TRAY_WORDS."""
        if self.state in ("lost", "connecting"):
            return "lost"
        return "timelapse" if self.capturing else "hidden" if self.state == "unused" else "live"

    def tray_words(self):
        """The tooltip of the tray icon. While an agent is connected, it says so; the drawing stays."""
        return " · ".join(["Bambu Cam", TRAY_WORDS[self.sign()],
                           *([agents_words(self.agent_sessions)] if self.agent_sessions else [])])

    def show_sign(self):
        if self.tray:
            self.tray.setIcon(tray_icon(self.sign(), self.light_bar))
            self.tray.setToolTip(self.tray_words())

    # --- timelapse, print alerts and print watcher ---

    def on_frame(self, jpg):
        self.jpg = jpg
        self.timelapse.frame(jpg, time.monotonic())
        self.alerts.frame(jpg)
        self.agent_alerts.frame(jpg)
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
        if self.agent_on:
            self.agent_alerts.report(report, now)
        if self.watching:
            self.watch.report(report, now)
        self.follow()

    def on_contact(self):
        if self.alerting:
            self.alerts.contact(time.monotonic())
        if self.agent_on:
            self.agent_alerts.contact(time.monotonic())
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
        if self.agent_on:
            self.agent_alerts.tick(now)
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

    def on_watch_alert(self, title, text, jpg):
        self.notify(title, text, jpg, alert=True)
        if self.agent_on:
            self.agent_log.add(title, text, jpg, time.time())

    # --- agent connection ---

    def set_agent(self, on):
        """The connection for agents on this computer. Off also turns the pictures off and ends each session."""
        self.widget.settings.setValue("agent", on)
        self.agent_on = on
        if on:
            self.agent.start()
        else:
            self.set_agent_pictures(False)
            self.agent.stop()
            self.agent_alerts.forget()
            self.agent_log.clear()
        self.follow()

    def set_agent_pictures(self, on):
        on = on and self.agent_on
        self.widget.settings.setValue("agent/pictures", on)
        self.agent_pictures = on
        self.widget.set_agent(self.agent_sessions, on)
        self.follow()

    def on_agent_sessions(self, n):
        self.agent_sessions = n
        self.widget.set_agent(n, self.agent_pictures)
        self.show_sign()
        self.follow()

    def agent_view(self):
        w = self.widget
        return AgentView(w.printer if w.data else None, self.agent_pictures,
                         self.jpg if w.stream is not None and w.link == "live" else None, self.agent_log, videos_folder())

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
        """The check box. The watcher needs a source first, so without one it opens the setup."""
        if on and make_source(self.watcher) is None:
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
        self.open_settings("alerts", "watcher")

    def save_watcher(self, settings):
        """The setup of the watcher is done: use its source, and turn the watcher on."""
        self.watcher = settings
        save_watcher(settings)
        self.set_watching(True)

    def on_detector_removed(self):
        """The user removes the detector in the setup of the watcher."""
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
        agent = self.agent_on and not self.quitting
        seen = agent and self.agent_pictures and self.agent_sessions > 0  # an agent can ask for the newest picture
        told = agent and self.agent_pictures and self.agent_alerts.active  # so an agent alert has a new picture
        self.widget.keep(camera=is_open or (alerts and self.alerts.active) or (watching and self.watch.active)
                         or seen or told,
                         status=(self.timelapse.mode != "off" or alerts or watching or updating or agent)
                         and not self.quitting)
        if not (watching and self.watch.active):
            self.drop_source()
        failure = FAILURES.get(self.watch.failure, "")
        if failure != self.widget.failure:
            self.widget.set_failure(failure)
        if (updating and self.updates.state == "waiting" and not self.printing() and not is_open
                and not self.savers and not self.quitting):
            self.download()
        self.awake.set(self.timelapse.printing)
        if self.capturing != (is_open or bool(self.savers)):
            self.capturing = not self.capturing
            self.show_sign()
        self.refresh()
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
        """A desktop notification. A print alert shows a square from the middle of the picture, all
        others the app icon. `kind` tells what a click on it does: update or failed."""
        self.message = "alert" if alert else kind
        picture = QPixmap.fromImage(decode(jpg)) if jpg else QPixmap()
        if not picture.isNull():
            side = min(picture.width(), picture.height())
            picture = picture.copy((picture.width() - side) // 2, (picture.height() - side) // 2, side, side)
        if self.tray:
            self.tray.showMessage(title, text, self.qapp.windowIcon() if picture.isNull() else QIcon(picture))
            self.linger = time.monotonic() + 10
            return
        image = "bambu-cam"  # the name of the app icon
        if not picture.isNull():
            path = str(runtime_dir() / "bambu-cam-alert.jpg")
            image = path if picture.save(path, "JPG", 90) else image
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            subprocess.run(["notify-send", "--app-name=Bambu Cam", "-i", image, "--", title, text], timeout=5)

    def on_message_click(self):
        if self.message == "alert":
            self.show()
        elif self.message == "failed":
            QDesktopServices.openUrl(QUrl(self.failed_page))
        elif self.message == "update":
            self.open_update()

    # --- updates ---

    def check_daily(self):
        if self.auto_check and time.time() - self.last_check >= CHECK_EVERY:
            self.check_updates()

    def set_auto_check(self, on):
        self.widget.settings.setValue("update/auto", on)
        self.auto_check = on

    def set_channel(self, channel):
        """Stable or Nightly. It works at once: an offered build of the other channel goes, and a check starts."""
        self.widget.settings.setValue("update/channel", channel)
        self.channel = channel
        u = self.updates
        if channel == "stable" and u.state in ("available", "waiting") and nightly(u.release.version):
            u.release, u.state, u.failed = None, "none", False
            if self.checked == "new":
                self.checked = ""
        if self.auto_check:
            self.check_updates()
        self.refresh()

    def check_updates(self, manual=False):
        self.manual_check |= manual
        if manual:
            self.checked = "busy"
            self.refresh()
        if self.checker:
            return
        self.last_check = time.time()
        self.checker = Checker(self.channel == "nightly" and (self.installs or nightly_source()))
        self.checker.done.connect(self.on_checked, Qt.QueuedConnection)
        self.checker.start()

    def on_checked(self, release, error):
        self.checker.wait()
        self.checker = None
        manual, self.manual_check = self.manual_check, False
        u = self.updates
        if manual:  # an automatic check that fails waits for the next one
            self.checked = "failed" if error else "new" if newer(release.version, u.version) else "latest"
        if release and u.checked(release):
            self.widget.settings.setValue("update/notified", release.version)
            self.notify(f"Bambu Cam {release.version} is available",
                        "Click to see how to update. It is also in the settings." if self.tray
                        else "The settings show how to update.", kind="update")
        self.follow()

    def printing(self):
        return self.print_state in ACTIVE

    def update_page(self):
        """What the page of the update shows."""
        u = self.updates
        if not self.installs:
            return "apt"
        if u.state in ("waiting", "downloading"):
            return u.state
        return "failed" if u.failed else "print" if self.printing() else "update"

    def open_update(self):
        self.open_settings("program", "update")

    def wait_for_print(self):
        self.updates.state = "waiting"
        self.follow()

    def drop_update(self):
        """The user cancels the update that waits for the print."""
        self.updates.state = "available"
        self.follow()

    def download(self, now=False):
        """`now`: the user chose Update now during a print, so the install does not wait for it."""
        self.now_chosen = now
        u = self.updates
        u.state, u.target, u.percent, u.failed = "downloading", u.release, 0, False
        self.notify(f"Downloading Bambu Cam {u.target.version}", "It installs when the download is done.")
        self.downloader = Downloader(u.target)
        self.downloader.progress.connect(self.on_progress, Qt.QueuedConnection)
        self.downloader.done.connect(self.on_downloaded, Qt.QueuedConnection)
        self.downloader.start()
        self.refresh()

    def on_progress(self, percent):
        self.updates.percent = percent
        self.refresh()

    def on_downloaded(self, path, error):
        self.downloader.wait()
        u = self.updates
        u.target = self.downloader.release  # a nightly build can be newer than the offer
        self.downloader = None
        if error:
            u.state, u.failed, self.failed_page = "available", True, u.target.page
            self.notify("Update failed", f"Bambu Cam {u.target.version} was not installed. "
                        + ("Click to open the release page." if self.tray else "Try again in the settings."), kind="failed")
        elif self.printing() and not self.now_chosen:  # a print started during the download
            shutil.rmtree(Path(path).parent, ignore_errors=True)
            u.state = "waiting"
            self.notify(f"Bambu Cam {u.target.version} waits for your print", "It installs when the print ends.",
                        kind="update")
        else:
            self.installer, u.state = path, "installing"
            self.quit()  # main() runs the installer when the open video is saved
            return
        self.follow()

    def drop_installer(self):
        """The user took the quit back: the update is offered again."""
        if self.installer:
            shutil.rmtree(Path(self.installer).parent, ignore_errors=True)
            self.installer, self.updates.state = None, "available"

    # --- tray, window and pages ---

    def needs(self):
        """What needs the user now, for the tray menu and the settings: (key, words, action, function or
        None when the user can do nothing)."""
        out = []
        if self.watch.failure:
            out.append(("failure", FAILURES[self.watch.failure], NOT_A_FAILURE, self.dismiss))
        if self.widget.stream is not None and self.widget.link == "lost":
            out.append(("connection", "No connection", "Try again now", self.try_again))
        words = self.updates.words() if self.updates else None
        if words:
            out.append(("update", words[0].removesuffix("…"), words[0], self.open_update if words[1] else None))
        return out

    def menu_rows(self):
        """The tray menu: (text, function or None), with None for a line."""
        now = [(action, run) for _, _, action, run in self.needs()]
        shown = self.widget.isVisible()
        return [*now, *([None] if now else []),
                (f"{'Hide' if shown else 'Show'} camera window", self.toggle),
                ("Settings…", self.open_settings), (PRINTER_SETTINGS, self.edit_printer),
                None, ("Quit Bambu Cam", self.quit)]

    def _rebuild_menu(self):
        rows = self.menu_rows()
        if self.tray is None or rows == self.menu_items:
            return
        self.menu_items = rows
        self.tray_menu.clear()
        for row in rows:
            if row is None:
                self.tray_menu.addSeparator()
                continue
            text, run = row
            item = self.tray_menu.addAction(text)
            item.setEnabled(run is not None)
            if run:
                item.triggered.connect(lambda _=False, run=run: run())

    def refresh(self):
        """Bring the tray menu and an open page in line with the app."""
        QTimer.singleShot(0, self._rebuild_menu)  # deferred: the menu can be the sender
        if isinstance(self.widget.page, SettingsPage):
            self.widget.page.refresh()

    def follow_bar(self):
        light = bar_is_light()
        if light != self.light_bar:
            self.light_bar = light
            self.show_sign()

    def on_tray_click(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.toggle()

    def _appear(self):
        """Bring the window to the user. A quit that still waits for a video is taken back."""
        self.quitting = self.restart = False
        self.drop_installer()
        self.widget.show()
        self.widget.raise_()
        self.widget.activateWindow()
        self.follow()

    def show(self):
        if not self.widget.cfg:
            if self.widget.page is None:
                self.widget.open_page(SetupPage(self, None))
        elif isinstance(self.widget.page, SettingsPage):
            self.widget.close_page()
        self._appear()

    def hide(self):
        if self.tray is None or not self.widget.cfg:  # nothing to come back from
            self.quit()
            return
        self.widget.close_page()
        self.widget.save_state()
        self.widget.hide()
        self.refresh()

    def toggle(self):
        self.hide() if self.widget.isVisible() else self.show()

    def quit(self, restart=False):
        """End the app when the open video is saved. Until then, show() takes it back."""
        self.quitting, self.restart = True, restart
        self.widget.close_page()
        self.widget.save_state()
        self.widget.hide()
        self.timelapse.finish()
        self.alerts.forget()
        self.agent_alerts.forget()
        self.watch.forget()
        self.follow()

    def shutdown(self):
        """The end of the process, also at a logout. Frames that are not saved wait for the next start."""
        self.widget.close_page()  # it can have threads of its own
        self.agent.stop()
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

    def open_settings(self, page="window", view=""):
        """The settings in the place of the camera picture. `view` is a page below: watcher or update."""
        if not isinstance(self.widget.page, SettingsPage):
            if self.widget.page is None and self.widget.cfg:
                self.back_to_tray = not self.widget.isVisible()
                self.checked = ""
                settings = SettingsPage(self)
                settings.show_page(page, view)
                self.widget.open_page(settings)
            else:  # the setup is open: the printer comes first
                self.show()
                return
        else:
            self.widget.page.show_page(page, view)
        self._appear()

    def close_settings(self):
        self.widget.close_page()
        if self.back_to_tray:
            self.hide()

    def edit_printer(self):
        if isinstance(self.widget.page, SetupPage):
            self._appear()
            return
        w = self.widget
        broken = w.why if w.stream is not None and w.link == "lost" and w.why in ("code", "cert") else ""
        w.open_page(SetupPage(self, w.cfg, broken, w.seen_certificate))
        self._appear()

    def save_printer(self, cfg, image):
        """The setup is done. `image` is the first picture, or None when it was saved without one."""
        old = self.widget.cfg
        save_config(cfg)
        if old and not same_printer(old, cfg):
            self.timelapse.finish()
        if cfg != old:
            self.alerts.forget()
            self.agent_alerts.forget()
            self.watch.forget()
        self.widget.set_printer(cfg, image)
        self.widget.close_page()
        self.follow() if old else self.begin()

    def try_again(self):
        if isinstance(self.widget.page, SettingsPage):
            self.close_settings()
        self.widget.reconnect()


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


A1_SERIES = ("A1", "A1 mini")  # saved as model "a1"


def model_name(serial):
    return MODELS.get((serial or "")[:3], "Bambu Lab printer")


def slicer_access_codes():
    """The access codes that a slicer saved: printer serial -> (code, name of the slicer)."""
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
                    codes.setdefault(serial, (code, "OrcaSlicer" if "Orca" in path.name else "Bambu Studio"))
    return codes


def local_prefix():
    """First three octets of this machine's LAN address (no packets are sent)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.254.254.254", 1))
        return s.getsockname()[0].rsplit(".", 1)[0]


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
    done = Signal(str, str, QImage, str)  # "" or a key of SETUP_ERRORS, the reason or a new certificate, frame, model

    def __init__(self, ip, code, certificate=""):
        super().__init__()
        self.ip, self.code = ip, code
        self.pin = {"cert_sha256": certificate} if certificate else {}  # the certificate, saved with the config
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
            self.done.emit("answer", "", QImage(), "")
            return
        source = CAMERAS[model]
        pin, seen = pin_trust(self.pin, persist=False), []
        trust = lambda der: (seen.append(der), pin(der))
        connect = lambda port: printer_tls(self.ip, port, trust, self._set_closer)
        try:
            for jpg in source(connect, self.code, lambda: self._stop, self._set_closer):
                img = decode(jpg)
                if not img.isNull():
                    if model == "p1" and model_name(subject_cn(seen[-1])) in A1_SERIES:
                        model = "a1"
                    self.done.emit("", "", img, model)
                    return
        except CertificateChanged as e:
            self.done.emit("cert", e.seen, QImage(), model)
        except PermissionError:
            self.done.emit("code", "", QImage(), model)
        except Exception as e:
            if not self._stop:
                self.done.emit("camera" if model == "x1" else "broke",
                               error_text(e) if isinstance(e, OSError) else str(e), QImage(), model)


CODE_PATH = "On the printer screen: Settings → Network (WLAN) → Access Code."
LIVEVIEW = "Also turn on LAN Mode Liveview there."
SETUP_ERRORS = {  # what went wrong, and what to do next
    "code": ("The printer rejected this access code.", REASONS["code"][1]),
    "answer": ("No printer answered at {ip}.", "Check that it is on, and that the address is right."),
    "camera": REASONS["camera"],
    "broke": ("The connection to the printer stopped.", "Try again. Reason: {reason}."),
    "slow": ("No picture came in 20 seconds.", "The printer answered. Try again."),
    "cert": (REASONS["cert"][0], "It can be a different printer, or yours after a reset. No access code was sent."),
}
CONNECTED = 900  # ms that the first picture shows before the camera window


class SetupPage(Page):
    """The first start and the printer settings: find the printer, enter the code, test and save."""

    def __init__(self, app, cfg, broken="", certificate=""):
        super().__init__(480, 270, BUTTON_HEIGHT)
        self.app, self.cfg = app, cfg or {}
        self.title = "Printer settings" if cfg else "Connect your printer"
        self.codes = slicer_access_codes()
        self.phase = "idle"  # idle | busy | failed | done
        self.error, self.reason = "", ""  # a key of SETUP_ERRORS, and its detail
        self.need = ""  # the field that is empty: printer | code
        self.filled = ""  # the slicer that gave the code, until the user types one
        self.searching = False
        self.found = []
        self.probe = self.discovery = self.image = None

        self.printer = Dropdown(editable=True)
        self.printer.setInsertPolicy(QComboBox.NoInsert)
        self.printer.setCompleter(None)
        self.printer.lineEdit().setFont(font())
        self.printer.activated.connect(self.on_picked)
        self.printer.lineEdit().textEdited.connect(self.on_typed)
        self.printer.lineEdit().returnPressed.connect(self.connect_printer)
        self.code = QLineEdit(echoMode=QLineEdit.Password, placeholderText="8 characters")
        self.code.textEdited.connect(self.on_code_typed)
        self.code.returnPressed.connect(self.connect_printer)
        self.reveal = self.code.addAction(icon_picture("eye", color("soft-dark")), QLineEdit.TrailingPosition)
        self.reveal.triggered.connect(self.toggle_reveal)
        self.eye = self.code.findChild(QAbstractButton)  # Qt gives it no name, and the Tab key skips it
        self.eye.setFocusPolicy(Qt.TabFocus)
        self.name_reveal("Show access code")

        self.find_words, self.hint = Words("", "small", "soft-dark", lines=1.35), Words("", "small", "soft-dark", lines=1.35)
        self.wrong, self.todo = red_words(), Words("", "small", lines=1.4)
        self.later = Words("", "small", "soft-dark", lines=1.4)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setVerticalSpacing(0)
        grid.setHorizontalSpacing(0)
        grid.setColumnStretch(1, 1)
        for row, (name, field, below) in enumerate((("Printer", self.printer, self.find_words),
                                                     ("Access code", self.code, self.hint))):
            grid.addWidget(field_name(name, field, 92), 3 * row, 0)
            grid.addWidget(field, 3 * row, 1)
            below.setContentsMargins(0, 4, 0, 0)
            grid.addWidget(below, 3 * row + 1, 1)
        grid.setRowMinimumHeight(2, FIELD_GAP)

        self.search_button = Button("Search again", "plain", self.search)
        self.save_button = Button("Save without a picture", "plain", self.save_anyway)
        self.cancel_button = Button("Cancel" if cfg else "Quit", "plain", self.leave)
        self.go = Button("Connect", "main", self.connect_printer)
        self.form = QWidget()
        room = self.form.sizePolicy()
        room.setRetainSizeWhenHidden(True)  # Cancel stays in its place during the test
        self.form.setSizePolicy(room)
        form = QVBoxLayout(self.form)
        form.setContentsMargins(12, 0, 0, 0)
        form.setSpacing(0)
        form.addWidget(Heading(self.title))
        form.addSpacing(12)
        form.addLayout(grid)
        form.addSpacing(8)
        form.addWidget(self.wrong)
        form.addSpacing(4)
        form.addWidget(self.todo)
        form.addWidget(self.later)
        form.addStretch(1)
        actions = QHBoxLayout()
        actions.setSpacing(4)
        actions.addWidget(self.search_button)
        actions.addStretch(1)
        for b in (self.save_button, self.cancel_button, self.go):
            actions.addWidget(b)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 14, SHEET, 12)  # the words of the first button start at the edge of the form
        lay.setSpacing(0)
        lay.addWidget(self.form, 1)
        lay.addLayout(actions)
        QWidget.setTabOrder(self.code, self.eye)
        QWidget.setTabOrder(self.eye, self.search_button)

        self.timeout = QTimer(self, singleShot=True, interval=20000, timeout=self.on_timeout)
        self.arrived = QTimer(self, singleShot=True, interval=CONNECTED)
        self.trusted = ""  # the new certificate that the user can trust
        self.accepted = ("", "")  # the address and the new certificate that the user did trust
        if cfg:
            self.printer.setEditText(cfg.get("ip", ""))
            self.code.setText(str(cfg.get("access_code", "")))
        self.search()
        if broken:
            self.fail(broken, certificate)
        self.sync()

    # --- search and choice ---

    def search(self):
        if self.searching:
            return
        self.searching, self.found = True, []
        text = self.printer.currentText()
        self.printer.clear()
        self.printer.setEditText(text)
        self.discovery = Discovery()
        self.discovery.found.connect(self.on_found)
        self.discovery.finished.connect(self.on_searched)
        self.discovery.start()
        self.sync()

    def on_found(self, d):
        if any(f["ip"] == d["ip"] for f in self.found):
            return
        text, at = self.printer.currentText(), self.printer.lineEdit().cursorPosition()
        self.found.append(d)
        self.printer.addItem(f"{d['name']} · {d['ip']}", d)
        if text.strip() == d["ip"]:  # the saved address now has a name
            self.printer.setCurrentIndex(self.printer.count() - 1)
            if self.phase == "idle":
                self.choose(d)
        elif not text.strip() and self.phase == "idle":
            at_field = self.printer.hasFocus()
            self.printer.setCurrentIndex(self.printer.count() - 1)
            self.choose(d)
            if at_field:
                (self.go if self.code.text() else self.code).setFocus()
        else:  # the combo box can take the new name into the field: put the user's text back
            self.printer.setCurrentIndex(self.printer.findText(text))
            self.printer.setEditText(text)
            self.printer.lineEdit().setCursorPosition(at)
        self.sync()

    def on_searched(self):
        self.searching = False
        self.sync()

    def on_picked(self, index):
        self.choose(self.printer.itemData(index))
        (self.go if self.code.text() else self.code).setFocus()

    def choose(self, d):
        """The user or the search chose this printer. Its code from a slicer never replaces a typed one."""
        code, slicer = self.codes.get(d["serial"], ("", ""))
        if self.filled or self.code.text() in ("", code):
            self.code.setText(code)
            self.filled = slicer
        self.changed()

    def on_typed(self, *_):
        if self.filled and self.picked() is None:  # the code of one printer must not go to another
            self.code.clear()
            self.filled = ""
        self.changed()

    def on_code_typed(self, *_):
        self.filled = ""
        self.changed()

    def changed(self):
        self.need = ""
        if self.phase == "failed":
            self.phase, self.error, self.trusted = "idle", "", ""
        self.sync()

    def picked(self):
        """The found printer in the field, or None."""
        i = self.printer.findText(self.printer.currentText().strip())
        return self.printer.itemData(i) if i >= 0 else None

    def ip(self):
        d = self.picked()
        return d["ip"] if d else self.printer.currentText().split("·")[-1].strip()

    def toggle_reveal(self):
        hidden = self.code.echoMode() == QLineEdit.Password
        self.code.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
        self.reveal.setIcon(icon_picture("eye", color("ink-dark" if hidden else "soft-dark")))
        self.name_reveal("Hide access code" if hidden else "Show access code")

    def name_reveal(self, name):
        self.reveal.setToolTip(name)
        self.eye.setAccessibleName(name)

    # --- test and save ---

    def known_certificate(self):
        """The certificate that the user trusted here, or the saved one, while the address is the same.
        Another address can have a new one."""
        if self.accepted[0] == self.ip():
            return self.accepted[1]
        return self.cfg.get("cert_sha256", "") if self.ip() == self.cfg.get("ip") else ""

    def connect_printer(self):
        if self.phase in ("busy", "done"):
            return
        ip, code = self.ip(), self.code.text().strip()
        if not ip or not code:
            self.need = "code" if ip else "printer"
            (self.code if ip else self.printer).setFocus()
            self.sync()
            return
        self.need, self.phase, self.error = "", "busy", ""
        self.drop_probe()
        if self.trusted:
            self.accepted = (ip, self.trusted)
        self.probe = Probe(ip, code, self.known_certificate())
        self.probe.done.connect(self.on_probed)
        self.probe.start()
        self.timeout.start()
        self.sync()
        self.setFocus()  # the form goes away; Esc must still work

    def on_probed(self, error, reason, image, model):
        if self.probe is None or self.sender() is not self.probe:  # it was queued when the test ended
            return
        self.timeout.stop()
        if error:
            self.fail(error, reason)
            return
        self.image, self.phase = image, "done"
        cfg = {"ip": self.probe.ip, "access_code": self.probe.code, "model": model, **self.probe.pin}
        self.arrived.timeout.connect(lambda: self.app.save_printer(cfg, image))
        self.arrived.start()
        self.sync()

    def on_timeout(self):
        self.drop_probe()
        self.fail("slow")

    def first(self):
        """The field to correct or to fill in, or else the main button."""
        field = {"code": self.code, "answer": self.printer.lineEdit()}.get(self.error)
        if field:
            field.selectAll()
            return field
        return self.go if self.error else self.code if self.ip() else self.printer

    def fail(self, error, reason=""):
        """Show the form again with the error, and the focus on the thing to correct."""
        self.phase, self.error, self.reason = "failed", error, reason
        self.trusted = reason if error == "cert" else ""
        self.sync()
        self.first().setFocus()

    def save_anyway(self):
        """Save the printer without a picture. Bambu Cam then keeps trying."""
        pin = self.known_certificate()
        self.app.save_printer({"ip": self.ip(), "access_code": self.code.text().strip(), "model": "auto",
                               **({"cert_sha256": pin} if pin else {})}, None)

    def leave(self):
        if self.cfg:
            self.app.widget.close_page()
        else:
            self.app.quit()

    def drop_probe(self):
        if self.probe:
            self.probe.done.disconnect(self.on_probed)
            self.probe.cancel()
            retire(self.probe)
            self.probe = None

    def stop(self):
        self.timeout.stop()
        self.arrived.stop()
        self.drop_probe()
        if self.discovery:
            self.discovery.found.disconnect(self.on_found)
            self.discovery.finished.disconnect(self.on_searched)
            self.discovery.requestInterruption()
            retire(self.discovery)
            self.discovery = None

    # --- what it says ---

    def find_text(self):
        ip, n = self.ip(), len(self.found)
        if self.need == "printer":
            return "Choose a printer, or type its address."
        if not n:
            return ("Searching your network…" if self.searching else
                    "No printer found. Check that it is on, and on the same network. Or type its address.")
        if self.cfg and not any(d["ip"] == ip for d in self.found):
            return f"Not at this address. The search found {self.found[0]['name']} · {self.found[0]['ip']}."
        return f"{n} printers found. Check that this is the right one." if n > 1 else "Found on your network."

    def hint_text(self):
        d = self.picked()
        x1 = d is not None and d["serial"][:3] in ("00M", "00W", "03W")
        if self.need == "code":
            return f"Enter the access code. {CODE_PATH}"
        if self.filled:
            return f"Filled in from {self.filled}." + (" Also turn on LAN Mode Liveview on the printer." if x1 else "")
        return CODE_PATH + (f" {LIVEVIEW}" if x1 else "")

    def sync(self):
        failed, busy, done = (self.phase == p for p in ("failed", "busy", "done"))
        testing = busy or done
        savable = failed and self.error != "cert"
        self.printer.lineEdit().setPlaceholderText(
            "Searching…" if self.searching else "Pick a printer or type its address" if self.found
            else "Address, such as 192.168.1.50")
        self.find_words.say("" if failed else self.find_text())
        self.hint.say("" if failed else self.hint_text())
        wrong, todo = SETUP_ERRORS.get(self.error, ("", ""))
        self.wrong.say(wrong.format(ip=self.ip()))
        self.todo.say(todo.format(reason=self.reason.rstrip(".")))
        self.later.say("Or save now. Bambu Cam then keeps trying." if savable else "")
        self.form.setVisible(not testing)
        self.search_button.setVisible(not testing)
        self.search_button.setEnabled(not self.searching)
        self.save_button.setVisible(savable)
        self.cancel_button.setVisible(not done)
        self.go.setVisible(not testing)
        self.go.setText("Trust and connect" if self.error == "cert" else "Try again" if failed else "Connect")
        self.go.updateGeometry()
        self.setAccessibleName("Connecting…" if busy else "Connected" if done else self.title)
        self.update()

    def paintEvent(self, _):
        if self.phase not in ("busy", "done"):
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        frame = rounded(self.rect(), ROUNDED["window"])
        p.fillPath(frame, color("screen"))
        p.setClipPath(frame)
        done = self.phase == "done"
        if done:
            p.drawImage(QPointF(0, 0), cover(self.image, self.size(), self.devicePixelRatioF()))
        draw_tag(p, INSET, INSET, [("lamp", done), ("text", "Connected" if done else "Connecting…", font("small"),
                                                    "on-picture", 8)])
        if not done:
            p.setFont(font())
            p.setPen(color("screen-soft"))
            p.drawText(self.rect(), Qt.AlignCenter, "This can take 20 seconds.")
        p.setClipping(False)
        draw_edge(p, self.rect())


# ---------- settings ----------

def test_picture():
    """A drawn JPEG of a print, for the test of a model in the setup."""
    image = QImage(640, 360, QImage.Format_RGB32)
    image.fill(QColor(96, 98, 104))
    p = QPainter(image)
    p.fillRect(0, 250, 640, 110, QColor(52, 54, 58))  # the bed
    p.fillRect(260, 150, 120, 120, QColor(230, 120, 40))  # the print
    p.end()
    return to_jpeg(image, 90)


def column(widget, spacing=0):
    lay = QVBoxLayout(widget)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(spacing)
    return lay


def every_words(seconds):
    return "every " + next((label for label, s in INTERVAL_CHOICES if s == seconds), f"{seconds} seconds").removeprefix("1 ")


class Thumb(Clickable, QPushButton):
    """The camera picture at the top of the settings. It goes back to the camera window."""

    def __init__(self, widget, run):
        super().__init__()
        self.widget = widget
        self.setFixedSize(130, 73)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("Back to the camera picture")
        self.setToolTip("Back to the camera picture")
        self.clicked.connect(lambda: run())

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        path = rounded(self.rect(), ROUNDED["control"])
        p.fillPath(path, color("screen"))
        if self.widget.image is not None:
            image = cover(self.widget.image, self.size(), self.devicePixelRatioF())
            p.setClipPath(path)
            p.drawImage(QPointF(0, 0), greyed(image) if self.widget.link == "lost" else image)


class Strip(QFrame):
    """What needs the user now, with the button that answers it."""

    def __init__(self, red, words, action, run):
        super().__init__()
        self.setFixedHeight(ALERT_HEIGHT)
        self.setStyleSheet(f"Strip {{ background: {COLORS['alert' if red else 'well-dark']}; "
                           f"border-radius: {ROUNDED['control']}px; }}")
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 0, 3, 0)
        label = QLabel(words)
        label.setFont(font("small", red))
        label.setStyleSheet(f"color: {COLORS['on-alert' if red else 'ink-dark']};")
        row.addWidget(label, 1)
        if run:
            row.addWidget(Button(action, "white" if red else "side", run))


class Pane(QWidget):
    """The right side of the settings: a heading, a body and the buttons at the bottom."""
    back = "Done"

    def __init__(self, page, title, tag=None):
        super().__init__()
        self.page, self.app = page, page.app
        lay = column(self)
        upper = QWidget()
        top = column(upper)
        top.setContentsMargins(12, 0, 0, 0)  # the words of a button at the left start at the same edge
        self.heading = Heading(title)
        self.strips = QWidget()
        column(self.strips, 5).setContentsMargins(0, 8, 0, 0)
        self.strips.hide()
        self.shown_strips = None
        body = QWidget()
        self.body = column(body, SECTION)
        self.body.setContentsMargins(0, 10, 0, 0)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(6)
        self.actions.addStretch(1)
        title_row = self.heading
        if tag:  # after the title, 8 px away, centred on it
            title_row = QWidget()
            row = QHBoxLayout(title_row)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            row.addWidget(self.heading)
            row.addWidget(tag, 0, Qt.AlignVCenter)
            row.addStretch(1)
        for part in (title_row, self.strips, body):
            top.addWidget(part)
        lay.addWidget(upper)
        lay.addStretch(1)
        lay.addLayout(self.actions)

    def group(self, *parts, gap=5):
        """Parts that belong together."""
        box = QWidget()
        lay = column(box, gap)
        for part in parts:
            lay.addWidget(part)
        self.body.addWidget(box)
        return box

    def add_done(self):
        self.actions.addWidget(Button(self.back, "plain", self.page.leave))

    def needs(self):
        """The strips of this page. A possible failure is on each one."""
        return [n for n in self.app.needs() if n[0] == "failure"]

    def refresh(self):
        needs = self.needs()
        if needs == self.shown_strips:
            return
        self.shown_strips, lay = needs, self.strips.layout()
        while lay.count():
            old = lay.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        for key, words, action, run in needs:
            lay.addWidget(Strip(key == "failure", words, "Update…" if key == "update" else action, run))
        self.strips.setVisible(bool(needs))

    def first(self):
        """The control that gets the focus when the pane opens, or None."""

    def leave(self):
        """Esc. True when the pane itself went back a step."""
        return False

    def stop(self):
        pass


class WindowPane(Pane):
    def __init__(self, page):
        super().__init__(page, "Window")
        w = self.app.widget
        self.size_choice = Choice("Size", SIZES, w.set_width)
        self.pin = CheckBox("Keep on top of other windows", w.set_on_top)
        self.group(Words("Size"), self.size_choice)
        self.group(self.pin)
        self.group(Words("You can also use the wheel, or + and −, for the size. The arrow keys move the window. "
                         f"Esc {'hides' if self.app.tray else 'closes'} it.", "small", "soft-dark"))
        if self.app.tray:
            self.actions.insertWidget(0, Button("Hide to tray", "plain", self.app.hide))
        self.add_done()

    def needs(self):
        return self.app.needs()

    def refresh(self):
        super().refresh()
        w = self.app.widget
        self.size_choice.select(next((px for _, px in SIZES if abs(px - w.cw()) < 20), None))
        self.pin.setChecked(w._on_top())


class TimelapsePane(Pane):
    HELP = {"off": "No videos.", "same": "About 30 seconds for each print.",
            "longer": "12 seconds for each hour of printing."}
    STEADY_HELP = {"off": "Each frame as the camera saw it.",
                   "pick": "Uses only frames with the bed in about the same place.",
                   "move": "As Pick frames, and lines up the bed. The video loses a small strip at the edges."}

    def __init__(self, page):
        super().__init__(page, "Timelapse")
        self.mode = Choice("Timelapse", TIMELAPSE_CHOICES, self.app.set_timelapse)
        self.mode_words = Words("", "small", "soft-dark")
        self.steady = Choice("Steady bed", STEADY_CHOICES, self.set_steady)
        self.steady_words = Words("", "small", "soft-dark")
        self.group(self.mode, self.mode_words)
        self.steady_group = self.group(Words("Steady bed"), self.steady, self.steady_words)
        self.add_done()

    def set_steady(self, steady):
        self.app.set_steady(steady)
        self.refresh()

    @staticmethod
    def kept(choices, value):
        name = next(label for label, key in choices if key == value)
        return f"The video of this print stays “{name}”. The change starts with the next print."

    def refresh(self):
        super().refresh()
        t, ready = self.app.timelapse, ffmpeg_path() is not None
        mode = t.mode if ready else "off"
        self.mode.setEnabled(ready)
        self.mode.select(mode)
        if not ready:
            words = "Install ffmpeg to use a timelapse."
        elif t.clip and t.clip.mode != mode:
            words = self.kept(TIMELAPSE_CHOICES, t.clip.mode)
        else:
            words = self.HELP[mode] + ("" if mode == "off" else " Saved in Videos, Bambu Cam. Keep the chamber light on.")
        self.mode_words.say(words + (" Off ends the video now." if t.clip else ""))
        self.steady_group.setVisible(self.app.model in STEADY_MODELS)
        self.steady.setEnabled(ready)
        self.steady.select(t.steady)
        kept = t.clip and self.app.model in STEADY_MODELS and t.clip.steady != t.steady
        self.steady_words.say(self.kept(STEADY_CHOICES, t.clip.steady) if kept else self.STEADY_HELP[t.steady])


class AlertsPane(Pane):
    def __init__(self, page):
        super().__init__(page, "Alerts")
        self.alerts = CheckBox("Print alerts", self.app.set_alerts)
        self.group(self.alerts, indented("A notification when a print finishes, fails or pauses, or when the printer "
                                         "goes silent."), gap=0)
        self.watcher = CheckBox("Print watcher (experimental)", self.set_watching)
        self.setup = Button("", "side", lambda: page.show_page("alerts", "watcher"))
        self.watcher_words = indented("", ink="ink-dark")
        self.group(beside(self.watcher, self.setup),
                   indented("Looks for a failed print in the camera picture. It can miss failures and give false alarms."),
                   self.watcher_words, gap=0)
        self.add_done()

    def set_watching(self, on):
        self.app.set_watching(on)
        self.refresh()

    def first(self):
        return self.setup if self.page.came_from == "watcher" else None

    def refresh(self):
        super().refresh()
        s, ready = self.app.watcher, make_source(self.app.watcher) is not None
        self.alerts.setChecked(self.app.alerting)
        self.watcher.setChecked(self.app.watching)
        self.setup.setText("Change…" if ready else "Set up…")
        if ready:
            what = f"{s['model']} on {OwnModel(s['address'], s['model']).host}" if s["source"] == "own" else "Obico detector"
            words = f"{'On' if self.app.watching else 'Off'}. {what}, {every_words(s[s['source'] + '_interval'])}."
        else:
            words = "Off. Set it up first."
        self.watcher_words.say(words)


class AgentPane(Pane):
    def __init__(self, page):
        super().__init__(page, "Agent")
        self.connection = CheckBox("Agent connection", self.set_agent)
        self.state = indented("", ink="ink-dark")
        self.group(self.connection, indented("Agents on this computer, such as Claude Code, can read the print status, "
                                             "alerts and timelapses. They cannot change anything."), self.state, gap=0)
        self.pictures = CheckBox("Camera pictures", self.set_pictures)
        self.pictures_words = indented("")
        self.group(self.pictures, self.pictures_words, gap=0)
        self.group(Words("What an agent reads goes to its AI provider, off this computer. Read-only is only for this "
                         "connection: the agent's permissions decide if it opens the settings file with the access "
                         "code, the camera or the videos.", "small", "soft-dark"))
        self.add_done()

    def set_agent(self, on):
        self.app.set_agent(on)
        self.refresh()

    def set_pictures(self, on):
        self.app.set_agent_pictures(on)
        self.refresh()

    def refresh(self):
        super().refresh()
        a, n = self.app, self.app.agent_sessions
        self.connection.setChecked(a.agent_on)
        self.state.say("Off." if not a.agent_on else "On. No agent is connected." if not n
                       else f"On. {agent_sign_words(n, False)}.")
        self.pictures.setEnabled(a.agent_on)
        self.pictures.setChecked(a.agent_pictures)
        self.pictures_words.say("Agents get pictures and videos only with this on." if a.agent_on
                                else "Turn on the agent connection first.")


class ProgramPane(Pane):
    CHANNEL_HELP = {"stable": "Tested releases only.",
                    "nightly": "A new build each night that the code changed. It is not tested."}
    COMMANDS = {  # Linux: the app shows the command and never changes the apt sources itself
        "add": ("Run this once, so that apt gets nightly builds:", NIGHTLY_ADD, "Add the nightly apt source"),
        "remove": ("Run this once, so that apt stops nightly builds:", NIGHTLY_REMOVE, "Remove the nightly apt source"),
    }

    def __init__(self, page):
        super().__init__(page, "Bambu Cam", beta_tag())
        self.login = CheckBox("Start at login", set_autostart)
        self.group(self.login, indented("Bambu Cam opens when you log in to this computer."), gap=0)
        if self.app.updates:  # a run from source has no version to compare
            self.auto = CheckBox("Check for updates automatically", self.app.set_auto_check)
            self.check_button = Button("Check now", "side", lambda: self.app.check_updates(manual=True))
            self.version = indented("")
            self.update_button = Button("", "side", self.app.open_update)
            self.group(beside(self.auto, self.check_button), self.version, gap=0)
            row = QHBoxLayout()
            row.setContentsMargins(24, 0, 0, 0)
            row.addWidget(self.update_button)
            row.addStretch(1)
            self.body.addLayout(row)
            self.channel = Choice("Updates", CHANNELS, self.app.set_channel)
            self.channel_words = StateWords()
            self.command_words = Words("", "small", "soft-dark")
            self.command = QLineEdit(readOnly=True)
            self.command.setFont(font("figures"))
            self.copy = Button("Copy", "command", self.copy_command)
            self.copy.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            self.command_row = beside(self.command, self.copy)
            self.need = None
            self.group(Words("Updates"), self.channel, self.channel_words, self.command_words, self.command_row)
        self.add_done()

    def copy_command(self):
        QApplication.clipboard().setText(self.command.text())
        self.copy.setText("Copied")

    def needs(self):
        update = [n for n in self.app.needs() if n[0] == "update"] if self.app.checked != "new" else []
        return super().needs() + update

    def first(self):
        return self.check_button if self.page.came_from == "update" else None

    def refresh(self):
        super().refresh()
        self.login.setChecked(autostart_enabled())
        u = self.app.updates
        if not u:
            return
        self.auto.setChecked(self.app.auto_check)
        found = self.app.checked == "new"
        self.version.say({"": f"This is version {u.version}.", "busy": "Checking…",
                          "latest": f"You have the latest version ({u.version}).",
                          "failed": "Could not check for updates. Try again later.",
                          "new": f"Bambu Cam {u.release.version if u.release else ''} is available."}[self.app.checked])
        words = u.words() if found else None
        self.update_button.setVisible(bool(words))
        if words:
            self.update_button.setText(words[0])
            self.update_button.setEnabled(words[1])
        self.refresh_channel()

    def refresh_channel(self):
        app, u = self.app, self.app.updates
        channel = app.channel
        self.channel.select(channel)
        source = not app.installs and nightly_source()
        need = None
        if not app.installs and channel == "nightly" and not source:
            need = "add"
        elif channel == "stable" and source:
            need = "remove"
        if need != self.need:
            self.need = need
            self.copy.setText("Copy")
        if need:
            lead, command, name = self.COMMANDS[need]
            self.command_words.say(lead)
            self.command.setText(command)
            self.command.setCursorPosition(0)
            self.command.setAccessibleName(name)
        else:
            self.command_words.say("")
            state = ""
            if source and channel == "nightly":
                state = "The nightly apt source is in use."
            elif channel == "stable" and nightly(u.version):
                state = f"You keep {u.version} until a newer stable release is out."
            self.channel_words.say(self.CHANNEL_HELP[channel], state)
        self.channel_words.setVisible(not need)
        self.command_row.setVisible(bool(need))


def indented(text, ink="soft-dark"):
    """The line below a check box, in line with its words."""
    words = Words(text, "small", ink)
    words.setContentsMargins(24, 0, 0, 0)
    return words


def beside(check, button):
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(6)
    row.addWidget(check, 1)
    row.addWidget(button)
    return box


class UpdatePane(Pane):
    """The one place for an update: the questions, the download, a failure and the Linux command."""
    back = "Back"

    def __init__(self, page):
        super().__init__(page, "")
        self.kind, self.drawn = None, None
        self.red, self.words = red_words(), Words()
        self.load_words, self.load = Words("", "figures"), Load()
        self.command = QLineEdit(APT_COMMAND, readOnly=True)
        self.command.setFont(font("figures"))
        self.command.setAccessibleName("Command")
        self.copy = Button("Copy", "main", self.copy_command)
        self.copy.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.body.setSpacing(10)
        for part in (self.red, self.words, self.load_words, self.load, self.command, self.copy):
            self.body.addWidget(part)

    def copy_command(self):
        QApplication.clipboard().setText(APT_COMMAND)
        self.copy.setText("Copied")

    def content(self, kind):
        """(title, text, buttons as (label, kind, function)) of this state. The main answer is last."""
        app, back = self.app, self.page.leave
        new = app.updates.release.version
        ends = "Updating now ends its timelapse early." if app.timelapse.clip else "Bambu Cam closes while it updates."
        now = ("Update now", "answer", lambda: app.download(now=True))
        return {
            "update": (f"Update to {new}?", "Bambu Cam closes, installs the update and starts again.",
                       [("Later", "plain", back), ("Update", "main", app.download)]),
            "print": (f"Update to {new}?", f"A print is running. {ends}",
                      [("Back", "plain", back), now, ("After this print", "main", app.wait_for_print)]),
            "waiting": (f"Bambu Cam {new} installs after this print", ends,
                        [("Back", "plain", back), ("Cancel the update", "answer", self.cancel), now]),
            "downloading": (f"Downloading {new}", "You can go on. When the download is done, Bambu Cam closes, "
                            "installs the update and starts again.", [("Done", "plain", back)]),
            "failed": ("Update failed", "Nothing changed. You can try again, or download it yourself from the release page.",
                       [("Release page", "answer", lambda: QDesktopServices.openUrl(QUrl(app.failed_page))),
                        ("Try again", "main", lambda: app.download(now=app.now_chosen))]),
            "apt": (f"Bambu Cam {new} is available", "Run this in a terminal. Then open Bambu Cam again.",
                    [("Back", "plain", back)]),
        }[kind]

    def cancel(self):
        self.app.drop_update()
        self.page.leave()

    def refresh(self):
        super().refresh()
        kind, u = self.app.update_page(), self.app.updates
        title, text, buttons = self.content(kind)
        self.words.say(text)
        self.load.setValue(u.percent)
        self.load_words.say(f"Downloading… {u.percent}%" if kind == "downloading" else "")
        if (kind, title) == self.drawn:
            return
        self.kind, self.drawn = kind, (kind, title)
        self.heading.setText(title)
        self.red.say(f"Bambu Cam {u.release.version} was not installed." if kind == "failed" else "")
        self.load.setVisible(kind == "downloading")
        for part in (self.command, self.copy):
            part.setVisible(kind == "apt")
        while self.actions.count() > 1:
            old = self.actions.takeAt(1).widget()
            old.hide()
            old.deleteLater()
        for label, look, run in buttons:
            self.actions.addWidget(Button(label, look, run))
        self.page.focus_soon()

    def first(self):
        if self.kind == "apt":
            return self.copy
        buttons = [self.actions.itemAt(i).widget() for i in range(1, self.actions.count())]
        return next((b for b in buttons if b.kind == "main"), buttons[0])


class WatcherPane(Pane):
    """The setup of the print watcher: choose a source, then download or test it, and turn it on."""
    DOWNLOADING = "Downloading… {}%. It stops if you leave this page."

    def __init__(self, page):
        super().__init__(page, "Print watcher")
        self.settings = {**self.app.watcher, "hosts": list(self.app.watcher["hosts"])}
        self.worker = None  # the download, or the test of the user's own model
        self.asking = ""  # the internet host that the user must allow
        self.available = bool(detector_downloads())
        self.heading.setTextFormat(Qt.RichText)
        self.heading.setText("Print watcher <span style='font-size:13px; font-weight:400; "
                             f"color:{COLORS['soft-dark']}'>(experimental)</span>")
        size = round(sum(f.size for f in detector_downloads()) / 1e6)

        self.cards = {
            "detector": Card(f"{OBICO.name} detector", (f"Finds {OBICO.finds}.", *(
                ("On this computer.", "Sends no pictures.") if self.available else ("Does not run on", "this system.")))),
            "own": Card("My own model", ("Finds spaghetti and", "detached parts.", "On a server that", "you choose."))}
        row = QHBoxLayout()
        row.setSpacing(8)
        for key, card in self.cards.items():
            card.clicked.connect(lambda _=False, key=key: self.choose(key))
            row.addWidget(card, 1)
        self.size_words = (f"The download is {size} MB. Made by {OBICO.maker}, licence {OBICO.license}."
                           if self.available else "Use the Bambu Cam package for Windows or Debian, or your own model.")
        self.facts = Words("", "small")
        self.remove_button = Button("Remove", "side", self.remove)
        self.detector_view = QWidget()
        facts = QHBoxLayout(self.detector_view)
        facts.setContentsMargins(0, 0, 0, 0)
        facts.addWidget(self.facts, 1)
        facts.addWidget(self.remove_button)

        self.address = QLineEdit(self.settings["address"], placeholderText="http://localhost:11434")
        self.model = QLineEdit(self.settings["model"], placeholderText="qwen3.5:4b")
        self.key = QLineEdit(self.settings["key"], echoMode=QLineEdit.Password, placeholderText="Only if the server needs one")
        self.interval = Dropdown()
        self.interval.setFixedWidth(150)
        for label, seconds in INTERVAL_CHOICES:
            self.interval.addItem(label, seconds)
        self.interval.activated.connect(lambda _: self.settings.update({f"{self.source}_interval": self.interval.currentData()}))
        self.own_view = QWidget()
        own = column(self.own_view, 6)
        for name, field in (("Address", self.address), ("Model", self.model), ("Key", self.key)):
            field.textEdited.connect(lambda _: self.say())
            field.returnPressed.connect(self.on_go)
            own.addLayout(self.line(name, field))
        self.help = Words("The model must see pictures, and the server needs the OpenAI chat API. With Ollama, run "
                          "“ollama pull qwen3.5:4b”, then use the address and model shown here.", "small", "soft-dark")
        self.red, self.message = red_words(), Words("", "small")
        self.message.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.load = Load()
        self.form = QWidget()
        form = column(self.form, 6)
        form.addLayout(row)
        form.addWidget(self.detector_view)
        form.addWidget(self.own_view)
        form.addLayout(self.line("Check every", self.interval))
        for part in (self.help, self.red, self.message, self.load):
            form.addWidget(part)

        self.consent = Words()
        self.sample = Thumb(self.app.widget, lambda: None)
        self.sample.setFixedSize(116, 65)
        self.sample.setEnabled(False)
        self.sample.setCursor(Qt.ArrowCursor)
        self.sample.setToolTip("")
        self.sample.setAccessibleName("The camera picture now")
        self.question = QWidget()
        ask = QHBoxLayout(self.question)
        ask.setContentsMargins(0, 4, 0, 0)
        ask.setSpacing(12)
        words, picture = QVBoxLayout(), QVBoxLayout()
        for part in (self.consent, Words("Without this, the model cannot check your prints.", "small", "soft-dark")):
            words.addWidget(part)
        words.addStretch(1)
        caption = Words("A picture like this one", "small", "soft-dark")
        caption.setFixedWidth(self.sample.width())
        for part in (self.sample, caption):
            picture.addWidget(part)
        picture.addStretch(1)
        ask.addLayout(words, 1)
        ask.addLayout(picture)
        self.body.setContentsMargins(0, 8, 0, 0)
        self.body.addWidget(self.form)
        self.body.addWidget(self.question)

        self.cancel_button = Button("Cancel", "plain", page.leave)
        self.go = Button("", "main", self.on_go)
        self.refuse_button = Button("Do not send", "answer", self.refuse)
        self.allow_button = Button("Send pictures", "answer", self.allow)
        for b in (self.cancel_button, self.go, self.refuse_button, self.allow_button):
            self.actions.addWidget(b)
        self.source = self.settings["source"] or ("detector" if self.available else "own")
        self.cards[self.source].setChecked(True)
        self.sync()

    @staticmethod
    def line(name, field):
        row = QHBoxLayout()
        row.setSpacing(0)
        row.addWidget(field_name(name, field, 82))
        row.addWidget(field)
        if isinstance(field, QComboBox):
            row.addStretch(1)
        return row

    def needs(self):
        return []  # the setup needs the room, and the camera window shows a failure

    def first(self):
        return None

    def choose(self, source):
        self.source = source
        self.say()
        self.sync()

    def sync(self):
        own, busy, installed = self.source == "own", self.worker is not None, installed_detector() is not None
        same = self.app.watching and self.app.watcher["source"] == self.source
        for card in self.cards.values():
            card.set_short(own)
            card.setEnabled(not busy)
        self.detector_view.setVisible(not own)
        self.own_view.setVisible(own)
        self.facts.say("The detector is on this computer." if installed else self.size_words)
        self.remove_button.setVisible(installed and not busy)
        for part in (self.address, self.model, self.key, self.interval):
            part.setEnabled(not busy)
        self.interval.setCurrentIndex(self.interval.findData(self.settings[f"{self.source}_interval"]))
        self.go.setText(("Test and save" if same else "Test and turn on") if own else "Save" if same
                        else "Turn on" if installed else "Download and turn on")
        self.go.updateGeometry()
        self.go.setEnabled(not busy and (own or self.available))
        self.load.setVisible(busy and not own)
        self.help.setVisible(own and not busy and not self.red.said and not self.message.said)
        asking = bool(self.asking)
        self.form.setVisible(not asking)
        self.question.setVisible(asking)
        for b in (self.cancel_button, self.go):
            b.setVisible(not asking)
        for b in (self.refuse_button, self.allow_button):
            b.setVisible(asking)
        self.heading.setVisible(not asking)
        if asking and not hasattr(self, "asked_heading"):
            self.asked_heading = Heading("Send pictures to the internet?")
            self.heading.parentWidget().layout().insertWidget(0, self.asked_heading)
        if hasattr(self, "asked_heading"):
            self.asked_heading.setVisible(asking)

    def say(self, red="", text=""):
        self.red.say(red)
        self.message.say(text)
        self.help.setVisible(self.source == "own" and not red and not text)

    def fail(self, red, text="", field=None):
        self.say(red, text)
        self.sync()
        (field or self.go).setFocus()

    def start(self, worker, words):
        self.worker = worker
        self.say(text=words)
        self.sync()
        self.cancel_button.setFocus()
        worker.start()

    def remove(self):
        self.app.on_detector_removed()
        self.sync()

    def on_go(self):
        if self.worker:
            return
        self.settings["source"] = self.source
        if self.source == "own":
            self.settings.update({k: field.text().strip() for k, field in
                                  (("address", self.address), ("model", self.model), ("key", self.key))})
            self.test()
        elif installed_detector():
            self.accept()
        else:
            worker = DetectorInstaller()
            worker.progress.connect(self.on_progress)
            worker.done.connect(self.on_installed, Qt.QueuedConnection)
            self.load.setValue(0)
            self.start(worker, self.DOWNLOADING.format(0))

    def on_progress(self, percent):
        self.load.setValue(percent)
        self.message.say(self.DOWNLOADING.format(percent))

    def end_worker(self):
        worker, self.worker = self.worker, None
        worker.wait()

    def on_installed(self, error):
        if self.worker is None:  # it was queued when the user cancelled
            return
        self.end_worker()
        if error:
            self.fail("The detector is not installed.", error)
        else:
            self.accept()

    def test(self):
        s = self.settings
        if not s["address"] or not s["model"]:
            self.fail("Enter the address and the name of the model.", field=self.model if s["address"] else self.address)
            return
        try:
            source = OwnModel(*(s[k] for k in ("address", "model", "key", "hosts")))
        except NoAnswer as e:
            key = "key" in str(e)
            self.fail(str(e), "" if key else "It looks like this: http://localhost:11434", self.key if key else self.address)
            return
        worker = Check(source, test_picture())
        worker.done.connect(self.on_tested, Qt.QueuedConnection)
        self.start(worker, "Testing the model. The first answer can take a minute or two.")

    def on_tested(self, result):
        if self.worker is None:
            return
        self.end_worker()
        self.say()
        if isinstance(result, Unconfirmed):
            self.asking = result.host
            self.consent.say(f"Your model is on {result.host}. Bambu Cam will send it a camera picture "
                             f"{every_words(self.settings['own_interval'])} during each print.", strong=result.host)
            self.sync()
            self.refuse_button.setFocus()
        elif isinstance(result, NoAnswer):
            if "https://" in str(result):
                self.fail(str(result), field=self.address)
            else:
                self.fail("The test failed.", re.sub(r"^(the|its|it|no)\b", lambda m: m[0].capitalize(), str(result)))
        else:
            self.accept()

    def allow(self):
        self.settings["hosts"].append(self.asking)
        self.asking = ""
        self.test()

    def refuse(self):
        self.asking = ""
        self.sync()
        self.address.setFocus()

    def accept(self):
        self.app.save_watcher(self.settings)
        self.page.show_page("alerts", came_from="watcher")

    def leave(self):
        if self.asking:
            self.refuse()
            return True
        return False

    def stop(self):
        worker, self.worker = self.worker, None
        if worker:
            worker.done.disconnect()
            worker.requestInterruption()
            if isinstance(worker, Check):
                worker.source.stop()
            retire(worker)


class SettingsPage(Page):
    """The settings: the camera picture and the list of pages on the left, one page on the right."""
    PANES = {"window": ("Window", WindowPane), "timelapse": ("Timelapse", TimelapsePane),
             "alerts": ("Alerts", AlertsPane), "agent": ("Agent", AgentPane), "program": ("Bambu Cam", ProgramPane)}
    VIEWS = {"watcher": ("alerts", WatcherPane), "update": ("program", UpdatePane)}

    def __init__(self, app):
        super().__init__(480, 348, 28)
        self.app = app
        self.pane, self.view, self.came_from = None, "", ""
        rail = QVBoxLayout()
        rail.setContentsMargins(8, 8, 0, 8)
        rail.setSpacing(1)
        self.thumb = Thumb(app.widget, app.close_settings)
        rail.addWidget(self.thumb)
        rail.addSpacing(6)
        self.rows = {}
        for key, (label, _) in self.PANES.items():
            self.rows[key] = row = Button(label, "row", lambda key=key: self.show_page(key))
            row.setCheckable(True)
            rail.addWidget(row)
        rail.addStretch(1)
        rail.addWidget(Button(PRINTER_SETTINGS, "row", app.edit_printer))
        rail.addWidget(Button("Quit Bambu Cam", "row", app.quit))
        self.right = QVBoxLayout()
        self.right.setContentsMargins(4, 11, 14, 10)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(rail)
        lay.addLayout(self.right, 1)

    def show_page(self, page, view="", came_from=""):
        if view and view == self.view:  # it is open already
            self.refresh()
            return
        self.page, self.view, self.came_from = page, view, came_from
        old, make = self.pane, self.VIEWS[view][1] if view else self.PANES[page][1]
        self.pane = make(self)
        self.right.addWidget(self.pane)
        if old:
            old.stop()
            old.hide()
            old.deleteLater()
        for key, row in self.rows.items():
            row.setChecked(key == page)
        self.refresh()
        if view or came_from:
            self.focus_soon()

    def focus_soon(self):
        """Put the focus on the control to use next, when the new controls are in their places."""
        QTimer.singleShot(0, self.focus_first)

    def focus_first(self):
        if shiboken6.isValid(self) and self.pane:
            (self.pane.first() or self).setFocus()

    def refresh(self):
        self.pane.refresh()

    def leave(self):
        """Esc, or the button that goes back: to the page above, or to the camera picture."""
        if self.pane.leave():
            return
        if self.view:
            self.show_page(self.page, came_from=self.view)
        else:
            self.app.close_settings()

    def stop(self):
        self.pane.stop()


# ---------- start ----------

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
    if sys.argv[1:] == ["--mcp"]:
        relay_mcp()
        return
    started_from = script_stamp()
    prefer_xwayland(os.environ)
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("bambu-cam")
    qapp.setApplicationDisplayName("Bambu Cam")
    qapp.setDesktopFileName("bambu-cam")
    qapp.setWindowIcon(QIcon(str(APP_DIR / "bambu-cam.ico")) if WINDOWS else QIcon.fromTheme("bambu-cam"))
    qapp.setQuitOnLastWindowClosed(False)

    # single instance: a second launch asks the first to show itself
    name = local_socket_name("bambu-cam")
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

    load_fonts()
    cfg = load_config()  # None: the app starts with the setup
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
