"""Restore and verify units packed by archive_pack.py. Standard library + the zstd binary; Python >= 3.8.

  python3 archive_restore.py --pieces DIR --dest DEST [--units runs-03,adapter-blobs] [--verify-only]

Needs every piece of a unit (DIR/<unit>.tar.zst.NNN) and its DIR/<unit>.index.tsv. Units that reference adapters
(kind blob:<sha>) also need adapter-blobs restored into the same DEST; those copies are made at the end.
Exit 0 only if every file in every requested index exists in DEST with the recorded sha256.
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pieces", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--units", default="")
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    units = [u for u in a.units.split(",") if u] or sorted(p.name[:-10] for p in a.pieces.glob("*.index.tsv"))
    a.dest.mkdir(parents=True, exist_ok=True)
    if not a.verify_only:
        for u in units:
            pieces = sorted(a.pieces.glob(f"{u}.tar.zst.[0-9][0-9][0-9]"))
            if not pieces:
                sys.exit(f"{u}: no pieces in {a.pieces}")
            cat = subprocess.Popen(["cat", *map(str, pieces)], stdout=subprocess.PIPE)
            zst = subprocess.Popen(["zstd", "-q", "-d", "--long=27", "-c"], stdin=cat.stdout, stdout=subprocess.PIPE)
            tar = subprocess.run(["tar", "-x", "-C", str(a.dest)], stdin=zst.stdout)
            if tar.returncode or zst.wait() or cat.wait():
                sys.exit(f"{u}: extract failed")
            print(f"{u}: extracted {len(pieces)} pieces", flush=True)
    bad = n = 0
    for u in units:
        rows = (a.pieces / f"{u}.index.tsv").read_text().splitlines()[1:]
        for row in rows:
            path, size, digest, kind = row.split("\t")
            target = a.dest / path
            if kind.startswith("blob:") and not a.verify_only:
                blob = a.dest / "blobs" / f"{kind[5:]}.safetensors"
                if blob.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(blob, target)
            n += 1
            if not target.exists() or target.stat().st_size != int(size) or sha_file(target) != digest:
                bad += 1
        print(f"{u}: {len(rows)} files checked", flush=True)
    print(f"verified {n - bad}/{n} files" + ("" if not bad else f"; {bad} MISSING OR WRONG"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
