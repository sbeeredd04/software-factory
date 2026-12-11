# H34 results: Sonnet majority judge passes

Run 2026-12-11 against [HYPOTHESIS-H34.md](HYPOTHESIS-H34.md) (9e83848). Prompt v2 unchanged,
claude-sonnet-5-5, six full runs of the 116 messages, majority sets A (runs 1-3) and B (runs 4-6).
Files: [h32/](h32/) (`out-h34-*`).

| # | Prediction | Set A | Set B | Status |
|---|---|---|---|---|
| 1 | Held-out recall >= 0.90 | 0.935 | 0.952 | held |
| 2 | Held-out precision >= 0.90 | 0.967 | 0.967 | held |
| 3 | Arm recall spread <= 0.10 | 0.100 | 0.075 | held (A at the bar) |
| 4 | A vs B Jaccard >= 0.95 | 0.957 | | held |
| 5 | Cost per message, three calls, <= $0.02 | 0.026 | 0.0064 | **falsified for A**, held for B |
| S | Agreement with labeller 1 >= 0.893 | 0.915 | 0.945 | held |

All 116: recall 0.95 / 0.975, precision 0.968 / 0.963.

Cost: run 1 cost $2.51; runs 2-6 cost $0.25 each, so three calls are about $0.0065 per message after
run 1. Set A, which includes run 1, averaged $0.026 per message: **prediction 5 is falsified for set A
as written** and held for set B. That run 1's extra cost is a one-time prompt-cache write is my
explanation, not verified; the wired version records judge cost per call so it can be checked.

Two of 696 calls failed to parse: the model corrected itself and printed two JSON objects. The
parser takes the first match; the wired version will take the last object.

## Decision

Per the pre-registration: propose the Sonnet majority judge for `bench/mini/runner/simuser.py`
behind a flag, keyword matcher still the default. It runs in one clean sidecar container per bench
run, as validated here, never in the trial container (whose plugins differ by arm) and never on the
host. Judge cost is recorded apart from the arm's cost. The gold is model-labelled, and the strict
rule scores soft confirms as not asked (see the stated limit in RESULTS-H31). Then re-run the H29 comparison on vague2 with the judge, same tasks and arms, to isolate the
instrument effect; vague3 stays reserved for confirming a factory change, because every vague-ask conclusion so far used the keyword instrument that H31
showed misses a quarter to a third of real asks.
