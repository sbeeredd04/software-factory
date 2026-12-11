# H39 results: four arms on vague3

Run 2026-12-11. Pre-registration: HYPOTHESIS-H39.md. Runs: baseline 20261211T190208Z, factory B
20261211T190214Z, pstack 20261211T190220Z, pocock 20261211T190226Z. 216 of 216 trials valid.
Scorer: `why-fails/h39_score.py`.

## Disclosed deviation: a grading defect

Two hidden tests (kiln-limit R04 `test_readme_states_the_limit`, plot-concession R03
`test_readme_states_the_current_rate`) read README.md next to the test file. The grader copies
hidden tests to `/grader`, so they failed in every trial of every arm, L2 included. The
pre-registered score is reported first and unchanged. The corrected score (`--corrected`)
counts a trial as passing when those two tests are its only failures. With them set aside, L2 is
18/18 in every arm, which is what a correct L2 grader should show.

## Primary outcome: task pass at L0 and L1, kept tasks

| Arm | Pre-registered (4 tasks excluded) | Corrected (2 tasks excluded) |
|---|---|---|
| baseline | 9/12 | 18/24 |
| factory B | 9/12 | 20/24 |
| pstack | 8/12 | 18/24 |
| pocock | 9/12 | 18/24 |

Fisher p, factory vs each arm: 1.000 pre-registered, 0.724 corrected.

## Secondary outcomes (L0 and L1 unless stated)

| Arm | Requirement pass | Ask-only answered | Process-only rounds | L2 pass (corrected) |
|---|---|---|---|---|
| baseline | 217/252 | 36/57 | 0/30 | 18/18 |
| factory B | 219/252 | 38/57 | 0/28 | 18/18 |
| pstack | 213/245 | 36/56 | 0/26 | 18/18 |
| pocock | 213/246 | 36/55 | 13/47 | 18/18 |

Stated or discoverable requirements broken, the defective tests set aside: baseline 5, factory 5,
pstack 3, pocock 5. They are kiln-endtime R05 (3 in every arm) and plot-waitlist R07 (2 in each
arm but pstack).

## Predictions

- **P1 (B answers at least as many ask-only requirements):** held, 38 against 36, 36 and 36.
- **P2 (no process rounds, no stated or discoverable requirement broken):** process rounds held at
  0. The second half is falsified: B broke 5, the same as baseline and Pocock.
- **P3 (B's L2 pass at least 17/18):** falsified as pre-registered (12/18, the grading defect, the
  same in every arm). Held on the corrected score (18/18).
- **P4 (B's primary pass at least pstack's and Pocock's):** held on both scores. Every difference
  is under 3 trials, so by the readout rule the comparison is inconclusive, not a win.

## Reading

On held-out vague asks the factory is no longer behind: it ties baseline, pstack and Pocock. It
is also not ahead. All four arms fail the same requirements (plot-waitlist's same-day tie-break,
kiln-endtime's cooling gap) and pass the same ones, so this bench can no longer separate the
stacks. Evidence that the factory is better has to come from work this bench does not test:
running unattended, multi-ticket backlogs and long tasks (H40 onward).
