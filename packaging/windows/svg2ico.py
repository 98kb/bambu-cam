"""Render an SVG to a multi-size Windows .ico (PNG entries). Usage: svg2ico.py in.svg out.ico"""
import struct
import sys

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

SIZES = (16, 24, 32, 48, 64, 128, 256)


def png(renderer, size):
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    image.save(buf, "PNG")
    return bytes(buf.data())


def main(src, dst):
    renderer = QSvgRenderer(src)
    if not renderer.isValid():
        sys.exit(f"cannot read {src}")
    images = [png(renderer, size) for size in SIZES]
    offset = 6 + 16 * len(images)
    out = [struct.pack("<HHH", 0, 1, len(images))]
    for size, data in zip(SIZES, images):  # width and height 0 mean 256
        out.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    with open(dst, "wb") as f:
        f.write(b"".join(out + images))


if __name__ == "__main__":
    main(*sys.argv[1:])
