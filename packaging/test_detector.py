"""Test the downloaded detector of the print watcher: its download against a local server, and its removal.

BAMBU_CAM_LIVE=1 also downloads the real detector (about 250 MB) and checks a picture with it.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_detector.py
"""
import hashlib
import io
import os
import shutil
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tangle  # noqa: E402
import test_update as tu  # noqa: E402  (its local server)

bambu_cam, tl, check = tu.bambu_cam, tu.tl, tu.check
REAL_FOLDER = bambu_cam.detectors_folder
FOLDER = tl.TMP / "detector"
bambu_cam.detectors_folder = lambda: FOLDER


def wheel(name):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(f"{name}/__init__.py", f"NAME = {name!r}\n")
    return out.getvalue()


FILES = {"/model.onnx": b"the model" * 50000, "/a-1.whl": wheel("a"), "/b-1.whl": wheel("b")}


def do_GET(self):
    self.body = FILES[self.path]
    tu.Handler.body = self.body
    serve(self)


serve, tu.Handler.do_GET = tu.Handler.do_GET, do_GET


def downloads(**wrong):
    return tuple(bambu_cam.Download(tu.SERVER + path, wrong.get(path[1:2], hashlib.sha256(data).hexdigest()), len(data))
                 for path, data in FILES.items())


def install(files):
    bambu_cam.detector_downloads = lambda: files
    installer, percents = bambu_cam.DetectorInstaller(), []
    installer.progress.connect(percents.append)
    return tu.run(installer), percents


def test_install():
    check(bambu_cam.installed_detector() is None, "a detector before the download")
    (error,), percents = install(downloads())
    check(error == "" and percents[-1] == 100 and percents == sorted(percents), f"{error} {percents}")
    folder = bambu_cam.installed_detector()
    check(sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
          == ["complete", "model.onnx", "runtime/a/__init__.py", "runtime/b/__init__.py"], "the installed files")
    source = bambu_cam.make_source({"source": "detector"})
    check((source.model, source.runtime, source.limit) == (folder / "model.onnx", folder / "runtime", 0.3), "the source")
    bambu_cam.clean_detectors()
    check(bambu_cam.installed_detector() == folder, "the start of the app deletes a good detector")
    bambu_cam.remove_detector()
    check(list(FOLDER.glob("*")) == [] and bambu_cam.make_source({"source": "detector"}) is None, "files after a removal")


def test_failures():
    for wrong in ("m", "b"):
        (error,), _ = install(downloads(**{wrong: "0" * 64}))
        check("differs from its known SHA-256" in error, f"a wrong hash: {error}")
        check(list(FOLDER.glob("*")) == [] and bambu_cam.installed_detector() is None, "a file with a wrong hash stays")
    (error,), _ = install(downloads()[:1] + (bambu_cam.Download("http://127.0.0.1:1/a.whl", "", 1),))
    check(error and list(FOLDER.glob("*")) == [], f"a server that is away: {error}")

    tu.Handler.slow = True
    bambu_cam.detector_downloads = downloads
    installer = bambu_cam.DetectorInstaller()
    installer.progress.connect(lambda _: installer.requestInterruption())
    (error,) = tu.run(installer)
    tu.Handler.slow = False
    check("stopped" in error and list(FOLDER.glob("*")) == [], f"a stopped download: {error}")


def test_locked():
    """Windows keeps the files of a loaded runtime until the app ends."""
    install(downloads())
    real, bambu_cam.shutil.rmtree = shutil.rmtree, lambda *_, **__: None
    bambu_cam.remove_detector()
    bambu_cam.shutil.rmtree = real
    check(list(FOLDER.glob("*")) and bambu_cam.installed_detector() is None, "a removed detector counts as installed")
    install(downloads())
    folder = bambu_cam.installed_detector()
    check(folder, "no new download after a removal")
    bambu_cam.clean_detectors()  # the next start
    check(list(FOLDER.glob("*")) == [folder], "the next start does not delete the rest")
    bambu_cam.remove_detector()


REAL_DOWNLOADS = bambu_cam.detector_downloads


def test_system():
    runtimes, bambu_cam.RUNTIMES = bambu_cam.RUNTIMES, {}
    check(REAL_DOWNLOADS() == () and bambu_cam.OBICO.model.url.startswith("https://"), "a system without a runtime")
    bambu_cam.RUNTIMES = runtimes
    for files in runtimes.values():
        check(all(f.url.startswith("https://files.pythonhosted.org/") and len(f.sha256) == 64 for f in files), "a runtime file")


def test_live():
    """The real files, in the Python of the packages (3.12)."""
    files = REAL_DOWNLOADS()
    check(files, "no runtime for this system")
    bambu_cam.detector_downloads = lambda: files
    installer, errors = bambu_cam.DetectorInstaller(), []
    installer.done.connect(errors.append)
    installer.start()
    tl.wait("end of the real download", lambda: errors, 900)
    installer.wait()
    error = errors[0]
    check(error == "", f"the real download: {error}")
    source = bambu_cam.make_source({"source": "detector"})
    check(source(bambu_cam.test_picture()) == "good", "the drawn print is spaghetti")
    check(source(tangle.tangle()) == "spaghetti", "the drawn tangle is not spaghetti")
    import numpy
    check(Path(numpy.__file__).is_relative_to(source.runtime), "another numpy")


TESTS = [test_install, test_failures, test_locked, test_system, *([test_live] if os.environ.get("BAMBU_CAM_LIVE") else [])]


def main():
    try:
        for test in TESTS:
            test()
            print(f"OK: {test.__name__.removeprefix('test_').replace('_', ' ')}", flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
