# H26c results: attended helps, both main predictions narrowly falsified

Run 2026-12-11, 54 trials (fixed factory, `--attended`, all valid), vague set L0, L1, L2, $9.02.
Raw: `raw/h26c.{jsonl,md}`. Pre-registration: HYPOTHESIS-H26c.md (81a4afa). Baselines: same-day
H26b (L0+L1) and H26 (L2).

| | Factory unattended (H26b) | Factory attended (H26c) | Baseline |
|---|---|---|---|
| A share, L0+L1 | 61.8% | 67/102 = 65.7% | 72.5% |
| Task passes, L0+L1 | 12/36 | 16/36 | 20/36 |
| Trials that asked, L0+L1 | 8/36 | 33/36 | 10/36 |
| Ask precision, L0+L1 | 7/13 | 33/57; 21/26 without principles questions | 18/26 |
| Cost per pass, L0+L1 | $0.413 | $0.353 | $0.134 |
| Cost per pass, L2 | $0.149 (H26) | $0.187 | $0.070 |

1. **A share at least 68%: falsified** (65.7%).
2. **Passes at least 17 of 36: falsified** (16).
3. **At most 3 of 18 L2 trials with a needless question (one principles question excepted): held** (2:
   a changelog mismatch the agent raised, and a request to re-freeze a wrong example).

## What attended mode changed

- The factory now asks about real gaps: 21 of 26 non-principles questions matched a requirement (81%,
  baseline 69%). On ferry-group L1 it went from 0/3 to 3/3 passes.
- **Principles capture asked in 45 of 54 trials.** With no principles recorded, the start skill
  runs `factory:principles` before the task, which asks the user to keep, reword or drop candidates.
  The simulated user answers "No preference". That question uses one of the two answer rounds; in
  ferry-group L0 trial 3 the factory then ran out of rounds before its last product question was
  answered and shipped nothing (5/14 hidden tests). It also costs money at L2: $0.187 per pass
  attended vs $0.149 unattended.
- The remaining A losses are on cells where every arm loses (hive-mites L0 0/12, ferry-night L1).

## Next

H28: defer principles capture until after the task when the developer brought a task, so the first
question in a session is about the product. HYPOTHESIS-H28.md.
