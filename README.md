# archive-data

Compressed pieces of everything the cluster copy of this project produced (runs, traces, adapters, LoRA data),
packed 2026-12-22 before that copy was deleted. This branch shares no history with `main`.

What each unit holds, what was left out, and how to restore: `harness-eng/archive/README.md` on `main`.
Short version:

    git clone --single-branch --branch main         <repo-url> repo
    git clone --single-branch --branch archive-data <repo-url> pieces
    cd pieces && sha256sum -c SHA256SUMS && cd ..
    python3 repo/harness-eng/tools/archive_restore.py --pieces pieces --dest restored --units runs-03,adapter-blobs
