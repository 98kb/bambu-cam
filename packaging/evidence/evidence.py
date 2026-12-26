#!/usr/bin/env python3
"""Render visual evidence for a pull request and publish it to the `evidence` branch.

capture: runs each recipe on the PR's base (the merge-base of --base and --head) and on
its head, in throwaway worktrees, under Xvfb with a dunst notification server, so the
real desktop draws the app's windows and notifications. A recipe saves PNG stills to
$EVIDENCE_OUT. A still from both sides becomes one image, base left and head right.
capture writes capture.json.

publish: commits the media to <head sha>/ on the orphan `evidence` branch, which never
merges, pushes it without force, and writes evidence.md: the Markdown to paste into the
PR body.

    python3 packaging/evidence/evidence.py capture packaging/evidence/camera_window.py \\
        --base origin/main --head HEAD --out /tmp/evidence
    python3 packaging/evidence/evidence.py publish --out /tmp/evidence

Needs Xvfb, dunst, dbus-run-session, ffmpeg and uv. XVFB_BIN and DUNST_BIN name the
binaries when they are not on PATH. Without sudo, unpack dunst into a user directory:
    cd "$(mktemp -d)" && apt-get download dunst && dpkg-deb -x dunst_*.deb ~/.local/opt/dunst
    export DUNST_BIN=~/.local/opt/dunst/usr/bin/dunst
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRANCH = "evidence"
SCREEN = "1024x768x24"
PYSIDE = "PySide6-Essentials==6.12.1"
TIMEOUT = 120


def git(repo, *args, env=None):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


def tool(name, variable):
    path = os.environ.get(variable) or shutil.which(name)
    if not path and name == "dunst":
        local = Path.home() / ".local/opt/dunst/usr/bin/dunst"
        path = str(local) if local.exists() else None
    return path


def capture(args):
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel"))
    out = Path(args.out).resolve()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    head = git(repo, "rev-parse", args.head)
    base = git(repo, "merge-base", args.base, head)
    recipes = [Path(r).resolve() for r in args.recipes]
    tools = {"Xvfb": tool("Xvfb", "XVFB_BIN"), "dunst": tool("dunst", "DUNST_BIN"),
             "dbus-run-session": shutil.which("dbus-run-session"), "ffmpeg": shutil.which("ffmpeg"),
             "uv": shutil.which("uv")}
    missing = [name for name, path in tools.items() if not path]
    entries = []
    for recipe in recipes:
        entry = {"recipe": str(recipe.relative_to(repo)), "stills": [], "notes": []}
        if missing:
            entry["notes"].append(f"no evidence: {', '.join(missing)} not found")
        else:
            sides = {side: render(repo, sha, recipe, out / side / recipe.stem, tools)
                     for side, sha in (("base", base), ("head", head))}
            entry["notes"] += [f"base could not render it: {sides['base']['error']}"] if sides["base"]["error"] else []
            entry["notes"] += [f"no evidence: head failed: {sides['head']['error']}"] if sides["head"]["error"] else []
            for still in sorted(sides["head"]["stills"]):
                name = f"{recipe.stem}-{still.stem}.png"
                pair = sides["base"]["dir"] / still.name
                if pair.exists():
                    side_by_side(pair, still, out / name)
                    entry["stills"].append({"file": name, "base": True})
                else:
                    shutil.copy(still, out / name)
                    entry["stills"].append({"file": name, "base": False})
        entries.append(entry)
    (out / "capture.json").write_text(json.dumps({"base": base, "head": head, "entries": entries}, indent=1))
    print(json.dumps(entries, indent=1))
    return 0 if all(e["stills"] for e in entries) else 1


def render(repo, sha, recipe, folder, tools):
    """Runs one recipe on one commit. Returns its folder, its stills and an error or None."""
    folder.mkdir(parents=True)
    tree = Path(tempfile.mkdtemp(prefix="evidence-")) / "tree"
    git(repo, "worktree", "add", "--detach", str(tree), sha)
    try:
        run = subprocess.run([tools["dbus-run-session"], "--", sys.executable, __file__, "session",
                              str(recipe), str(tree), str(folder)],
                             capture_output=True, text=True, timeout=TIMEOUT, env=dict(os.environ, **{
                                 "XVFB_BIN": tools["Xvfb"], "DUNST_BIN": tools["dunst"]}))
        log = (folder / "log.txt").read_text().strip().splitlines() if (folder / "log.txt").exists() else []
        error = None if run.returncode == 0 else (log or [run.stderr.strip() or "failed"])[-1:]
        skipped = folder / "skip.txt"
        if skipped.exists():
            error = [skipped.read_text().strip()]
    except subprocess.TimeoutExpired:
        error = [f"timed out after {TIMEOUT} s"]
    finally:
        git(repo, "worktree", "remove", "--force", str(tree))
    return {"dir": folder, "stills": list(folder.glob("*.png")), "error": error and error[0]}


def session(args):
    """Inside a private D-Bus session: a display, a notification server, then the recipe."""
    number = next(n for n in range(90, 200) if not Path(f"/tmp/.X11-unix/X{n}").exists()
                  and not Path(f"/tmp/.X{n}-lock").exists())
    display = f":{number}"
    xvfb = subprocess.Popen([os.environ["XVFB_BIN"], display, "-screen", "0", SCREEN, "-nolisten", "tcp"],
                            stderr=subprocess.DEVNULL)
    dunst = None
    try:
        deadline = time.monotonic() + 20
        while not Path(f"/tmp/.X11-unix/X{number}").exists():
            if time.monotonic() > deadline or xvfb.poll() is not None:
                raise SystemExit("virtual display unavailable")
            time.sleep(0.1)
        env = dict(os.environ, DISPLAY=display, QT_QPA_PLATFORM="xcb", EVIDENCE_OUT=args.folder)
        dunst = subprocess.Popen([os.environ["DUNST_BIN"], "-config", str(HERE / "dunstrc")], env=env,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1)
        with open(Path(args.folder) / "log.txt", "w") as log:
            return subprocess.run(["uv", "run", "--no-project", "--with", PYSIDE, "python", args.recipe],
                                  cwd=args.tree, env=env, stdout=log, stderr=log).returncode
    finally:
        for process in (dunst, xvfb):
            if process:
                process.terminate()
                process.wait()


def side_by_side(left, right, target):
    """Base left, head right, tops aligned, on one dark canvas with a gap."""
    height = max(int.from_bytes(path.read_bytes()[20:24], "big") for path in (left, right))  # PNG IHDR
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(left), "-i", str(right),
                    "-filter_complex", f"[0]pad=iw+24:{height}:0:0:0x101010[l];[1]pad=iw:{height}:0:0:0x101010[r];"
                    "[l][r]hstack", str(target)], check=True)


def publish(args):
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel"))
    out = Path(args.out).resolve()
    manifest = json.loads((out / "capture.json").read_text())
    head = manifest["head"]
    files = [out / still["file"] for entry in manifest["entries"] for still in entry["stills"]]
    commit = push(repo, files, head) if files else None
    owner_repo = re.search(r"github\.com[:/](.+?)(?:\.git)?$", git(repo, "remote", "get-url", "origin")).group(1)
    lines = []
    for entry in manifest["entries"]:
        recipe = f"https://github.com/{owner_repo}/blob/{head}/{entry['recipe']}"
        lines.append(f"Recipe: [{entry['recipe']}]({recipe})")
        lines += [f"- {note}" for note in entry["notes"]]
        for still in entry["stills"]:
            sides = (f"left: base {manifest['base'][:7]}, right: head {head[:7]}" if still["base"]
                     else f"head {head[:7]} only")
            url = f"https://raw.githubusercontent.com/{owner_repo}/{commit}/{head}/{still['file']}"
            lines += [f"- evidence attached ({sides}; Xvfb with dunst)", "", f"  ![{still['file']}]({url})", ""]
    (out / "evidence.md").write_text("\n".join(lines) + "\n")
    print(f"published {len(files)} file(s) to {BRANCH} at {commit}")
    return 0


def push(repo, files, head):
    """Commits [files] into <head>/ on the evidence branch, in a private index, and pushes
    without force. A lost race refetches and tries again."""
    for _ in range(3):
        listed = git(repo, "ls-remote", "--heads", "origin", BRANCH)
        parent = None
        if listed:
            git(repo, "fetch", "origin", BRANCH)
            parent = git(repo, "rev-parse", "FETCH_HEAD")
        with tempfile.TemporaryDirectory() as scratch:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(scratch, "index"))
            if parent:
                git(repo, "read-tree", parent, env=env)
                git(repo, "rm", "-r", "--cached", "--quiet", "--ignore-unmatch", head, env=env)
            for path in files:
                blob = git(repo, "hash-object", "-w", str(path))
                git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{head}/{path.name}", env=env)
            tree = git(repo, "write-tree", env=env)
        commit = git(repo, "commit-tree", tree, *(["-p", parent] if parent else []), "-m", f"evidence: {head[:7]}")
        if subprocess.run(["git", "-C", str(repo), "push", "origin", f"{commit}:refs/heads/{BRANCH}"],
                          capture_output=True).returncode == 0:
            return commit
    raise SystemExit(f"push to {BRANCH} failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    c = sub.add_parser("capture")
    c.add_argument("recipes", nargs="+")
    c.add_argument("--base", default="origin/main")
    c.add_argument("--head", default="HEAD")
    c.add_argument("--out", required=True)
    p = sub.add_parser("publish")
    p.add_argument("--out", required=True)
    s = sub.add_parser("session")  # internal: run by capture inside dbus-run-session
    s.add_argument("recipe")
    s.add_argument("tree")
    s.add_argument("folder")
    args = parser.parse_args()
    return {"capture": capture, "publish": publish, "session": session}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
