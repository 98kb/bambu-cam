"""Test that the relay between an X1 printer and ffmpeg passes data both ways.

With TLS 1.3, the server sends session tickets after the handshake, before ffmpeg asks for
the video. The relay must not wait for data at that point.

Usage: uv run --no-project --with PySide6-Essentials==6.12.1 packaging/test_relay.py   (needs openssl)
"""
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

if sys.platform == "win32":
    os.environ.setdefault("APPDATA", tempfile.gettempdir())
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bambu_cam  # noqa: E402

REQUEST = b"DESCRIBE" + bytes(300_000)  # more than one TLS record and one read


def echo(server, ctx):
    """The printer: sends back what it receives."""
    with ctx.wrap_socket(server.accept()[0], server_side=True) as s:
        while data := s.recv(65536):
            s.sendall(data)


def exchange(ctx, delay):
    """Send REQUEST through the relay, `delay` seconds after the TLS handshake. True when it comes back."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        threading.Thread(target=echo, args=(server, ctx), daemon=True).start()
        printer = bambu_cam.printer_tls(*server.getsockname(), lambda der: None, lambda close: None)
    printer.settimeout(None)
    ffmpeg, client = socket.socketpair()
    threading.Thread(target=bambu_cam.relay, args=(client, printer), daemon=True).start()
    time.sleep(delay)
    with ffmpeg:
        ffmpeg.settimeout(5)
        threading.Thread(target=ffmpeg.sendall, args=(REQUEST,), daemon=True).start()
        received = bytearray()
        try:
            while len(received) < len(REQUEST):
                chunk = ffmpeg.recv(65536)
                if not chunk:
                    return False
                received += chunk
        except TimeoutError:
            return False
        return received == REQUEST


def main():
    with tempfile.TemporaryDirectory() as tmp:
        cert, key = Path(tmp, "cert.pem"), Path(tmp, "key.pem")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                        "-subj", "/CN=test", "-keyout", key, "-out", cert],
                       check=True, stderr=subprocess.DEVNULL)
        for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            ctx.minimum_version = ctx.maximum_version = version
            for delay in (0, 0.5):
                if not exchange(ctx, delay):
                    sys.exit(f"FAIL: {version.name}, request after {delay} s: no answer")
                print(f"OK: {version.name}, request after {delay} s")


if __name__ == "__main__":
    main()
