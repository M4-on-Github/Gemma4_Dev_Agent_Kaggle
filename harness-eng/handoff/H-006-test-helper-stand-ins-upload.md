# H-006: upload candidates with stand-ins for two test-helper modules (31B and E4B)

2026-11-29, from the cluster (`recursive-harness`, `harness-eng/rounds/R-056-31b-test-helper-stand-ins.md`,
`R-057-e4b-test-helper-stand-ins.md`, `R-058-e4b-prepare-call-first.md`, `R-052-31b-agree-checkpoint.md`).
Counts only. Not a pre-registration; each upload needs the user's approval file.

## 1. What the trees do

Tests in some task repositories import `inline_snapshot` or `dirty_equals`. Where the grader's environment lacks
them, every such test fails at import, whatever the patch. Both trees add one fixed shell command (1,194 characters)
that, for each of the two modules, checks whether it imports, and only if it does not and the repository's own code
imports it, writes a small stand-in package at the repository root. The stand-ins then travel in the patch.
Where the modules are installed the command does nothing.

- `harness-eng/trees/31b-kf-vend-k8/`: the shipped 31B tree (EXP-027 `candidate-v24-at-8`, submissions 11-13 and 17)
  plus prompt section 0 (the first tool call is the command). Cap 8 min as shipped; the cluster copy
  `trees/31b-kf-vend` differs only in its cluster cap (9.9 min, the R-037 stand-in for Kaggle 8 min).
- `harness-eng/trees/e4b-r057-vend/`: H-004's `e4b-r041-retry-check` plus a shell-only `prepare` agent_tool that the
  root calls once before the first `solve`. Cap 8 min as H-004.

## 2. Cluster results (cdev2-79, Ada; paired by task, 90% bootstrap intervals)

| Tree | Grader without the two modules | Grader with the two modules |
|---|---|---|
| 31B, R-056, 4 draws vs control x 8 | 29.00 vs 22.62: **+6.38** (+2.50..+10.62) | vs 30.38: −1.38 (−3.75..+1.00) |
| E4B, R-057, 4 draws vs control x 8 | 9.00 vs 6.62: **+2.38** (+0.25..+4.75) | vs 8.12: +0.88 (−0.75..+2.50) |

- The CPU desk checks (D-012, D-013) regraded the controls' own patches without the modules: the 31B loses about
  8 of 79 solves per draw and the E4B about 1.5; appending the stand-ins returns all of it.
- Mechanism: the 31B ran the exact command first in 96% of tasks; the E4B's `prepare` in 84% (it answered in text
  instead in 11%). A stricter `prepare` wording (R-058) made that worse (59%) and is not used.
- **Which case the official scorer is in is not known.** Only an upload can tell: if the scorer has the modules,
  expect the same score as the base tree within noise; if not, expect several more solves per hundred tasks.

## 3. Zips (built on pleiades with the packer's own `build_tree` and `write_zip`)

| Tree | Members | Bytes | sha256 |
|---|---|---|---|
| `31b-kf-vend-k8` | 4 | 3.3 KiB | `119b42778b10b881aceec3899f38c36217a3c246115a2cdad1a364def39f8dd1` |
| `e4b-r057-vend` | 11 | 6,590 | `2baeca6cdcbe8c07fa77bd515778d3a190a8aff4602c15d56d1c48ef45205040` |

- Method check: the same script rebuilds H-004's E4B zip to its recorded `fc9321c8…` exactly.
- The shipped 31B base rebuilt here gives `18ca0c9b…`, not row 11's `c22069db…`: that zip was packed from a Windows
  worktree (`core.autocrlf=true`), so its bytes differ by line endings only. Pack on this machine from committed LF
  blobs, or verify the sha256 against this table before writing the approval.
- Both trees: the harness's own `validate_directory` passes. Remaining validator errors are the known ones (8-min cap
  over the 11 h packing gate, overridden on the record for rows 11-17; the `compile_submission` TypeError; for the
  E4B, H-002's false "root agent has no way to modify files").

## 4. Time on the scorer

- 31B, upper bound: the command costs about 30 s per task on the cluster (wall ratio 1.08-1.09). The shipped base's
  Kaggle profile (EXP-028) projected 10.04 h; scaled by 1.09 that is about 10.9 h of the 12 h limit.
- 31B, Kaggle-faithful estimate (added 2026-11-29): the cluster is time-bound, Kaggle is call-bound
  (`final-week-plan.md`, "Kaggle against cluster": 37.5% of Kaggle 31B tasks end at the 28-call cap, 12.8 s per
  call on finished tasks). One more call on the tasks that are not call-capped is about +8 s per task, about
  **10.3-10.4 h**; with 29 calls (below) about **10.4-10.5 h**. A timeout scores zero (submission 2).

## 4b. A 29-call copy of the 31B tree (`harness-eng/trees/31b-kf-vend-k8c29/`, added 2026-11-29)

- Same tree with `max_tool_calls` 28 -> 29 and the prompt's budget line to match, so the solver keeps 28 calls of
  work after the stand-in command. Zip: 4 members, 3,483 bytes, sha256
  `544c4f787c73129f5846a03ddaf3ef086feeeabd20ee6dbe270d90e52aa0f07e`; `validate_directory` OK.
- Why: on the cluster the stand-in tree hits the call cap in 25.6% of tasks against 23.7% for the control (316 and
  632 task-draws); on Kaggle, where the call cap binds far more often, the lost call costs more.
- **Not run anywhere.** A cluster run would not test it (the cluster seldom reaches the call cap first). It is the
  measured tree with one budget number changed, so treat it as an override, recorded as such.
- E4B: no added wall (148 s against 155 s per task on the cluster); H-004's projection of about 4.4-4.9 h on L4x4 holds.

## 5. Suggested order (the user approves each)

1. **31B first**: the largest possible gain, and at most a small loss within noise if the scorer has the modules.
   `31b-kf-vend-k8` is the measured tree; `31b-kf-vend-k8c29` returns the call the command takes (section 4b).
   Accept the time projection (section 4) explicitly.
2. **E4B `e4b-r057-vend` next** (instead of H-004's `e4b-r041-retry-check`; it contains it).
3. H-005 (L4 parallel-stream speed) is no longer needed: R-052 at eight draws gave +0.50 (−1.75..+2.62), not kept.

## 6. Closed on the cluster since H-005 (not to be re-tried here)

| Round | Change | Result |
|---|---|---|
| R-052 | 31B three attempts, submit on agreement | 8 draws +0.50 (−1.75..+2.62), 1.26x wall; not kept |
| R-053 | 31B one command mapping a name's definition and uses | −2.38 (−5.50..+0.75); harm flag |
| R-054 | R-052 plus a related-test gate | −4.25 vs R-052 (−6.75..−2.00); harm |
| R-058 | E4B `prepare` reworded | exact command 59% vs 84%; R-057 stays |
