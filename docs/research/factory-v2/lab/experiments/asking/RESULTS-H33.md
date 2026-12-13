# H33 results: majority-of-three judge

Run 2026-12-11 against [HYPOTHESIS-H33.md](HYPOTHESIS-H33.md) (a93a299). Prompt v2, claude-haiku-5-5,
six full runs of the 116 messages: majority set A from runs 1-3, set B from runs 4-6. Files: [h32/](h32/)
(`out-h33-*`, `majority.py`).

| # | Prediction | Set A | Set B | Status |
|---|---|---|---|---|
| 1 | Held-out recall >= 0.90 | 0.952 | 1.000 | held |
| 2 | Held-out precision >= 0.90 | 0.881 | 0.873 | **falsified** (narrowly) |
| 3 | Arm recall spread <= 0.10 | 0.075 | 0.000 | held |
| 4 | A vs B Jaccard >= 0.95 | 0.927 | | **falsified** (narrowly) |

All 116 messages: recall 0.975 / 0.994, precision 0.917 / 0.919. Cost about $0.0012 per message for
three calls.

## Exploratory (not pre-registered)

The bars I set were stricter than the human-style labels themselves: the two blind labellers agree
at Jaccard 0.893. Agreement with labeller 1: majority set A 0.902, set B 0.919, a single H32 run 0.866.
So the majority judge agrees with a labeller at least as well as the two labellers agree with each
other, while the keyword matcher misses a quarter to a third of real asks. This is a reading, not a
pass: the pre-registered verdict stands.

## Next

Per the pre-registration, prediction 2 failing points to a stronger judge model: H34 runs the same
protocol with claude-sonnet-5-5.
