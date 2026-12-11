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
- Kernel stalls: 4 of 54 (L0+L1 2/36, L2 2/18), read from the full final messages:
  - a wrong frozen example the agent could not amend (hive-export L2 t3);
  - the tier check raised a 52-line change to high because it counted 1,263 lines, mostly untracked
    `__pycache__/` files in a repo with no `.gitignore` (hive-export L2 t1; see `tier.py` \_untracked_changes);
  - the final message says "paused on the two questions above", but the agent never wrote them: the
    session transcript has no question text in any message of the round, only a redacted thinking block
    (ferry-senior L0 t3). An earlier draft called this a harness fault; it is the agent's. Replaying the
    simulated user on all assistant text of each round, over all 248 rounds with saved transcripts,
    finds no question that the final message missed, so the simulated user stays as it is;
  - questions still open when the two answer rounds ran out (ferry-group L0 t1; the tests passed anyway).
- An earlier draft of this file said 6 stalls and three trials with no run record. That came from a
  parser bug in the bench (`factory_phases` split records on any `== `, so a record whose text contained
  `== ` was dropped); fixed with a test in the same commit. Re-parsed counts for every run: H26 HEAD 7/18,
  FIX 0/18, PRE 0/18 (not 1); H26b 3/36; H26c 3/54; H28 4/54.
- Results at the edge of a bar (17 passes against 17, $0.159 against $0.160) are within noise at n = 3
  per cell. All four fixes since H21 were diagnosed and scored on the same six tasks, so an adopted fix
  needs confirming on fresh tasks.

## Decision for the owner

Adopting the change means updating the principles trigger evals, which expect capture before routing.
Recommendation: adopt. It removes a question the developer did not ask for, at no measured loss.

## What this means for the north star

On small, clear-to-moderately-vague tasks the factory is now close to baseline on correctness (17 vs 20
of 36, not significant at this size) and about 2.2x its cost. Nothing measured so far shows the factory
better than baseline here. The cost is the factory's own process; H27 measures where it goes.
