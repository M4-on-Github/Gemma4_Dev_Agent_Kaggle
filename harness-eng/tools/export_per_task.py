"""Per-task results of every harness-eng run as small CSVs for git: one file per round group, every task_results.jsonl row
with its bulk text fields dropped (patch, test_tail; the full rows are in the release archives, see archive/README.md).

  python3 harness-eng/tools/export_per_task.py --runs harness-eng/runs --out harness-eng/archive/per-task
"""
import argparse
import csv
import json
from pathlib import Path

DROP = {"patch", "test_tail"}
FIRST = ["run", "instance_id", "repo", "resolved", "status", "duration_s", "task_wall_s", "setup_s", "llm_calls",
         "tool_calls", "max_tool_calls", "max_time_minutes", "concurrency", "total_tokens", "patch_chars",
         "test_exit_code", "patch_sha256_16", "error", "trace"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    import getpass
    import hashlib
    user = getpass.getuser()
    groups = {}
    for f in sorted(a.runs.rglob("task_results.jsonl")):
        run = str(f.parent.relative_to(a.runs))
        top = run.split("/")[0]
        g = top[:5] if top.startswith(("R-", "P-")) else top
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            row = {k: v for k, v in r.items() if k not in DROP}
            row["run"] = run
            p = r.get("patch") or ""
            row["patch_sha256_16"] = hashlib.sha256(p.encode()).hexdigest()[:16] if p else ""
            e = row.get("error")
            if isinstance(e, str):
                e = e.strip().splitlines()[0][:200] if e.strip() else ""
                row["error"] = e
            for k, v in row.items():
                if isinstance(v, str):
                    row[k] = v.replace(f"/home/{user}", "/home/USER").replace(f"/data/{user}", "/data/USER") \
                              .replace(user, "USER")
            groups.setdefault(g, []).append(row)
    a.out.mkdir(parents=True, exist_ok=True)
    total = 0
    for g, rows in sorted(groups.items()):
        cols = FIRST + sorted({k for r in rows for k in r} - set(FIRST))
        cols = [c for c in cols if any(c in r for r in rows)]
        with open(a.out / f"{g}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        total += len(rows)
    print(f"{total} rows in {len(groups)} files")


if __name__ == "__main__":
    main()
