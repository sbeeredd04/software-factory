# H36: the principles stop on tight specs (pre-registered)

Committed before any H36 trial ran. Exploratory analysis behind it: saved H29 and H30
transcripts, no new model calls.

## What the saved runs show

- On tight specs (L2), PR #16's factory ends its first run with a question in 15 of 18
  trials. In every one of them the question is principle approval from `factory:principles`,
  which `factory:start` step 5 invokes when the project has no principles. The simulated user
  answers "no preference" and nothing is recorded, so the detour adds no product value here.
- Token-weighted cost split of PR #16 L2 trials (list prices as weights; per trial): routing
  before the detour 0.055, the principles detour 0.056, the build 0.160. The detour is about
  21% of L2 cost. Baseline's whole trial is 0.109 on the same weights.
- The deferred-v2 arm (H30) never stops at L2 and costs 14% less than PR #16, close to the
  21% the split predicts. Removing the detour alone cannot reach the GOAL bar of 1.2 x
  baseline at L2: routing plus build is still about 2 x baseline.
- Every bench trial is a fresh project, so the bench charges a once-per-project onboarding
  step on every trial. In real use the detour also repeats in every conversation when the
  developer declines, because "do not ask again" holds only within a conversation.
- On vague asks (L0, L1) the principles question used up the first simulated-user round in
  about 22 of 36 PR #16 trials (MAX_ROUNDS is 2). The factory therefore had one fewer round
  for product questions than baseline in H29, H30 and H35. See the correction in
  `../asking/ANALYSIS-H35.md`.

## Theory

A question that does not change the work costs a full extra session turn (resume, re-read
context, cache writes). Principles shape later work, but on a first, fully specified ask the
developer has nothing to approve and the stop only delays delivery.

## Arms (run at the same time, vague2, L0 L1 L2, 3 trials, Claude Code 2.1.332)

1. **control:** PR #16 head (c9b2750 plus the bench seed option, which is off).
2. **defer:** branch `exp/h36-principles-defer`. Start step 5 and route.md no longer invoke
   `factory:principles` before the work and ask nothing; the route line offers "set up
   principles" as a statement.
3. **seeded:** PR #16 skills, with one approved principle recorded through
   `factory intent append` before the session (`BENCH_FACTORY_SEED_PRINCIPLE`). It measures a
   project past onboarding. Principle text: "Keep each change small and within the ticket's
   scope."

## Predictions

- **P1 (cost):** defer's total L2 cost is at most 0.90 x control's L2 cost. Expected about
  0.80. Falsified if the drop is under 10%.
- **P2 (correctness, tight):** defer passes at least 17 of 18 L2 trials.
- **P3 (stops):** at most 3 of 18 defer L2 trials have a conversation round. Control is
  expected at 12 or more.
- **P4 (onboarding share):** seeded's L2 cost is within 15% of defer's, and at most 3 of 18
  seeded L2 trials have a round.
- **P5 (vague, directional):** defer passes at least as many L0+L1 trials as control.
  Falsified if defer is 3 or more lower; a gap of 1 or 2 is inconclusive.
- **P6 (GOAL bar, expected to fail):** defer's L2 cost per pass is at most 1.2 x H29
  baseline's. Expected near 1.9 x. If it fails, the next cut targets routing and build
  turns (12.2 turns a trial against baseline's 4.9).
- **A/A:** control's L2 cost is within 20% of H29 factory's ($3.23 for 18 trials).
  Otherwise run-to-run drift is too large for P1 and is reported first.

## Decision rule

If P1, P2 and P3 hold and P5 is not falsified, adopt the defer change into PR #16. Principle
capture then happens when the developer asks for it or when `factory:improve` promotes
repeated lessons.
