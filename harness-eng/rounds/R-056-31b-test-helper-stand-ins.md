# R-056: 31B, stand-ins for two missing test-helper modules, added by the agent's first command (pre-registration)

Written 2026-11-28, before any GPU job of this round is submitted. Counts only.
User instruction (2026-11-28): think outside the box; do not be confined to the model's own skill.

## Desk checks behind it (CPU only, no model; done before this file)

Two control draws (`R-037-31b-kfctl-d1`, `d2`) were regraded patch by patch in three test environments.

| Test environment | d1 | d2 |
|---|---|---|
| Cluster standard: scorer Python plus each task's own test packages (`env/taskenvs`) | 35 | 32 |
| D-011: our copy of the public scorer, no task packages | 16 | 14 |
| D-011: same, with the two stand-ins appended to each patch | 16 | 14 |
| D-012: task packages at the right versions, only `inline_snapshot` and `dirty_equals` removed (`env/taskenvs-nosnap`) | 26 | 23 |
| D-012: same, with the two stand-ins appended to each patch | 35 | 32 |

- In our scorer copy the reference patch resolves 38 of the 79 tasks. 22 fail first on one of the two missing
  modules, 15 on a library-version `TypeError`. With stand-ins, 17 of the 22 then fail on the version error, so the
  stand-ins gain nothing there.
- With versions right and only the two modules missing, stand-ins recover 9 solves per draw and lose none; the
  result equals the standard cluster grading task for task.
- Which of these the official scorer resembles is not known. The scorer copy as is gives 0.18-0.20, close to the
  Kaggle scores of this kind of tree (0.12-0.18); the Kaggle-notebook check of 2026-11 (EXP-036) had stand-ins
  gaining 3 to 6 solves of 40, which fits the D-012 picture. No current tree adds the stand-ins; the old root
  prompt asked the model to write them by hand.
- Limit: both modules belong to the public repository families. Hidden tasks from other repositories may miss
  other modules.

## Design

`trees/31b-kf-vend` = `trees/31b-kf-ctl` plus prompt section 0: the first tool call is one fixed shell command
(1,194 characters). For each of the two modules it does nothing when the module imports or when no `.py` file
imports it; otherwise it writes a compact stand-in package (765 bytes for both) at the repository root. It runs first so a
task that ends at a cap still carries the stand-ins. Scratch test: the stand-ins pass the equality cases of the
longer versions in `tools/compat_shims`; a second run changes nothing.

Runs use `--task-envs env/taskenvs-nosnap` (the D-012 environment), where the command has work to do. The control
is kfctl x8 regraded in that environment (CPU jobs `D-012-kfctl-d1..d8-v0`); its ceiling is kfctl x8 as graded on
the cluster (30.38).

## Readings (written before any GPU job runs)

1. Smoke (2 tasks that import the modules): the first tool call is the command, copied exactly; the stand-in
   folders are in the graded patch.
2. Draw-1 kill gate: 25 or more empty patches, or mean task wall above 452 s.
3. Mechanism, all draws: share of tasks whose first tool call is the exact command (bar 90%); among tasks that
   import one of the modules, share whose graded patch holds the stand-in (bar 85%).
4. Decision, `R-056-31b-vend-d1..d4` against the regraded control x8: kept as an upload candidate at +5.0 solves or
   more with CI lower bound above +2.0. Against the ceiling (30.38): the loss from spending one call and about
   450 output tokens is reported; more than -2.0 is a harm flag.
5. Wall ratio against kfctl (385.6 s) is reported; above 1.06 is flagged.

**Blind guess.** Exact first-call copy in 90% of tasks: 65%. Kept: 60%. Regraded control near 21.5 per draw; arm
near 28.

## Deviation logged before any result: smoke job 68699 did not start the model server (2026-11-28)

Job 68699 ended after 52 s with no task run: the model server refused to start because 11 GiB of the assigned
card were held by another process (36.1 of 47.4 GiB free against the 42.7 GiB it reserves). No result file was
written. The smoke run is resubmitted unchanged under the same run id; readings as written.

## Deviation logged before any result: second failed start, jobs pinned to pleiades-0-23 (2026-11-28)

The resubmitted smoke job 68743 failed like 68699 (25.3 of 47.4 GiB free on the same card of pleiades-0-17, held
by a process outside the scheduler). The smoke run is resubmitted unchanged as job 68747 and, with the four held
draws, pinned to pleiades-0-23. Readings as written.

## Deviation logged before any result: smoke run on a shared card at memory share 0.70 (2026-11-28)

Smoke job 68747 failed on pleiades-0-23 the same way, and 68748 (with a new wait-and-log guard in
`slurm/eval.sbatch`) showed the holder is another user's processes outside the scheduler, about 11 GiB. The cards
the scheduler has free are exactly those. The smoke run is resubmitted with `HENG_GPU_MEM=0.70`; its reading has
no time component. The four draws stay held for a clean card, because the wall clauses of the d1 gate and the
wall-ratio flag need the control's conditions.

## Reading 1 (smoke, job 68749, memory share 0.70 on a shared card): pass

| Check | Task 1 | Task 2 |
|---|---|---|
| First tool call is `run_command` with the exact command | yes | yes |
| Stand-in files in the graded patch | 2 | 2 |
| Solved (graded without the two modules installed) | yes | yes |

## Deviation logged before any draw result: draws may run on a shared card (2026-11-28)

Clean cards are not expected for many hours. The four draws are resubmitted under the same run ids with the guard:
on a clean card they run at 0.90 as the control did; on a part-held card the server takes what is left, and below
0.65 the job stops before starting. Added check, fixed now: seconds per model call in each draw against the
control's. A draw more than 15% slower is marked slowed; the wall clause of the d1 gate and the wall-ratio flag
are not applied to slowed draws, and the decision is read both with and without them.

## Results (2026-11-28): draws d1..d4, jobs 68755-68758

All four draws ran with the two modules absent at grading (`--task-envs env/taskenvs-nosnap`), 79 tasks each. No
job logged a part-held card at start.

| | d1 | d2 | d3 | d4 | mean |
|---|---|---|---|---|---|
| Solved | 31 | 30 | 27 | 28 | 29.00 |
| Empty patch | 8 | 11 | 9 | 8 | 9.0 |
| Mean task wall, s | 417 | 396 | 431 | 460 | 426 |
| Seconds per model call | 16.6 | 13.7 | 15.2 | 17.6 | 15.8 |

Comparators, eight control draws (`R-037-31b-kfctl-d1..d8`):

| Comparator | Solves per draw | Paired difference, four draws | 90% interval | Without d4 |
|---|---|---|---|---|
| Control regraded without the modules (D-012) | 22.62 | +6.38 | +2.50 to +10.62 | +6.71 (+2.58 to +11.00) |
| Control as run, both modules installed | 30.38 | −1.38 | −3.75 to +1.00 | −1.04 (−3.38 to +1.29) |

Readings as written:

- **Speed check (added before the draws):** the control's eight draws ran at 14.4 to 16.8 s per model call, mean
  15.3. d4 is at 17.6, 15.4% above the mean, so d4 is marked slowed; d1 to d3 are within 9%. The decision is
  given with and without d4 above; it does not change.
- **d1 kill gate:** 8 empty (limit 25), mean task wall 417 s (limit 452 s). Not killed.
- **Mechanism:** the first tool call is the exact command in 303 of 316 tasks, 96% (bar 90%, met). A stand-in is
  in the graded patch in 172 of 176 task-draws, 98%, over the 44 tasks that carried one in any draw (bar 85%,
  met).
- **Decision:** +6.38 with the interval's low end at +2.50. Bar (+5.0 with the low end above +2.0) **met**: kept
  as the 31B upload candidate.
- **Harm flag against the control with both modules installed:** −1.38, inside the −2.0 line. Not flagged. The
  interval reaches −3.75, so a real cost of that size is not excluded.
- **Wall-ratio flag:** d1 to d3 average 415 s against the control's 385.6 s, ratio 1.08, above the 1.06 line.
  **Flagged.** (With slowed d4: 426 s, 1.10.)

What this does and does not show:

- Where the two modules are missing at grading, this tree solves about 6.4 more tasks of 79 per draw than the
  current 31B tree: 0.37 against 0.29 on this cohort.
- Where they are installed, it is 1.4 lower, not distinguishable from no change at four draws.
- The tree is slower: about 30 s more per task. Tasks at the time cap number 81 over four draws (20 per draw)
  against 14 to 17 in the control's first four. In 26 task-draws the graded patch holds stand-ins and no source
  change; with the 36 empty patches that is 15.5 tasks per draw without a source change, against 11.8 empty in
  the control.
- Which case the official scorer is in remains unknown; only an upload can tell. On Kaggle's slower cards the
  wall cost has to fit the 12 h budget.
