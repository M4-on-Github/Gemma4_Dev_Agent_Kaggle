#!/bin/bash
#SBATCH -p pleiades
#SBATCH -J heng_archive
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=24:00:00
#SBATCH --output=/path/to/Gemma4_Dev_Agent_Kaggle/harness-eng/logs/%x_%j.out
#SBATCH --error=/path/to/Gemma4_Dev_Agent_Kaggle/harness-eng/logs/%x_%j.out
# Pack every untracked output into release-sized pieces (archive_pack.py), then restore all of it into a scratch dir
# and verify every sha256 (archive_restore.py). CPU only.
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"   # submit from the repo root
PY=harness-eng/env/py313-scorer/bin/python3.13
OUT=${LORA_DIR:-/data/$USER/gemma4-lora}/archive-out
$PY -W ignore harness-eng/tools/archive_pack.py --out $OUT --cpus 4
(cd $OUT && sha256sum *.tar.zst.* *.index.tsv > SHA256SUMS)
rm -rf ${LORA_DIR:-/data/$USER/gemma4-lora}/archive-restore-test
$PY -I harness-eng/tools/archive_restore.py --pieces $OUT --dest ${LORA_DIR:-/data/$USER/gemma4-lora}/archive-restore-test
