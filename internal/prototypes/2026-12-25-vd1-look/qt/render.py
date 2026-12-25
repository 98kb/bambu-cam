# /// script
# requires-python = ">=3.11"
# dependencies = ["PySide6-Essentials==6.12.1"]
# ///
"""The signed-off look, drawn by real Qt, to compare with the web prototype (R16).

    uv run render.py OUT_DIR       needs a display, for example Xvfb

It uses only Qt Widgets and QPainter, as the app does. It is not app code. DESIGN.md has the values.
"""
import math
import re
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath, QPen,
                           QPixmap, QIcon)
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QGraphicsBlurEffect, QGraphicsPixmapItem,
                               QGraphicsScene, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget)

HERE = Path(__file__).resolve().parent
PICTURES = HERE.parents[1] / "2026-12-25-design-system-overhaul" / "pictures"

NOW, ON_NOW, ALERT = QColor("#ff7a1f"), "#1f0e03", QColor("#b3170e")
GLASS, TRACK, OUTLINE = QColor(12, 15, 16, 179), QColor(12, 15, 16, 204), QColor("#0c0f10")
WHITE, WHITE_SOFT = QColor("white"), QColor(255, 255, 255, 217)
DESKTOP = {"light": "#b9c4c9", "dark": "#20282c"}
SHEETS = {
    "light": dict(sheet="#f4f6f6", ink="#14181a", soft="#545f64", well="#ffffff", edge="#7c878c"),
    "dark": dict(sheet="#14181a", ink="#eef1f2", soft="#a7b1b5", well="#0a0c0d", edge="#6f7a7f"),
}
ICONS = {  # (outline, True when it is the body that fills), on a 24-unit grid
    "light": [("M12 3a6 6 0 0 0-3.7 10.7c.7.6 1 1.3 1 2.1h5.4c0-.8.3-1.5 1-2.1A6 6 0 0 0 12 3Z", True), ("M9.6 19h4.8M10.6 21.5h2.8", False)],
    "pin": [("M9 3.5h6l-.8 6.2 3.3 3v1.8h-11v-1.8l3.3-3Z", True), ("M12 14.5v6", False)],
    "size": [("M14 4.5h5.5V10M19.5 4.5 13.5 10.5M10 19.5H4.5V14M4.5 19.5l6-6", False)],
    "close": [("m6.5 6.5 11 11M17.5 6.5l-11 11", False)],
    "nozzle": [("M8 3h8v6l3 2.5-7 5.5-7-5.5L8 9Z", False), ("M12 19.5v2", False)],
    "bed": [("M3 19h18M7 15c-2-2 2-4 0-6.5M12 15c-2-2 2-4 0-6.5M17 15c-2-2 2-4 0-6.5", False)],
    "eye": [("M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z", False), ("M9.2 12a2.8 2.8 0 1 1 5.6 0a2.8 2.8 0 1 1-5.6 0", False)],
    "down": [("m6 9.5 6 6 6-6", False)],
}
HEAD_EDGE = "M6 2h10a2 2 0 0 1 2 2v9h-3v2l-3 5h-2l-3-5v-2H4V4a2 2 0 0 1 2-2Z"
HEAD = "M6 2h10a2 2 0 0 1 2 2v8H4V4a2 2 0 0 1 2-2ZM7 13.5h8V15l-3 5h-2l-3-5Z"


def outline(d):
    """An SVG path as a QPainterPath. It knows the commands that the icons use."""
    path, x, y, sx, sy, cx, cy, last = QPainterPath(), 0, 0, 0, 0, 0, 0, ""
    size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "A": 7, "Z": 0}
    for cmd, body in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        up, n, rel = cmd.upper(), [float(v) for v in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", body)], cmd.islower()
        for i in range(0, max(len(n), 1), size[up] or 1):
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
                a = (ox + v[0], oy + v[1]) if up == "C" else (2 * x - cx, 2 * y - cy) if last in "CS" else (x, y)
                b = v[-4:]
                cx, cy = ox + b[0], oy + b[1]
                x, y = ox + b[2], oy + b[3]
                path.cubicTo(*a, cx, cy, x, y)
            elif up == "A":  # a circle, not turned
                r, large, sweep, ex, ey = v[0], v[3], v[4], ox + v[5], oy + v[6]
                dx, dy = ex - x, ey - y
                q = math.hypot(dx, dy)
                r = max(r, q / 2)
                h = math.sqrt(max(0, r * r - q * q / 4)) * (1 if large != sweep else -1)
                mx, my = (x + ex) / 2 - h * dy / q, (y + ey) / 2 + h * dx / q
                a0 = math.degrees(math.atan2(my - y, x - mx))
                a1 = math.degrees(math.atan2(my - ey, ex - mx))
                span = -((a0 - a1) % 360) if sweep else (a1 - a0) % 360
                path.arcTo(QRectF(mx - r, my - r, 2 * r, 2 * r), a0, span)
                x, y = ex, ey
            last = up
    return path


def draw_icon(p, name, x, y, size, color, on=False):
    p.save()
    p.translate(x, y)
    p.scale(size / 24, size / 24)
    pen = QPen(color, 1.5, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin)
    for d, body in ICONS[name]:
        p.setPen(pen)
        p.setBrush(color if on and body else Qt.NoBrush)
        p.drawPath(outline(d))
    p.restore()


def font(px, bold=False, mono=False):
    f = QFont("B612 Mono" if mono else "B612")
    f.setPixelSize(px)
    f.setBold(bold)
    f.setHintingPreference(QFont.PreferNoHinting)
    if mono:
        f.setLetterSpacing(QFont.AbsoluteSpacing, -0.03 * px)
    return f


def blurred(img, sigma):
    """The blur that the app uses. It works in device pixels, and its radius is twice the sigma of CSS."""
    img = QImage(img)
    ratio = img.devicePixelRatio()
    img.setDevicePixelRatio(1)
    scene, item = QGraphicsScene(), QGraphicsPixmapItem(QPixmap.fromImage(img))
    item.setGraphicsEffect(QGraphicsBlurEffect(blurRadius=2 * sigma * ratio, blurHints=QGraphicsBlurEffect.QualityHint))
    scene.addItem(item)
    out = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
    out.fill(Qt.transparent)
    p = QPainter(out)
    scene.render(p, QRectF(out.rect()), QRectF(img.rect()))
    p.end()
    out.setDevicePixelRatio(ratio)
    return out


def rounded(rect, r):
    path = QPainterPath()
    path.addRoundedRect(QRectF(rect), r, r)
    return path


class Camera(QWidget):
    M = 40  # room for the shadow in the picture

    def __init__(self, picture, facts, hover, alert, theme, width=480):
        super().__init__()
        self.w, self.h = width, width * 9 / 16
        self.facts, self.hover, self.alert, self.theme = facts, hover, alert, theme
        self.setFixedSize(int(self.w + 2 * self.M), int(self.h + 2 * self.M))
        r = self.devicePixelRatioF()
        src = QImage(str(PICTURES / picture))
        big = src.scaled(round(self.w * r), round(self.h * r), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        self.cover = big.copy(QRect((big.width() - round(self.w * r)) // 2, (big.height() - round(self.h * r)) // 2, round(self.w * r), round(self.h * r)))
        self.cover.setDevicePixelRatio(r)
        self.soft = blurred(self.cover, 12)
        box = QImage(self.size() * r, QImage.Format_ARGB32_Premultiplied)
        self.shadows = []
        for y, blur, spread, alpha in ((1, 3, 0, 0x55), (12, 28, -4, 0x77)):
            box.setDevicePixelRatio(r)
            box.fill(Qt.transparent)
            p = QPainter(box)
            p.setRenderHint(QPainter.Antialiasing)
            p.fillPath(rounded(QRectF(self.M - spread, self.M + y - spread, self.w + 2 * spread, self.h + 2 * spread), 6), QColor(0, 0, 0, alpha))
            p.end()
            self.shadows.append(blurred(box, blur / 2))

    def glass(self, p, x, y, w, h, r=3):
        path = rounded(QRectF(x, y, w, h), r)
        p.save()
        p.setClipPath(path, Qt.IntersectClip)
        p.drawImage(QPointF(0, 0), self.soft)
        p.fillRect(QRectF(x, y, w, h), GLASS)
        p.restore()

    def text(self, p, x, y, h, s, f, color=WHITE):
        p.setFont(f)
        p.setPen(color)
        w = QFontMetricsF(f).horizontalAdvance(s)
        p.drawText(QRectF(x, y, w + 4, h), Qt.AlignVCenter | Qt.AlignLeft, s)
        return x + w

    def advance(self, *parts):
        return sum(QFontMetricsF(f).horizontalAdvance(s) for s, f in parts)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing)
        p.fillRect(self.rect(), QColor(DESKTOP[self.theme]))
        for s in self.shadows:
            p.drawImage(QPointF(0, 0), s)
        p.translate(self.M, self.M)
        p.setClipPath(rounded(QRectF(0, 0, self.w, self.h), 6))
        p.drawImage(QPointF(0, 0), self.cover)
        bold, plain, fig, figb = font(12, True), font(12), font(12, mono=True), font(12, True, True)
        w, h, facts = self.w, self.h, self.facts

        if not self.hover:
            self.glass(p, 8, 8, 9 + 7 + 8 + self.advance((facts["glance"], fig)) + 9, 24)
            p.fillRect(QRectF(17, 16.5, 7, 7), NOW)
            self.text(p, 32, 8, 24, facts["glance"], fig)
        else:
            self.glass(p, 8, 8, 9 + 7 + 8 + self.advance((facts["state"], bold)) + 8 + self.advance((facts["job"], plain)) + 9, 24)
            p.fillRect(QRectF(17, 16.5, 7, 7), NOW)
            x = self.text(p, 32, 8, 24, facts["state"], bold)
            self.text(p, x + 8, 8, 24, facts["job"], plain, WHITE_SOFT)
            self.glass(p, w - 120, 8, 112, 24)
            for i, name in enumerate(("light", "pin", "size", "close")):
                draw_icon(p, name, w - 120 + 28 * i + 6, 12, 16, WHITE_SOFT, name in ("light", "pin"))
            y = h - 19 - 24
            self.glass(p, 8, y, 18 + 11 + self.advance((facts["percent"], figb), (facts["left"], fig)), 24)
            x = self.text(p, 17, y, 24, facts["percent"], figb)
            self.text(p, x + 11, y, 24, facts["left"], fig)
            total = 18 + 13 + 4 + 4 + 7 + 13 + 4 + self.advance((facts["nozzle"], fig), (facts["bed"], fig))
            x = w - 8 - total
            self.glass(p, x, y, total, 24)
            draw_icon(p, "nozzle", x + 9, y + 5.5, 13, WHITE)
            x = self.text(p, x + 26, y, 24, facts["nozzle"], fig) + 11
            draw_icon(p, "bed", x, y + 5.5, 13, WHITE)
            self.text(p, x + 17, y, 24, facts["bed"], fig)

        if self.alert:
            y = h - (49 if self.hover else 32) - 30
            bw = 20 + self.advance(("Not a failure", bold))
            bx = 8 + 11 + self.advance((self.alert, bold)) + 14
            p.fillPath(rounded(QRectF(8, y, bx + bw + 3 - 8, 30), 3), ALERT)
            self.text(p, 19, y, 30, self.alert, bold)
            p.fillPath(rounded(QRectF(bx, y + 3, bw, 24), 2), WHITE)
            self.text(p, bx + 10, y + 3, 24, "Not a failure", bold, QColor("#8a0d06"))

        bar, at = 11 if self.hover else 5, w * facts["done"] / 100
        p.fillRect(QRectF(0, h - bar, w, bar), TRACK)
        p.fillRect(QRectF(0, h - bar, at, bar), WHITE)
        p.fillRect(QRectF(at - 12, h - bar, 2, bar), OUTLINE)
        p.fillRect(QRectF(at - 10, h - bar, 10, bar), NOW)
        if not self.hover:
            p.translate(max(-1, min(at - 16, w - 21)), h - 25)
            p.setPen(QPen(OUTLINE, 3, Qt.SolidLine, Qt.FlatCap, Qt.RoundJoin))
            p.setBrush(OUTLINE)
            p.drawPath(outline(HEAD_EDGE))
            p.setPen(Qt.NoPen)
            p.setBrush(NOW)
            p.drawPath(outline(HEAD))
            p.setBrush(OUTLINE)
            p.drawEllipse(QPointF(11, 7), 3.5, 3.5)
            p.setBrush(NOW)
            p.drawEllipse(QPointF(11, 7), 1.2, 1.2)


class Preview(QWidget):
    """The picture side of the dialog: a hint, an error, or the first picture."""

    def __init__(self, step):
        super().__init__()
        self.step = step
        self.cam = Camera("entry-level.jpg", {}, False, "", "dark") if step == "done" else None

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect())
        p.setClipPath(rounded(r, 3))
        p.fillRect(r, QColor("#0a0c0d"))
        if self.step == "done":
            ratio = self.devicePixelRatioF()
            img = QImage(str(PICTURES / "entry-level.jpg")).scaled(self.size() * ratio, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            img = img.copy((img.width() - round(r.width() * ratio)) // 2, 0, round(r.width() * ratio), round(r.height() * ratio))
            img.setDevicePixelRatio(ratio)
            p.drawImage(QPointF(0, 0), img)
            self.cam.soft = blurred(img, 12)
            f = font(12)
            self.cam.glass(p, 8, r.height() - 32, 9 + 7 + 8 + QFontMetricsF(f).horizontalAdvance("Connected") + 9, 24)
            p.fillRect(QRectF(17, r.height() - 23.5, 7, 7), NOW)
            self.cam.text(p, 32, r.height() - 32, 24, "Connected", f)
            return
        wrong = self.step == "wrong"
        lines = ["The printer rejected this", "access code."] if wrong else ["Pick your printer and enter its", "access code."]
        if wrong:
            p.fillPath(rounded(QRectF(14, r.height() / 2 - 26.5, r.width() - 28, 53), 3), ALERT)
        p.setFont(font(13, wrong))
        p.setPen(WHITE if wrong else QColor("#a7b1b5"))
        for i, line in enumerate(lines):
            p.drawText(QRectF(0, r.height() / 2 - 19.5 + 19.5 * i, r.width(), 19.5), Qt.AlignCenter, line)


def icon(name, color, size=16):
    r = 4
    pm = QPixmap(size * r, size * r)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    draw_icon(p, name, 0, 0, size * r, QColor(color))
    p.end()
    return pm


class Setup(QDialog):
    """Real Qt form widgets with a style sheet, as in the app."""

    def __init__(self, theme, step, tmp):
        super().__init__()
        c = SHEETS[theme]
        arrow = tmp / f"down-{theme}.png"
        icon("down", c["soft"]).save(str(arrow))
        self.setStyleSheet(f"""
            QDialog {{ background: {c['sheet']}; }}
            QLabel {{ color: {c['ink']}; }}  QLabel#soft {{ color: {c['soft']}; }}
            QLineEdit, QComboBox {{ background: {c['well']}; color: {c['ink']}; border: 1px solid {c['edge']}; border-radius: 3px;
                                    padding: 0 7px; min-height: 32px; max-height: 32px; placeholder-text-color: {c['soft']}; selection-background-color: #ff7a1f; selection-color: {ON_NOW}; }}
            QLineEdit:focus, QComboBox:focus {{ border: 2px solid {'#14181a' if theme == 'light' else '#ff7a1f'}; padding: 0 6px; min-height: 30px; max-height: 30px; }}
            QComboBox::drop-down {{ border: none; width: 34px; }}  QComboBox::down-arrow {{ image: url({arrow.as_posix()}); width: 16px; height: 16px; }}
            QPushButton {{ background: transparent; color: {c['ink']}; border: none; border-radius: 3px; padding: 0 14px; min-height: 34px; max-height: 34px; }}
            QPushButton#main {{ background: #ff7a1f; color: {ON_NOW}; padding: 0 20px; }}  QPushButton#main:hover {{ background: #ff9147; }}
        """)
        self.setFixedWidth(580)

        def label(text, f, height, name=""):
            out = QLabel(text, objectName=name)
            out.setFont(f)
            out.setFixedHeight(height)
            return out

        title = label("Connect your printer", font(18, True), 23)
        sub = label("Your printer and this computer must be on the same network.", font(13), 19, "soft")
        printer = QComboBox(editable=True)
        printer.addItem("Workshop P1S · 192.168.1.50")
        printer.setFont(font(13))
        printer.lineEdit().setFont(font(13))
        printer.lineEdit().setStyleSheet("border: none; padding: 0; background: transparent;")
        code = QLineEdit(echoMode=QLineEdit.Password, placeholderText="8 characters")
        code.setFont(font(13))
        code.addAction(QIcon(icon("eye", c["soft"])), QLineEdit.TrailingPosition)
        if step != "ready":
            code.setText("12345678")
        hint = QVBoxLayout()
        hint.setSpacing(0)
        for line in ("On the printer screen: Settings → Network", "(WLAN) → Access Code."):
            hint.addWidget(label(line, font(12), 18, "soft"))

        form = QVBoxLayout()
        form.setSpacing(0)
        form.addWidget(label("Printer", font(13), 20))
        form.addSpacing(4)
        form.addWidget(printer)
        form.addSpacing(13)
        form.addWidget(label("Access code", font(13), 20))
        form.addSpacing(4)
        form.addWidget(code)
        form.addSpacing(7)
        form.addLayout(hint)
        preview = Preview(step)
        preview.setFixedWidth(236)
        split = QHBoxLayout()
        split.setSpacing(22)
        split.addLayout(form, 1)
        split.addWidget(preview)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        actions.setContentsMargins(0, 0, 0, 0)
        for text, name in (("Search again", ""), (None, ""), ("Cancel", ""), ("Save anyway" if step == "wrong" else "Connect", "main")):
            if text is None:
                actions.addStretch(1)
                continue
            b = QPushButton(text, objectName=name, autoDefault=False)
            b.setFont(font(13, name == "main"))
            if text == "Search again":
                b.setStyleSheet("padding: 0 14px 0 0;")
            actions.addWidget(b)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(0)
        lay.addWidget(title)
        lay.addSpacing(3)
        lay.addWidget(sub)
        lay.addSpacing(18)
        lay.addLayout(split)
        lay.addSpacing(18)
        lay.addLayout(actions)
        self.setFocus()


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    for f in sorted((HERE / "fonts").glob("*.ttf")):
        assert QFontDatabase.addApplicationFont(str(f)) >= 0, f
    base = dict(state="Printing", percent="58%", left="42 min left", glance="42 min left", nozzle="220°", bed="55°", done=58)
    scenes = {
        "rest": Camera("pale-print.jpg", base, False, "", "light"),
        "hover": Camera("bright-chamber.jpg", {**base, "job": "Twisted planter"}, True, "", "light"),
        "failure": Camera("failed-print.jpg", {**base, "job": "Phone stand"}, True, "Possible spaghetti", "dark"),
        "dialog-light": Setup("light", "ready", out), "dialog-wrong": Setup("dark", "wrong", out), "dialog-done": Setup("dark", "done", out),
    }
    for name, widget in scenes.items():
        widget.show()
        widget.adjustSize() if name.startswith("dialog") else None
        app.processEvents()
        widget.grab().save(str(out / f"qt-{name}.png"))
        print(name, widget.width(), widget.height(), widget.devicePixelRatioF())


main()
