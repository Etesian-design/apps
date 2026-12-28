#!/bin/bash
# Makes the whole site in ./site from the apps' releases: the workflow's one build step, also run as it is by
# tests/local.sh. Needs REPO_KEYSTORE (the repository key, a PKCS12 keystore with the alias "repo", base64) and
# REPO_KEYSTORE_PASS; ANDROID_HOME; and tools/requirements.txt installed. APPS_CONFIG names another apps.yml.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -n "${REPO_KEYSTORE:-}" ] && [ -n "${REPO_KEYSTORE_PASS:-}" ] || { echo "REPO_KEYSTORE and REPO_KEYSTORE_PASS are not set" >&2; exit 1; }
CONFIG="${APPS_CONFIG:-apps.yml}"
STATE="$(python3 tools/build.py state --config "$CONFIG")"
python3 tools/build.py fetch --config "$CONFIG"

trap 'rm -f keystore.p12' EXIT
( umask 077; printf %s "$REPO_KEYSTORE" | base64 -d > keystore.p12 )
chmod 600 config.yml   # fdroid insists, though the passwords are not in it
# The alias must be there: fdroid would otherwise make a key of its own and sign with that.
keytool -list -keystore keystore.p12 -storetype PKCS12 -storepass:env REPO_KEYSTORE_PASS -alias repo >/dev/null ||
    { echo "REPO_KEYSTORE has no key with the alias \"repo\", or the password is wrong" >&2; exit 1; }
python3 tools/fdroid_update.py --use-date-from-apk --pretty
python3 tools/build.py check --config "$CONFIG"

rm -rf site; mkdir site
cp -r repo site/repo
FINGERPRINT="$(keytool -list -keystore keystore.p12 -storetype PKCS12 -storepass:env REPO_KEYSTORE_PASS -alias repo | sed -n 's/.*SHA-256[^:]*: *//p' | tr -d ':' | tr 'A-F' 'a-f')"
python3 tools/build.py obtainium --config "$CONFIG" > site/obtainium.json
python3 tools/build.py page --config "$CONFIG" --fingerprint "$FINGERPRINT"
printf '%s\n' "$STATE" > site/state.txt
echo "repository key SHA-256: $FINGERPRINT"
du -sh site | cut -f1
