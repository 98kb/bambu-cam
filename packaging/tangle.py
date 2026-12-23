"""Draw a print that turned to spaghetti, for tests and stills: no picture of a real print is needed."""
import math
import random

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen


def tangle():
    """The JPEG. The detector of the app finds spaghetti in it."""
    rng = random.Random(7)
    image = QImage(1280, 720, QImage.Format_RGB32)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    wall = QLinearGradient(0, 0, 0, 430)
    wall.setColorAt(0, QColor(58, 60, 66))
    wall.setColorAt(1, QColor(92, 94, 100))
    p.fillRect(0, 0, 1280, 430, wall)
    bed = QLinearGradient(0, 430, 0, 720)
    bed.setColorAt(0, QColor(44, 46, 50))
    bed.setColorAt(1, QColor(26, 27, 30))
    p.fillRect(0, 430, 1280, 290, bed)
    p.fillRect(560, 470, 170, 60, QColor(196, 98, 34))  # what is left of the print
    for _ in range(70):
        x, y, angle = rng.gauss(645, 90), rng.gauss(440, 45), rng.uniform(0, 2 * math.pi)
        path = QPainterPath(QPointF(x, y))
        for _ in range(26):
            points = []
            for _ in range(3):
                angle += rng.gauss(0.35, 0.55)
                x += 13 * math.cos(angle) + (645 - x) * 0.02
                y += 9 * math.sin(angle) + (450 - y) * 0.03
                points.append(QPointF(x, y))
            path.cubicTo(*points)
        for colour, width in ((QColor(90, 40, 10), 5), (QColor(240, 134 + rng.randrange(-20, 20), 52), 3)):
            p.setPen(QPen(colour, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(path)
    p.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    image.save(buffer, "JPG", 92)
    return bytes(data)
