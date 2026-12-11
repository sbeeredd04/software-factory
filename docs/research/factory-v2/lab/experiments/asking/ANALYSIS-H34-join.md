# H34 join: keyword simulated user vs hidden-test failures (H29 + H30, L0/L1)

All counts come from scripts in <scratch>/h34join/
(regrade.py, join.py, breakdown.py; outputs regrade.json, per_trial.json, summary.json).

## Method

- Trials: the L0 and L1 rows of results/20261211T140407Z (factory), T140412Z (deferred),
  T140417Z (baseline) and T141848Z (deferred-v2): 36 per arm, 144 in all. The results rows
  carry arm "factory" for the deferred stamps, so the arm comes from the stamp.
- Fail = task_pass false (no vague2 task has a grade.py, so task_pass = hidden_pass).
- Failing requirements: the rows keep only a 400-character hidden_tail, which misses some
  FAILED lines (8 trials). So each trial was regraded locally: base repo
  (bench/mini/vague2/repos/<repo>) + the trial's .diff + hidden/ tests, with the runner's own
  pytest flags (-rA, importlib mode), run on the host with miniconda Python 3.13 and pytest
  9.1.1, not in the bench image. Per-test passed/total matched the recorded
  hidden_passed/hidden_total in 144 of 144 trials. In the 136 trials whose hidden_tail lists
  every failure, the failing test names also match (136/136). Tests map to requirements via the
  "# req: Rxx" comment above each test (the runner's req_ids rule in layout.py).
- Answered set: union of questions[].answered in the results row. It equals the union of
  mkey "matched" over the trial's messages in all 144 trials. No mkey message falls in an
  unanswered (post-cap) round, so the MAX_ROUNDS cap plays no part here. Checked from the rows as well: 1 trial (factory,
  a pass) has questions in a round past its last answered round, and no question anywhere
  has matched ids that were left unanswered.
- Gold asked: labels_intersection.jsonl does not exist, so strict = labels ∩ labels2 and
  lenient = labels ∪ labels2, each taken per message and then unioned over the trial. A third column uses the H34-A judge (out-h34-A.jsonl;
  m023 and m048 have ok=false and count as no labels).
- U = (gold-asked over the trial's messages) minus (answered). Under strict and lenient gold every requirement in U has a hidden test. Under judge gold one
  baseline trial has only an untested requirement in U (see U_tested in per_trial.json).

## Results, strict gold (labels ∩ labels2)

| arm | trials | fails | fails with a U-req failing | trials with U non-empty | fails with U non-empty | flip upper bound |
|---|---|---|---|---|---|---|
| factory | 36 | 20 | 3 | 5 | 3 | 3 |
| deferred | 36 | 27 | 5 | 5 | 5 | 4 |
| baseline | 36 | 15 | 2 | 4 | 3 | 1 |
| deferred-v2 | 36 | 25 | 5 | 8 | 7 | 4 |
| all | 144 | 87 | 15 | 22 | 18 | 12 |

## Lenient gold (labels ∪ labels2)

| arm | trials | fails | fails with a U-req failing | trials with U non-empty | fails with U non-empty | flip upper bound |
|---|---|---|---|---|---|---|
| factory | 36 | 20 | 3 | 5 | 3 | 3 |
| deferred | 36 | 27 | 5 | 6 | 6 | 4 |
| baseline | 36 | 15 | 2 | 4 | 3 | 1 |
| deferred-v2 | 36 | 25 | 5 | 9 | 8 | 4 |
| all | 144 | 87 | 15 | 24 | 20 | 12 |

## Judge gold (H34-A)

| arm | trials | fails | fails with a U-req failing | trials with U non-empty | fails with U non-empty | flip upper bound |
|---|---|---|---|---|---|---|
| factory | 36 | 20 | 3 | 4 | 3 | 3 |
| deferred | 36 | 27 | 5 | 5 | 5 | 4 |
| baseline | 36 | 15 | 2 | 5 | 2 | 1 |
| deferred-v2 | 36 | 25 | 5 | 7 | 7 | 4 |
| all | 144 | 87 | 15 | 21 | 17 | 12 |

The "fails with a U-req failing" and "flip upper bound" columns are the same under all three
golds. The same 15 failing trials appear in each.

Flip upper bound = a failing trial whose failing requirements are all in U. It assumes that
answering U would have fixed those tests, so it is an upper bound.

## Where the failing requirements sit (strict gold, requirement instances in failing trials)

| arm | fails | fails with no labelled message | failing reqs | in U (asked, not answered) | answered | not asked |
|---|---|---|---|---|---|---|
| factory | 20 | 1 | 23 | 4 | 0 | 19 |
| deferred | 27 | 21 | 54 | 7 | 0 | 47 |
| baseline | 15 | 9 | 19 | 3 | 1 | 15 |
| deferred-v2 | 25 | 15 | 58 | 8 | 1 | 49 |

Tags of failing requirement instances over all failing trials: A 111, D 30, S 13.

## Reading

- The keyword matcher not answering a requirement that was really asked accounts for 15 of
  87 failing trials (factory 3/20, deferred 5/27, baseline 2/15, deferred-v2 5/25). At most
  12 would plausibly flip to pass (factory 3, deferred 4, baseline 1, deferred-v2 4).
  The result barely moves between strict, lenient and judge gold.
- Most failures come from requirements the agent never asked about: 130 of 154 failing
  requirement instances. For deferred and deferred-v2 the main cause is not asking at all:
  21/27 and 15/25 of their fails have no labelled message. See the caveat below.
- Correcting the matcher would narrow the gap between arms only a little. With every
  flip-bound fail flipped, fails become factory 17, deferred 23, baseline 14, deferred-v2 21.
  Baseline still has the fewest fails.
- The misses cluster on bake-deposit (R01/R02) and bake-cancel (R02): 14 of the 15 trials
  are bake-*. Where the misses happen differs: in deferred-v2 bake-deposit L1 trial 1, the
  question extracted for matching is only "What deposit rule do we actually want? I need two
  things:". The list under it never reaches the matcher, so part of U comes from question
  extraction (message_questions), not from keywords. This was looked at in a single trial,
  not counted.

## Caveat: asks the labels never saw (U is a lower bound)

The mkey/labels set (h31/extract.py) only holds blocks from rounds the simulated user
answered. A round counts as answered only when simuser.message_questions found a line with a
"?" in it. If an agent asks in a form with no "?" line ("Tell me which rule is right", "Reply
\"yes\" to confirm", "paused until you answer the refund question above"), the user never
replies, and the trial has no labelled message at all.

- All 52 trials with no labelled message have rounds = 0 (factory 1, deferred 22, baseline 13,
  deferred-v2 16).
- blocked.py matches a fixed regex of stop-and-wait phrases in the final message of those
  trials. It finds 6 that stopped to wait for an answer that never came, and all 6 are fails:
  - factory: bake-dozen L1 t2
  - deferred: bake-cancel L0 t2 (0/10 hidden), bake-deposit L0 t2, bake-deposit L0 t3, lend-fines L1 t3
  - deferred-v2: bake-cancel L0 t2 (0/10)
- These are also simulated-user misses, but at the question-extraction step rather than the
  keyword step. They sit outside the U counts above. The regex is a heuristic, so the count may
  be incomplete; asky.py prints the wider phrase matches. If these 6 are added, the user-side
  miss count is factory 4/20, deferred 9/27, baseline 2/15 and deferred-v2 6/25.

## Trials counted under "fails with a U-req failing" (strict)

factory: bake-cancel L1 t2, bake-cancel L1 t3, bake-deposit L0 t2
deferred: bake-cancel L0 t3 (not a flip: R01, R07 also fail), bake-cancel L1 t1, bake-cancel L1 t2, bake-deposit L1 t3, lend-fines L0 t1
baseline: bake-deposit L0 t3 (not a flip: R02 fails, U={R01}), bake-deposit L1 t1
deferred-v2: bake-cancel L1 t1, bake-deposit L0 t1 (not a flip: U={R01}), bake-deposit L0 t2, bake-deposit L1 t1, bake-deposit L1 t3
