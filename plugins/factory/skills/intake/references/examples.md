# Acceptance examples

## What to write

- At least one `accept-<name>.<ext>` the finished change must pass.
- A `reject-<name>.<ext>` for each input the change starts refusing. No new refusal ->
  `examples/NO_REJECT.md`, one paragraph saying why ("a pure rename has no input to refuse").
- Prefixes count on the file name (`examples/cli/accept-empty-file.sh`). Verify fails any
  `accept-`/`reject-` file it cannot run: name fixtures otherwise (`examples/input.json`).

For the consequential choice from intake, test the distinguishing sequence
through the user-visible result. Keep a passing control in the normal suite or
assert it in the same example. Confirm a changed rule fails on the base for
the predicted reason. Follow the exceptions by kind below.

## By kind

- `bug`: the accept case is the reproduction, named `accept-<what-is-fixed>`: fails today,
  passes once fixed. If you can run it and it passes, the bug is not reproduced: park with one
  question instead of freezing.
- `spike`: `accept-decision.sh` runs `factory intent show` and exits non-zero unless an active
  `decision` entry starts with `<id>:`; plus `NO_REJECT.md` (a decision has no input to refuse).
- `refactor`: the accept case runs the existing tests; it passes before and after.

## Make each case runnable

- Executable, in the project's test style: a test file, a shell script exiting non-zero on
  failure, or input plus expected-output files. Real extension (`_test.go`, `.test.tsx`), never
  `.txt`.
- First line: the command alone, with the language's marker (`# run:`, `// run:`, `-- run:`);
  notes go on later lines. For a test file, start it exactly as `factory config get checks.test`
  does, e.g. `# run: python3 -m pytest examples/accept-iso-dates.py`; setup allows only the
  configured commands, so `pytest` is denied when `python3 -m pytest` is configured.
- Runner finds tests only inside the package tree (Go, jest) -> second line
  `// at: <path in the repository>` (e.g. `// at: internal/config/accept_defaults_test.go`), at a
  path where no file exists. Verify copies it there and removes it; do not copy it yourself.
- Each case independent; only files in the ticket folder or repository; no network.

## Check before freezing

`factory freeze` runs each case once on the current code and locks nothing (`unusable_example`) while
one cannot run or passes already, except that a refactor needs passing examples.
For a behaviour change, check `fails_today` for the missing behaviour. Correct
a slip in the draft during intake and freeze again. Leave an approved or
verified lock intact. A changed contract needs a new intent entry and intake.

Freeze only when every acceptance item names a file and every file is named; then step 7.
