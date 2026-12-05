# Proposal: change tests as discriminating evidence (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in f9aa0f2. SPINE is
not edited until the owner accepts.

## Problem

`factory verify` passes only when some check failed on the base and passed on the change
(`_needs_discrimination`). AD-9 names two such checks: frozen examples and a bug ticket's
reproduction commit. The fast lane writes no examples, and `factory begin` stored every
fast-lane ask as `kind: bug`, so a specified feature could pass only through a commit named
`test(<scope>): reproduce <id>` that touched test files alone and came before the fix.

On the HARD-51 dev set (run quality3-r1), 45 of 51 factory trials opened a run. Their run
records (`factory_runs` in each trial's `agent/bench-meta.json`) hold 40 verdicts: 35
`fail`, 5 `environment`, none `pass`. `bug-repro` failed in 39 of the 40 and in 33 of the
45 runs; it passed in one run. The agents had written tests: factory trials edited a test file
in 28 of 51 trials, as many as pstack and twice baseline. The gate did not accept the evidence
it was given.

## Proposed rule

Add to AD-9:

- For any ticket kind, each test file the change adds or edits (working tree against
  `base_sha`, files under `.factory/` left out) runs on the base with that file overlaid and
  on the change, with the runner derived from `checks.test`. It is recorded as
  `change-test`.
  - Fails on the base and passes on the change: `pass`, and it discriminates.
  - Fails on the change: `fail`.
  - Passes on both: `skipped`; it is not discrimination.
- A test file is one a runner collects by name (`test_*.py`, `*_test.py`, `*_test.go`,
  `*.test.js` and `*.spec.ts` and their kin, `*_spec.rb`), not any file under `tests/`.
- A bug ticket keeps the reproduction commit check unchanged.

And to the begin rule: a ticket that `factory begin` creates is `kind: feature`, the AD-5
default, with the chosen lane on a `lane:` line in the stored ask. Begin reads that line
before the kind, so begin again stays on the lane it chose.

## What it does not change

- An example that passes on the base still fails the verdict.
- Skipped is still not a pass: with no example, reproduction or change test that
  discriminates, verify fails with `discriminate`.
- The configured test and lint commands still run on the change only. Comparing them with
  the base is a separate proposal ([ad9-base-relative-checks.md](ad9-base-relative-checks.md)).
  This change alone moves few verdicts: the configured test failed in 25 of the 45 runs. At the
  time a failure also raised the tier; that was removed in 5061948
  ([tier-from-the-diff.md](tier-from-the-diff.md)).

## Evidence on the lab branch

- Four frozen examples under `.factory/tickets/fast-lane-evidence/examples/` fail on 246afea
  and pass on f9aa0f2.
- The seven T1 regression examples pass on f9aa0f2.
- `tests/test_lean.py` gains four tests, including one where the runner is targeted at the
  new file and a data file under `tests/` is ignored; the two bug-ticket tests now write a
  `kind: bug` ticket first. `bash scripts/check.sh` passed.

## Risks

- When `checks.test` is a whole-suite command that cannot be targeted (`npm test`, `make
  test`), the change test runs the whole suite twice, and a suite that fails in the
  environment fails the change test too.
- A change test that edits an existing file with many tests discriminates if any test in it
  fails on the base, even when the new assertion is weak.
