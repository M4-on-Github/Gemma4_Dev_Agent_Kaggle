# Archive of the local copy (2026-12-22)

The cluster copy of this repo (under `/home/USER` and `/data/USER`) was deleted after the competition ended.
Everything it held that we produced is kept in this repo: small files in git on `main`, large ones as
compressed pieces on the separate branch `archive-data` (no shared history with `main`, about 7.4 GB). This file says where each thing went and how to get it back.

## Where things are

| What | Where now | How to get it back |
|---|---|---|
| Code, configs, docs, round files, tweaks, lessons, trees | git, as before | clone |
| Per-task results of every run (34,434 rows, 231 round groups) | git: `archive/per-task/<round>.csv` | read directly |
| Full run outputs: `task_results.jsonl` (with patches and test tails), traces, run notes | branch `archive-data`, units `runs-00` .. `runs-09` | `archive_restore.py` |
| Teacher outputs (`teacher/`) | branch `archive-data`, unit `teacher` | `archive_restore.py` |
| LoRA adapters, training rows, probes (`/data/USER/gemma4-lora`) | branch `archive-data`, units `lora-*` | `archive_restore.py` |
| Adapters in `adapters/`, ignored files under `trees/`, `dist/` zips | branch `archive-data`, units `harness-adapters`, `trees-ignored`, `dist` | `archive_restore.py` |
| Every `*.safetensors`, stored once by sha256 | branch `archive-data`, unit `adapter-blobs` | restored with any unit that refers to it |
| A map of every unit on disk before the deletion (bytes, files, category) | git: `inventory/inventory.md`, `inventory.json` | read directly |

Not kept, by decision:

| What | Why | How to get it back |
|---|---|---|
| Competition download (`data/raw`, 22 GB), wheelhouse, task envs | it can be downloaded again | `tools/fetch_inputs.sh`; hashes in `inputs.sha256`, sources and sha256 of each archive in `inputs.archives.tsv` |
| Model checkpoints (`models/`, 35 GB) | public Kaggle models | same; `inputs.archives.tsv` |
| `env/` (Apptainer image, Python envs, caches) | rebuildable | `slurm/harness.def`, `slurm/harness.lock.txt`, `slurm/build_env.sbatch`; README "Setup results" |
| SLURM logs (`logs/`), `.env` (Kaggle token) | the user's decision 2026-12-22 | none |
| `/data/USER/gemma4-31b-it-w4a16`, `/data/USER/gemma4_judge.sif` | dated before this project, not ours | none |

## What was changed on the way in

- The cluster username, home and data paths, and the git email were replaced with `USER`, `/home/USER`,
  `/data/USER` and `USER@example.invalid` in every text file. The index marks such files `scrubbed`, and its
  sha256 is of the scrubbed bytes. Tracked scripts got the same treatment in git (`/path/to/...`), so a
  script with a hard-coded path needs that path edited before it runs.
- A file holding a `.env` value or a key-shaped string is left out and listed in `<unit>.secret-hits.txt`.
- Empty directories are not kept.

The competition rules restrict redistributing Competition Data, and the traces and full `task_results.jsonl`
quote task problem statements and repo code. The user decided on 2026-12-22, after the competition closed,
to publish them here anyway. `plan.md:52` and the README's "Why the inputs are not in git" describe the rule
as it applied during the competition.

## Restore

Each unit is a tar stream compressed with `zstd --long=27` and split into pieces of at most 49 MiB
(`<unit>.tar.zst.000`, `.001`, ...). `<unit>.index.tsv` lists every file with its size, sha256 and kind;
`SHA256SUMS` covers every piece and index.

```bash
git clone --single-branch --branch main git@github.com:M4-on-Github/Gemma4_Dev_Agent_Kaggle.git repo   # code only
git clone --single-branch --branch archive-data git@github.com:M4-on-Github/Gemma4_Dev_Agent_Kaggle.git pieces
cd pieces && sha256sum -c SHA256SUMS && cd ..
python3 repo/harness-eng/tools/archive_restore.py --pieces pieces --dest restored --units runs-03,adapter-blobs
```

A plain `git clone` without `--single-branch` fetches `archive-data` too (about 7.4 GB). To fetch only some
units, clone with `--no-checkout --filter=blob:none` and `git checkout archive-data -- <unit>.*`.

`archive_restore.py` needs Python 3.8+ and the `zstd` binary. It exits 0 only when every file in each
requested index is back with its recorded sha256. A unit that refers to adapters (kind `blob:<sha>`) copies
them out of `restored/blobs/` at the end, so restore `adapter-blobs` with it. To find which unit holds a
file, grep the index files.

Paths inside the archive are repo-relative (`harness-eng/runs/...`); the `/data/USER/gemma4-lora` tree is
under `data-gemma4-lora/`.

## Units

| Unit | Files | Adapter refs | Scrubbed | Stored bytes | Pieces | Packed |
|---|---|---|---|---|---|---|
| `adapter-blobs` | 81 | 0 | 0 | 6.54 GB | 97 | 4.94 GB |
| `dist` | 7 | 0 | 0 | 0.00 GB | 1 | 0.00 GB |
| `harness-adapters` | 50 | 11 | 0 | 0.00 GB | 1 | 0.00 GB |
| `lora-adapters` | 226 | 77 | 14 | 0.00 GB | 1 | 0.00 GB |
| `lora-data` | 26 | 0 | 8 | 1.46 GB | 16 | 0.81 GB |
| `lora-probe` | 2 | 0 | 0 | 0.00 GB | 1 | 0.00 GB |
| `lora-schema` | 1 | 0 | 0 | 0.00 GB | 1 | 0.00 GB |
| `runs-00` | 8,819 | 29 | 414 | 0.30 GB | 1 | 0.01 GB |
| `runs-01` | 8,158 | 26 | 2,866 | 0.35 GB | 1 | 0.02 GB |
| `runs-02` | 41,990 | 19 | 16,782 | 1.49 GB | 2 | 0.07 GB |
| `runs-03` | 58,219 | 7 | 22,894 | 2.53 GB | 3 | 0.11 GB |
| `runs-04` | 16,900 | 0 | 7,030 | 3.04 GB | 5 | 0.23 GB |
| `runs-05` | 3,560 | 0 | 1,388 | 3.81 GB | 6 | 0.26 GB |
| `runs-06` | 3,766 | 0 | 1,614 | 3.09 GB | 5 | 0.23 GB |
| `runs-07` | 9,377 | 0 | 3,916 | 8.82 GB | 8 | 0.38 GB |
| `runs-08` | 4,282 | 0 | 1,856 | 6.38 GB | 6 | 0.26 GB |
| `runs-09` | 21,808 | 80 | 5,903 | 0.87 GB | 1 | 0.04 GB |
| `teacher` | 6,318 | 0 | 52 | 0.01 GB | 1 | 0.00 GB |
| `trees-ignored` | 12 | 12 | 0 | 0.00 GB | 1 | 0.00 GB |

Restore test 2026-12-22, from these pieces into an empty folder: 183,602 of 183,602 files back with their recorded sha256.
