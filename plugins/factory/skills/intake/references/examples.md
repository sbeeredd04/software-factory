# Acceptance examples

Read this when you write the files under `.factory/tickets/<id>/examples/`.

The examples are the checks the change is judged by. Once frozen, the implementer cannot
edit them (SPINE AD-7), so write them now, before any code exists.

## What to write

- At least one `accept-<name>.<ext>`: a case the finished change must pass.
- At least one `reject-<name>.<ext>`: a case the change must refuse or fail. It guards against
  an implementation that accepts everything.
- When no reject case can exist, write `examples/NO_REJECT.md` with one paragraph saying why,
  for example "a pure rename has no input to refuse". The freeze accepts either.
- The prefixes are checked on the file name, so `examples/cli/accept-empty-file.sh` counts.
- Verify fails any `accept-` or `reject-` file it cannot run, so give fixtures another name
  (`examples/input.json`, not `examples/accept-input.json`).

## By kind

- `bug`: the accept case is the reproduction. It runs the failing behaviour and expects
  the fixed result, so it fails today and passes once the bug is fixed. Name it
  `accept-<what-is-fixed>`. When you can run it, confirm it fails; if it passes, the bug
  is not reproduced, so park with one question instead of freezing.
- `spike`: write `accept-decision.sh` that runs `factory intent show` and exits non-zero
  unless an active `decision` entry starts with `<id>:`, plus `NO_REJECT.md` saying a
  decision has no input to refuse.
- `feature` and `refactor`: as below. A refactor's accept case runs the existing tests.

## Make each case runnable

The verifier runs these cases in a fresh subagent without write access (SPINE AD-9). A case
it cannot run is no check at all.

- Prefer an executable check in the project's own test style: a test file, a shell script
  that exits non-zero on failure, or an input file plus an expected output file.
- Name the command that runs it in the first comment line. For a test file, use the
  project's test command from `factory config get checks.test`, written exactly as that
  command starts, for example `# run: python3 -m pytest examples/accept-iso-dates.py`.
  Setup allows only the configured commands, so `pytest` or `python -m pytest` is denied
  when the project configured `python3 -m pytest`.
- Use the language's own comment marker: `# run:`, `// run:` or `-- run:`. The line holds
  only the command. Put any note on a later line.
- When the test runner only finds tests inside the package tree (Go, jest), add a second line
  `// at: <path in the repository>`, for example `// at: internal/config/accept_defaults_test.go`.
  Verify copies the frozen file there, runs the command, then removes the copy. Do not copy it
  yourself. Pick a path where no file exists.
- Give the file its real extension (`_test.go`, `.test.tsx`), never `.txt`.
- Keep each case independent: its own input, its own expected result.
- Use only files inside the ticket folder or the repository, and no network.

## Check the reject case

- The reject case must fail against an empty or do-nothing implementation. If a stub that
  returns nothing would pass it, it does not test anything; rewrite it.
- The accept case must fail against the current code when the ask is new behaviour. Run it
  once with the command from its `# run:` line; note the result in your report.

## After writing

- Every acceptance item in `ticket.md` names one of these files, and every file is named.
- Do not freeze until both hold. Then return to step 7 of the skill.
