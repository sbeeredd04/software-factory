# H10: the loop rarely reaches its own judge

Status: pre-registered before the run. Raw outputs go in this folder.

## Observation (replay, no model)

`bench/swe-pro/score_loop.py` was run over the 47 hard51-r1 factory trials. The output is in `r1-loop.jsonl`.

| measure | count |
|---|---|
| froze an example before the first code edit | 40 of 47 |
| any verify verdict recorded | 19 of 47 |
| a verdict that judged a frozen example (it ran and passed or failed) | 11 of 47 |
| run ended at phase verify with no verdict (agent stopped after advancing) | 17 of 47 |
| verdict `environment`, then parked | 12 of 19 verdicts |

Reward did not differ by whether an example was judged: 8 of 11 judged against 28 of 35 not judged (one unscored).

The completion condition was written down in most trials, but it decided the outcome in about a quarter of them. Two causes repeat:

- the session ends once the run is advanced to verify, because nothing requires verify to run;
- the whole-suite `checks.test` command errors for environment reasons (no npm, unrelated collection errors, Docker needed), so verify returns `environment` and parks.

Those trials ran the older flow, in which the agent wrote the evidence itself. The current kernel (this branch, after H7 to H9) runs the frozen examples itself during `factory verify`.

## Hypothesis

With the current kernel the loop still reaches a verdict that judges a frozen example in fewer than half of factory trials. Ending the session before verify and environment verdicts remain the main causes.

## Prediction and test

- **Run:** 7 factory-arm trials on the current branch with Claude Code 2.1.332, using `--max-weekly 0.9`:
  - 3 on `ids-protonmail.txt` (these also serve as H7 P3);
  - 1 each on the 4 tasks in `ids-spread.txt`.
- **Measure:** `score_loop.py` over every job, and nothing else.
- **H10 falsified if** `example_judged` is true in 4 or more of the 7 trials. If it is, the earlier no-judge rate belonged to the old flow, and the fix is not a completion gate.
- **H7 P3:** falsified if the example item runs in at most 1 of the 3 protonmail trials, or if verify passes on a patch with reward 0. The wording is unchanged from `example-languages/HYPOTHESIS.md`.
- **H9 P2:** tested only by trials whose lane is `fast`. With fewer than 2 fast-lane trials it is recorded as untested, not as passed.
- **Recorded, not judged:** lane, `lock_before_edit`, final phase, every verdict, reward, harness commit (it must be this branch's commit with no `+dirty`), wall time and turns.

## Not claimed

These are tuning-set tasks, so nothing here bears on correctness against baseline or pstack. That needs the pre-registered held-out run.
