"""Test that a launch after an update replaces the running version.

It starts a copy of the app, launches it a second time, replaces the copy as dpkg does,
and launches it again. It uses its own config and runtime directories, and no display.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/linux/test_restart.py
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "bambu_cam.py"


def version(name):
    """The app, changed to report its name and process ID when it starts to show the widget."""
    text = SOURCE.read_text()
    marker = "    app = App(qapp, cfg)\n"
    assert text.count(marker) == 1
    return text.replace(marker, f'{marker}    print("{name}", os.getpid(), flush=True)\n')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        script, log, errors = tmp / "bambu_cam.py", tmp / "log", tmp / "errors"
        config, runtime = tmp / ".config/bambu-cam", tmp / "run"
        config.mkdir(parents=True)
        runtime.mkdir(mode=0o700)
        (config / "config.toml").write_text(  # nothing listens at this address
            'ip = "127.0.0.1"\naccess_code = "12345678"\nmodel = "p1"\n')
        env = {**os.environ, "HOME": str(tmp), "XDG_CONFIG_HOME": str(tmp / ".config"),
               "XDG_RUNTIME_DIR": str(runtime), "QT_QPA_PLATFORM": "offscreen"}
        command = [sys.executable, "-I", str(script)]

        def expect(lines, why):
            deadline = time.monotonic() + 20
            while log.read_text().split("\n")[:-1] != lines:
                if app.poll() is not None or time.monotonic() > deadline:
                    sys.exit(f"FAIL: {why}: expected {lines}, got:\n"
                             f"{log.read_text()}{errors.read_text()}")
                time.sleep(0.05)

        def saved():
            return any("geometry" in f.read_text() for f in (tmp / ".config").rglob("*.conf"))

        script.write_text(version("old"))
        with log.open("w") as out, errors.open("w") as err:
            app = subprocess.Popen(command, env=env, stdout=out, stderr=err)
        try:
            old, new = f"old {app.pid}", f"new {app.pid}"
            expect([old], "first launch")
            time.sleep(1)
            subprocess.run(command, env=env, check=True, timeout=20)
            time.sleep(2)
            expect([old], "launch without an update")
            print("OK: without an update, the running app stays")

            update = tmp / "bambu_cam.py.dpkg-new"
            update.write_text(version("new"))
            update.replace(script)
            assert not saved()
            subprocess.run(command, env=env, check=True, timeout=20)
            expect([old, new], "launch after an update")
            if not saved():
                sys.exit("FAIL: the restart lost the position of the widget")
            print("OK: after an update, the new version replaces the running one")

            time.sleep(1)
            subprocess.run(command, env=env, check=True, timeout=20)
            time.sleep(2)
            expect([old, new], "second launch after an update")
            print("OK: it restarts only once")
        finally:
            app.kill()
            app.wait()


if __name__ == "__main__":
    main()
