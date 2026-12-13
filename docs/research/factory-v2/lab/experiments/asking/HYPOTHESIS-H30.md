# H30: does the deferral cost questions only because of its wording?

Committed before the run. Status: pre-registered.

## Why

H29 (RESULTS-H29.md): deferring principles to the report cut the L0+L1 trials with a product question
from 27 to 14 of 36 and passes from 16 to 9. The deferred step 5 began "do not stop the task for it".
Theory: the agent generalised that to "do not stop to ask". If so, wording that limits the deferral to
principles should restore the questions while keeping principles out of the way.

## Arm

`deferred-v2`: exp/h30-defer-wording (on top of exp/h28-defer-principles). Step 5 reads: "If
`principles` is 0, record none now and go on to step 6. This is only about principles: ask the
developer what the task itself needs exactly as you otherwise would." Everything else as H29: vague2,
attended, L0 L1 L2, 3 trials, claude-sonnet-5-5, Claude Code 2.1.332, $3 cap. Compared against the
H29 rows of the other arms (same day, same tasks).

## Predictions

1. L0+L1 trials with a product question >= 24/36 (H29: PR #16 factory 27, deferred 14).
2. L0+L1 passes >= 14/36 (PR #16 factory 16 minus 2).
3. Principles questions <= 3/54.
4. Kernel stalls <= 5/54; L2 passes >= 17/18.

## Reading

- 1 and 2 hold: the H29 loss was the wording; propose deferred-v2 for adoption, after a check on a
  third blind set.
- 1 fails: the wording is not the cause; look for another difference between the two factory arms.
- Caveat fixed in advance: vague2 is no longer fresh for this question, since H29 diagnosed on it.
