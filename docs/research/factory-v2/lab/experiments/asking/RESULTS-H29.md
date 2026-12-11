# H29 results: the vague-ask fixes on six fresh tasks

> **Instrument warning (added after H31):** the simulated user used here misses a quarter to a third of
> real asks. Measured effect on passes is small (at most 3 factory, 1 baseline and 4 deferred fails
> would plausibly flip; most failures are requirements never asked), so the ordering below stands. See [RESULTS-H31.md](RESULTS-H31.md) and [RESULTS-H34.md](RESULTS-H34.md).

Run 2026-12-11 14:04 UTC against [HYPOTHESIS-H29.md](HYPOTHESIS-H29.md) (fd34bc9), on bench/mini/vague2
(authored blind). 162 trials, all valid, $21.18. A first start at 12:37 UTC hit the account's usage
limit within two minutes; all three partial runs were discarded unread and every arm was rerun.
Raw rows: [raw/h29](raw/h29/).

## Verdict

| # | Prediction | factory (PR #16) | deferred | baseline | Status |
|---|---|---|---|---|---|
| 1 | Deferred L0+L1 passes >= baseline - 3 | 16/36 | **9/36** | 21/36 | **falsified** |
| 2 | Principles questions: factory >= 27/54, deferred <= 3/54 | **23/54** | 0/54 | 0/54 | factory part **falsified**; deferred part held |
| 3 | Kernel stalls <= 5/54 per factory arm | 3/54 | 5/54 | n/a | held (deferred at the bar) |
| 4 | L2: deferred passes >= baseline - 1, cost per pass <= 2.5x | 18/18, 2.3x | 17/18, 2.1x | 18/18, $0.079 | held |
| 5 | Deferred ask-only share >= baseline - 5 points | 75.2% | **54.3%** | 80.0% | **falsified** |

Reading, as pre-registered: prediction 1 failed, so the old-set gains for the deferred variant were
fitted to the old tasks. The stall fix (prediction 3) and the tight-spec cost (prediction 4) did
carry over.

## Numbers

| | factory | deferred | baseline |
|---|---|---|---|
| L0+L1 passes | 16/36 | 9/36 | 21/36 |
| L0+L1 ask-only requirements passed | 79/105 | 57/105 | 84/105 |
| L0+L1 cost per pass | $0.381 | $0.531 | $0.135 |
| L2 passes | 18/18 | 17/18 | 18/18 |
| L2 cost per pass | $0.180 | $0.166 | $0.079 |
| L0+L1 trials with a product question | 27/36 | 14/36 | 23/36 |
| Product questions asked (matched a requirement) | 45 (22) | 21 (16) | 61 (45) |

## What the deferral did

- Deferring principles took the principles question away (0/54), as intended, but it also halved the
  trials in which the factory asked any product question (27 to 14 of 36). Every deferred-arm question
  came in the first round.
- The only difference between the two factory arms is step 5 of the start skill. The deferred text
  begins "do not stop the task for it"; the likeliest reading is that the agent took this as "do not
  stop to ask", not only "do not stop for principles". This is a hypothesis, not a measured cause.
- On the old six tasks the deferral cost nothing (H28 17/36 against H26c 16/36). The fresh set
  disagrees by 7 passes. With n = 3 per cell this is suggestive, not settled; it is enough to withdraw
  the recommendation to adopt the deferral as worded.

## Where the factory still loses to baseline

- PR #16 factory against baseline at L0+L1: 16 against 21 passes, 75% against 80% of ask-only
  requirements, 2.8x the cost per pass.
- Its product questions hit a real gap less often: 22 of 45 against 45 of 61.
- lend-holds is the largest gap (factory 1/6, baseline 5/6). Baseline asked one question in six
  trials and still guessed the rule; the factory decided it differently and wrote its choice in the
  report ("two things the ask didn't specify") instead of asking.
- bake-dozen and lend-due fail in every arm (0/6 each at L0+L1); those tasks do not separate the arms.

## Kernel stalls

- factory: bake-cancel L1 t1, lend-due L1 t1, lend-fines L1 t1, each ending in phase build; two of
  the three still passed the hidden tests.
- deferred: bake-cancel L0 t2 (stopped before any edit), bake-deposit L0 t2 and t3, lend-fines L1 t3,
  lend-holds L2 t3 (two tickets opened); one passed.

## Caveats

- n = 3 per cell; differences of one or two passes per task are noise.
- The three arms ran at the same time on one machine; the usage limit was not hit in this run (no
  result says so).
