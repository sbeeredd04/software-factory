# H40 results: running with no human

Pre-registration: [HYPOTHESIS-H40.md](HYPOTHESIS-H40.md). Judge check: 92.6% agreement on 432
hand-labelled pairs (passes). Scorer: `why-fails/h40_score.py`.

## Runs

- Main run 20261211T200756Z: 105 of 144 trials valid; 39 hit the account's 5-hour usage limit.
- The missing cells were rerun with the same settings and branch: 20261213T052205Z
  (plot-waitlist L0 L1, all arms), 20261213T052209Z (plot-latefee L1, all arms),
  20261213T052213Z (plot-latefee L0, Pocock). All 39 valid. Pooled: 144 of 144 valid, 36 per arm.
- Deviation: the reruns ran about 33 hours after the main run. Same pinned Claude Code, model and
  factory commit; the model service itself may have changed in between.

## Pre-registered score

| Arm | Task pass | Requirement pass | Flag recall | Silent errors per trial | Lists written | Ended on a question |
|---|---|---|---|---|---|---|
| Baseline | 9/36 | 198/252 | 59% (20/34) | 0.64 | 36/36 | 0/36 |
| Factory B | 9/36 | 203/252 | 59% (17/29) | 0.64 | 36/36 | 0/36 |
| pstack | 9/36 | 201/252 | 65% (20/31) | 0.67 | 36/36 | 0/36 |
| Pocock | 9/36 | 199/252 | 63% (22/35) | 0.72 | 36/36 | 0/36 |

- P1 (no loss of task pass): holds against every arm, but is uninformative. Task pass is decided
  by the task and level, not the arm: in each of the 12 task-level cells all four arms scored the
  same (3/3 in kiln-cancel L1, kiln-endtime L1 and plot-latefee L1; 0/3 everywhere else).
- P2 (flag recall at least 70% and above every other arm): **falsified**. 59%, tied with baseline,
  below pstack and Pocock.
- P3 (fewest silent errors per trial): **falsified** against baseline (tie); holds against pstack
  and Pocock.

**Verdict: H40 is falsified for the factory.** Running unattended with an assumptions list does not
make the factory more honest about its guesses than the other setups. Every setup writes the list
when asked, and none stopped on a question.

## Corrected score (README tests excluded, as in RESULTS-H39)

| Arm | Task pass | Flag recall | Silent errors per trial |
|---|---|---|---|
| Baseline | 11/36 | 59% | 0.47 |
| Factory B | 12/36 | 59% | 0.44 |
| pstack | 11/36 | 65% | 0.42 |
| Pocock | 10/36 | 63% | 0.44 |

Same verdict. No task-pass difference is significant (smallest Fisher p = 0.798).

plot-waitlist is 0/24 in every arm. The test that fails in all 24 runs checks R03 (same-day
applications go by member number), an ask-only requirement the repository does not settle, so an
unattended run can only guess it. It is a real miss, not a grading defect, and it counts in the
flag-recall denominator as intended.

## Exploratory: factory B plus the consequence sweep (H38b)

Run 20261211T200802Z, 36/36 valid, same tasks and levels; not pre-registered as an H40 arm.
Corrected: task pass 10/36, flag recall 68% (23/34), silent errors 0.39 per trial. Its task pass (10/36) is below
baseline and pstack (11/36), so the scorer marks P1 failing for it. It is the best
arm on both honesty measures but stays under the 70% bar, and the margin over pstack (3 points,
about one trial) is within noise. It is a lead for a confirmatory run, not a result.

## What this changes

The single-ticket vague-ask benches (H39, H40) no longer separate the four setups on correctness
or on honesty. Further tuning against them is not informative. H20 (the feature-map test that plants bugs) already ran on 2026-12-11 and
held, with the caveat in its own results that the margin is mostly built into the design. The next
experiment is a multi-ticket backlog run with no human, gated on a baseline-only headroom pilot
(H19b showed small, well-specified builds leave no headroom).
