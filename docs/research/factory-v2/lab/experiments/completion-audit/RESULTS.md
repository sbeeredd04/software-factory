# H10 results: the loop did not reach its judge in any of 7 trials

Run on 2026-12-10. The plugins were staged from 05a2c3a. Claude Code was 2.1.332 and the model was sonnet-5-5. The raw rows are in `h10-rows.jsonl` (from `score_loop.py`) and the wall times in `h10-wall-seconds.txt`.

## Verdicts on the pre-registered predictions

| Prediction | Threshold | Result | Verdict |
|---|---|---|---|
| H10: a verdict judges a frozen example in fewer than half of the trials | falsified at 4 or more of 7 | 0 of 7 | **holds** |
| H7 P3: the example item runs in at least 2 of the 3 protonmail trials | falsified at 1 or fewer | 0 of 3, because no example was written | **falsified as written; the runner itself is untested** |
| H9 P2: a fast-lane trial freezes an example before its first code edit | falsified at 1 or fewer of 3 | 0 of 6 fast-lane trials | **falsified** |

## What happened

- **Lane and examples:** 6 trials took the fast lane (`lane_reason: a specified fix`). One trial (protonmail RaBVPtn) never called the factory. None wrote an example, although every ask named behaviour. The skill text added for H9 did not change the behaviour.
- **Verify:** it never passed. In 5 trials it failed `discriminate`:
  - The agent's own change tests either passed on the base too (ansible) or could not be run on their own. In protonmail the root `package.json` has no test script, so `npm test` failed on both sides and was marked inconclusive. NodeBB's tests are mocha (`test/user.js`), which `_TEST_FILE` does not match; its `npm test` exited 254 on the base worktree, which has no `package.json` or `node_modules`.
  - Follow-up H13 (experiments/base-env) shows the base worktree itself is not a fair base: in all four replayed tasks the verdict class changed on a fair base.
  - The project test command was wrong (openlibrary is Python, but setup chose `npm test`, as it did in all 8 openlibrary r1 trials) or was red on the base (445 ansible failures on both sides).
- **Endings:** 4 runs ended in `build` after a failed verify, either released or out of attempts. 2 runs parked: one on a 639-line diff that reached tier high, one after the agent edited `.factory/overrides.toml`.
- **Time:** in ansible, each verify ran the whole suite twice and took about 13 minutes. Three verifies took about 40 of the trial's 46 minutes and produced no signal.
- **Reward:** 7 of 7 trials passed the hidden tests, including two tasks the r1 factory arm lost (protonmail Dq2jKc4 and ansible WCNarye). The factory's checks played no part in any of these passes. They come from the model and are not evidence for the factory.

## Notes on the method

- `score_loop.py` was changed during the run, at commit 1 of the results, to read the lane from begin's JSON. The pre-registered measures are unchanged.
- That edit was to a tracked file, so the NodeBB trial staged as `05a2c3a+dirty`. Its plugins come from `git archive HEAD`, so the plugin code was the same in all 7 trials.
- These are tuning tasks, so nothing here is a correctness claim.

## What this says about the fundamentals

1. **Prose does not make the agent write an example.** That makes 0 of 61 in earlier runs and 0 of 6 here. Agent compliance cannot be the gate.
2. **The discrimination rule has no satisfiable path in the fast lane:**
   - without a frozen example, only a change test can satisfy it;
   - a change test is aimed only for pytest and go test;
   - the whole-suite check is usually red on SWE-bench Pro images.

   So verify fails for reasons unrelated to the change, and a failed verify carries no information.
3. **Verify's cost does not depend on its value.** Two whole-suite runs per verify cost more than the build on big repos.
4. **In unattended mode a park ends the run.** The tier-high park on line count ends the run before any check runs.

The next hypotheses (H11 and H12) follow from items 1 to 3. See `../../proposals/judge-reachability.md`.

## Scorer correction (after the run)

score_loop.py missed edits made by inline scripts (`python3 - <<'E' ... write_text(...)`). With
the fix, first_edit_step moves for three trials: openlibrary 40 to 26 (matches a manual read),
NodeBB none to 21, ansible 21 to 17. lock_before_edit stays false in all 7, so no H10 outcome
changes. Rescored rows: h10-rows-rescored.jsonl. The r1 replay (r1-loop.jsonl) used the old
scorer; its lock_before_edit counts are an upper bound.
