#!/usr/bin/env python3
"""Stages the Etesian app repository's APKs from the apps' GitHub releases, for `fdroid update` to index.

  build.py state   prints a hash of everything the repository is made from (sources, texts, the releases on offer),
                   without downloading: the workflow publishes only when it differs from the published one
  build.py fetch   downloads the newest releases of each app into repo/, each checked: its .sha256 when the release
                   has one, its package name, and its signer against the Etesian app key
  build.py obtainium   prints obtainium.json: the apps that have a release, for Obtainium to follow on GitHub
  build.py page    writes site/index.html, the page with the buttons that add the apps
  build.py check   after `fdroid update`: the signed index is there and lists exactly what was staged

Every refusal stops the run: a repository is published whole or not at all.
"""
import argparse
import calendar
import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def die(msg):
    sys.exit(f"build.py: {msg}")


def load(path):
    c = yaml.safe_load(pathlib.Path(path).read_text())
    key = str(c.get("app_key_sha256", "")).lower().replace(":", "")
    if not HEX64.match(key):
        die(f"{path}: app_key_sha256 is not set. Put the SHA-256 of the Etesian app key's certificate there: "
            "`apksigner verify --print-certs` on an app it signed prints it as the signer's SHA-256 digest.")
    c["app_key_sha256"] = key
    c["retired_signers"] = [str(s).lower().replace(":", "") for s in c.get("retired_signers") or []]
    for s in c["retired_signers"]:
        if not HEX64.match(s) or s == key:
            die(f"{path}: retired signer {s} is not a SHA-256, or is the app key itself")
    seen = set()
    for a in c.get("apps") or []:
        if not re.match(r"^[A-Za-z0-9_.]+$", a.get("package", "")) or not re.match(r"^[\w.-]+/[\w.-]+$", a.get("github", "")):
            die(f"{path}: an app needs a package and a github owner/repo: {a}")
        if a["package"] in seen:
            die(f"{path}: {a['package']} is listed twice")
        seen.add(a["package"])
        a["repository"] = a.get("repository", True) is not False
        a["signer"] = str(a.get("signer", key)).lower().replace(":", "")
        if not HEX64.match(a["signer"]) or a["signer"] in c["retired_signers"]:
            die(f"{path}: the signer of {a['package']} is not a SHA-256, or is a retired one")
        if not a.get("name"):
            die(f"{path}: {a['package']} needs a name")
        if not (ROOT / "metadata" / f"{a['package']}.yml").is_file():
            die(f"metadata/{a['package']}.yml is missing: an app is not listed without its texts")
        a["keep"] = int(a.get("keep", c.get("keep", 3)))
        if a["keep"] < 1:
            die(f"{path}: keep must be 1 or more for {a['package']}")
    return c


def get(url, binary=False):
    req = urllib.request.Request(url, headers={"User-Agent": "etesian-apps", "Accept": "application/octet-stream" if binary else "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith(API):
        req.add_header("Authorization", f"Bearer {token}")
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except Exception as e:  # GitHub answers 502/503 now and then: three tries, then the run fails
            if attempt == 3:
                die(f"{url}: {e}")
            time.sleep(attempt * 10)


def listing(app, fresh):
    """GitHub's list of the app's releases. state asks for it, and the later steps of the same run read what it got."""
    kept = ROOT / ".cache" / "releases" / f"{app['package']}.json"
    if fresh or not kept.is_file():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(get(f"{API}/repos/{app['github']}/releases?per_page=30"))
    return json.loads(kept.read_text())


def releases(app, fresh=False):
    """The app's published releases that hold an APK, newest first."""
    out = []
    for r in listing(app, fresh):
        if r.get("draft") or r.get("prerelease"):
            continue
        assets = {a["name"]: a for a in r.get("assets", [])}
        apks = [n for n in assets if n.endswith(".apk")]
        if not apks:
            continue
        if not app["repository"]:
            out.append({"tag": r["tag_name"], "published": r["published_at"]})
            continue
        if len(apks) > 1:
            die(f"{app['github']} {r['tag_name']} has more than one .apk: {sorted(apks)}")
        apk = assets[apks[0]]
        sha = assets.get(apks[0] + ".sha256")
        out.append({"tag": r["tag_name"], "published": r["published_at"], "name": apk["name"], "size": apk["size"],
                    "updated": apk["updated_at"], "url": apk["browser_download_url"],
                    "sha_url": sha["browser_download_url"] if sha else None})
    out.sort(key=lambda r: r["published"], reverse=True)
    return out


def tool(name):
    home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if not home:
        die("ANDROID_HOME is not set (apksigner and aapt2 come from the Android SDK's build-tools)")
    versions = sorted((p for p in pathlib.Path(home, "build-tools").iterdir() if (p / name).exists()),
                      key=lambda p: [int(x) if x.isdigit() else 0 for x in re.split(r"[.-]", p.name)])
    if not versions:
        die(f"no {name} under {home}/build-tools")
    return str(versions[-1] / name)


def signer(apk):
    """The SHA-256 of the one certificate Android takes as the APK's signer (after a key rotation, the new key)."""
    out = subprocess.run([tool("apksigner"), "verify", "--print-certs", str(apk)], capture_output=True, text=True)
    if out.returncode != 0:
        die(f"{apk.name} does not verify: {out.stderr.strip() or out.stdout.strip()}")
    # "Signer #1 certificate …" up to build-tools 36, "V3.0 Signer: certificate …" from 37
    found = set(re.findall(r"^(?:Signer #\d+|V[\d.]+ Signer[^:]*:?) certificate SHA-256 digest: ([0-9a-f]{64})$", out.stdout, re.M))
    if len(found) != 1:
        die(f"{apk.name} has {len(found)} signers; exactly one is accepted")
    return found.pop()


def package(apk):
    out = subprocess.run([tool("aapt2"), "dump", "packagename", str(apk)], capture_output=True, text=True)
    if out.returncode != 0:
        die(f"{apk.name}: {out.stderr.strip()}")
    return out.stdout.strip()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def tree_hash(h, path):
    for p in sorted(path.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            h.update(str(p.relative_to(ROOT)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())


def cmd_state(c, _):
    h = hashlib.sha256()
    for f in ("apps.yml", "config.yml", "icon.png", "index.html"):
        h.update(f.encode() + b"\0" + hashlib.sha256((ROOT / f).read_bytes()).digest())
    h.update(pathlib.Path(_.config).read_bytes())
    for d in ("metadata", "tools"):
        tree_hash(h, ROOT / d)
    for a in c["apps"]:
        if not a["repository"]:  # only whether there is a release counts, for obtainium.json
            h.update(json.dumps([a["package"], bool(releases(a, fresh=True))]).encode())
            continue
        for r in releases(a, fresh=True)[:a["keep"] + 5]:
            h.update(json.dumps([a["package"], r["tag"], r["name"], r["size"], r["updated"]]).encode())
    print(h.hexdigest())


def cmd_fetch(c, args):
    repo = ROOT / "repo"
    cache = ROOT / ".cache"
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir()
    cache.mkdir(exist_ok=True)
    staged, names = [], set()
    for a in c["apps"]:
        if not a["repository"]:
            continue
        kept = 0
        for r in releases(a):
            if kept == a["keep"]:
                break
            if "/" in r["name"] or r["name"] in names:
                die(f"{a['github']} {r['tag']}: the file name {r['name']} is unusable or already taken by another app")
            f = cache / f"{a['package']}-{r['tag']}-{r['size']}.apk"
            if not f.exists():
                tmp = f.with_suffix(".part")
                tmp.write_bytes(get(r["url"], binary=True))
                tmp.rename(f)
            digest = sha256(f)
            if r["sha_url"]:
                want = get(r["sha_url"], binary=True).decode().split()[0].lower()
                if want != digest:
                    f.unlink()
                    die(f"{a['github']} {r['tag']}: {r['name']} is {digest}, its .sha256 says {want}")
            who = signer(f)
            if who in c["retired_signers"]:
                # Releases are read newest first and a key is retired once: everything older is signed by it too.
                print(f"left out: {a['package']} {r['tag']} and older, signed by a retired key ({who[:16]}…)")
                break
            if who != a["signer"]:
                die(f"{a['github']} {r['tag']}: {r['name']} is signed by {who}, not by {a['signer']}")
            pkg = package(f)
            if pkg != a["package"]:
                die(f"{a['github']} {r['tag']}: {r['name']} is {pkg}, not {a['package']}")
            dst = repo / r["name"]
            shutil.copyfile(f, dst)
            when = calendar.timegm(time.strptime(r["published"], "%Y-%m-%dT%H:%M:%SZ"))
            os.utime(dst, (when, when))  # fdroid update --use-date-from-apk: an app's dates are its releases' dates
            names.add(r["name"])
            staged.append({"package": pkg, "tag": r["tag"], "name": r["name"], "sha256": digest, "signer": who})
            kept += 1
            print(f"staged: {pkg} {r['tag']} ({r['size'] // 1024 // 1024} MB)")
        if kept == 0:
            print(f"notice: {a['package']} has no release signed by the app key yet; it is not listed")
    total = sum(p.stat().st_size for p in repo.glob("*.apk"))
    if total > 900 * 1024 * 1024:
        die(f"the APKs are {total // 1024 // 1024} MB: GitHub Pages holds 1 GB. Lower keep in apps.yml.")
    for p in repo.glob("*.apk"):
        if p.stat().st_size > 95 * 1024 * 1024:
            die(f"{p.name} is over 95 MB: GitHub Pages takes no file over 100 MB")
    (ROOT / ".cache" / "staged.json").write_text(json.dumps(staged, indent=1))


def cmd_obtainium(c, _):
    print(json.dumps(obtainium(c), indent=1))


def obtainium(c):
    """The format of Obtainium's own export: it fills in all that is not said here when it first looks at an app."""
    apps = []
    for a in c["apps"]:
        if not releases(a):
            continue
        settings = {"includePrereleases": False}
        if a.get("apk_filter"):
            settings["autoApkFilterByArch"] = True
        apps.append({"id": a["package"], "url": f"https://github.com/{a['github']}", "author": a["github"].split("/")[0],
                     "name": a["name"], "additionalSettings": json.dumps(settings)})
    return {"apps": apps}


def cmd_page(c, args):
    """index.html with the apps that can be had now, and the address, the key and the links of the two buttons."""
    if not HEX64.match(args.fingerprint):
        die("page needs --fingerprint, the SHA-256 of the repository key")
    repo = yaml.safe_load((ROOT / "config.yml").read_text())["repo_url"]
    listed, rows = obtainium(c)["apps"], []
    for a in listed:
        meta = ROOT / "metadata" / f"{a['id']}.yml"
        text = yaml.safe_load(meta.read_text())["Summary"]
        where = "" if next(x for x in c["apps"] if x["package"] == a["id"])["repository"] else " Obtainium only: too large for the F-Droid repository."
        rows.append(f'<li><img src="icons/{a["id"]}.png" alt=""><span><b><a href="{a["url"]}">{html.escape(a["name"])}</a></b>'
                    f'<small>{html.escape(text)}.{where}</small></span></li>')
    packed = json.dumps(listed, separators=(",", ":"))
    page = (ROOT / "index.html").read_text()
    for name, value in {"REPO": repo, "FINGERPRINT": args.fingerprint, "APPS": "\n".join(rows),
                        "FDROID": f"https://fdroid.link/#{repo}?fingerprint={args.fingerprint}",
                        "OBTAINIUM": "obtainium://apps/" + urllib.parse.quote(packed, safe="")}.items():
        page = page.replace("{{%s}}" % name, value)
    site = ROOT / "site"
    (site / "icons").mkdir(parents=True, exist_ok=True)
    for a in listed:
        shutil.copyfile(ROOT / "metadata" / a["id"] / "en-US" / "icon.png", site / "icons" / f"{a['id']}.png")
    (site / "index.html").write_text(page)


def cmd_check(c, args):
    repo = ROOT / "repo"
    staged = json.loads((ROOT / ".cache" / "staged.json").read_text())
    for f in ("entry.jar", "index-v2.json", "index-v1.jar"):
        if not (repo / f).is_file():
            die(f"fdroid update made no repo/{f}")
    out = subprocess.run(["jarsigner", "-verify", "-strict", str(repo / "entry.jar")], capture_output=True, text=True)
    # the repository key is self-signed, as every F-Droid repository's is: clients pin its fingerprint
    if "jar verified" not in out.stdout:
        die(f"entry.jar does not verify: {out.stdout.strip()} {out.stderr.strip()}")
    index = json.loads((repo / "index-v2.json").read_text())
    listed = {}
    for pkg, p in index.get("packages", {}).items():
        for v in p.get("versions", {}).values():
            listed[v["file"]["name"].lstrip("/")] = (pkg, v["file"]["sha256"], v["manifest"]["signer"]["sha256"])
    want = {s["name"]: (s["package"], s["sha256"], [s["signer"]]) for s in staged}
    if listed != want:
        die(f"the index does not list exactly what was staged:\n index: {listed}\n staged: {want}")
    entry = json.loads(subprocess.run(["unzip", "-p", str(repo / "entry.jar"), "entry.json"], capture_output=True, text=True, check=True).stdout)
    if entry["index"]["sha256"] != sha256(repo / "index-v2.json"):
        die("entry.json does not pin this index-v2.json")
    print(f"ok: {len(listed)} APKs of {len(index.get('packages', {}))} apps, signed index")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["state", "fetch", "obtainium", "page", "check"])
    ap.add_argument("--config", default=str(ROOT / "apps.yml"))
    ap.add_argument("--fingerprint", default="", help="the repository key's SHA-256, for page")
    args = ap.parse_args()
    {"state": cmd_state, "fetch": cmd_fetch, "obtainium": cmd_obtainium, "page": cmd_page, "check": cmd_check}[args.command](load(args.config), args)
