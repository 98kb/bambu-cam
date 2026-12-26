#!/usr/bin/env bash
# Make the key that signs the nightly apt files. The owner runs this once.
# The private key goes only into the secret NIGHTLY_SIGNING_KEY of the GitHub environment nightly,
# which only main can use. The public keyring goes to docs/bambu-cam-nightly.gpg, for users.
# Usage: nightly-key.sh   (needs gpg, and gh signed in as an admin of the repository)
set -euo pipefail
REPO=98kb/bambu-cam
KEYRING="$(cd "$(dirname "$0")/../.." && pwd)/docs/bambu-cam-nightly.gpg"
for tool in gpg gh; do
  command -v "$tool" > /dev/null || { echo "$tool is missing: install it first" >&2; exit 1; }
done
[ ! -e "$KEYRING" ] || { echo "$KEYRING exists: the nightly key is already made" >&2; exit 1; }

# Nobody types a passphrase at night, so the key has none. It lives here only until the script ends.
GNUPGHOME="$(mktemp -d)"
export GNUPGHOME
trap 'gpgconf --kill gpg-agent; rm -rf "$GNUPGHOME"' EXIT
gpg --batch --quiet --passphrase '' --quick-gen-key "Bambu Cam Nightly" ed25519 sign never
KEY="$(gpg --list-keys --with-colons | awk -F: '$1 == "fpr" { print $10; exit }')"

# Only a workflow on main can read the secret.
gh api -X PUT "repos/$REPO/environments/nightly" -F 'deployment_branch_policy[protected_branches]=false' \
  -F 'deployment_branch_policy[custom_branch_policies]=true' > /dev/null
POLICIES="repos/$REPO/environments/nightly/deployment-branch-policies"
BRANCHES="$(gh api "$POLICIES" --jq '.branch_policies[].name')"
grep -qx main <<< "$BRANCHES" || gh api -X POST "$POLICIES" -f name=main -f type=branch > /dev/null
gpg --armor --export-secret-keys "$KEY" | gh secret set NIGHTLY_SIGNING_KEY --env nightly -R "$REPO"

gpg --export "$KEY" > "$KEYRING"
echo "Nightly key: $KEY"
echo "Now commit docs/bambu-cam-nightly.gpg"
