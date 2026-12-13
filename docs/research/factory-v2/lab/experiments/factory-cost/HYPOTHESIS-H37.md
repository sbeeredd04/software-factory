# H37: keep the pause where it helps (pre-registered)

Committed before any H37 trial ran. Follows `RESULTS-H36.md`: removing the principles stop
cut tight-spec cost 14% but vague-ask passes fell from 16/36 to 8/36, because the stop was
the factory's only reliable pause for product questions.

## Theory

The factory should pause only when the ask leaves product decisions open, and the pause
should carry product questions, not principle approval. Two ways to get there:

- **A, tight-skip** (`exp/h37-tight-skip`, 962b672): keep the principles stop, but skip it
  when the ask is fully specified (states the rule and the expected results).
- **B, ask-first** (`exp/h37-ask-first`, 77c0bbf): never stop for principles before the work;
  instead, `factory:start` asks the open product decisions in one message before handing to
  the loop, and goes straight on when nothing is open.

## Runs (concurrent; vague2, L0 L1 L2, Claude Code 2.1.332, Sonnet)

- A and B: 6 trials a cell (108 trials each).
- Control (PR #16 head, de7bfe4): 3 more trials a cell, pooled with the H36 control for 6 a
  cell. An A/A check compares the two control halves.

## Predictions (rates over 72 vague trials, 36 tight trials)

- **P1 (A, tight cost):** A's L2 cost per trial is at most 0.90 x control's, and at most 15% of
  A's L2 trials have a round.
- **P2 (A, vague):** A's L0+L1 pass rate is no more than 8 points below control's.
- **P3 (B, vague):** B's L0+L1 pass rate is at least control's. Falsified if 8 or more points
  below.
- **P4 (B, asking):** B asks something in at least 80% of vague trials, and its mean
  ask recall is at least control's.
- **P5 (B, tight):** B's L2 cost per trial is at most 0.90 x control's, with at most 15% of L2
  trials having a round, and L2 passes at least 34 of 36.
- **P6 (both, correctness at L2):** A and B pass at least 34 of 36 L2 trials.
- **A/A:** the new control half's L0+L1 pass rate is within 15 points of the H36 control's.

## Decision rule

Adopt the arm whose predictions hold, preferring B if both hold (it asks product questions on
purpose rather than relying on a principles detour). If neither holds, keep PR #16 as it is.
Baseline (H29: 21/36 vague, $0.079 per L2 pass) stays the reference for the GOAL bar.
