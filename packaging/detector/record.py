"""Record prints for the detector test: the camera pictures with their times, and the print state.

Record each print until Ctrl+C. It uses the printer of Bambu Cam. A failed print must print on for
at least 2 minutes after the failure is clearly visible:
  uv run --no-project --with PySide6-Essentials==6.12.1 packaging/detector/record.py

Then look at the pictures and label the recording. The name of a picture is its time in the recording:
  … packaging/detector/record.py --label good FOLDER
  … packaging/detector/record.py --label spaghetti --visible 00-41-20 [--staged] FOLDER

A recording is a folder with HH-MM-SS.jpg pictures, reports.jsonl and info.json. Keep recordings out
of the repository.
"""
import argparse
import json
import re
import signal
import sys
import time
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QObject

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import bambu_cam  # noqa: E402

GAP = 5  # seconds between two pictures
FOLDER = Path.home() / "bambu-cam-recordings"
FIELDS = ("gcode_state", "mc_percent", "stg_cur")


def clock(seconds):
    return f"{int(seconds) // 3600:02}-{int(seconds) // 60 % 60:02}-{int(seconds) % 60:02}"


def seconds(text):
    """The seconds in HH-MM-SS, also with colons."""
    m = re.fullmatch(r"(\d+)[-:]([0-5]\d)[-:]([0-5]\d)", text)
    if not m:
        raise ValueError(f"not a time such as 00-41-20: {text}")
    h, m, s = map(int, m.groups())
    return h * 3600 + m * 60 + s


def write_info(folder, info):
    (folder / "info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")


class Recorder:
    """One folder for each print, from the first Printing state to the end. The caller gives the time."""

    def __init__(self, root, say=print):
        self.root, self.say = root, say
        self.folder = None
        self._state = self._session = None
        self._print = bambu_cam.PrintIdentity()

    def report(self, report, now):
        state = report.get("gcode_state")
        if state not in bambu_cam.STATES:
            return
        same = self._state is None or self._print.same(report)
        if self.folder and (not same or state not in bambu_cam.ACTIVE):
            self._finish(state, now, ended=same)
        if not self.folder and state == "RUNNING":
            # the start is known only when this connection also showed the state before it
            self._start(report, now, from_start=self._state not in (None, "RUNNING", "PAUSE")
                        and report.get("_session") == self._session)
        self._state, self._session = state, report.get("_session")
        if self.folder:
            self._log(report, now)

    def _start(self, report, now, from_start):
        self._print.start(report)
        self.folder = self.root / time.strftime("%Y-%m-%d-%H%M%S")
        self.folder.mkdir(parents=True)
        self.began, self.last, self.pictures = now, None, 0
        self.info = {"printer": report.get("_model"), "from_start": from_start, "ended": False}
        write_info(self.folder, self.info)
        self.say(f"Recording to {self.folder}" + ("" if from_start else " (the print had already started)"))

    def _log(self, report, now):
        fields = {k: report[k] for k in FIELDS if k in report}
        if fields != self.last:
            self.last = fields
            with open(self.folder / "reports.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"t": round(now - self.began, 1), **fields}) + "\n")

    def _finish(self, state, now, ended):
        if ended:  # the last report shows the end; after a change of print the end is not known
            self._log({"gcode_state": state}, now)
        self.info["ended"] = ended
        write_info(self.folder, self.info)
        self.say(f"Recorded {self.pictures} pictures in {clock(now - self.began)}: {self.folder}")
        self.folder = None

    def frame(self, jpg, now):
        if not self.folder:
            return
        if self.pictures % 60 == 0 and bambu_cam.is_dark(jpg):
            self.say("The picture is too dark for the test. Turn on the printer light.")
        (self.folder / f"{clock(now - self.began)}.jpg").write_bytes(jpg)
        self.pictures += 1


class Receiver(QObject):
    """Passes the signals of the connections to the recorder, in the main thread."""

    def __init__(self, recorder):
        super().__init__()
        self.recorder = recorder

    def on_frame(self, _, jpg):
        self._record(self.recorder.frame, jpg)

    def on_report(self, report):
        self._record(self.recorder.report, report)

    def on_status(self, text):
        self.recorder.say(f"Camera: {text}")

    def _record(self, step, data):
        try:
            step(data, time.monotonic())
        except OSError as e:  # for example a full disk
            print(f"Cannot record: {bambu_cam.error_text(e)}", file=sys.stderr, flush=True)
            QCoreApplication.exit(1)


def record(root):
    cfg = bambu_cam.load_config()
    if cfg is None:
        raise SystemExit("Set up the printer in Bambu Cam first.")
    signal.signal(signal.SIGINT, signal.SIG_DFL)  # each picture is already on the disk
    qapp = QCoreApplication(sys.argv[:1])
    receiver = Receiver(Recorder(root, lambda text: print(text, flush=True)))
    stream, status = bambu_cam.Stream(cfg), bambu_cam.Status(cfg)
    stream.min_gap = GAP
    stream.frame.connect(receiver.on_frame)
    stream.status.connect(receiver.on_status)
    status.report.connect(receiver.on_report)
    print("Waiting for a print. Stop with Ctrl+C.", flush=True)
    for thread in (stream, status):
        thread.start()
    code = qapp.exec()
    for thread in (stream, status):
        thread.stop()
        thread.wait()
    return code


def label(folder, kind, visible, staged):
    info = json.loads((folder / "info.json").read_text(encoding="utf-8"))
    for key in ("label", "visible", "staged"):
        info.pop(key, None)
    info["label"] = kind
    if kind == "spaghetti":
        info.update(visible=clock(seconds(visible)), staged=staged)
    write_info(folder, info)


def main():
    p = argparse.ArgumentParser(description="Record prints for the detector test.")
    p.add_argument("folder", nargs="?", type=Path, help=f"where recordings go ({FOLDER}), or the recording to label")
    p.add_argument("--label", choices=("good", "spaghetti"))
    p.add_argument("--visible", help="when the spaghetti is clearly visible, as HH-MM-SS")
    p.add_argument("--staged", action="store_true", help="the failure was made on purpose")
    a = p.parse_args()
    if not a.label:
        if a.visible or a.staged:
            p.error("--visible and --staged need --label")
        return record(a.folder or FOLDER)
    if not a.folder or not (a.folder / "info.json").is_file():
        p.error("give the folder of a recording")
    if (a.label == "spaghetti") != bool(a.visible) or a.staged and a.label == "good":
        p.error("--visible goes with --label spaghetti, and --staged only with it")
    try:
        label(a.folder, a.label, a.visible, a.staged)
    except ValueError as e:
        p.error(str(e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
