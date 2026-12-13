# H15: a fair-base judge built on the agent's own tests does not fail wrong patches

Pre-registered before the run. Follows base-env/RESULTS.md (H13), where all four patches
scored reward 1.

## Theory

A change test the agent writes encodes the agent's own reading of the task. A wrong patch
and its own tests agree with each other, so they pass on the change and fail on a fair
base just as a right patch does. If so, fixing the base side (proposal fair-base.md,
option A) makes verdicts honest but would not have caught r1's losses. The lever would
then be where the example comes from (H11), not the base side.

## Sample

hard51-r1 factory trials whose agent/model.patch changes test files.
- reward 0 (all 4 such trials): flipt-3d5a345 w5GzfZj, flipt-cd18e54 gz5M545,
  vuls-5af1a22 T8qKR3J, protonmail-5f0745d Dq2jKc4.
- reward 1 (4, matched by repo and language): flipt-c188284 jgtCuk9, flipt-524f277
  BNbWRH4, vuls-ef2be3d LNUBvTK, protonmail-715dbd4 BiQW5jP.

Only each trial's own model.patch is used; never task tests or gold patches.

## Method

fair.sh-style, one fresh container per trial. Apply model.patch, run the trial's own changed
tests aimed (Go: `go test ./<dir>/` per test directory; jest: `npx --no-install jest <files>`
from the owning package) on head. Then revert the non-test files in place and run again
(fair base). Files kept on the base side: changed files matching the test patterns, or under
testdata/, fixtures/, __snapshots__/, test/ or tests/.

Classes per side: pass (exit 0); fail (tests ran and some failed); cannot-run (no test ran:
build failure, suite failed to run). "Discriminates (strict)" = head pass and base fail.
"Discriminates (broad)" = head pass and base fail or cannot-run where the error names an
identifier that the patch's non-test lines add.

## Predictions

- P1: broad discrimination in at least 3 of 4 reward-0 trials.
- P2: the broad rate on reward 0 is within 1 of the reward-1 rate.

## Falsified if

Broad discrimination on reward 0 is at most 1 of 4 while reward 1 is at least 3 of 4: the
agent's own tests then do separate wrong patches, and option A alone is the fix.

## Note

Small sample (4 vs 4). A null result here bounds, it does not prove.
