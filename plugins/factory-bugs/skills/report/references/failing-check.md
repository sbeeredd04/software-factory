# Write the failing check

Goal: one test or script under the project's tests that fails now, for the reported
reason, and will pass once the bug is fixed.

## Where and how

- Put it where the project keeps its tests, next to the tests for the same code. Use the
  project's test framework and naming. If the project has no tests folder, create the
  check under `tests/` as a small script that exits non-zero when the bug shows.
- Name it after the behaviour, not the issue number, for example `test_leap_day_parses`.
- Assert the expected behaviour. The check fails today because the actual behaviour
  differs, and it passes after a correct fix. Do not assert the buggy output.
- Keep it minimal: only the steps from `reproduce.md`, no network, no real services, no
  sleeps, no dependence on test order or the current time unless the bug is about time.
- Add one comment line in the check that states the expected versus actual behaviour.

## Run it

Run only the new check with the project's test command from
`factory config get checks.test`, narrowed to the new file or test name. If no test
command is configured, use the runner the project's existing tests use.

Run it twice. A check that passes once and fails once is flaky; shrink it further or
remove the timing it depends on before you file.

## Confirm the stated reason

A check reproduces the bug only when it fails on the assertion about the reported
behaviour, and the failure output shows the reported actual value or error.

These do not count as a reproduction:

- an import error, a syntax error or a missing module;
- a fixture, setup or configuration error;
- a failure that also happens in unrelated tests on the same code (a pre-existing break);
- an error message or value that differs from the one reported.

If the failure is one of these, fix the check, not the product code, and run it again.
If you cannot get it to fail for the stated reason, delete the check file with
`rm -- <path>` and go to the "Cannot reproduce" part of `issue.md`.

Keep the exact command and the key lines of its output (the assertion and the actual
value). The issue needs both.

## Next

Go to `issue.md`.
