# H35 (exploratory): what the vague-ask gap is made of

Zero-cost analysis, 2026-12-11, not pre-registered. Data: H29 and H30 vague2 trials (L0 + L1, 36 per
arm), strict labels from H31, hidden tests regraded per requirement in
[ANALYSIS-H34-join.md](ANALYSIS-H34-join.md). Scripts: [h35/](h35/).

## Asking is at parity

Ask-only requirements the agent asked about (strict gold): factory 28 of 69, baseline 30 of 69,
deferred 23 of 69, deferred-v2 29 of 69. Per requirement, factory and baseline ask the same ones
(bake-cancel R02, bake-deposit R01/R02, lend-fines R01: 6 of 6 each); the only difference is
lend-fines R02 (factory 4 of 6, baseline 6 of 6).

## Nine ask-only requirements are never asked by any arm

bake-cancel R07, bake-dozen R04/R05/R06, lend-due R04/R08, lend-holds R03/R04/R07: 0 asks in all 144
trials. Those trials pass or fail on the agent's default.

| Arm | Never-asked reqs passed | Asked-by-someone reqs passed | Fails explained only by never-asked reqs |
|---|---|---|---|
| factory | 20 / 39 | 26 / 30 | 17 of 20 |
| baseline | 24 / 39 | 26 / 30 | 13 of 15 |
| deferred | 16 / 39 | 16 / 30 | 16 of 27 |
| deferred-v2 | 17 / 39 | 20 / 30 | 15 of 25 |

- On requirements anyone asks about, factory and baseline are identical (26 of 30).
- Nearly all of the factory vs baseline gap is one default: lend-holds R07 (a hold on a title the
  member already has on loan), factory 1 of 6, baseline 5 of 6. Factory permits it; baseline refuses.
- bake-dozen R06 and lend-due R08 are 0 of 6 in every arm: no agent asks, no agent guesses. They make
  those two tasks unwinnable and add only noise.

## What this changes

1. "The factory trails baseline on vague asks" is not supported as an asking problem. Asking is at
   parity; the pass gap is mostly one default on one task, within noise overall (16 vs 21, p = 0.35).
2. The factory's real, measured vague-ask cost is money: 2.8x baseline per pass. That is the target.
3. Bench validity: an ask-only requirement that no arm asks about and no arm guesses measures nothing.
   Proposed rule for vague3: pilot each task with baseline; a requirement 0 of 6 asked and 0 of 6
   passed is rewritten (give the ask a hint that the decision exists) or dropped before the run.
4. The judge rerun of H29 drops in priority: the instrument moved few outcomes. It stays available
   behind the flag.

## Correction (2026-12-11, found while preparing H36)

PR #16's factory spent its first simulated-user round on a principles question in about 22
of 36 vague trials, and MAX_ROUNDS is 2. Baseline had both rounds for product questions. So
"asking is the same" compares the factory with one product round against baseline with two.
The factory still asked about 28 of 69 ask-only requirements against baseline's 30, but the
round budget was not equal. H36 removes the principles stop and tests the asking claim again
(its P5).
