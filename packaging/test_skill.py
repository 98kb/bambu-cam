"""Test the helper of the design-to-print skill: it finds and merges the Bambu Studio profiles, slices, and opens the file.

A fake Bambu Studio config folder and a fake Bambu Studio program stand in for the real ones.
The helper runs as the agent runs it, as its own process.

Usage: python3 packaging/test_skill.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "skills" / "design-to-print" / "slicer.py"
WINDOWS = sys.platform == "win32"

# The fake Bambu Studio. It slices when it gets --slice, else it opens the file.
FAKE = r'''
import json, os, sys, time
from pathlib import Path
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if "--slice" not in args:
    if os.environ.get("FAKE_OPEN") == "fail":
        sys.exit(1)
    time.sleep(30)
    sys.exit(0)
out = Path(args[args.index("--outputdir") + 1])
code = int(os.environ.get("FAKE_CODE", "0"))
if os.environ.get("FAKE_RESULT") != "none":
    (out / "result.json").write_text(json.dumps({"return_code": code, "error_string": "Odd problem"}))
if code == 0:
    (out / args[args.index("--export-3mf") + 1]).write_bytes(b"3mf")
'''


class Box:
    """A home folder with a Bambu Studio config folder and a fake Bambu Studio program."""

    def __init__(self, flatpak=False):
        self.dir = Path(tempfile.mkdtemp(prefix="bambu-cam-skill-")).resolve()  # the long name: Windows temp can be 8.3, and the helper resolves
        self.home = self.dir / "home"
        if WINDOWS:
            self.config = self.dir / "AppData" / "Roaming" / "BambuStudio"
        elif flatpak:
            self.config = self.home / ".var/app/com.bambulab.BambuStudio/config/BambuStudio"
        else:
            self.config = self.home / ".config" / "BambuStudio"
        self.config.mkdir(parents=True)
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        fake = self.dir / "fake.py"
        fake.write_text(FAKE)
        self.log = self.dir / "log.jsonl"
        self.log.touch()
        name = "flatpak" if flatpak else "bambu-studio"
        if WINDOWS:
            (self.bin / f"{name}.cmd").write_text(f'@"{sys.executable}" "{fake}" %*\n')
        else:
            shim = self.bin / name
            run = f'shift 2\nexec "{sys.executable}" "{fake}" "$@"' if flatpak else f'exec "{sys.executable}" "{fake}" "$@"'
            shim.write_text(f"#!/bin/sh\n{run}\n")
            shim.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if k not in ("XDG_CONFIG_HOME", "FAKE_CODE", "FAKE_OPEN", "FAKE_RESULT")}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), APPDATA=str(self.dir / "AppData" / "Roaming"),
                        PATH=str(self.bin) + os.pathsep + os.environ["PATH"], FAKE_LOG=str(self.log),
                        ProgramFiles=str(self.dir / "none"))
        self.models = self.home / "models"
        self.models.mkdir(parents=True)  # on Windows the config is not in the home folder, so home is new here

    def preset(self, kind, name, user=False, folder="", **keys):
        base = self.config / ("user/1234" if user else "system/BBL") / kind / folder
        base.mkdir(parents=True, exist_ok=True)
        data = {"name": name, **({} if user else {"from": "system"}), **keys}
        (base / f"{name}.json").write_text(json.dumps(data))

    def conf(self, machine, process, filament, plate):
        (self.config / "BambuStudio.conf").write_text(json.dumps(
            {"app": {"curr_bed_type": plate}, "presets": {"machine": machine, "process": process, "filaments": [filament]}}))

    def model(self, name="Bracket.stl"):
        path = self.models / name
        path.write_bytes(b"solid")
        return path

    def run(self, *args, **env):
        out = subprocess.run([sys.executable, str(HELPER), *map(str, args)], capture_output=True, text=True,
                             env={**self.env, **env}, timeout=60)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def a1_box(**kw):
    """System presets of the A1 and the P1S as Bambu Studio has them: base presets, inherits, includes."""
    box = Box(**kw)
    box.preset("machine", "fdm_machine_common", instantiation="false", nozzle_diameter=["0.4"], gcode_flavor="marlin")
    box.preset("machine", "A1 template start", instantiation="false", machine_start_gcode="G28 ; A1")
    box.preset("machine", "Bambu Lab A1 0.4 nozzle", inherits="fdm_machine_common", instantiation="true",
               printer_model="Bambu Lab A1", include=["A1 template start"], default_bed_type="Textured PEI Plate")
    box.preset("machine", "Bambu Lab P1S 0.4 nozzle", inherits="fdm_machine_common", instantiation="true",
               printer_model="Bambu Lab P1S")
    box.preset("process", "fdm_process_common", instantiation="false", layer_height="0.2", wall_loops="2")
    box.preset("process", "0.20mm Standard @BBL A1", inherits="fdm_process_common", instantiation="true",
               compatible_printers=["Bambu Lab A1 0.4 nozzle"])
    box.preset("process", "0.20mm Standard @BBL P1S", inherits="fdm_process_common", instantiation="true",
               compatible_printers=["Bambu Lab P1S 0.4 nozzle"])
    box.preset("filament", "Bambu PLA Basic @base", instantiation="false", nozzle_temperature=["220"])
    box.preset("filament", "Bambu PLA Basic @BBL A1", folder="BBL", inherits="Bambu PLA Basic @base",
               instantiation="true", compatible_printers=["Bambu Lab A1 0.4 nozzle"])
    box.preset("filament", "Generic PLA", inherits="Bambu PLA Basic @base", instantiation="true", compatible_printers=[])
    return box


# ---------- profiles ----------

def test_merged_files():
    """The merged presets that the CLI gets: the nearest parent wins, includes are in, no inherits."""
    box = a1_box()
    try:
        box.preset("process", "Fine @A1", user=True, inherits="0.20mm Standard @BBL A1", layer_height="0.12")
        box.preset("process", "Finer @A1", user=True, inherits="Fine @A1", wall_loops="4")
        seen = {}
        fake_keep = box.dir / "keep"
        fake_keep.mkdir()
        # Copy the work folder while the fake CLI runs, by a wrapper around the fake.
        shim = box.dir / "keep.py"
        shim.write_text(
            "import shutil, sys, subprocess, os\n"
            "a = sys.argv[1:]\n"
            f"shutil.copytree(a[a.index('--outputdir') + 1], r'{fake_keep}', dirs_exist_ok=True)\n"
            f"sys.exit(subprocess.call([sys.executable, r'{box.dir / 'fake.py'}', *a]))\n")
        if WINDOWS:
            (box.bin / "bambu-studio.cmd").write_text(f'@"{sys.executable}" "{shim}" %*\n')
        else:
            (box.bin / "bambu-studio").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{shim}" "$@"\n')
        answer = box.run("slice", box.model(), "--machine", "Bambu Lab A1 0.4 nozzle", "--process", "Finer @A1",
                         "--filament", "Bambu PLA Basic @BBL A1", "--plate", "Textured PEI Plate")
        assert "problem" not in answer, answer
        for name in ("machine", "process", "filament"):
            seen[name] = json.loads((fake_keep / f"{name}.json").read_text())
        process = seen["process"]
        assert process["layer_height"] == "0.12" and process["wall_loops"] == "4", process
        assert process["name"] == "Finer @A1" and "inherits" not in process, process
        machine = seen["machine"]
        assert machine["machine_start_gcode"] == "G28 ; A1" and machine["gcode_flavor"] == "marlin", machine
        assert "include" not in machine and "inherits" not in machine, machine
        assert seen["filament"]["nozzle_temperature"] == ["220"], seen["filament"]
        assert not (box.models / ".design-to-print").exists(), "the work folder stays"
    finally:
        box.close()


def test_match_printer():
    box = a1_box()
    try:
        found = box.run("profiles", "--printer", "A1")
        assert found["printers"] == ["Bambu Lab A1 0.4 nozzle"], found
        assert found["processes"] == ["0.20mm Standard @BBL A1"], found
        assert found["filaments"] == ["Bambu PLA Basic @BBL A1", "Generic PLA"], found
    finally:
        box.close()


def test_user_printer_preset():
    """A user printer preset matches the system profiles of the printer that it inherits."""
    box = a1_box()
    try:
        box.preset("machine", "My A1", user=True, inherits="Bambu Lab A1 0.4 nozzle")
        found = box.run("profiles", "--printer", "A1")
        assert found["printers"] == ["My A1"], found
        assert found["processes"] == ["0.20mm Standard @BBL A1"], found
        assert found["suggestion"]["printer"] == "My A1", found
    finally:
        box.close()


def test_other_nozzle():
    """The system preset of a 0.2 nozzle inherits the one of the 0.4 nozzle, but the profiles of the 0.4 nozzle do not suit it."""
    box = a1_box()
    try:
        box.preset("machine", "Bambu Lab A1 0.2 nozzle", inherits="Bambu Lab A1 0.4 nozzle", instantiation="true",
                   nozzle_diameter=["0.2"])
        box.preset("process", "0.10mm Standard @BBL A1 0.2 nozzle", inherits="fdm_process_common", instantiation="true",
                   compatible_printers=["Bambu Lab A1 0.2 nozzle"])
        box.preset("process", "Fine @A1", user=True, inherits="0.20mm Standard @BBL A1")
        box.preset("machine", "My A1 0.2", user=True, inherits="Bambu Lab A1 0.2 nozzle")
        box.preset("machine", "My A1 0.2 copy", user=True, inherits="My A1 0.2")
        for machine in ("Bambu Lab A1 0.2 nozzle", "My A1 0.2", "My A1 0.2 copy"):
            found = box.run("profiles", "--machine", machine)
            assert found["processes"] == ["0.10mm Standard @BBL A1 0.2 nozzle"], found
            assert found["filaments"] == ["Generic PLA"], found
    finally:
        box.close()


def test_unknown_printer():
    box = a1_box()
    try:
        for args in (["--printer", "Bambu Lab printer"], []):
            found = box.run("profiles", *args)
            assert found["printers"] == ["Bambu Lab A1 0.4 nozzle", "Bambu Lab P1S 0.4 nozzle"], found
        found = box.run("profiles", "--machine", "Bambu Lab P1S 0.4 nozzle")
        assert found["processes"] == ["0.20mm Standard @BBL P1S"], found
    finally:
        box.close()


def test_suggestion():
    box = a1_box()
    try:
        box.preset("process", "Fine @A1", user=True, inherits="0.20mm Standard @BBL A1")
        box.preset("process", "Draft @A1", user=True, inherits="0.20mm Standard @BBL A1")
        box.conf("Bambu Lab A1 0.4 nozzle", "Fine @A1", "Generic PLA", "3")
        found = box.run("profiles", "--printer", "A1")
        assert found["suggestion"] == {"printer": "Bambu Lab A1 0.4 nozzle", "process": "Fine @A1",
                                       "filament": "Generic PLA", "plate": "High Temp Plate",
                                       "reason": "You used this set last in Bambu Studio."}, found
        assert found["processes"] == ["Draft @A1", "Fine @A1"], found
        box.conf("Bambu Lab P1S 0.4 nozzle", "0.20mm Standard @BBL P1S", "Generic PLA", "1")
        found = box.run("profiles", "--printer", "A1")
        suggestion = found["suggestion"]
        assert suggestion["printer"] == "Bambu Lab A1 0.4 nozzle" and suggestion["process"] == "Draft @A1", found
        assert suggestion["plate"] == "Textured PEI Plate", found
        assert suggestion["reason"] == ("The set that you used last does not suit this printer, "
                                        "so this is the first match by name."), found
    finally:
        box.close()


def test_suggestion_last_used_system_set():
    """User presets do not hide the system set that the user used last."""
    box = a1_box()
    try:
        box.preset("process", "Fine @A1", user=True, inherits="0.20mm Standard @BBL A1")
        box.preset("filament", "My PLA", user=True, inherits="Bambu PLA Basic @BBL A1")
        box.conf("Bambu Lab A1 0.4 nozzle", "0.20mm Standard @BBL A1", "Bambu PLA Basic @BBL A1", "4")
        found = box.run("profiles", "--printer", "A1")
        assert found["processes"] == ["0.20mm Standard @BBL A1", "Fine @A1"], found
        assert found["filaments"] == ["Bambu PLA Basic @BBL A1", "My PLA"], found
        assert found["suggestion"]["process"] == "0.20mm Standard @BBL A1", found
        assert found["suggestion"]["reason"] == "You used this set last in Bambu Studio.", found
    finally:
        box.close()


def test_profile_problems():
    box = Box()
    try:
        shutil.rmtree(box.config)
        assert "Bambu Studio" in box.run("profiles", "--printer", "A1")["problem"]
    finally:
        box.close()
    box = a1_box()
    try:
        box.preset("process", "Lost @A1", user=True, inherits="Gone parent")
        answer = box.run("slice", box.model(), "--machine", "Bambu Lab A1 0.4 nozzle", "--process", "Lost @A1",
                         "--filament", "Generic PLA", "--plate", "Cool Plate")
        assert "Gone parent" in answer["problem"], answer
        answer = box.run("slice", box.model(), "--machine", "No such printer", "--process", "Lost @A1",
                         "--filament", "Generic PLA", "--plate", "Cool Plate")
        assert "No such printer" in answer["problem"], answer
    finally:
        box.close()


# ---------- slice ----------

def slice_a1(box, model, **env):
    return box.run("slice", model, "--machine", "Bambu Lab A1 0.4 nozzle", "--process", "0.20mm Standard @BBL A1",
                   "--filament", "Bambu PLA Basic @BBL A1", "--plate", "Textured PEI Plate", **env)


def test_slice():
    box = a1_box()
    try:
        model = box.model()
        for _ in range(3):  # the name has the minute in it: try again when the minute changes during the slices
            for old in box.models.glob("*.3mf"):
                old.unlink()
            box.log.write_text("")
            answers = [slice_a1(box, model)["name"] for _ in range(3)]
            if answers[2].startswith(answers[0]):
                break
        name = answers[0]
        assert name.startswith("Bracket ") and len(name) == len("Bracket 1226-1430"), answers
        assert answers[1:] == [f"{name}-2", f"{name}-3"], answers
        assert (box.models / f"{name}.3mf").exists(), name
        args = box.calls()[0]
        assert args[args.index("--curr-bed-type") + 1] == "Textured PEI Plate", args
        assert "--min-save" not in args and args[-1] == str(model), args
        assert args[args.index("--arrange") + 1] == "1", args
        assert args[args.index("--export-3mf") + 1] == f"{name}.3mf", args
    finally:
        box.close()


def test_slice_3mf():
    box = a1_box()
    try:
        answer = slice_a1(box, box.model("Painted.3mf"))
        assert answer["name"].startswith("Painted "), answer
        args = box.calls()[0]
        assert "--min-save" not in args and "--arrange" not in args, args
    finally:
        box.close()


def test_slice_problems():
    box = a1_box()
    try:
        model = box.model()
        cases = {"-50": "too big for the plate", "-52": "outside the plate", "-61": "does not suit the Textured PEI Plate",
                 "-5": "could not read the chosen profiles", "-16": "do not suit this printer", "-99": "Odd problem"}
        for code, words in cases.items():
            answer = slice_a1(box, model, FAKE_CODE=code)
            assert words in answer["problem"] and "file" not in answer, (code, answer)
        answer = slice_a1(box, model, FAKE_CODE="-1", FAKE_RESULT="none")
        assert "could not slice" in answer["problem"], answer
        assert not list(box.models.glob("*.3mf")), "a failed slice leaves a file"
        assert not (box.models / ".design-to-print").exists(), "the work folder stays"
        if not WINDOWS:  # a native Linux config with no bambu-studio command, as with the AppImage
            os.remove(box.bin / "bambu-studio")
            assert "AppImage" in slice_a1(box, model)["problem"]
    finally:
        box.close()


def test_flatpak_outside_home():
    if WINDOWS:
        return
    box = a1_box(flatpak=True)
    try:
        outside = Path(tempfile.mkdtemp(prefix="bambu-cam-outside-"))
        try:
            model = outside / "Bracket.stl"
            model.write_bytes(b"solid")
            assert "home folder" in slice_a1(box, model)["problem"]
            assert box.calls() == []
        finally:
            shutil.rmtree(outside, ignore_errors=True)
        answer = slice_a1(box, box.model())
        assert "file" in answer, answer
        assert box.calls()[0][0] == "--load-settings", box.calls()
    finally:
        box.close()


# ---------- open ----------

def test_open():
    box = a1_box()
    try:
        file = box.models / "Bracket 1226-1430.3mf"
        file.write_bytes(b"3mf")
        assert box.run("open", file) == {"opened": True}
        assert box.calls()[-1] == [str(file)]
        answer = box.run("open", file, FAKE_OPEN="fail")
        assert answer["opened"] is False and answer["file"] == str(file), answer
        os.remove(box.bin / ("bambu-studio.cmd" if WINDOWS else "bambu-studio"))
        answer = box.run("open", file)
        assert answer["opened"] is False and answer["file"] == str(file), answer
    finally:
        box.close()


TESTS = [test_merged_files, test_match_printer, test_user_printer_preset,
         test_other_nozzle, test_unknown_printer, test_suggestion, test_suggestion_last_used_system_set, test_profile_problems, test_slice, test_slice_3mf,
         test_slice_problems, test_flatpak_outside_home, test_open]


def main():
    for test in TESTS:
        test()
        print("OK:", test.__name__.removeprefix("test_").replace("_", " "), flush=True)


if __name__ == "__main__":
    main()
