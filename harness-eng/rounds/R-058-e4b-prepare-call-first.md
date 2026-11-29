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

## Results (2026-11-28): draws d1..d4, jobs 68807-68810

79 tasks per draw, graded without the two modules installed (`--task-envs env/taskenvs-nosnap`).

| | d1 | d2 | d3 | d4 | total / mean |
|---|---|---|---|---|---|
| Solved | 9 | 8 | 7 | 9 | 8.25 |
| `prepare` ran the exact command | 43 | 45 | 53 | 44 | 185 of 316, 59% |
| No `prepare` tool call | 23 | 19 | 17 | 22 | 81 of 316, 26% |
| Command miscopied | 13 | 15 | 9 | 13 | 50 of 316, 16% |
| Mean task wall, s | 141 | 152 | 129 | 156 | 145 |
| Seconds per solver call | 8.5 | 9.3 | 9.0 | 10.4 | 9.3 |

R-057 by the same script: exact 265 of 316 (84%), no call 35 (11%), miscopied 16 (5%).

Readings as written:

- **Reading 1, mechanism:** 59% exact against a success line of 93%. **Failed**, and below R-057's 84%: the
  reworded prompt more than doubled the share of tasks with no tool call (26% against 11%) and tripled miscopies.
- **Reading 2, d1 kill gate:** 9 solved (floor 4), mean wall 141 s (limit 178 s). Not killed.
- **Reading 3, score:** against the regraded control x8 (6.62): +1.62, 90% interval −0.25 to +3.75. Paired against
  R-057's four draws: −0.75 (−2.75 to +1.50). Reading 1 failed, so **R-057 stays the E4B upload candidate**.
- **Reading 4, speed:** the slowest draw (d4, 10.4 s) is 13% above 9.2 s; no draw is slowed.

What this shows: telling the E4B that a text reply is a failure made it reply with text more often, not less. The
R-057 wording stays. A miss now costs a task its stand-ins; a variant that does not depend on the model calling
the tool (the command run by the root's own first step, or by the solver's first `run_command`) is the open lead.
