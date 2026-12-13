# H36 results: the principles stop on tight specs

Pre-registered in `HYPOTHESIS-H36.md` (e44876b). Three arms ran concurrently on vague2,
L0 L1 L2, 3 trials each, Claude Code 2.1.332, Sonnet. All 162 trials valid.
Run stamps: control 20261211T152712Z, defer 20261211T152721Z, seeded 20261211T152730Z.

| Arm | L2 pass | L2 cost | L2 trials with a round | L0+L1 pass | L0+L1 cost | L0+L1 trials that asked |
|---|---|---|---|---|---|---|
| control (PR #16) | 17/18 | $3.25 | 17/18 | 16/36 | $6.03 | 35/36 |
| defer (no detour) | 18/18 | $2.80 | 1/18 | 8/36 | $5.09 | 17/36 |
| seeded (one principle recorded) | 18/18 | $3.13 | 3/18 | 14/36 | $5.13 | 17/36 |
| H29 baseline, for reference | 18/18 | $1.42 | 2/18 | 21/36 | $2.84 | 23/36 |

## Predictions

- **A/A held.** Control L2 cost $3.25 against H29 factory's $3.23; control L0+L1 passes 16,
  the same as H29.
- **P1 held.** Defer L2 cost is 0.86 x control (a 14% drop; 10% was the bar, 20% expected).
- **P2 held.** Defer passed 18/18 at L2.
- **P3 held.** 1 of 18 defer L2 trials had a round, against 17 of 18 for control.
- **P4 held.** Seeded L2 cost is 12% above defer's (bar 15%), with 3 of 18 trials having a
  round.
- **P5 falsified.** Defer passed 8 of 36 vague trials against control's 16 (Fisher two-sided
  p = 0.079). The pre-registered rule counts 3 or more lower as falsified.
- **P6 failed, as expected.** Defer L2 cost per pass is $0.156 against baseline's $0.079,
  2.0 x. The bar is 1.2 x.

## What it means

- The principles stop works as an accidental clarifying round on vague asks. With it, the
  factory asked something in 35 of 36 vague trials, and about 14 of those first messages also
  carried product questions (H29 transcripts). Without it, defer and seeded asked in only 17
  of 36, fewer than baseline's 23.
- Defer (8) and seeded (14) ask equally often, and their gap is within noise (p = 0.20). The
  seeded arm did not stop either, so the honest reading is that removing the pause costs
  vague-ask passes, with defer's 8 likely at the low end of noise.
- The deeper defect is that the factory does not ask product questions on vague asks unless
  something forces a pause. That is the same weakness H26 to H30 circled.
- Decision, per the pre-registered rule: the defer change is **not adopted**. It saves 14% at
  L2 and costs vague-ask correctness, and correctness comes first.

## Next

H37 keeps the pause where it helps and drops it where it doesn't: skip the principles stop
only when the ask is fully specified. Separately, the GOAL cost bar needs cuts to routing and
build turns (defer still takes 10.6 turns a trial at L2 against baseline's 5.6).
