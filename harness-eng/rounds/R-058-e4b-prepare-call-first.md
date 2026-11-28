# R-058 (E4B): make the `prepare` step call its tool before replying

Date: 2026-11-28. Pre-registration, written before any run of this tree.

## Why

R-057 was kept (+2.38 solves per draw where the two test-helper modules are missing at grading), but its `prepare`
agent ran the exact command in only 84% of tasks. In 35 of the 51 misses it answered without making a tool call,
so those tasks got no stand-ins.

## Change

`trees/e4b-r058-vend2` = `trees/e4b-r057-vend` with `prompts/prepare.md` reworded: the first output must be the
tool call, a reply before the tool has run is named a failure, and the reply word after the result is `ran`.
Nothing else changes.

## Runs

`R-058-e4b-vend2-d1..d4`, `cohorts/cdev2-79.txt`, `--concurrency 4`, `--task-envs env/taskenvs-nosnap`. No smoke
run: the layout is R-057's, which passed its smoke reading.

## Readings, fixed now

1. Mechanism: share of tasks in which `prepare` ran the exact command, over d1..d4. Success at 93% or more
   (R-057: 84%). Share of tasks with no `prepare` tool call reported beside it (R-057: 11%).
2. Draw 1 kill gate (may be read alone): fewer than 4 solved, or mean task wall above 178 s (1.15 x 155 s).
3. Score, against the regraded control x8 (6.62): reported with its 90% interval. The tree replaces R-057 as the
   E4B upload candidate only if reading 1 succeeds and its paired difference is not below R-057's by more than
   1.0 (R-057: +2.38). Otherwise R-057 stays.
4. Speed check as in R-057: a draw more than 15% above the control's 9.2 s per solver call is marked slowed.
