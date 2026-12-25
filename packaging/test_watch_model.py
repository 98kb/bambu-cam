"""Test the user's own model of the print watcher against a local server.

BAMBU_CAM_OLLAMA=<model> also asks a real Ollama server on this computer.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_watch_model.py
"""
import base64
import http.server
import json
import os
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_timelapse as tl  # noqa: E402  (its folders and helpers)

bambu_cam, check = tl.bambu_cam, tl.check
OwnModel, NoAnswer = bambu_cam.OwnModel, bambu_cam.NoAnswer
JPG = b"\xff\xd8 a picture"


class Server(http.server.ThreadingHTTPServer):
    """An OpenAI-compatible server that gives one fixed answer."""

    def __init__(self, text="NONE", status=200, body=None, headers=(), delay=0, drip=False):
        super().__init__(("127.0.0.1", 0), Handler)
        self.answer = json.dumps({"choices": [{"message": {"content": text}}]}) if body is None else body
        self.status, self.headers, self.delay, self.drip = status, headers, delay, drip
        self.requests = []
        self.address = f"http://127.0.0.1:{self.server_address[1]}"
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def handle_error(self, *_):
        """The app closed the connection."""


class Handler(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        s = self.server
        s.requests.append((self.path, dict(self.headers), self.rfile.read(int(self.headers["Content-Length"]))))
        time.sleep(s.delay)
        self.send_response(s.status)
        for name, value in s.headers:
            self.send_header(name, value)
        self.end_headers()
        for i in range(0, len(s.answer), 1 if s.drip else len(s.answer)):
            self.wfile.write(s.answer[i:i + (1 if s.drip else len(s.answer))].encode())
            time.sleep(0.2 if s.drip else 0)

    def log_message(self, *_):
        pass


def reason(call):
    """Why the call gave no answer."""
    try:
        result = call()
    except NoAnswer as e:
        return str(e)
    raise SystemExit(f"FAIL: an answer: {result}")


def ask(server, key="", model="m"):
    return OwnModel(server.address, model, key)(JPG)


def names(**hosts):
    """Resolve invented names. The value is the address of each lookup in turn; the last one stays."""
    real = socket.getaddrinfo

    def lookup(host, port, *args, **kwargs):
        ips = hosts.get(host.replace(".", "_"))
        if ips is None:
            return real(host, port, *args, **kwargs)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in (ips.pop(0) if len(ips) > 1 else ips[0])]

    bambu_cam.socket.getaddrinfo = lookup
    return lambda: setattr(bambu_cam.socket, "getaddrinfo", real)


def test_request():
    server = Server()
    check(ask(server, key="secret", model="qwen") == "good", "NONE is not good")
    path, headers, body = server.requests[0]
    body = json.loads(body)
    text, image = body["messages"][0]["content"]
    check(path == "/v1/chat/completions" and set(body) == {"model", "messages", "reasoning_effort"} and body["model"] == "qwen", f"{path} {body}")
    check(image["image_url"]["url"] == "data:image/jpeg;base64," + base64.b64encode(JPG).decode(), "the picture")
    check(text["text"] == bambu_cam.PROMPT and headers["Authorization"] == "Bearer secret", f"headers: {headers}")
    ask(server)
    check("Authorization" not in server.requests[1][1], "a key header without a key")


def test_address():
    for text, path in (("127.0.0.1", "/v1"), ("http://a/", "/v1"), ("https://a/v1/", "/v1"), ("https://a/v1beta/openai", "/v1beta/openai"),
                       ("https://a/v1/chat/completions", "/v1")):
        check(OwnModel(text, "m").path == path + "/chat/completions", f"{text}: {OwnModel(text, 'm').path}")
    for bad in ("ftp://a", "http://", "http://user@a", "http://a?x=1", "http://a:x", "http://a b", "http://[::1"):
        check(reason(lambda: OwnModel(bad, "m")) == "The address is not valid.", bad)
    check("Enter" in reason(lambda: OwnModel("http://a", "")), "no model name")
    check("secret" not in reason(lambda: OwnModel("http://a", "m", "secret\nX: 1")), "the key is in the reason")


def test_answers():
    for text, wanted in (("SPAGHETTI.", "spaghetti"), ("none", "good"), (" **Detached**\n", "detached")):
        check(ask(Server(text)) == wanted, text)
    for text in ("No spaghetti is visible", "NONE or SPAGHETTI", "", None, "Yes", ["NONE"]):
        check("answer" in reason(lambda: ask(Server(text))), f"accepted: {text}")


def test_reasoning():
    """A server that does not know the field gets the request without it, from then on."""
    server = Server(status=400, body="{}")
    source = OwnModel(server.address, "m")
    check(reason(lambda: source(JPG)) == "127.0.0.1 says: error 400", "an error without the field")
    reason(lambda: source(JPG))
    check(["reasoning_effort" in json.loads(body) for _, _, body in server.requests] == [True, False, False], "the requests")


def test_failures():
    error = {"error": {"message": "model 'm' not found\nkey sk-1 used"}}
    check(reason(lambda: ask(Server(status=404, body=json.dumps(error)), key="sk-1"))
          == "127.0.0.1 says: model 'm' not found key … used", "the message of the server")
    check(reason(lambda: ask(Server(status=401, body="<html>"))) == "127.0.0.1 says: error 401", "no message")
    for body in ("<html>", "[" * 200000, "[]", '{"choices": []}', '{"choices": [{"message": null}]}'):
        check("OpenAI" in reason(lambda: ask(Server(body=body))), body)
    with socket.create_server(("127.0.0.1", 0)) as s:
        port = s.getsockname()[1]
    check(reason(lambda: OwnModel(f"http://127.0.0.1:{port}", "m")(JPG)).startswith("no connection to 127.0.0.1"), "refused")
    check(reason(lambda: OwnModel("http://nothing.invalid", "m")(JPG)) == "nothing.invalid was not found.", "no such name")

    limit, bambu_cam.ANSWER_LIMIT = bambu_cam.ANSWER_LIMIT, 0.5
    try:
        for slow in (Server(delay=3), Server(drip=True)):
            start = time.monotonic()
            check(reason(lambda: ask(slow)) == "127.0.0.1 did not answer in time.", "a slow server")
            check(time.monotonic() - start < 2, "the limit is late")
    finally:
        bambu_cam.ANSWER_LIMIT = limit

    source = OwnModel(Server(delay=5).address, "m")
    threading.Timer(0.3, source.stop).start()
    start = time.monotonic()
    reason(lambda: source(JPG))
    check(time.monotonic() - start < 2, "stop does not end a check")


def test_home():
    for ip in ("127.0.0.1", "::1", "10.1.2.3", "172.31.0.1", "192.168.1.5", "169.254.1.1", "fe80::1%eth0", "fd00::1", "::ffff:192.168.1.5"):
        check(bambu_cam.at_home(ip), f"{ip} is not at home")
    for ip in ("8.8.8.8", "100.64.0.1", "172.32.0.1", "0.0.0.0", "2606:4700::1", "::ffff:8.8.8.8"):
        check(not bambu_cam.at_home(ip), f"{ip} is at home")


def test_internet():
    """203.0.113.0/24 is for documentation: a connection to it would only time out."""
    connected, real = [], socket.socket.connect
    socket.socket.connect = lambda s, address: (connected.append(address), real(s, address))[1]
    restore = names(out_test=[["203.0.113.9"]], mixed_test=[["192.168.1.5", "203.0.113.9"]])
    try:
        for host in ("out.test", "mixed.test"):
            check("https://" in reason(lambda: OwnModel(f"http://{host}", "m", hosts=[host])(JPG)), f"HTTP to {host}")
            try:
                OwnModel(f"https://{host}", "m", hosts=["other.test"])(JPG)
                check(False, "no confirmation")
            except bambu_cam.Unconfirmed as e:
                check(e.host == host, f"asks for {e.host}")
        check(connected == [], f"a connection before the confirmation: {connected}")
    finally:
        restore()
        socket.socket.connect = real


def test_localhost():
    """A hosts file can give only ::1, where Ollama does not listen."""
    server = Server()
    restore = names(localhost=[["127.0.0.2"]])
    try:
        check(OwnModel(f"localhost:{server.server_address[1]}", "m")(JPG) == "good", "no answer")
    finally:
        restore()


def test_no_detour():
    """A second name lookup, a proxy and a redirect do not lead a picture elsewhere."""
    server, other = Server(), Server()
    port = server.server_address[1]
    restore = names(home_test=[["127.0.0.1"], ["203.0.113.9"]])
    os.environ.update(http_proxy=other.address, HTTP_PROXY=other.address, all_proxy=other.address)
    try:
        check(OwnModel(f"http://home.test:{port}", "m")(JPG) == "good", "no answer")
        check(server.requests[0][1]["Host"] == f"home.test:{port}", "the host name is not in the request")
        moved = Server(status=307, headers=[("Location", other.address + "/v1/chat/completions")])
        check("another address" in reason(lambda: ask(moved)), "a redirect")
        check(other.requests == [], "the picture went to another server")
    finally:
        restore()
        for name in ("http_proxy", "HTTP_PROXY", "all_proxy"):
            os.environ.pop(name, None)


def test_tls():
    """HTTPS checks the certificate: this one is made by the test."""
    import ssl
    cert, key = tl.TMP / "own.pem", tl.TMP / "own.key"
    tl.subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1", "-subj", "/CN=localhost",
                       "-addext", "subjectAltName=DNS:localhost", "-keyout", key, "-out", cert],
                      check=True, stderr=tl.subprocess.DEVNULL)
    server = Server()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    port, real = server.server_address[1], ssl.create_default_context
    restore = names(localhost=[["127.0.0.1"]], other_test=[["127.0.0.1"]])
    try:
        check("certificate" in reason(lambda: OwnModel(f"https://localhost:{port}", "m")(JPG)), "an unknown certificate")
        ssl.create_default_context = lambda: real(cafile=cert)
        check(OwnModel(f"https://localhost:{port}", "m")(JPG) == "good", "a good certificate")
        check("certificate" in reason(lambda: OwnModel(f"https://other.test:{port}", "m")(JPG)), "the certificate of another host")
        check(len(server.requests) == 1, "a request before the certificate check")
    finally:
        ssl.create_default_context = real
        restore()


def test_settings():
    path = bambu_cam.WATCHER
    empty = bambu_cam.load_watcher()
    check((empty["source"], empty["detector_interval"], empty["own_interval"], empty["hosts"]) == ("", 30, 120, []), f"{empty}")
    check(bambu_cam.make_source(empty) is None, "a source without settings")
    saved = {**empty, "source": "own", "address": "https://a", "model": 'x "ü" 🤖', "key": "k", "own_interval": 10, "hosts": ["a"]}
    bambu_cam.save_watcher(saved)
    check(bambu_cam.load_watcher() == saved, f"{bambu_cam.load_watcher()}")
    check(bambu_cam.WINDOWS or path.stat().st_mode & 0o777 == 0o600, "other users can read the key")
    source = bambu_cam.make_source(saved)
    check(source.hosts == ["a"] and source.key == "k", "the source has other settings")
    path.write_text('source = "x"\nown_interval = 1\nhosts = "a"\nkey = 5\n')
    check(bambu_cam.load_watcher() == empty, "values that are not valid")
    path.write_text("nonsense")
    check(bambu_cam.load_watcher() == empty, "a file that is not TOML")
    path.unlink()


def test_ollama():
    model = os.environ["BAMBU_CAM_OLLAMA"]
    print("   the drawn picture:", OwnModel("localhost:11434", model)(bambu_cam.test_picture()))
    print("   a wrong name:", reason(lambda: OwnModel("localhost:11434", "no-such-model")(bambu_cam.test_picture())))


TESTS = [test_request, test_address, test_answers, test_reasoning, test_failures, test_home, test_internet, test_localhost, test_no_detour, test_tls,
         test_settings, *([test_ollama] if os.environ.get("BAMBU_CAM_OLLAMA") else [])]


def main():
    try:
        for test in TESTS:
            test()
            print(f"OK: {test.__name__.removeprefix('test_').replace('_', ' ')}")
    finally:
        shutil.rmtree(tl.TMP, ignore_errors=True)


if __name__ == "__main__":
    main()
