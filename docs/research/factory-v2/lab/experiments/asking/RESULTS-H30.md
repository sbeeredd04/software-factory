# H30 results: deferral wording

Run 2026-12-11 14:18 UTC against [HYPOTHESIS-H30.md](HYPOTHESIS-H30.md) (3cbd99e). 54 trials, all
valid, $7.86, on vague2. Compared with the H29 arms from the same day. Raw rows: [raw/h30](raw/h30/).

| # | Prediction | deferred-v2 | Status |
|---|---|---|---|
| 1 | L0+L1 trials with a product question >= 24/36 | 20/36 | **falsified** |
| 2 | L0+L1 passes >= 14/36 | 11/36 | **falsified** |
| 3 | Principles questions <= 3/54 | 0/54 | held |
| 4 | Stalls <= 5/54; L2 passes >= 17/18 | 2/54; 17/18 | held |

| | PR #16 factory (H29) | deferred (H29) | deferred-v2 | baseline (H29) |
|---|---|---|---|---|
| L0+L1 passes | 16/36 | 9/36 | 11/36 | 21/36 |
| Trials with a product question | 27/36 | 14/36 | 20/36 | 23/36 |
| Ask-only requirements passed | 79/105 | 57/105 | 65/105 | 84/105 |
| L0+L1 cost per pass | $0.381 | $0.531 | $0.461 | $0.135 |

Reading, as pre-registered: the wording is not the whole cause. Rewording recovered some questions
(14 to 20 trials) and two passes, but neither bar was met.

The gap to PR #16 is itself within noise: 16 vs 11 passes (two-sided Fisher p = 0.33) and 27 vs
20 trials with a product question (p = 0.137). So H30 shows no reliable difference between
the reworded deferral and PR #16, and also no reason to adopt it.

A mechanism I expected, the principles stop acting as the round where product questions get asked,
is contradicted by the data: in PR #16's vague trials only 5 of the 27 trials with a product question
also asked about principles (13 trials asked about principles). Product questions were asked in round
1 in 25 of 27 PR #16 trials and 20 of 20 deferred-v2 trials.

Decision: keep PR #16's step 5 as it is.

Correction to the H29 framing: factory vs baseline passes on vague asks (16 vs 21 of 36) are also
within noise (Fisher p = 0.346). Cost per pass ($0.381 vs $0.135) is a real gap. The question
precision gap (22/45 vs 45/61, p = 0.014) is mostly a counting artifact: the h29 script counted 12
principle-curation prompts and 3 frozen-example questions as product questions, because they lack the
word "principle". Without them, factory precision is about 21/30 against baseline 45/61. See
[ANALYSIS-H31-prep.md](ANALYSIS-H31-prep.md). The simulated user is also a confound for every asking
experiment: it sees only lines containing "?" and matches keywords as whole words ("refunded" misses
"refund"), so a real gap phrased differently gets "No preference." H31 tests the instrument itself.

Control check: the three factory arms differ only in `plugins/factory/skills/start/SKILL.md`
(diff --stat against the PR #16 commit), but the PR #16 arm ran from the main worktree and the two
deferral arms from a scratch worktree. The next comparison runs the control from a worktree too.
