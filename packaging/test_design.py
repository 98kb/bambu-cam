"""Test that the app and the website have the values of DESIGN.md: colours, type, corners and sizes, and the fonts.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_design.py
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders and settings)

from PySide6.QtGui import QFontInfo  # noqa: E402

bambu_cam, check = tl.bambu_cam, tl.check
ROOT = Path(__file__).resolve().parents[1]


def front_matter(text):
    """The values at the top of DESIGN.md: {"colors.now": "#ff7a1f", …}. It holds only maps and strings."""
    values, path = {}, []
    for line in text.split("---\n")[1].splitlines():
        depth, key, value = re.fullmatch(r'( *)([\w-]+): *(.*)', line).groups()
        path[len(depth) // 2:] = [key]
        if value:
            values[".".join(path)] = value.strip('"')
    return values


DESIGN = front_matter((ROOT / "DESIGN.md").read_text(encoding="utf-8"))
px = lambda name: int(DESIGN[name].split()[-1].removesuffix("px"))


def app_values():
    """What the app uses, with the names of DESIGN.md."""
    b, kinds = bambu_cam, bambu_cam.Button.KINDS
    values = {f"colors.{name}": value for name, value in b.COLORS.items()}
    values |= {f"rounded.{name}": f"{value}px" for name, value in b.ROUNDED.items()}
    for name, (size, bold) in b.TYPE.items():
        values |= {f"typography.{name}.fontSize": f"{size}px", f"typography.{name}.fontWeight": "700" if bold else "400"}
    return values | {
        "typography.figures.letterSpacing": f"{b.TRACKING}em",
        "spacing.inset": f"{b.INSET}px", "spacing.tag": f"{b.TAG_PAD}px",
        "components.field.height": f"{b.BUTTON_HEIGHT}px", "components.alert.height": f"{b.ALERT_HEIGHT}px",
        "spacing.field-gap": f"{b.FIELD_GAP}px", "spacing.section": f"{b.SECTION}px", "spacing.sheet": f"{b.SHEET}px",
        "components.tag.height": f"{b.TAG_HEIGHT}px", "components.tag.padding": f"0 {b.TAG_PAD}px",
        "components.button-main.height": f"{kinds['main'][0]}px", "components.button-main.padding": f"0 {kinds['main'][1]}px",
        "components.button-main.backgroundColor": f"{{colors.{kinds['main'][5]}}}",
        "components.button-main.textColor": f"{{colors.{kinds['main'][4]}}}",
        "components.button-main-hover.backgroundColor": f"{{colors.{kinds['main'][6]}}}"}


def differences(values):
    return [f"{name}: {value}, DESIGN.md {DESIGN.get(name)}" for name, value in values.items() if DESIGN.get(name) != value]


def test_app():
    values = app_values()
    check(not differences(values), "; ".join(differences(values)))
    check(differences({**values, "colors.now": "#ff7a1e"}), "a changed colour is not seen")
    missing = [n for n in DESIGN if n.startswith("colors.") and not n.endswith("-light") and n not in values]
    check(not missing, f"the app does not have {missing}")


def test_fonts():
    folder, bambu_cam.APP_DIR = bambu_cam.APP_DIR, tl.TMP  # a copy without the fonts still starts
    bambu_cam.load_fonts()
    families = bambu_cam.QFontDatabase.families
    bambu_cam.APP_DIR = folder
    check(len(list((folder / "fonts").glob("*.ttf"))) == 4, "the font files")
    bambu_cam.load_fonts()
    check({"B612", "B612 Mono"} <= set(families()), "the fonts do not load")
    for kind in bambu_cam.TYPE:
        f = bambu_cam.font(kind)
        check(QFontInfo(f).family() == f.family(), f"{kind}: {f.family()}")


def test_website():
    css = (ROOT / "docs/style.css").read_text(encoding="utf-8")
    shared = dict(re.findall(r"--([\w-]+): (#\w+);", re.search(r":root \{(.*?)\n\}", css, re.S)[1]))
    values = {f"colors.{n if f'colors.{n}' in DESIGN else f'{n}-light'}": value for n, value in shared.items()}
    check(len(values) > 15 and not differences(values), "; ".join(differences(values)) or "no colours in style.css")
    # the other colours are values of DESIGN.md too, or its text about the website has them
    website = (ROOT / "DESIGN.md").read_text(encoding="utf-8").split("### Website")[1]
    others = {(n, c) for n, c in re.findall(r"--([\w-]+): (#\w{6})", css.split("\n}", 1)[1]) if n not in ("hover", "focus", "rule", "line", "fine")}
    missing = [f"{n}: {c}" for n, c in sorted(others) if c not in DESIGN.values() and f"`{c}`" not in website]
    check(not missing, f"DESIGN.md does not have {missing}")
    known = {px(n) for n in DESIGN if n.endswith(".fontSize")} | {int(n) for n in re.findall(r"(\d+)(?= px| to \d+ px)", website)}
    sizes = {int(n) for value in re.findall(r"font-size: ([^;}]*)", css) for n in re.findall(r"(\d+)px", value)}
    check(sizes and sizes <= known, f"DESIGN.md does not have the text sizes {sorted(sizes - known)}")


TESTS = [test_app, test_fonts, test_website]


def main():
    try:
        for test in TESTS:
            test()
            print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
