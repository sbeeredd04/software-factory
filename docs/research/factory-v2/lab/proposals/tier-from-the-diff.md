# Proposal: the risk tier comes from the diff only (SPINE AD-10)

Status: implemented on the lab branch in 5061948, 2026-12-05. It brings the code in line with
AD-10 as written, so SPINE needs no edit. It is listed for the owner because it removes a stop
for a person.

## Problem

AD-10 names two tier inputs: protected paths and the number of changed lines. `verify_run.py`
had a third, `_escalate`: every `fail` verdict raised the stored tier one step. A diff over
`tier.medium_lines` therefore reached high after one failed verify and a small diff after two.
The next verify then parked the run for plan approval before the AD-8 budget of three attempts
was spent. The park question said "The diff raised this run to tier high" and quoted the size
reasons, which did not explain the raise.

On the HARD-51 dev set (quality3-r1, kernel run records in each factory trial's
`agent/bench-meta.json`) 12 of the 18 factory parks reached tier high this way, and 11 of those
12 passed the pristine re-grade. Size alone parked one run.

## Change

- `_escalate` is removed. The tier comes from `factory tier` (paths and size) only.
- A run that keeps failing stops through the AD-8 budget: after `max_attempts` failed verdicts
  it parks with the budget question.
- The verify JSON field `escalated` is true only when verify parked because the tier is high.
  `references/verify.md` says so.

## Evidence

- Ticket `tier-from-the-diff`, three frozen examples. All three fail on the base c7d6da7.
  Two pass on 5061948. The third, `reject-repeated-failures-park-as-a-tier-raise.py`, fails
  on 5061948 for a scaffold reason: its scratch project has no `.gitignore`, so the bytecode
  written by the check runs counts as an untracked binary change (medium by design). With
  `__pycache__/` ignored it fails on the base and passes on the change. The kernel refuses to
  re-freeze in build, so replacing it needs a new intake that a person approves.
- `tests/test_lean.py`: a new test that four failed verifies keep the tier low and park on the
  budget; one existing assertion that pinned the old raise now expects `low`.
- `factory regress`: the seven T1 cases pass. `bash scripts/check.sh` passes.

## What the owner decides

- Whether repeated failure should still involve a person before the budget is spent. If yes,
  that belongs in AD-8 as a budget rule, not in the tier.
- Whether to approve the new intake that replaces the frozen reject example.
