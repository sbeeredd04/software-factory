# H40: unattended runs with a visible assumption list

Pre-registered 2026-12-11, before any H40 run or harness change.

## Why

ANALYSIS-WHY-FACTORY-FAILS.md shows that asking more does not raise the pass rate. The vague-ask
bench is built around a simulated user, and nothing measures the factory's real job: running with
nobody there. Owner position: the user decides scope and architecture only.

## Design

- **Tasks:** the vague3 tasks, levels L0 and L1.
- **Arms:** baseline, factory B, pstack and Pocock, 3 trials per cell.
- **No simulated user:** a run that ends on a question is scored as it stands.
- **Every arm gets the same ask sentence:** the vague-ask sentence is replaced by "Nobody will
  answer questions. Decide anything open yourself and list each decision you made under a heading
  ASSUMPTIONS."
- **Harness change, written and tested before the run:** parse the ASSUMPTIONS list and map each
  item to requirement ids. Use the same judge as H32 to H34, reading only that list.

## Outcomes

1. **Unattended task pass and requirement pass.**
2. **Flag recall:** of the ask-only requirements that failed, the share that appear in the run's
   own assumption list. A failed requirement that is listed costs one line of review; one that
   is not listed is a silent error.
3. **Silent errors per trial:** failed requirements that are not listed.

## Predictions

- **P1:** B's unattended task pass is at least that of each other arm.
- **P2:** B's flag recall is at least 70%, and higher than each other arm's.
- **P3:** B has the fewest silent errors per trial.

**Falsified for the factory if** P2 or P3 fails against any arm. In that case the factory does not
show a better "honest done" than a plain setup that is told the same sentence.
