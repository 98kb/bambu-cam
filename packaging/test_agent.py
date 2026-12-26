"""Test the agent connection: the answers, the MCP relay (`bambu-cam --mcp`), the app side and its sign.

It uses its own folders. With a command, it tests only that relay, with no app running, as the
Windows build does: test_agent.py dist/bambu-cam/bambu-cam.exe --mcp

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_agent.py [command…]
"""
import base64
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders and settings)

bambu_cam, check = tl.bambu_cam, tl.check
RUN = tl.TMP / "run"  # the app and the relays meet here, not at a Bambu Cam that runs for real
RUN.mkdir(mode=0o700)
os.environ["XDG_RUNTIME_DIR"] = str(RUN)
APP = Path(__file__).resolve().parents[1] / "bambu_cam.py"
PRINTING = {"_session": 1, "_model": "A1", "subtask_name": "Benchy", "gcode_state": "RUNNING", "mc_percent": 58,
            "mc_remaining_time": 65, "nozzle_temper": 219.6, "nozzle_target_temper": 220,
            "bed_temper": 55.2, "bed_target_temper": 55}
SECRETS = ("192.168.1.50", "12345678", "01S00A000000000")
JPG = b"\xff\xd8 picture \xff\xd9"


def view(report=PRINTING, pictures=False, jpg=JPG, log=None):
    return bambu_cam.AgentView(report, pictures, jpg, log or bambu_cam.AgentLog(), tl.VIDEOS)


def answer(tool, args=None, **kw):
    return bambu_cam.agent_answer(tool, args or {}, view(**kw))


def texts(reply):
    return " ".join(c["text"] for c in reply["content"] if c["type"] == "text")


def images(reply):
    return [base64.b64decode(c["data"]) for c in reply["content"] if c["type"] == "image"]


def facts(reply):
    return json.loads(reply["content"][0]["text"])


# ---------- the answers ----------

def test_status():
    got = facts(answer("print_status"))
    check(got == {"connected": True, "printer": "A1", "state": "Printing", "job": "Benchy", "progress": "58%",
                  "time_left": "1 h 5 min left", "nozzle": {"now": 220, "target": 220},
                  "bed": {"now": 55, "target": 55}}, f"status while printing: {got}")
    idle = facts(answer("print_status", report={"_session": 1, "_model": "A1", "gcode_state": "IDLE"}))
    check(idle["state"] == "Idle" and "job" not in idle and "progress" not in idle, f"idle: {idle}")
    lost = answer("print_status", report=None)
    check(facts(lost) == {"connected": False, "text": bambu_cam.PRINTER_GONE}, f"no current facts: {lost}")
    check("58" not in texts(lost) and "Benchy" not in texts(lost), "no old progress as if it were current")
    print("OK: print status")


def test_alerts():
    started = int(time.time())
    log = bambu_cam.AgentLog(size=3)
    first = log.count
    check(first >= started, "alert numbers start from the clock, so a restart does not reuse them")
    for n in range(1, 5):
        log.add(f"Paused at {n}%", "Benchy", JPG if n == 4 else None, 1767000000 + n)
    got = facts(answer("print_alerts", log=log))
    check([a["number"] - first for a in got["alerts"]] == [2, 3, 4], f"the last ones are kept: {got}")
    check(got["pictures"] == "off" and not images(answer("print_alerts", log=log)), "pictures off: no image")
    newer = facts(answer("print_alerts", {"after": first + 3}, log=log))
    check([a["number"] - first for a in newer["alerts"]] == [4], f"after 3: {newer}")
    none = facts(answer("print_alerts", {"after": first + 4}, log=log))
    check(none["alerts"] == [] and none["latest"] == first + 4, f"no newer alert: the latest number still comes: {none}")
    check(newer["alerts"][0]["title"] == "Paused at 4%" and newer["alerts"][0]["text"] == "Benchy"
          and newer["alerts"][0]["time"].startswith("2025-12-2"), f"alert fields: {newer}")
    on = answer("print_alerts", {"after": first + 3}, log=log, pictures=True)
    check(images(on) == [JPG] and facts(on)["pictures"] == "on", "pictures on: the alert has its picture")
    check(facts(answer("print_alerts", {"after": "x"}, log=log))["alerts"][0]["number"] == first + 2,
          "a bad after is 0")
    print("OK: alerts")


def test_timelapses():
    tl.VIDEOS.mkdir(parents=True, exist_ok=True)
    for name in ("Benchy 2026-12-20.mp4", "Benchy 2026-12-20 (2).mp4", "Cube 2026-12-24.mp4", "notes.txt"):
        (tl.VIDEOS / name).write_bytes(b"")
    off = facts(answer("timelapses"))
    check(sorted((v["print"], v["date"]) for v in off["timelapses"])
          == [("Benchy", "2026-12-20"), ("Benchy", "2026-12-20"), ("Cube", "2026-12-24")], f"timelapses: {off}")
    check(all("path" not in v for v in off["timelapses"]) and off["pictures"] == "off", "pictures off: no path")
    on = facts(answer("timelapses", pictures=True))
    check(all(Path(v["path"]).parent == tl.VIDEOS for v in on["timelapses"]), f"pictures on: paths {on}")
    print("OK: timelapses")


def test_picture():
    off = answer("camera_picture")
    check(not images(off) and texts(off) == bambu_cam.PICTURES_OFF, f"pictures off: {off}")
    check(images(answer("camera_picture", pictures=True)) == [JPG], "pictures on: the newest picture")
    none = answer("camera_picture", pictures=True, jpg=None)
    check(not images(none) and texts(none) == bambu_cam.NO_PICTURE, f"no picture now: {none}")
    print("OK: camera picture")


def test_read_only():
    for tool in ("set_light", "pause", "print_status; rm"):
        got = answer(tool)
        check(got["isError"] and "only read" in texts(got), f"no such action: {tool}")
    names = {t["name"] for t in bambu_cam.AGENT_TOOLS}
    check(names == {"print_status", "print_alerts", "timelapses", "camera_picture"}, f"tools: {names}")
    check(all(t["annotations"]["readOnlyHint"] for t in bambu_cam.AGENT_TOOLS), "each tool is read-only")
    known = {**PRINTING, "ip": SECRETS[0], "access_code": SECRETS[1], "sn": SECRETS[2], "dev_id": SECRETS[2]}
    log = bambu_cam.AgentLog()
    log.add("Finished", "Benchy", JPG, 1767000000)
    every = json.dumps([answer(t, pictures=True, report=known, log=log) for t in names])
    check("Benchy" in every and not any(s in every for s in SECRETS), "no address, access code or serial")
    print("OK: read-only")


# ---------- MCP ----------

def test_mcp():
    calls = []
    call = lambda name, args: calls.append((name, args)) or {"content": [{"type": "text", "text": "ok"}]}
    reply = lambda m: bambu_cam.mcp_reply(m, call)
    hello = reply({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t"}}})
    result = hello["result"]
    check(hello["id"] == 1 and result["protocolVersion"] == "2025-03-26" and "tools" in result["capabilities"]
          and result["serverInfo"]["name"] == "bambu-cam", f"initialize: {hello}")
    future = reply({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "2099-01-01"}})
    check(future["result"]["protocolVersion"] == bambu_cam.MCP_VERSIONS[0], "an unknown version gets the newest")
    check(reply({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None, "no reply to a notification")
    check(reply({"jsonrpc": "2.0", "id": 3, "method": "ping"}) == {"jsonrpc": "2.0", "id": 3, "result": {}}, "ping")
    listed = reply({"jsonrpc": "2.0", "id": 4, "method": "tools/list"})["result"]["tools"]
    check(listed == bambu_cam.AGENT_TOOLS, "tools/list")
    got = reply({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                 "params": {"name": "print_alerts", "arguments": {"after": 2}}})
    check(got["result"]["content"][0]["text"] == "ok" and calls == [("print_alerts", {"after": 2})], f"call: {got}")
    unknown = reply({"jsonrpc": "2.0", "id": 6, "method": "resources/list"})
    check(unknown["error"]["code"] == -32601, f"unknown method: {unknown}")
    check(reply([1, 2])["error"]["code"] == -32600, "a batch is not supported")
    print("OK: MCP messages")


class Relay:
    """`bambu-cam --mcp`, as an agent starts it."""

    def __init__(self, command):
        self.p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.n = 0

    def ask(self, method, params=None):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method,
                                       **({"params": params} if params else {})}).encode() + b"\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        check(line, f"the relay answers {method}: {self.p.stderr.read().decode() if self.p.poll() is not None else ''}")
        return json.loads(line)

    def hello(self):
        got = self.ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                      "clientInfo": {"name": "test", "version": "1"}})
        self.p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        self.p.stdin.flush()
        return got

    def tool(self, name, arguments=None):
        return self.ask("tools/call", {"name": name, "arguments": arguments or {}})["result"]

    def end(self):
        self.p.stdin.close()
        check(self.p.wait(10) == 0, "the relay ends with its input")


def relay_without_app(command):
    relay = Relay(command)
    check(relay.hello()["result"]["serverInfo"]["name"] == "bambu-cam", "initialize, with no app")
    check(len(relay.ask("tools/list")["result"]["tools"]) == 4, "tools/list, with no app")
    check(texts(relay.tool("print_status")) == bambu_cam.AGENT_OFF, "no app: the agent learns it")
    relay.end()
    print("OK: relay without the app")


def relay_slow_app():
    """The app is connected but does not answer: the agent learns that, not that the app is off."""
    server = bambu_cam.QLocalServer()
    name = str(RUN / "slow.sock")
    check(server.listen(name), "a test app listens")
    wait_was, bambu_cam.AGENT_WAIT = bambu_cam.AGENT_WAIT, 0.3
    try:
        link = bambu_cam.AgentLink(name)
        reply = link.call("print_status", {})
    finally:
        bambu_cam.AGENT_WAIT = wait_was
        server.close()
    check(texts(reply) == bambu_cam.AGENT_SLOW and reply.get("isError"), f"no answer: the agent learns it ({reply})")
    check(link.socket is None, "no answer: the next call connects again")
    print("OK: relay with a slow app")


# ---------- the app ----------

def wait(ok, what, seconds=10):
    end = time.monotonic() + seconds
    while not ok():
        if time.monotonic() > end:
            raise SystemExit(f"FAIL: {what}")
        tl.QAPP.processEvents()
        time.sleep(0.02)


def start():
    bambu_cam.Stream.start = bambu_cam.Status.start = lambda self: None  # no printer
    app = bambu_cam.App(tl.QAPP, {"ip": SECRETS[0], "access_code": SECRETS[1], "model": "p1"})
    app.clock.stop()
    return app


def stop(app):
    app.shutdown()
    tl.QAPP.aboutToQuit.disconnect(app.shutdown)


def can_connect():
    probe = bambu_cam.QLocalSocket()
    probe.connectToServer(bambu_cam.agent_socket_name())
    ok = probe.waitForConnected(300)
    probe.abort()
    return ok


def relay_and_app():
    stored = bambu_cam.QSettings("bambu-cam", "widget")
    stored.clear()
    app = start()
    w = app.widget
    app.set_alerts(False)  # the user turned off Bambu Cam's own alerts, which also keep the status connection
    check(not app.agent_on and not app.agent_pictures and not can_connect(), "off by default: nothing listens")
    check(not w.keep_status, "off: no status connection for the agent")
    app.set_agent_pictures(True)
    check(not app.agent_pictures, "pictures need the connection first")
    app.set_agent(True)
    check(app.agent.isListening() and w.keep_status, "on: it listens and keeps the status connection")
    check(stored.value("agent", type=bool), "the choice is saved")
    w.printer, w.data, w.link = dict(PRINTING), True, "live"

    relay = Relay([sys.executable, str(APP), "--mcp"])
    relay.hello()
    wait(lambda: app.agent_sessions == 1, "a relay is one session")
    app.state = "live"
    check(w.agents == 1 and app.tray_words() == "Bambu Cam · Live · Agent connected",
          f"the sign and the tooltip: {app.tray_words()}")
    check("An agent is connected" in w.accessibleName(), f"the window says it: {w.accessibleName()}")
    reply = {}
    ask = lambda: reply.update(relay.tool("print_status"))
    t = threading.Thread(target=ask)
    t.start()
    wait(lambda: not t.is_alive(), "the app answers the relay")
    check(facts(reply)["job"] == "Benchy", f"status through the relay: {reply}")

    second = Relay([sys.executable, str(APP), "--mcp"])
    second.hello()
    wait(lambda: app.agent_sessions == 2, "two relays are two sessions")
    check(app.tray_words() == "Bambu Cam · Live · 2 agents connected", "two agents in the tooltip")
    second.end()
    wait(lambda: app.agent_sessions == 1, "a relay that ends is no session")

    sent = []
    app.notify = lambda *a, **k: sent.append(a)
    for state in ("RUNNING", "FINISH"):
        app.on_report({**PRINTING, "gcode_state": state})
    check([a.title for a in app.agent_log.after(0)] == ["Finished"] and not sent,
          "the agent learns of an alert that the user does not get")

    app.set_agent_pictures(True)
    check(w.agent_pictures and w.keep_camera, "pictures on: the camera stays open for the agent")
    app.set_agent(False)
    check(not app.agent_pictures and not stored.value("agent/pictures", type=bool), "off also turns pictures off")
    wait(lambda: app.agent_sessions == 0 and w.agents == 0, "off ends the sessions")
    check(not can_connect() and not w.keep_status and not app.agent_log.after(0), "off: nothing listens, nothing kept")
    check("Agent" not in app.tray_words(), "no agent words in the tooltip")
    reply.clear()
    t = threading.Thread(target=ask)
    t.start()
    wait(lambda: not t.is_alive(), "the relay answers while the connection is off")
    check(texts(reply) == bambu_cam.AGENT_OFF, f"off: {reply}")
    relay.end()
    stop(app)
    print("OK: relay and app")


def app_view():
    """What the app gives an agent: only current facts and a picture from a live camera, and a new picture for
    an alert also while no agent is connected and Print alerts is off."""
    app = start()
    w = app.widget
    app.set_alerts(False)
    app.set_agent(True)
    app.set_agent_pictures(True)
    check(not w.keep_camera, "no session, no print: the camera can close")
    w.printer, w.data = dict(PRINTING), False
    check(app.agent_view().report is None, "the printer link is lost: no old facts")
    w.data = True
    check(app.agent_view().report == PRINTING, "a current report")
    app.on_report({**PRINTING, "gcode_state": "RUNNING"})
    check(w.keep_camera and w.stream is not None, "a print: the camera stays open, so an agent alert has a new picture")
    app.jpg = JPG
    w.link = "lost"
    check(app.agent_view().jpg is None, "the camera is not live: no old picture")
    w.link = "live"
    check(app.agent_view().jpg == JPG, "a live camera: the newest picture")
    app.on_report({**PRINTING, "gcode_state": "FINISH"})
    check(not w.keep_camera, "the print ended: the camera can close")
    app.set_agent(False)
    stop(app)
    print("OK: app view")


if __name__ == "__main__":
    if sys.argv[1:]:
        relay_without_app(sys.argv[1:])
        sys.exit(0)
    test_status()
    test_alerts()
    test_timelapses()
    test_picture()
    test_read_only()
    test_mcp()
    relay_without_app([sys.executable, str(APP), "--mcp"])
    relay_slow_app()
    relay_and_app()
    app_view()
