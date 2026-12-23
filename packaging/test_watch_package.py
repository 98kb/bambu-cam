"""Test the print watcher of the installed app with the real detector (a download of about 250 MB).

A simulated P1S prints and its camera shows a tangle. The test passes when the app loads the
detector, finds the failure and shows the message on the screen.

Usage: test_watch_package.py <screenshot.png> <app command...>
Needs PySide6 and openssl. On Windows it writes to the settings of the user, so run it in CI.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WINDOWS = sys.platform == "win32"


def printer(folder):
    """In a process of its own: install the detector in the folder, then play the printer."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import tangle
    import test_alerts as ta
    ta.bambu_cam.detectors_folder = lambda: Path(folder)
    if not ta.bambu_cam.installed_detector():
        installer, errors = ta.bambu_cam.DetectorInstaller(), []
        installer.done.connect(errors.append)
        installer.start()
        ta.wait("detector", lambda: errors, 900)
        installer.wait()
        ta.check(errors == [""], f"no detector: {errors}")
    jpg = tangle.tangle()
    ta.tl.picture = lambda colour: jpg
    ta.Printer().report.update(gcode_state="RUNNING", mc_percent=42)
    print("ready", flush=True)
    while True:
        time.sleep(1)


def shows_message(image):
    """Whether a wide bar has the dark red of the failure message. The strands of the tangle are thin."""
    image = image.convertToFormat(image.Format.Format_RGB888)
    data, stride = bytes(image.constBits()), image.bytesPerLine()
    for y in range(0, image.height(), 2):
        row = data[y * stride:y * stride + image.width() * 3]
        run = 0
        for r, g, b in zip(row[0::3], row[1::3], row[2::3]):
            run = run + 1 if r > 80 and g < 75 and b < 75 else 0
            if run == 120:
                return True
    return False


def main(screenshot, *app):
    from PySide6.QtGui import QGuiApplication
    qapp = QGuiApplication([])
    tmp = Path(tempfile.mkdtemp())
    if WINDOWS:
        import winreg
        config, data = tmp, Path(os.environ["LOCALAPPDATA"])
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\bambu-cam\widget") as key:
            winreg.SetValueEx(key, "watcher", 0, winreg.REG_SZ, "true")
    else:
        config, data = tmp / ".config", tmp / ".local/share"
        (config / "bambu-cam").mkdir(parents=True)
        (config / "bambu-cam/widget.conf").write_text("[General]\nwatcher=true\n")
    (config / "bambu-cam").mkdir(parents=True, exist_ok=True)
    (config / "bambu-cam/config.toml").write_text('ip = "127.0.0.77"\naccess_code = "12345678"\nmodel = "p1"\n')
    (config / "bambu-cam/watcher.toml").write_text('source = "detector"\ndetector_interval = 10\n')
    env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
    env.update(HOME=str(tmp), APPDATA=str(tmp), XDG_RUNTIME_DIR=str(tmp))
    running = [subprocess.Popen([sys.executable, __file__, "--printer", str(data / "bambu-cam/detector")],
                                stdout=subprocess.PIPE, text=True)]
    try:
        if running[0].stdout.readline().strip() != "ready":
            sys.exit("FAIL: the simulated printer did not start")
        running.append(subprocess.Popen(app, env=env))
        deadline = time.monotonic() + 90
        while True:
            image = qapp.primaryScreen().grabWindow(0).toImage()
            image.save(screenshot)
            if shows_message(image):
                break
            if running[1].poll() is not None:
                sys.exit(f"FAIL: the app stopped with exit code {running[1].returncode}")
            if time.monotonic() > deadline:
                sys.exit("FAIL: no failure message on the screen in 90 s")
            time.sleep(1)
        print("OK: the packaged app found the tangle with the real detector")
    finally:
        for process in reversed(running):
            process.kill()
            process.wait()


if __name__ == "__main__":
    printer(sys.argv[2]) if sys.argv[1] == "--printer" else main(*sys.argv[1:])
