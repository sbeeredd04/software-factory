# H28 results: deferring principles capture holds on 3 of 4 predictions

Run 2026-12-11, 54 trials (factory at `exp/h28-defer-principles` 3b14fe8, `--attended`, all valid),
vague set L0, L1, L2, $7.86. Raw: `raw/h28.{jsonl,md}`. Pre-registration: HYPOTHESIS-H28.md (222f667).

| | H26c (capture first) | H28 (capture deferred) | Baseline (same day) |
|---|---|---|---|
| Principles questions | 45/54 trials | 0/54 | n/a |
| A share, L0+L1 | 65.7% | 68/102 = 66.7% | 72.5% |
| Passes, L0+L1 | 16/36 | 17/36 | 20/36 |
| Trials that asked, L0+L1 | 33/36 | 10/36 | 10/36 |
| Product-question precision, L0+L1 | 21/26 | 18/22 | 18/26 |
| Cost per pass, L0+L1 | $0.353 | $0.293 | $0.134 |
| Cost per pass, L2 | $0.187 | $0.159 | $0.070 |

1. **Principles questions in at most 3 of 54: held** (0).
2. **Passes at least 17 of 36: held** (17).
3. **A share at least 68%: falsified** (66.7%).
4. **L2 cost per pass at most $0.160: held** ($0.159, at the edge).

## Reading

- Deferring capture removes the detour and its cost, and the run no longer spends an answer round on
  it. It does not close the gap to baseline: the factory still passes 3 fewer tasks at L0+L1 and costs
  about 2.2x baseline per pass at every level.
- Cell by cell the arms are within noise (n = 3 per cell); ferry-senior L0 fell from 2 to 1 pass and
  ferry-group L0 rose from 0 to 2.
- Remaining self-inflicted failures in 6 of 54 trials: a wrong frozen example the agent could not fix (2),
  questions asked in an earlier message that the simulated user never saw (1), a tier check that parked
  a small change (1), and runs that left a stale ticket open or committed on `main` (2). Three trials
  show no run record at all in the captured state; those count as stalls under the pre-registered label.

## Decision for the owner

Adopting the change means updating the principles trigger evals, which expect capture before routing.
Recommendation: adopt. It removes a question the developer did not ask for, at no measured loss.

## What this means for the north star

On small, clear-to-moderately-vague tasks the factory is now close to baseline on correctness (17 vs 20
of 36, not significant at this size) and about 2.2x its cost. Nothing measured so far shows the factory
better than baseline here. The cost is the factory's own process; H27 measures where it goes.
