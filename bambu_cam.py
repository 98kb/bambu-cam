#!/usr/bin/env -S uv run --quiet --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["PySide6-Essentials>=6.7"]
# ///
"""Floating, draggable, always-on-top camera widget for Bambu Lab printers.

Config: ~/.config/bambu-cam/config.toml
    ip = "192.168.1.50"
    access_code = "12345678"
    model = "auto"   # auto | x1 (RTSP :322) | p1 (JPEG :6000, also A1)

Controls: drag = move, wheel = resize, double-click = toggle size,
hover = glass toolbar (keep on top, size, close),
right-click or tray icon = full menu, Esc = hide to tray.
Only one instance runs; launching again shows the widget.
"""

import socket
import ssl
import struct
import subprocess
import sys
import time
import tomllib
from pathlib import Path

from PySide6.QtCore import (QEasingCurve, QPointF, QRectF, QSettings, QSize, Qt, QThread,
                            QTimer, QVariantAnimation, Signal)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtGui import (QAction, QActionGroup, QColor, QFont, QFontMetricsF, QIcon, QImage,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

CONFIG = Path.home() / ".config/bambu-cam/config.toml"
AUTOSTART = Path.home() / ".config/autostart/bambu-cam.desktop"
SIZES = (("Small", 320), ("Medium", 480), ("Large", 960))
ASPECT = 16 / 9
MIN_W, MAX_W = 240, 1920


# ---------- stream sources: each yields JPEG bytes ----------

def port_open(ip, port, timeout=2.0):
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except OSError:
        return False


def p1_frames(ip, code, stop, on_close):
    """P1/A1 proprietary stream: TLS on :6000, 80-byte auth, 16-byte header + JPEG."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    auth = struct.pack("<IIII", 0x40, 0x3000, 0, 0)
    auth += b"bblp".ljust(32, b"\0") + code.encode().ljust(32, b"\0")

    with socket.create_connection((ip, 6000), timeout=10) as raw:
        on_close(lambda: raw.shutdown(socket.SHUT_RDWR))
        with ctx.wrap_socket(raw, server_hostname=ip) as s:
            s.sendall(auth)

            def read(n):
                buf = bytearray()
                while len(buf) < n:
                    chunk = s.recv(n - len(buf))
                    if not chunk:
                        raise ConnectionError("stream closed")
                    buf += chunk
                return bytes(buf)

            while not stop():
                size = struct.unpack_from("<I", read(16))[0]
                if not 0 < size < 16_000_000:
                    raise ConnectionError(f"bad frame size {size}")
                jpg = read(size)
                if jpg[:2] == b"\xff\xd8":
                    yield jpg


def x1_frames(ip, code, stop, on_close):
    """X1 RTSPS on :322, transcoded to MJPEG by ffmpeg."""
    url = f"rtsps://bblp:{code}@{ip}:322/streaming/live/1"
    cmd = ["ffmpeg", "-loglevel", "error", "-rtsp_transport", "tcp",
           "-fflags", "nobuffer", "-flags", "low_delay", "-i", url,
           "-an", "-c:v", "mjpeg", "-q:v", "4", "-f", "image2pipe", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    on_close(proc.kill)
    buf = bytearray()
    try:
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
        proc.kill()
        proc.wait()


class Stream(QThread):
    frame = Signal(QImage)
    status = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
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
        backoff = 1
        while not self._stop:
            try:
                if model == "auto":
                    self.status.emit("Detecting printer…")
                    model = "x1" if port_open(ip, 322) else "p1"
                source = x1_frames if model == "x1" else p1_frames
                self.status.emit("Connecting…")
                for jpg in source(ip, code, lambda: self._stop, self._set_closer):
                    img = QImage.fromData(jpg, "JPG")
                    if not img.isNull():
                        self.frame.emit(img)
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


# ---------- widget ----------

RADIUS = 16
BTN, PAD = 28, 4
ICON_PEN = QColor(255, 255, 255, 235)


def rounded(rect, r):
    path = QPainterPath()
    path.addRoundedRect(QRectF(rect), r, r)
    return path


class CamWidget(QWidget):
    state_changed = Signal(str)  # live | offline | paused
    menu_requested = Signal(QMenu)
    hide_requested = Signal()

    def __init__(self, cfg):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setWindowTitle("Bambu Cam")
        self.setMinimumSize(MIN_W, int(MIN_W / ASPECT))
        self.image = self.cover = self.blur = None
        self.aspect = ASPECT
        self.text = "Starting…"
        self.hovered = None
        self.pressed = None
        self.ui = 0.0  # toolbar opacity
        self.fade = QVariantAnimation(self, duration=180, easingCurve=QEasingCurve.OutCubic)
        self.fade.valueChanged.connect(self._set_ui)

        self.settings = QSettings("bambu-cam", "widget")
        if not self.restoreGeometry(self.settings.value("geometry", b"")):
            self.resize(480, 338)
            scr = QApplication.primaryScreen().availableGeometry()
            self.move(scr.right() - 500, scr.bottom() - 358)

        self.cfg = cfg
        self.stream = None
        self.retired = set()  # stopped streams still finishing a blocking read

    # --- stream lifecycle ---

    def start_stream(self):
        self.stop_stream()
        self.stream = Stream(self.cfg)
        self.stream.frame.connect(self.on_frame)
        self.stream.status.connect(self.on_status)
        self.stream.start()

    def stop_stream(self):
        old, self.stream = self.stream, None
        if old is None:
            return
        old.frame.disconnect(self.on_frame)
        old.status.disconnect(self.on_status)
        old.stop()
        self.retired.add(old)
        old.finished.connect(lambda: self.retired.discard(old))

    def reconnect(self):
        if self.isVisible():
            self.start_stream()

    def showEvent(self, e):
        self.start_stream()
        super().showEvent(e)

    def hideEvent(self, e):
        self.stop_stream()
        self.text = "Paused"
        self.state_changed.emit("paused")
        super().hideEvent(e)

    # --- state ---

    def on_frame(self, img):
        if self.text:
            self.state_changed.emit("live")
        self.image, self.text = img, ""
        aspect = img.width() / img.height()
        if abs(aspect - self.aspect) > 0.01:
            self.aspect = aspect
            self.set_width(self.width())
        self._rebuild()
        self.update()

    def on_status(self, text):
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
        size = self.size() * dpr
        img = self.image.scaled(size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x, y = (img.width() - size.width()) // 2, (img.height() - size.height()) // 2
        self.cover = img.copy(x, y, size.width(), size.height())
        self.cover.setDevicePixelRatio(dpr)
        small = self.cover.scaled(max(1, size.width() // 16), max(1, size.height() // 16),
                                  Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur = small.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        self.blur.setDevicePixelRatio(dpr)

    def resizeEvent(self, e):
        self._rebuild()
        super().resizeEvent(e)

    # --- layout ---

    def _buttons(self):
        """Toolbar buttons, right to left: close, size, pin."""
        top = 10
        x = self.width() - 10 - PAD - BTN
        out = {}
        for name in ("close", "size", "pin"):
            out[name] = QRectF(x, top + PAD, BTN, BTN)
            x -= BTN
        return out

    def _toolbar_rect(self):
        b = self._buttons()
        return QRectF(b["pin"].left() - PAD, b["pin"].top() - PAD,
                      3 * BTN + 2 * PAD, BTN + 2 * PAD)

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
        p.fillPath(path, QColor(20, 20, 24, 110))
        p.fillPath(path, QColor(255, 255, 255, 22))
        p.setClipping(False)
        grad = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        grad.setColorAt(0, QColor(255, 255, 255, 90))
        grad.setColorAt(1, QColor(255, 255, 255, 25))
        p.setPen(QPen(grad, 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(rounded(rect.adjusted(0.5, 0.5, -0.5, -0.5), r))
        p.restore()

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
            grow = self.width() < 700
            for sx, sy in ((1, -1), (-1, 1)):
                tip = QPointF(c.x() + sx * d, c.y() + sy * d)
                if not grow:
                    tip = QPointF(c.x() + sx * 1.2, c.y() + sy * 1.2)
                kx, ky = (-sx * k, -sy * k) if grow else (sx * k, sy * k)
                p.drawPolyline([QPointF(tip.x() + kx, tip.y()), tip, QPointF(tip.x(), tip.y() + ky)])
        elif name == "pin":
            # bar with an upward arrow: "keep on top"
            p.drawLine(QPointF(c.x() - 5, c.y() - 5), QPointF(c.x() + 5, c.y() - 5))
            p.drawLine(QPointF(c.x(), c.y() - 1.5), QPointF(c.x(), c.y() + 5.5))
            p.drawPolyline([QPointF(c.x() - 3.2, c.y() + 1.6), QPointF(c.x(), c.y() - 1.6),
                            QPointF(c.x() + 3.2, c.y() + 1.6)])
        p.restore()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        frame = rounded(self.rect(), RADIUS)

        p.setClipPath(frame)
        if self.cover is not None:
            p.drawImage(QPointF(0, 0), self.cover)
        else:
            g = QLinearGradient(0, 0, 0, self.height())
            g.setColorAt(0, QColor(38, 40, 46))
            g.setColorAt(1, QColor(18, 19, 22))
            p.fillRect(self.rect(), g)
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
        max_w = self.width() - 20 - 30
        label = fm.elidedText(label, Qt.ElideRight, max_w)
        chip = QRectF(10, self.height() - 10 - 24, 24 + fm.horizontalAdvance(label) + 10, 24)
        self._glass(p, chip, 12, 0.55 + 0.45 * self.ui if live else 1.0)
        dot = QColor(52, 211, 120) if live else QColor(245, 180, 60)
        p.setPen(Qt.NoPen)
        p.setBrush(dot)
        p.drawEllipse(QPointF(chip.left() + 13, chip.center().y()), 3.5, 3.5)
        p.setPen(ICON_PEN)
        p.drawText(chip.adjusted(23, 0, -8, 0), Qt.AlignVCenter | Qt.AlignLeft, label)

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
        p.drawPath(rounded(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), RADIUS))

    # --- input ---

    def _hit(self, pos):
        if self.ui < 0.5:
            return None
        for name, r in self._buttons().items():
            if r.contains(QPointF(pos)):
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
            elif name == "pin":
                self.set_on_top(not self._on_top())
        self.update()

    def mouseDoubleClickEvent(self, e):
        if not self._hit(e.position()):
            self.toggle_size()

    def toggle_size(self):
        self.set_width(960 if self.width() < 700 else 480)

    def set_width(self, w):
        w = max(MIN_W, min(MAX_W, int(w)))
        self.resize(QSize(w, int(w / self.aspect)))

    def wheelEvent(self, e):
        self.set_width(self.width() * (1.1 if e.angleDelta().y() > 0 else 1 / 1.1))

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
        self.move(scr.right() - self.width() - 20, scr.bottom() - self.height() - 20)

    def save_state(self):
        self.settings.setValue("geometry", self.saveGeometry())
        self.settings.setValue("on_top", self._on_top())

    def shutdown(self):
        self.save_state()
        self.hide()
        self.stop_stream()
        for t in [*self.retired]:
            t.wait(11000)  # at most one pending connect timeout


# ---------- tray + app ----------

def tray_icon(state):
    """Camera glyph with a status dot, drawn at 2x for crisp panels."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(240, 240, 240), 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(QRectF(6, 18, 38, 30), 7, 7)
    p.drawPolygon([QPointF(44, 28), QPointF(58, 20), QPointF(58, 46), QPointF(44, 38)])
    dot = {"live": QColor(52, 211, 120), "offline": QColor(245, 180, 60)}.get(state)
    if dot:
        p.setPen(QPen(QColor(30, 30, 30), 3))
        p.setBrush(dot)
        p.drawEllipse(QPointF(50, 50), 10, 10)
    p.end()
    return QIcon(pm)


def autostart_enabled():
    return AUTOSTART.exists()


def set_autostart(on):
    if not on:
        AUTOSTART.unlink(missing_ok=True)
        return
    AUTOSTART.parent.mkdir(parents=True, exist_ok=True)
    system = Path("/usr/bin/bambu-cam")
    exe = str(system) if system.exists() else (
        f"{Path.home() / '.local/bin/uv'} run --quiet --script {Path(__file__).resolve()}")
    AUTOSTART.write_text(
        "[Desktop Entry]\nType=Application\nName=Bambu Cam\n"
        "Comment=Floating camera view for Bambu Lab printer\n"
        f"Exec={exe}\nIcon=bambu-cam\n"
        "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n")


class App:
    def __init__(self, qapp, cfg):
        self.qapp = qapp
        self.state = "offline"
        self.widget = CamWidget(cfg)
        self.widget.set_on_top(self.widget.settings.value("on_top", True, type=bool))
        self.widget.menu_requested.connect(self.fill_menu)
        self.widget.hide_requested.connect(self.hide)
        self.widget.state_changed.connect(self.on_state)

        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(tray_icon(self.state))
            self.tray_menu = QMenu()
            self.tray_menu.aboutToShow.connect(self._rebuild_menu)
            self.tray.setContextMenu(self.tray_menu)
            self.tray.activated.connect(self.on_tray_click)
            self._rebuild_menu()
            self.tray.show()
        self.on_state(self.state)
        qapp.aboutToQuit.connect(self.widget.shutdown)

    def on_state(self, state):
        self.state = state
        if self.tray:
            self.tray.setIcon(tray_icon(state))
            self.tray.setToolTip(f"Bambu Cam · {state.capitalize()}")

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
        self.widget.show()
        self.widget.raise_()
        self.widget.activateWindow()
        self.refresh_menu()

    def hide(self):
        if self.tray is None:  # no tray: hiding would strand the app
            self.qapp.quit()
            return
        self.widget.save_state()
        self.widget.hide()
        self.refresh_menu()

    def toggle(self):
        self.hide() if self.widget.isVisible() else self.show()

    def fill_menu(self, m):
        w = self.widget
        m.addAction("Hide widget" if w.isVisible() else "Show widget", self.toggle)
        top = m.addAction("Keep on top")
        top.setCheckable(True)
        top.setChecked(w._on_top())
        top.toggled.connect(lambda on: (w.set_on_top(on), self.refresh_menu()))
        size = m.addMenu("Size")
        group = QActionGroup(size)
        for label, px in SIZES:
            a = size.addAction(label)
            a.setCheckable(True)
            a.setChecked(abs(w.width() - px) < 20)
            group.addAction(a)
            a.triggered.connect(lambda _=False, px=px: w.set_width(px))
        m.addAction("Reset position", w.reset_position)
        m.addAction("Reconnect", w.reconnect).setEnabled(w.isVisible())
        m.addSeparator()
        auto = m.addAction("Start at login")
        auto.setCheckable(True)
        auto.setChecked(autostart_enabled())
        auto.toggled.connect(set_autostart)
        m.addSeparator()
        m.addAction("Quit Bambu Cam", self.qapp.quit)


def main():
    if not CONFIG.exists():
        sys.exit(f"Missing {CONFIG}. Create it with:\n"
                 'ip = "PRINTER_IP"\naccess_code = "ACCESS_CODE"\nmodel = "auto"')
    cfg = tomllib.loads(CONFIG.read_text())
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("bambu-cam")
    qapp.setApplicationDisplayName("Bambu Cam")
    qapp.setDesktopFileName("bambu-cam")
    qapp.setWindowIcon(QIcon.fromTheme("bambu-cam"))
    qapp.setQuitOnLastWindowClosed(False)

    # single instance: a second launch asks the first to show itself
    name = "bambu-cam"
    probe = QLocalSocket()
    probe.connectToServer(name)
    if probe.waitForConnected(300):
        probe.write(b"show")
        probe.waitForBytesWritten(300)
        return
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)

    app = App(qapp, cfg)
    server.newConnection.connect(lambda: (server.nextPendingConnection(), app.show()))
    app.show()
    sys.exit(qapp.exec())


if __name__ == "__main__":
    main()
