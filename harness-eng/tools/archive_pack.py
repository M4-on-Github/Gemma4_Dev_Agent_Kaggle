"""Pack this project's untracked outputs into GitHub-release-sized pieces, before the local copy is deleted.

  python3 harness-eng/tools/archive_pack.py --out DIR [--units a,b] [--list] [--cpus 4]   # run from the repo root

Units (one tar stream each, zstd --long=27, split at 1900 MiB):
  runs-NN          harness-eng/runs/, round groups merged in order until >= 3 GB raw
  adapter-blobs    every *.safetensors from every source, stored once as blobs/<sha256>.safetensors
  teacher, harness-adapters, trees-ignored, dist, lora-<child>   (lora = $LORA_DIR, default /data/$USER/gemma4-lora)
Per unit: DIR/<unit>.tar.zst.NNN pieces, DIR/<unit>.index.tsv (path, bytes, sha256 of archived bytes, kind), DIR/<unit>.done.
kind: file | scrubbed (username/home paths replaced) | blob:<sha256> (restore copies the blob there).
A file holding a .env value or a key-shaped string is left out and listed in DIR/<unit>.secret-hits.txt.
Reruns skip units with a .done marker. Restore with archive_restore.py.
"""
import argparse
import getpass
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
from pathlib import Path

USER = getpass.getuser()
LORA = Path(os.environ.get("LORA_DIR", f"/data/{USER}/gemma4-lora"))
PIECE = "1900m"
GROUP_BYTES = 3e9
_U = USER.encode()
_MAIL = subprocess.run(["git", "config", "user.email"], capture_output=True).stdout.strip()
SCRUB = [(b"/home/" + _U, b"/home/USER"), (b"/data/" + _U, b"/data/USER"), (_U, b"USER")] + \
        ([(_MAIL, b"USER@example.invalid")] if _MAIL else [])
KEYISH = re.compile(rb"ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|hf_[A-Za-z0-9]{30,}|KGAT_[A-Za-z0-9]{20,}"
                    rb"|-----BEGIN [A-Z ]*PRIVATE KEY-----")
SKIP_NAMES = {".env", "__pycache__"}


def env_values():
    vals = []
    for line in Path(".env").read_text().splitlines() if Path(".env").exists() else []:
        if "=" in line and not line.lstrip().startswith("#"):
            v = line.split("=", 1)[1].strip().strip("'\"")
            if len(v) >= 12:
                vals.append(v.encode())
    return vals


def walk(root):
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in SKIP_NAMES)
        for f in sorted(fns):
            if f not in SKIP_NAMES:
                yield Path(dp) / f


def git_ignored_under(prefix):
    out = subprocess.run(["git", "ls-files", "-o", "-i", "--exclude-standard", "-z", prefix],
                         capture_output=True, check=True).stdout
    return [Path(p.decode()) for p in out.split(b"\0") if p and "__pycache__" not in p.decode()]


def plan_units():
    """name -> list of (source path, archive name)."""
    units = {}
    runs = Path("harness-eng/runs")
    groups = {}
    for d in sorted(runs.iterdir()):
        g = d.name[:5] if d.name.startswith(("R-", "P-")) else d.name
        groups.setdefault(g, []).append(d)
    cur, cur_bytes, k = [], 0, 0
    for g in sorted(groups):
        for d in groups[g]:
            cur.append(d)
            cur_bytes += sum(p.stat().st_size for p in walk(d)) if d.is_dir() else d.stat().st_size
        if cur_bytes >= GROUP_BYTES:
            units[f"runs-{k:02d}"] = cur; cur, cur_bytes, k = [], 0, k + 1
    if cur:
        units[f"runs-{k:02d}"] = cur
    units["teacher"] = [Path("harness-eng/teacher")]
    units["harness-adapters"] = [Path("harness-eng/adapters")]
    units["trees-ignored"] = git_ignored_under("harness-eng/trees")
    units["dist"] = [Path("harness-eng/dist")]
    for c in sorted(LORA.iterdir()):
        if c.name != "archive-out":
            units[f"lora-{c.name}"] = [c]
    out = {}
    for name, roots in units.items():
        files = []
        for r in roots:
            for p in (walk(r) if r.is_dir() else [r]):
                arc = ("data-gemma4-lora/" + str(p.relative_to(LORA))) if p.is_relative_to(LORA) else str(p)
                files.append((p, arc))
        out[name] = files
    blobs = {}
    for files in out.values():
        for p, _ in files:
            if p.suffix == ".safetensors":
                blobs.setdefault(p.stat().st_ino, p)
    out["adapter-blobs"] = [(p, None) for p in blobs.values()]
    return out


def sha(data):
    return hashlib.sha256(data).hexdigest()


def is_text(data):
    return b"\0" not in data[:8192]


def add(tar, arcname, data, src):
    st = src.stat()
    ti = tarfile.TarInfo(arcname)
    ti.size, ti.mtime, ti.mode = len(data), int(st.st_mtime), 0o644
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = ""
    tar.addfile(ti, io.BytesIO(data))


def pack(name, files, out, cpus, secrets):
    done = out / f"{name}.done"
    if done.exists():
        print(f"{name}: done already, skipped"); return
    for old in out.glob(f"{name}.tar.zst.*"):
        old.unlink()
    z = subprocess.Popen(f"zstd -q -T{cpus} -10 --long=27 -c | split -b {PIECE} -d -a 3 - {out}/{name}.tar.zst.",
                         shell=True, stdin=subprocess.PIPE)
    index, hits, n_scrub, raw, seen = [], [], 0, 0, set()
    with tarfile.open(fileobj=z.stdin, mode="w|") as tar:
        for p, arc in files:
            data = p.read_bytes()
            raw += len(data)
            if p.suffix == ".safetensors":
                h = sha(data)
                if name == "adapter-blobs":
                    if h in seen:
                        continue
                    seen.add(h)
                    add(tar, f"blobs/{h}.safetensors", data, p)
                    index.append((f"blobs/{h}.safetensors", len(data), h, "file"))
                else:
                    index.append((arc, len(data), h, f"blob:{h}"))
                continue
            if any(v in data for v in secrets) or KEYISH.search(data):
                hits.append(arc); continue
            kind = "file"
            if is_text(data):
                new = data
                for a, b in SCRUB:
                    new = new.replace(a, b)
                if new != data:
                    data, kind = new, "scrubbed"; n_scrub += 1
            add(tar, arc, data, p)
            index.append((arc, len(data), sha(data), kind))
    z.stdin.close()
    if z.wait():
        sys.exit(f"{name}: zstd/split failed")
    with open(out / f"{name}.index.tsv", "w") as f:
        f.write("path\tbytes\tsha256\tkind\n")
        f.writelines(f"{a}\t{b}\t{c}\t{d}\n" for a, b, c, d in index)
    if hits:
        (out / f"{name}.secret-hits.txt").write_text("\n".join(hits) + "\n")
    pieces = sorted(out.glob(f"{name}.tar.zst.*"))
    packed = sum(p.stat().st_size for p in pieces)
    done.write_text("")
    print(f"{name}: {len(index)} files, {raw / 1e9:.2f} GB raw -> {packed / 1e9:.2f} GB in {len(pieces)} pieces; "
          f"{n_scrub} scrubbed, {len(hits)} left out (secret-shaped)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--units", default="")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--cpus", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 2)))
    a = ap.parse_args()
    units = plan_units()
    if a.list:
        for n, fs in units.items():
            print(f"{n}\t{len(fs)} files\t{sum(p.stat().st_size for p, _ in fs) / 1e9:.2f} GB")
        return
    a.out.mkdir(parents=True, exist_ok=True)
    want = [u for u in a.units.split(",") if u] or list(units)
    secrets = env_values()
    for n in want:
        pack(n, units[n], a.out, a.cpus, secrets)


if __name__ == "__main__":
    main()
