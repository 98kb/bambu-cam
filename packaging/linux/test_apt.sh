#!/usr/bin/env bash
# Test the apt repository in clean containers: install with the commands of the README, update,
# refuse a changed index, purge. A local server takes the place of GitHub and the website, with
# the same redirects. It uses the packages of two releases, each made by build-deb.sh and apt-repo.sh.
# Run it in a copy of the repository with a throwaway key in docs/bambu-cam.gpg: apt on the
# computers of users would accept a test version that the real key signed.
# Usage: test_apt.sh <folder of the old release> <folder of the new release> [image...]   (needs Docker)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OLD="$(realpath "$1")" NEW="$(realpath "$2")"
shift 2
[ $# -gt 0 ] || set -- ubuntu:22.04 ubuntu:24.04 debian:12 debian:13
TMP="$(mktemp -d)"
NET="bambu-apt-$$"
trap 'docker rm -f "$NET" >/dev/null 2>&1 || true; docker network rm "$NET" >/dev/null 2>&1 || true; rm -rf "$TMP"' EXIT
mkdir "$TMP/www" "$TMP/tls"
cp -r "$OLD" "$TMP/www/old"
cp -r "$NEW" "$TMP/www/new"
cp -r "$NEW" "$TMP/www/changed"
sed -i 's/^Version: .*/Version: 99/' "$TMP/www/changed/Packages"
cp "$ROOT/docs/bambu-cam.gpg" "$TMP/www/"
sed -n '/^   sudo wget .*bambu-cam.gpg/,/^   ```/{/```/d;p}' "$ROOT/README.md" > "$TMP/www/install.sh"
[ "$(wc -l < "$TMP/www/install.sh")" = 3 ]

openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=test -keyout "$TMP/tls/key" -out "$TMP/tls/cert" \
    -addext "subjectAltName=DNS:github.com,DNS:assets.test,DNS:bambu-cam.98kb.dev" 2>/dev/null
cat > "$TMP/tls/server.py" <<'PY'
import http.server, pathlib, ssl
WWW = pathlib.Path("/www")
REPO = "/98kb/bambu-cam/releases/"

class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # as GitHub: keeps connections open

    def do_GET(self):
        path = self.path.partition("?")[0]
        host = self.headers["Host"]
        if host == "github.com" and path.startswith(REPO + "latest/download/"):
            tag = (WWW / "latest").read_text().strip()
            return self.redirect(f"https://github.com{REPO}download/{tag}/{path.rpartition('/')[2]}")
        if host == "github.com" and path.startswith(REPO + "download/"):
            file = path.removeprefix(REPO + "download/")
            if (WWW / file).is_file():
                return self.redirect(f"https://assets.test/{file}?sig=a%2Fb&se=1")
        elif host != "github.com" and (WWW / path[1:]).is_file():
            body = (WWW / path[1:]).read_bytes()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        self.send_error(404)

    def redirect(self, url):
        self.send_response(302)
        self.send_header("Location", url)
        self.send_header("Content-Length", "0")
        self.end_headers()

server = http.server.ThreadingHTTPServer(("", 443), Handler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("/tls/cert", "/tls/key")
server.socket = ctx.wrap_socket(server.socket, server_side=True)
server.serve_forever()
PY
cat > "$TMP/www/client.sh" <<'SH'
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
quiet() { "$@" > /tmp/out 2>&1 < /dev/null || { cat /tmp/out; echo "FAIL: $*"; exit 1; }; }
version() { dpkg-query -W -f '${Version}' bambu-cam; }
is() { [ "$2" = "$3" ] || { cat /tmp/out; echo "FAIL: $1: expected '$3', got '$2'"; exit 1; }; echo "  OK: $1"; }
quiet apt-get update
# only what a default desktop has: Ubuntu has wget but no curl
quiet apt-get install -y --no-install-recommends ca-certificates wget sudo
cp /tls/cert /usr/local/share/ca-certificates/test.crt
quiet update-ca-certificates
mkdir -p /etc/apt/keyrings

echo old > /www/latest
if [ "$1" = commands ]; then
    sed 's/apt install/apt install -y --no-install-recommends/' /www/install.sh > /tmp/install.sh
    quiet bash -e /tmp/install.sh
else
    quiet apt-get install -y --no-install-recommends /www/old/bambu-cam_amd64.deb
fi
is "install by $1" "$(version)" "$OLD_VERSION"
missing="$(find /opt/bambu-cam -name '*.so*' -type f -exec env \
    LD_LIBRARY_PATH=/opt/bambu-cam/python/lib/python3.12/site-packages/PySide6/Qt/lib ldd {} + 2>/dev/null |
    sed -n 's/^\t\(.*\) => not found/\1/p' | sort -u | xargs)"
is "no library is missing" "$missing" ""

echo new > /www/latest
quiet apt-get update
is "apt update gives no warning" "$(grep '^[WE]:' /tmp/out || true)" ""
quiet apt-get upgrade -y
is "update by apt upgrade" "$(version)" "$NEW_VERSION"

echo changed > /www/latest
apt-get update > /tmp/out 2>&1 || true
is "a changed index is refused" "$(apt-cache policy bambu-cam | grep -c ' 99 ' || true)" 0

quiet apt-get purge -y bambu-cam
is "purge removes the repository" "$(ls /etc/apt/sources.list.d/bambu-cam.list /etc/apt/keyrings/bambu-cam.gpg 2>/dev/null || true)" ""
SH

docker network create "$NET" >/dev/null
docker run -d --name "$NET" --network "$NET" --network-alias github.com --network-alias assets.test \
    --network-alias bambu-cam.98kb.dev -v "$TMP/www:/www:ro" -v "$TMP/tls:/tls:ro" \
    python:3.12-slim python /tls/server.py >/dev/null
for image; do
    for way in commands download; do
        echo "$image, $way"
        docker run --rm --network "$NET" -v "$TMP/www:/www" -v "$TMP/tls:/tls:ro" \
            -e OLD_VERSION="$(dpkg-deb -f "$OLD/bambu-cam_amd64.deb" Version)" \
            -e NEW_VERSION="$(dpkg-deb -f "$NEW/bambu-cam_amd64.deb" Version)" "$image" bash /www/client.sh "$way"
    done
done
echo "OK: all"
