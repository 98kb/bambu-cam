"""Test that the tray icon follows the colour of the Windows taskbar while the app runs.

It switches the taskbar colour of the current user, and restores it at the end.

Usage: test_tray.py   (needs PySide6)
"""
import os
import sys
import tempfile
import time
import winreg
from pathlib import Path

os.environ["APPDATA"] = tempfile.mkdtemp()  # apart from the config of the user
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bambu_cam  # noqa: E402

VALUE = "SystemUsesLightTheme"


def glyph_is_dark(app):
    """Lightness of the middle layer, which has the colour of the glyph in the hidden state."""
    x, _, high, gap, y, *_ = bambu_cam.TRAY_GRID[32]
    image = app.tray.icon().pixmap(32, 32).toImage()
    return image.pixelColor(image.width() * (x + 6) // 32, image.height() * (y + high + gap + 2) // 32).lightness() < 128


def main():
    qapp = bambu_cam.QApplication([])
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, bambu_cam.WINDOWS_THEME_KEY, 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            before = winreg.QueryValueEx(key, VALUE)[0]
        except FileNotFoundError:
            before = None
        try:
            winreg.SetValueEx(key, VALUE, 0, winreg.REG_DWORD, 0)
            app = bambu_cam.App(qapp, {})
            if app.tray is None:
                sys.exit("FAIL: no system tray")
            if glyph_is_dark(app):
                sys.exit("FAIL: dark icon on a dark taskbar at the start")
            for light in (1, 0):
                winreg.SetValueEx(key, VALUE, 0, winreg.REG_DWORD, light)
                deadline = time.monotonic() + 10
                while glyph_is_dark(app) != bool(light):
                    if time.monotonic() > deadline:
                        sys.exit(f"FAIL: the icon did not change for {VALUE}={light}")
                    qapp.processEvents()
                    time.sleep(0.05)
                print(f"OK: {VALUE}={light} gives a {'dark' if light else 'light'} icon")
        finally:
            if before is None:
                winreg.DeleteValue(key, VALUE)
            else:
                winreg.SetValueEx(key, VALUE, 0, winreg.REG_DWORD, before)


if __name__ == "__main__":
    main()
