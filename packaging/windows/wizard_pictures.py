"""Draw the pictures of the Windows installer: the app icon for the top of each page, and the tall
picture of the last page. Usage: wizard_pictures.py icon.svg layers.svg out-folder"""
import sys
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

SCALES = (100, 150, 200)  # percent, of the sizes that Inno Setup uses
SIZES = {"icon": QSize(58, 58), "layers": QSize(164, 314)}


def main(icon, layers, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for (name, size), source in zip(SIZES.items(), (icon, layers)):
        renderer = QSvgRenderer(source)
        if not renderer.isValid():
            sys.exit(f"cannot read {source}")
        for percent in SCALES:
            image = QImage(size * (percent / 100), QImage.Format_RGB32)
            image.fill("#ffffff")  # as the top of the installer pages
            painter = QPainter(image)
            renderer.render(painter)
            painter.end()
            path = folder / f"{name}-{percent}.bmp"
            if not image.save(str(path), "BMP"):
                sys.exit(f"cannot write {path}")


if __name__ == "__main__":
    main(*sys.argv[1:])
