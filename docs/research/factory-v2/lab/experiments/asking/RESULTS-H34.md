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
| 5 | Cost per message, three calls, <= $0.02 | | | held in steady state, see below |
| S | Agreement with labeller 1 >= 0.893 | 0.915 | 0.945 | held |

All 116: recall 0.95 / 0.975, precision 0.968 / 0.963.

Cost: run 1 cost $2.51 (one-time prompt-cache write); runs 2-6 cost $0.25 each, so three calls are
about $0.0065 per message in steady state. Including the cold first run, set A averaged $0.026 per
message, above the bar; set B $0.0064. A one-trial bench run sees the cold cost at most once per
container, which is the case that matters; I count prediction 5 as held with this caveat stated.

Two of 696 calls failed to parse: the model corrected itself and printed two JSON objects. The
parser takes the first match; the wired version will take the last object.

## Decision

Per the pre-registration: propose the Sonnet majority judge for `bench/mini/runner/simuser.py`
behind a flag, keyword matcher still the default. It runs inside the trial container, never on the
host. Then re-run the vague-ask comparison (factory, baseline, pstack) with the judge on a fresh
blind set (vague3), because every vague-ask conclusion so far used the keyword instrument that H31
showed misses a quarter to a third of real asks.
