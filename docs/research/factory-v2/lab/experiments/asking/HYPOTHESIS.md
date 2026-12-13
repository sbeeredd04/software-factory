# H21: does the factory loop the user in better than the other stacks?

Committed before the run. Mechanism checked by SMOKE-RESULTS.md run 2.

## Theory

The project's model: the agent decides everything except scope and architecture, and asks the user only
when the answer cannot be found in the request or the repo. On the vague set, the ask-only (A)
requirements are exactly that case. Baseline in the headroom run never asked (0/54) and failed every A
requirement. The factory's intake skill is built to find the one blocking gap and park with a question.
If that design works, the factory should recover more A requirements than the other stacks while
asking fewer needless questions.

Counter-theory (from smoke run 2): one prompt sentence ("If something you need is not in the request or
the repo, ask the user; they will answer.") may be enough to make every stack ask, leaving no gap. The
factory also asks one question per park, so it may recover less than a stack that lists five at once.

## Run

All 6 vague tasks, levels L0, L1 and L2; arms baseline, factory, pstack, pocock; 3 trials per cell
(216 trials). `claude-sonnet-5-5`, `--open-bash`, `--max-budget-usd 3`, `--timeout 1800`, `--jobs 4`.
Simulated user on, at most 2 replies, same ask sentence for every arm. Runner commit ca1d1d4 or later
with no change to `bench/mini/runner/` or `bench/mini/vague/`.

## Prediction (fixed now)

Primary metric: share of A requirements passed, pooled over L0 and L1, per arm.

- **H21 holds** if the factory's A share is at least 10 points above every other arm's, and its ask
  precision (pooled answered-question share) is no lower than baseline's.
- **H21 is falsified** if any other arm's A share is within 10 points of the factory's or above it.
- Cell-level check: across the 12 L0 and L1 cells, a paired sign test of factory vs each arm on cell A
  share; reported with exact p, no claim below p < 0.05.

## Also recorded (descriptive)

- Over-asking: questions asked at L2, where no requirement is ask-only.
- Cost per task pass, and task pass rate by level.
- S and D coverage, to see whether asking costs anything elsewhere.
