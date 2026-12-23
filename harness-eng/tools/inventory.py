"""Map every byte that belongs to this project, in the repo and outside it, before the local copy is deleted.

  python3 -I harness-eng/tools/inventory.py --out <dir>      # run from the repo root; writes inventory.md + .json

One row per unit (a folder or file that is archived, rebuilt or dropped as one piece). Each row: where it is, size,
file count, git state (tracked / untracked / ignored / mixed), category, and how it comes back if deleted.
Names only, never file contents: run ids and our own folder names are printed; nothing below data/raw, the traces
or the task cohorts is listed by name. env/ is sized with du per child, never walked with find.
"""
import argparse
import json
import os
import re
import subprocess
from collections import defaultdict

REPO = os.getcwd()
HOME = os.path.expanduser("~")
DATA = "/data/" + os.path.basename(HOME)

# (prefix, category, how it comes back). First match wins; prefixes are repo-relative unless absolute.
RULES = [
    (".env", "secret", "Kaggle token: keep it yourself or revoke it; never archived"),
    ("harness-eng/runs/", "our-output", "irreplaceable: run results, traces, patches, adapter copies"),
    ("harness-eng/logs/", "our-output", "irreplaceable: SLURM logs"),
    ("harness-eng/teacher/", "our-output", "irreplaceable: graded teacher outputs (training material)"),
    ("harness-eng/adapters/", "our-output", "irreplaceable: LoRA adapters (retrainable only at GPU cost)"),
    ("harness-eng/trees/", "our-output", "tracked configs in git; adapter weights ignored, irreplaceable"),
    ("harness-eng/dist/", "rebuildable", "packer output; rebuilt bit-identical from the committed trees"),
    ("harness-eng/data/", "competition-data", "Kaggle competition download; re-download while the page serves it"),
    ("harness-eng/env/taskenvs", "competition-data", "built from the competition download (build_task_envs)"),
    ("harness-eng/env/", "rebuildable", "Python envs / container, rebuilt from wheelhouse + recorded hashes"),
    ("harness-eng/models/", "public-download", "public Gemma 4 QAT checkpoints; record revision + sha256"),
    ("harness-eng/wheelhouse/", "public-download", "public wheels; names + sha256 are enough"),
    (DATA + "/gemma4-lora/", "our-output", "irreplaceable: adapters, training rows, probe results"),
    (DATA + "/gemma4-31b-it-w4a16", "unclear", "dated 2026-07-20, before this project: probably another project"),
    (DATA + "/gemma4_judge.sif", "unclear", "dated 2026-07-20, before this project: probably another project"),
    (HOME + "/.claude/projects/", "session-record", "my memory + session transcripts (contain trace text)"),
    (HOME + "/.claude/jobs/", "session-record", "session scratch scripts; may belong to other projects"),
    ("Harness_sq.pdf", "kept-out", "your rule: stays uncommitted"),
    ("", "code-doc", "in git"),
]


def classify(path):
    for prefix, cat, how in RULES:
        if path.startswith(prefix):
            return cat, how
    raise AssertionError(path)


def git_lines(*args):
    out = subprocess.run(["git", *args, "-z"], capture_output=True, check=True).stdout
    return [p.decode() for p in out.split(b"\0") if p]


def du(path, count=True):
    """(bytes, files) for a file or folder, apparent size. count=False skips the file walk (env/: files = -1)."""
    if os.path.isfile(path) or os.path.islink(path):
        return os.lstat(path).st_size, 1
    size = int(subprocess.run(["du", "-sb", "--apparent-size", path], capture_output=True, text=True).stdout.split()[0])
    if not count:
        return size, -1
    n = int(subprocess.run(f"find {shq(path)} -type f | wc -l", shell=True, capture_output=True, text=True).stdout)
    return size, n


def shq(s):
    return "'" + s.replace("'", "'\\''") + "'"


def unit_of(rel):
    """Group a repo-relative path into its unit. Deeper splits only where a unit is large or mixed."""
    parts = rel.rstrip("/").split("/")
    if parts[0] != "harness-eng":
        return parts[0]
    if len(parts) < 2:
        return rel
    top = parts[1]
    if top == "runs" and len(parts) > 2:  # group draws of one round: R-057-e4b-vend-d1 -> runs/R-057
        rid = parts[2]
        return "harness-eng/runs/" + (rid[:5] if rid.startswith(("R-", "P-")) else rid)
    if top in ("env", "trees", "adapters") and len(parts) > 2:
        return f"harness-eng/{top}/{parts[2]}"
    return f"harness-eng/{top}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    tracked = git_lines("ls-files")
    untracked = git_lines("ls-files", "-o", "--exclude-standard")
    ignored = git_lines("ls-files", "-o", "-i", "--exclude-standard", "--directory")

    units = defaultdict(lambda: {"bytes": 0, "files": 0, "states": set()})
    for state, paths in (("tracked", tracked), ("untracked", untracked)):
        for p in paths:
            if not os.path.lexists(p):  # tracked but deleted in the worktree
                continue
            u = units[unit_of(p)]
            u["bytes"] += os.lstat(p).st_size
            u["files"] += 1
            u["states"].add(state)
    for p in ignored:  # collapsed: whole ignored folders come back as one entry
        p = p.rstrip("/")
        if os.path.basename(p) == "__pycache__":
            continue
        if p == "harness-eng/env":  # size env per child, never walk it as one
            for c in sorted(os.listdir(p)):
                b, n = du(f"{p}/{c}", count=False)
                u = units[f"{p}/{c}"]
                u["bytes"] += b; u["files"] += n; u["states"].add("ignored")
            continue
        if p == "harness-eng/runs":
            for c in sorted(os.listdir(p)):
                b, n = du(f"{p}/{c}")
                u = units[unit_of(f"{p}/{c}/")]
                u["bytes"] += b; u["files"] += n; u["states"].add("ignored")
            continue
        b, n = du(p)
        u = units[unit_of(p)]
        u["bytes"] += b; u["files"] += n; u["states"].add("ignored")

    outside = [DATA + "/gemma4-lora/" + c for c in sorted(os.listdir(DATA + "/gemma4-lora"))]
    outside += [DATA + "/gemma4-31b-it-w4a16", DATA + "/gemma4_judge.sif"]
    proj = HOME + "/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", REPO)
    outside += [proj + "/memory", proj]
    outside += [HOME + "/.claude/jobs/" + c for c in sorted(os.listdir(HOME + "/.claude/jobs"))]
    for p in outside:
        if not os.path.exists(p):
            continue
        b, n = du(p)
        units[p] = {"bytes": b, "files": n, "states": {"outside-repo"}}
    if proj + "/memory" in units:  # memory is inside proj; report transcripts without it
        m = units[proj + "/memory"]
        units[proj]["bytes"] -= m["bytes"]; units[proj]["files"] -= m["files"]

    rows = []
    for path, u in units.items():
        cat, how = classify(path if path.startswith("/") else path + ("/" if not os.path.isfile(path) else ""))
        st = sorted(u["states"])
        rows.append({"path": path, "bytes": u["bytes"], "files": u["files"],
                     "git": st[0] if len(st) == 1 else "mixed(" + "+".join(st) + ")", "category": cat, "how_back": how})
    rows.sort(key=lambda r: (r["category"], -r["bytes"]))

    os.makedirs(a.out, exist_ok=True)
    json.dump(rows, open(os.path.join(a.out, "inventory.json"), "w"), indent=1)
    tot = defaultdict(lambda: [0, 0])
    for r in rows:
        tot[r["category"]][0] += r["bytes"]; tot[r["category"]][1] += r["files"]
    g = lambda b: f"{b / 1e9:.2f} GB" if b >= 1e8 else f"{b / 1e6:.1f} MB"
    md = ["# Inventory", "", "| Category | Size | Files |", "|---|---|---|"]
    md += [f"| {c} | {g(b)} | {n:,} |" for c, (b, n) in sorted(tot.items(), key=lambda kv: -kv[1][0])]
    md += ["", "| Path | Size | Files | Git | Category | How it comes back |", "|---|---|---|---|---|---|"]
    md += [f"| `{r['path'].replace(HOME, '~')}` | {g(r['bytes'])} | {r['files'] if r['files'] >= 0 else 'not walked'} | {r['git']} | {r['category']} | "
           f"{r['how_back']} |" for r in rows]
    open(os.path.join(a.out, "inventory.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md[:4 + len(tot)]))
    print(f"{len(rows)} units -> {a.out}/inventory.md")


if __name__ == "__main__":
    main()
