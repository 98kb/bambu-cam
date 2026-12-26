#!/usr/bin/env bash
# Make the two files that turn a release into an apt repository, next to the package:
# Packages (the index) and InRelease (its signed hashes).
# Usage: apt-repo.sh <folder with bambu-cam_amd64.deb> [keyring]   (needs apt-utils and the signing key)
# The keyring is docs/bambu-cam.gpg, or docs/bambu-cam-nightly.gpg for the nightly build.
set -euo pipefail
KEYRING="$(realpath "${2:-$(dirname "$0")/../../docs/bambu-cam.gpg}")"
NAME="Bambu Cam"
[ "$(basename "$KEYRING")" = bambu-cam-nightly.gpg ] && NAME="Bambu Cam Nightly"
cd "$1"
INDEX="$(mktemp -d)"
trap 'rm -rf "$INDEX"' EXIT

# apt does not remove the "./" from the URL
apt-ftparchive packages bambu-cam_amd64.deb | sed 's|^Filename: \./|Filename: |' > "$INDEX/Packages"
grep -qx 'Filename: bambu-cam_amd64.deb' "$INDEX/Packages"
RELEASE="$(apt-ftparchive -o APT::FTPArchive::Release::Origin="$NAME" \
    -o APT::FTPArchive::Release::Label="$NAME" \
    -o APT::FTPArchive::Release::Architectures=amd64 release "$INDEX")"

# Sign with the key that users have, and check the result as apt does.
KEY="$(gpg --show-keys --with-colons "$KEYRING" | awk -F: '$1 == "fpr" { print $10; exit }')"
gpg --local-user "$KEY" --clearsign --output "$INDEX/InRelease" <<< "$RELEASE"
gpgv --quiet --keyring "$KEYRING" "$INDEX/InRelease"
cp "$INDEX/Packages" "$INDEX/InRelease" .
