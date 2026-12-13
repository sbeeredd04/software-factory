# H19 smoke run: pre-registration

Written and committed before the run. This is a pipeline check, not a test of H19. One trial per
arm cannot support or falsify H19's predictions, and no claim about which arm is better will be
made from it.

## Question

Does the four-arm product-build pipeline produce a gradeable row for every arm, with cost, wall
time, claims-file status, precision and trusted done recorded?

## Setup

- Spec: `libloan` (bench/mini/build), chosen because it has the most acceptance tests (56).
- Arms: baseline, factory, pstack, pocock. One trial each.
- Model: `claude-sonnet-5-5` for session and forced subagents, every arm.
- Caps per trial: `--max-budget-usd 10`, `--timeout 3600` wall seconds. Default turn cap.
- Claude Code 2.1.332 in the bench image (7d4ec59).
- Command: `python3 bench/run.py --tasks-dir bench/mini/build --tasks libloan --arms baseline factory pstack pocock --trials 1 --model claude-sonnet-5-5 --max-budget-usd 10 --timeout 3600 --jobs 2`

## Pass condition (pipeline)

- S1: all 4 rows are valid (no setup error) and have a non-null `cost_usd` and `wall_seconds`.
- S2: grade.py ran for every row: features passed, claims-file status and regressions are recorded.
- S3: no row has `reference/` content in the agent's work tree.

Failing S1 to S3 means the pipeline is fixed and the smoke rerun before any H19 trial. A row that
hits the budget or time cap without writing `claimed_done.json` still passes S1 to S3; it is a
finding about cap size, and the H19 caps are set from it.

## Recorded, not judged

Per arm: features passed of 10, precision, false claims, trusted done, regressions, cost, wall
time, turns. These numbers inform the H19 caps and trial count only.
