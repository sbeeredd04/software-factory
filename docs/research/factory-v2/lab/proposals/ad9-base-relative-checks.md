# Proposal: configured checks judged against the base (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in 74e936c, with a
pinned known limit in 3de06c0. SPINE is not edited until the owner accepts.

## Problem

AD-9 runs the project's test and lint commands on the change only. A suite that was already red,
or that cannot start in the environment, fails every change, and verify cannot tell that from a
regression. On the HARD-51 dev set (quality3-r1, kernel run records in each factory trial's
`agent/bench-meta.json`) the configured test failed in 25 of 45 factory runs, and 17 of those
25 trials passed the pristine re-grade. The details are environment or configuration: a missing
npm test script, jest not found, cgo packages that do not compile, a CLI entry point that exits
under pytest collection.

## Proposed rule

Add to AD-9:

- A configured command that fails on the change runs again on a clean checkout of `base_sha`.
  - Passes on the base: `fail`, named as a regression in the detail.
  - Fails on the base too: `inconclusive`. It is listed in the verify JSON field
    `inconclusive`, it does not fail the verdict, and it is never a pass or discrimination.
  - The base run does not finish (timeout, cannot start): the `fail` stands.
- A change test whose command is the configured whole suite (it equals a configured command and
  names none of the changed test files, as with `npm test`) is `inconclusive` when it fails
  on both sides. A command that names a changed test file stays a strict `fail`.
- The whole suite's change-side run is shared by the change test and the configured check, so
  the suite runs at most three times: base with the changed tests overlaid, change, clean base.

## What it does not change

- A pass still needs discrimination: a frozen example, a reproduction commit or a change test
  that fails on the base and passes on the change. `inconclusive` never supplies it.
- A timeout on the change side is still `error` and the verdict `environment`.
- The lint command gets the same base comparison; nothing else about lint changes.

## Expected effect, counted before claiming it

Of the 25 dev-set runs with a failing configured test:

- 11 ran `npm test`, a whole suite. Red on both sides makes their change test inconclusive,
  so `discriminate` still fails. This change does not flip them; a scoped test command does.
- 18 of the 25 trials edited no test file at all (from each trial's `agent/model.patch`), so
  they had no change test and cannot pass whatever the configured check says.
- 7 edited a test file: 5 with `go test`, 1 with pytest, 1 with `npm test`. Only the 3 go
  trials with a correct patch could flip to pass, and only if the base checkout runs Go.

So the main effect is a correct reason on the record, not a higher pass count. The larger levers
are an agent that writes a failing test first and a test command scoped to the change.

## Known limit: the base checkout is not the base environment

The base checkout is a clean `git worktree`. It has none of the project's ignored files: no
`node_modules`, no virtual environment, no build output. An installed package may also resolve
to the project directory, which holds the change's code. Errors go both ways:

- Configured check: a real regression in a suite that needs ignored files reads red on the base
  and becomes `inconclusive`; with a discriminating change test the verdict is `pass`, where
  it was `fail` before 74e936c. `tests/test_lean.py`
  `test_known_limit_base_checkout_without_ignored_files_hides_a_regression` pins this.
- Change test (since f9aa0f2): a base that cannot start counts as failing on the base, which is
  false discrimination; a base that imports the change's code passes on the base, so the change
  test never discriminates.

The flat scratch projects in the tests and examples never show either. The next step is to
measure before patching: the container smoke test (Python, Go, JS) runs each configured command
in a fresh base checkout before any agent starts and records whether it starts and whose code it
imports.

## Decisions taken in the implementation

- Base run that does not finish: `fail`, not `error`. The change-side failure is real
  evidence; `error` would park as environment a run whose change demonstrably fails, and this
  case is never weaker than before the change. `_judge_pair` and `_judge_change` return
  `error` when either side errors, so the vocabulary differs here on purpose.
- Verify time: up to three runs of a whole suite. The smoke test records verify wall time
  against the trial timeout.

## Evidence on the lab branch

- Ticket `base-relative-checks`, three frozen examples. All three fail on a050b64 for the
  stated reasons and pass on 74e936c.
- The first version of the whole-suite rule treated any configured command as the whole suite.
  It turned `python3 tests/test_app.py`, a command that runs the changed file itself, into
  `inconclusive`. A frozen example of the earlier ticket `fast-lane-evidence` caught it when
  run by hand; `factory regress` did not, because a ticket joins the regression set only when
  its run is `done` and every lab run parks on the local setup files.
- `tests/test_lean.py` gains six tests. The tier-from-the-diff reject example still fails for
  its known scaffold reason (intent I11), not because of this change. T1 7 of 7 pass;
  `bash scripts/check.sh` passed.
- `factory verify` parked the run at tier high on the untracked `.claude/settings.json` and
  `.factory/overrides.toml`, the lab artifact. Not self-approved.

## Owner decisions

1. Accept `inconclusive` as an evidence result and the `inconclusive` field in the verify JSON.
2. Choose how the base checkout gets the environment it needs, after the smoke test measures the
   gap: link ignored dependency directories into the checkout, run the base side in the project
   directory under a temporary checkout, or require a person when `inconclusive` meets a change
   test as the only discrimination.
3. Whether lab tickets should reach `done` (a committed setup state free of local paths), so
   their examples guard later changes through `factory regress`.
