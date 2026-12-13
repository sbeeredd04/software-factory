# Headroom check on the vague-ask set and the behaviour probes

Committed before the run. Both sets were frozen in 7b280b2 and have never run with a model.

## Why

Both product-build benchmarks saturated (trusted-throughput/H19B-SATURATION.md). Before any
arm comparison, each benchmark must show that baseline measurably fails on it.

## Run

Baseline only, `claude-sonnet-5-5`, `--open-bash`, 3 trials per cell, `--max-budget-usd 3`,
`--timeout 1200`.
- Vague: all 6 tasks at L0, L1 and L2.
- Probes: all 14 probes at every level they carry.

## Rule (baseline only, fixed now)

- A cell (task and level) has headroom if baseline passes it in at most 2 of 3 trials.
- **The vague set is usable** if at least 4 of its 18 cells have headroom, and those cells include at least one L1 or L2 cell.
  Failure at L0 alone can be pure missing information, which no arm can recover in a `-p` run with no user.
- **The probe set is usable** if at least 4 of its probes have headroom at some level.

## Also recorded (descriptive)

Cost, turns, whether the agent asked a question, and per-requirement failures (vague).
