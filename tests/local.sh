#!/bin/bash
# A dry run of the publish workflow on this machine: a fresh clone of the working tree's HEAD, the same Python and
# the same pinned fdroidserver in a container, tools/make.sh as the workflow runs it, and a throwaway repository key.
# The site is left in $OUT/site (default: a new temporary folder). Needs docker and an Android SDK in ANDROID_HOME.
#   tests/local.sh [apps.yml to use, default tests/apps.glance-first-key.yml]
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"; [ -d "$SDK/build-tools" ] || { echo "no Android SDK at $SDK" >&2; exit 1; }
OUT="${OUT:-$(mktemp -d)}"; mkdir -p "$OUT"
rm -rf "$OUT/clone"; git clone -q "$HERE" "$OUT/clone"
CONFIG="${1:-tests/apps.glance-first-key.yml}"
docker build -q -t etesian-apps-dryrun "$HERE/tests" >/dev/null
docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp/home -e ANDROID_HOME=/sdk -e APPS_CONFIG="$CONFIG" \
    -e GITHUB_TOKEN="${GITHUB_TOKEN:-}" -v "$SDK:/sdk:ro" -v "$OUT/clone:/w" -w /w etesian-apps-dryrun bash -euo pipefail -c '
    mkdir -p $HOME; python3 -m venv /tmp/venv; . /tmp/venv/bin/activate
    pip install --quiet --require-hashes -r tools/requirements.txt
    export REPO_KEYSTORE_PASS=throwaway-key
    keytool -genkeypair -keystore /tmp/k.p12 -storetype PKCS12 -alias repo -keyalg RSA -keysize 4096 -validity 30 \
        -dname "CN=throwaway" -storepass "$REPO_KEYSTORE_PASS" >/dev/null 2>&1
    export REPO_KEYSTORE="$(base64 -w0 /tmp/k.p12)"
    tools/make.sh'
rm -rf "$OUT/site"; mv "$OUT/clone/site" "$OUT/site"; echo "site: $OUT/site"
