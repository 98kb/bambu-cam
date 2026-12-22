# PyInstaller spec for the Windows app folder. Run by build-windows.sh:
#   pyinstaller packaging/windows/bambu-cam.spec  (ICON=<path to .ico> and VERSION_FILE=<path> in the environment)
import os
from pathlib import PurePath

ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
ICON = os.path.abspath(os.environ["ICON"])
VERSION_FILE = os.path.abspath(os.environ["VERSION_FILE"])

# Qt parts the widget never loads. Matched against the bundle path, lower case.
DROP_FILES = ("opengl32sw.dll", "qt6pdf", "qt6qml", "qt6quick", "qt6virtualkeyboard")
DROP_DIRS = ("translations", "tls", "networkinformation", "generic", "qmltooling",
             "platforminputcontexts")
KEEP_PLUGINS = {
    "platforms": ("qwindows.dll",),
    "imageformats": ("qjpeg.dll", "qsvg.dll", "qico.dll"),
}


def wanted(dest):
    parts = [p.lower() for p in PurePath(dest.replace("\\", "/")).parts]
    name = parts[-1]
    if any(name.startswith(d) for d in DROP_FILES) or any(d in parts[:-1] for d in DROP_DIRS):
        return False
    folder = parts[-2] if len(parts) > 1 else ""
    return folder not in KEEP_PLUGINS or name in KEEP_PLUGINS[folder]


a = Analysis(
    [os.path.join(ROOT, "bambu_cam.py")],
    datas=[(os.path.join(ROOT, "bambu_ca.pem"), "."), (ICON, "."), (VERSION_FILE, ".")],
    excludes=["tkinter", "unittest", "pydoc", "doctest", "lib2to3", "test"],
)
a.binaries = [b for b in a.binaries if wanted(b[0])]
a.datas = [d for d in a.datas if wanted(d[0])]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="bambu-cam",
    console=False,
    upx=False,
    icon=ICON,
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="bambu-cam")
