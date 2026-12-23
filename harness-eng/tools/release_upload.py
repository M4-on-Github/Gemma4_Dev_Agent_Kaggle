"""Upload archive_pack.py output as assets of one GitHub release, then check every asset is there at the right size.

  python3 release_upload.py --dir PIECES --repo OWNER/NAME --tag archive-2026-12-22 --token-file FILE [--check-only]

The token file holds one fine-grained token with Contents: read and write on that repo; it is read, never printed.
Creates the release if it is missing. Uploads only the assets that are missing or the wrong size, so a rerun resumes.
Assets: every <unit>.tar.zst.NNN, <unit>.index.tsv, <unit>.secret-hits.txt, and SHA256SUMS.
"""
import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.github.com"


def call(method, url, token, body=None, headers=None, data=None):
    h = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "archive-uploader"}
    h.update(headers or {})
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=h)
    with urllib.request.urlopen(req, timeout=3600) as r:
        txt = r.read()
        return json.loads(txt) if txt else None


def assets_of(rel, token):
    out, page = {}, 1
    while True:
        got = call("GET", f"{API}/repos/{rel['_repo']}/releases/{rel['id']}/assets?per_page=100&page={page}", token)
        for a in got:
            out[a["name"]] = a
        if len(got) < 100:
            return out
        page += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--token-file", required=True, type=Path)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()
    token = a.token_file.read_text().strip()
    files = sorted(p for p in a.dir.iterdir() if p.is_file() and (
        ".tar.zst." in p.name or p.name.endswith((".index.tsv", ".secret-hits.txt")) or p.name == "SHA256SUMS"))
    try:
        rel = call("GET", f"{API}/repos/{a.repo}/releases/tags/{a.tag}", token)
    except urllib.error.HTTPError as e:
        if e.code != 404 or a.check_only:
            sys.exit(f"release lookup failed: HTTP {e.code}")
        rel = call("POST", f"{API}/repos/{a.repo}/releases", token,
                   {"tag_name": a.tag, "name": a.tag, "draft": False, "prerelease": False,
                    "body": "Archive of the cluster copy; see harness-eng/archive/README.md for what each unit holds "
                            "and how to restore it."})
        print(f"created release {a.tag}")
    rel["_repo"] = a.repo
    have = assets_of(rel, token)
    base = rel["upload_url"].split("{")[0]
    todo = [p for p in files if p.name not in have or have[p.name]["size"] != p.stat().st_size]
    print(f"{len(files)} assets wanted, {len(files) - len(todo)} already there, {len(todo)} to upload", flush=True)
    for p in [] if a.check_only else todo:
        if p.name in have:
            call("DELETE", f"{API}/repos/{a.repo}/releases/assets/{have[p.name]['id']}", token)
        with open(p, "rb") as fh:
            call("POST", f"{base}?name={urllib.parse.quote(p.name)}", token, data=fh,
                 headers={"Content-Type": "application/octet-stream", "Content-Length": str(p.stat().st_size)})
        print(f"uploaded {p.name} ({p.stat().st_size / 1e6:.1f} MB)", flush=True)
    have = assets_of(rel, token)
    bad = [p.name for p in files if p.name not in have or have[p.name]["size"] != p.stat().st_size]
    print(f"check: {len(files) - len(bad)}/{len(files)} assets present at the right size" + (f"; missing {bad}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
