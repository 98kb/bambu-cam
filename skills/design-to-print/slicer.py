"""Helper of the design-to-print skill: find the Bambu Studio profiles, slice a model, open the result.

Each command writes one JSON object to stdout. When a command fails, the object has "problem":
a plain sentence for the user that says what went wrong and what to do next.

    slicer.py profiles [--printer MODEL] [--machine PRESET]
    slicer.py slice MODEL --machine PRESET --process PRESET --filament PRESET --plate PLATE
    slicer.py open FILE

It uses only the Python standard library. It never talks to the printer.
"""
import argparse
import functools
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

KINDS = ("machine", "process", "filament")
FLATPAK = "com.bambulab.BambuStudio"
PLATE_NUMBERS = {"1": "Cool Plate", "2": "Engineering Plate", "3": "High Temp Plate", "4": "Textured PEI Plate"}
PLATES = tuple(PLATE_NUMBERS.values())
WORK = ".design-to-print"  # the folder of merged presets, next to the sliced file, while the CLI slices
OPEN_WAIT = 5  # seconds that a starting Bambu Studio has to fail before the file counts as open
LAST_USED = "You used this set last in Bambu Studio."
FIRST_MATCH = "The set that you used last does not suit this printer, so this is the first match by name."
NO_PROGRAM = ("The command bambu-studio is not found. If you use the Bambu Studio AppImage, "
              "put a link to it named bambu-studio in a folder on your PATH, then try again.")
NO_STUDIO = ("Bambu Studio is not found on this computer. Install it from bambulab.com, "
             "open it once and sign in, then try again.")
SLICE_PROBLEMS = {
    -50: "The model is too big for the plate. Make it smaller in Bambu Studio, or choose a printer with a bigger plate.",
    -52: "Part of the model is outside the plate. Move or turn it in Bambu Studio, so that all of it is on the plate.",
    -61: "The filament does not suit the {plate}. Choose another plate type or another filament.",
    -5: "Bambu Studio could not read the chosen profiles. Open them in Bambu Studio, save them again, and try again.",
    -15: "The profiles do not suit this printer. Choose profiles for this printer.",
    -16: "The profiles do not suit this printer. Choose profiles for this printer.",
    -17: "The profiles do not suit this printer. Choose profiles for this printer.",
}


class Problem(Exception):
    """A failure that the user can fix. The text goes to the user as it is."""


class Studio:
    """The Bambu Studio install: its config folder with the presets, and the command that runs it."""

    def __init__(self):
        home = Path.home()
        if sys.platform == "win32":
            found = [(Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "BambuStudio", False)]
        else:
            config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
            found = [(config / "BambuStudio", False), (home / ".var/app" / FLATPAK / "config/BambuStudio", True)]
        found = [(path, flatpak) for path, flatpak in found if (path / "system").is_dir()]
        if not found:
            raise Problem(NO_STUDIO)
        # A config folder that has its program wins, for a computer with two installs.
        self.config, self.flatpak = next((f for f in found if self._command(f[1])), found[0])

    @functools.cached_property
    def presets(self):
        """For each kind, name -> (data, is a user preset). Read only when a command needs them."""
        presets = {kind: {} for kind in KINDS}
        for kind in KINDS:
            for user, paths in ((False, (self.config / "system").glob(f"*/{kind}/**/*.json")),
                                (True, (self.config / "user").glob(f"*/{kind}/*.json"))):
                for path in sorted(paths):
                    try:
                        data = json.loads(path.read_text(encoding="utf-8"))
                    except (OSError, ValueError):
                        continue
                    if isinstance(data, dict):
                        presets[kind][data.get("name") or path.stem] = (data, user)
        return presets

    def command(self):
        """The command that starts Bambu Studio, or None."""
        return self._command(self.flatpak)

    @staticmethod
    def _command(flatpak):
        if flatpak:
            return ["flatpak", "run", FLATPAK] if shutil.which("flatpak") else None
        program = shutil.which("bambu-studio")
        if not program and sys.platform == "win32":
            path = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Bambu Studio" / "bambu-studio.exe"
            program = str(path) if path.exists() else None
        return [program] if program else None

    def merged(self, kind, name, seen=()):
        """The preset with its parents and includes merged in: the parent first, then the includes, then its own keys."""
        if name not in self.presets[kind]:
            raise Problem(f'The profile "{name}" is not in Bambu Studio. Choose another profile.')
        if name in seen:
            raise Problem(f'The profile "{name}" inherits from itself. Repair it in Bambu Studio.')
        data = self.presets[kind][name][0]
        out = self.merged(kind, data["inherits"], (*seen, name)) if data.get("inherits") else {}
        for part in data.get("include") or []:
            out.update(self.merged(kind, part, (*seen, name)))
        out.update(data)
        out.pop("inherits", None)
        out.pop("include", None)
        return out

    def printer_names(self, name):
        """The names that a profile can list to suit this printer preset: its own, and for a user preset its parents up to the system preset.

        The parent of a system preset can be another nozzle, so it does not count."""
        names = []
        while name in self.presets["machine"] and name not in names:
            names.append(name)
            data, user = self.presets["machine"][name]
            name = data.get("inherits") if user else None
        return names

    def choices(self, kind, fits, last=None):
        """The presets that the user can choose and that fit: user presets, or system presets when no user preset fits.

        The preset that the user used last is also a choice when it fits, so that it can be the suggestion."""
        found = {True: [], False: []}
        for name, (data, user) in self.presets[kind].items():
            if user or data.get("instantiation") == "true":
                try:
                    if fits(self.merged(kind, name)):
                        found[user].append(name)
                except Problem:
                    continue
        names = found[True] or found[False]
        if last in found[True] + found[False] and last not in names:
            names.append(last)
        return sorted(names)


def profiles(studio, printer, machine):
    try:
        conf = json.loads((studio.config / "BambuStudio.conf").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        conf = {}
    last = conf.get("presets") or {}
    last_filament = (last.get("filaments") or [None])[0]
    model = f"Bambu Lab {printer}"
    printers = studio.choices("machine", lambda p: p.get("printer_model") == model, last.get("machine")) if printer else []
    if not printers:
        printers = studio.choices("machine", lambda p: True, last.get("machine"))
    if machine:
        chosen = machine
    elif last.get("machine") in printers:
        chosen = last.get("machine")
    elif printers:
        chosen = printers[0]
    else:
        raise Problem(NO_STUDIO)
    names = set(studio.printer_names(chosen))

    def fits(preset):
        listed = preset.get("compatible_printers") or []
        return not listed or bool(names & set(listed))

    processes = studio.choices("process", fits, last.get("process"))
    filaments = studio.choices("filament", fits, last_filament)
    # The plate that the user used last goes with the printer that they used last.
    plate = PLATE_NUMBERS.get(str((conf.get("app") or {}).get("curr_bed_type"))) if chosen == last.get("machine") else None
    suggestion = {"printer": chosen}
    all_last = bool(plate) and chosen == last.get("machine")
    for slot, options, used in (("process", processes, last.get("process")), ("filament", filaments, last_filament)):
        suggestion[slot] = used if used in options else (options[0] if options else None)
        all_last = all_last and suggestion[slot] == used
    suggestion["plate"] = plate or studio.merged("machine", chosen).get("default_bed_type") or "Textured PEI Plate"
    suggestion["reason"] = LAST_USED if all_last else FIRST_MATCH
    return {"printers": printers, "processes": processes, "filaments": filaments, "plates": list(PLATES),
            "suggestion": suggestion}


def unique_name(model):
    base = f"{model.stem} {time.strftime('%m%d-%H%M')}"
    name, number = base, 1
    while (model.parent / f"{name}.3mf").exists():
        number += 1
        name = f"{base}-{number}"
    return name


def readable_by_flatpak(path):
    """The Bambu Studio flatpak sees only the home folder and the removable drives."""
    path = path.resolve()
    return any(path.is_relative_to(Path(p).resolve()) for p in (Path.home(), "/media", "/run/media"))


def slice_model(studio, model, machine, process, filament, plate):
    model = Path(model).expanduser().resolve()
    if not model.is_file():
        raise Problem(f"There is no file at {model}. Give the path of the model file.")
    if studio.flatpak and not readable_by_flatpak(model):
        raise Problem("Bambu Studio cannot read files outside your home folder. Move the model into your home folder.")
    command = studio.command()
    if command is None:
        raise Problem(NO_STUDIO if studio.flatpak or sys.platform == "win32" else NO_PROGRAM)
    merged = {kind: studio.merged(kind, name) for kind, name in zip(KINDS, (machine, process, filament))}
    name = unique_name(model)
    work = model.parent / WORK
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    try:
        for kind, data in merged.items():
            (work / f"{kind}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
        args = ["--load-settings", f"{work / 'machine.json'};{work / 'process.json'}",
                "--load-filaments", str(work / "filament.json"), "--curr-bed-type", plate,
                *([] if model.suffix.lower() == ".3mf" else ["--arrange", "1"]),
                "--slice", "0", "--outputdir", str(work), "--export-3mf", f"{name}.3mf", str(model)]
        subprocess.run(command + args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            result = json.loads((work / "result.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            result = {}
        code = result.get("return_code")
        if code == 0 and (work / f"{name}.3mf").is_file():
            file = model.parent / f"{name}.3mf"
            shutil.move(work / f"{name}.3mf", file)
            return {"file": str(file), "name": name}
        if code in SLICE_PROBLEMS:
            raise Problem(SLICE_PROBLEMS[code].format(plate=plate))
        detail = f": {result['error_string']}" if result.get("error_string") else ""
        raise Problem(f"Bambu Studio could not slice the model{detail}. Open the model in Bambu Studio to see the problem.")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def open_file(studio, file):
    file = str(Path(file).expanduser().resolve())
    command = studio.command()
    if command:
        flags = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} \
            if sys.platform == "win32" else {"start_new_session": True}
        try:
            process = subprocess.Popen(command + [file], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, **flags)
            if process.wait(OPEN_WAIT) == 0:
                return {"opened": True}
        except subprocess.TimeoutExpired:
            return {"opened": True}
        except OSError:
            pass
    return {"opened": False, "file": file}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("profiles")
    find.add_argument("--printer", help="the printer model, as print_status gives it, such as A1")
    find.add_argument("--machine", help="the printer preset that the user chose")
    cut = commands.add_parser("slice")
    cut.add_argument("model")
    for option in ("--machine", "--process", "--filament", "--plate"):
        cut.add_argument(option, required=True)
    show = commands.add_parser("open")
    show.add_argument("file")
    args = parser.parse_args()
    try:
        studio = Studio()
        if args.command == "profiles":
            answer = profiles(studio, args.printer, args.machine)
        elif args.command == "slice":
            answer = slice_model(studio, args.model, args.machine, args.process, args.filament, args.plate)
        else:
            answer = open_file(studio, args.file)
    except Problem as problem:
        answer = {"problem": str(problem)}
        if args.command == "open":  # the user can still open the file by hand
            answer.update(opened=False, file=str(Path(args.file).expanduser().resolve()))
    print(json.dumps(answer, ensure_ascii=False))


if __name__ == "__main__":
    main()
