# H38 results: consequence requirements

Pre-registration: HYPOTHESIS-H38.md (H38a in 485ea6f, H38b in 91a26bc, both before their runs).

## H38a: is the factory's miss on consequence requirements real?

R07 pass where R07 was not answered, L0 and L1, keyword user.

| Task | Baseline | Factory B | Gap |
|---|---|---|---|
| bake-cancel | 16/17 (94%) | 13/24 (54%) | 40 points, Fisher p = 0.006 |
| lend-holds | 15/18 (83%) | 1/2 | not measurable: B asked about R07 in 9 of 12 trials |

P1 held on bake-cancel. H38a is not falsified.

## H38b: a consequence sweep before the open-decisions question

Branch exp/h38b-consequence (b0fbb22). Runs: vague2 20261211T193031Z (24/24 valid) and vague3
20261211T193056Z (54/54 valid, model judge).

| Measure | Factory B (before) | Factory B + sweep | Baseline |
|---|---|---|---|
| bake-cancel R07, unanswered | 13/24 (54%) | 11/11 (100%) | 16/17 (94%) |
| bake-cancel task pass | 7/12 (H38a) | 11/12 | 11/12 |
| lend-holds task pass | 9/12 (H38a) | 7/12 | 9/12 |
| vague3 primary pass, corrected, L0+L1 | 20/24 (H39) | 20/24 | 18/24 |
| vague3 requirement pass, L0+L1 | 219/252 | 220/252 | 217/252 |
| vague3 L2 pass, corrected | 18/18 | 17/18 | 18/18 |

- **P2 (R07 within 15 points of baseline):** held on bake-cancel (100% against 94%). Not
  measurable on lend-holds, where the factory asks about R07 instead.
- **P3 (no other requirement worse by more than 1 trial in 12):** held. The worst change is
  lend-holds R01 to R03, 2 failures in 10 scorable trials against 1 in 11. Disclosed: lend-holds
  task pass fell from 9/12 to 7/12. Four of its five failures changed the holds API the hidden
  tests call (2 of B's three failures in H38a did the same), so it is the contract-drift failure
  of ANALYSIS-WHY-FACTORY-FAILS.md Finding 2, and the sample is too small to say whether the
  sweep made it worse.
- **P4 (vague3 guard, no task loses more than 1 of 6):** held. Every vague3 task scored the same
  as B in H39.

## Reading

The sweep closes the consequence gap where the gap was measured and costs nothing on the held-out
set. It is adopted into the factory candidate (B + sweep). Contract drift on lend-holds stays an
open problem and is watched in the next runs.
