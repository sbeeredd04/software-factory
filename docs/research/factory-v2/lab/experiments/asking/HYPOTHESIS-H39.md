# H39: four-arm held-out comparison on vague3

Pre-registered 2026-12-11, before any valid vague3 trial. vague3 was authored blind (f7bf313); its
only earlier run (155742Z) was invalid because of the usage limit.

## Question

On asks nobody has tuned against, is the best current factory (B: ask product questions first,
branch exp/h37-ask-first, 77c0bbf) at least as accurate as baseline Claude Code, pstack and the
Pocock skills? Cost is a guard rail, not an outcome.

## Design

- **Arms:** baseline, factory B, pstack and pocock (the pstack and pocock setups are as in H21).
- **Tasks:** the 6 vague3 tasks, levels L0, L1 and L2, 3 trials per cell, so 216 trials in all.
- **Settings:** Claude Code 2.1.332, sonnet, budget $3, timeout 900 s.
- **Simulated user:** the model judge (`--simuser-judge model`, validated in H32 to H34). It reads
  the whole message, so a list of options under a "which of these?" line is answered.
  ANALYSIS-WHY-FACTORY-FAILS.md, Finding 5, explains why this matters.
- **Exclusion rule, fixed now:** a task whose L0 and L1 trials all fail in every arm, or all pass
  in every arm, is reported but left out of the primary task-level comparison.

## Outcomes

1. **Primary:** task pass at L0 and L1, by arm, over the tasks the rule keeps.
2. **Co-primary:** requirement pass rate at L0 and L1, by arm, over every requirement of every
   valid trial.
3. **Secondary:**
   - L2 task pass;
   - ask-only requirements answered;
   - process-only question rounds;
   - stated or discoverable requirements broken.

## Predictions

- **P1:** B answers at least as many ask-only requirements as each other arm.
- **P2:** B has 0 process-only rounds and breaks no stated or discoverable requirement.
- **P3:** B's L2 task pass is at least 17 of 18, the same as each other arm.
- **P4 (the goal claim):** B's primary task pass is at least pstack's and at least Pocock's.

## Readout rules

- **P4 falsified:** if B is below either pstack or Pocock on the primary outcome by 3 or more
  trials, P4 is falsified for that arm, and the report says so plainly.
- **Inconclusive:** a difference under 3 trials is reported as inconclusive. No significance is
  claimed without a test: a Fisher exact test on task pass, and a task-level sign test.
