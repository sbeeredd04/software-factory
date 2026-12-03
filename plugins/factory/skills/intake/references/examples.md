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
  command starts, with the path from the project root, for example
  `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-iso-dates.py`.
  `factory freeze` and `factory gate` run pytest cases from this line, without a shell.
  Setup allows only the configured commands, so `pytest` or `python -m pytest` is denied
  when the project configured `python3 -m pytest`.
- Keep each case independent: its own input, its own expected result.
- Use only files inside the ticket folder or the repository, and no network.

## Check the reject case

- The reject case must fail against an empty or do-nothing implementation. If a stub that
  returns nothing would pass it, it does not test anything; rewrite it.
- The accept case must fail against the current code when the ask is new behaviour.
  `factory freeze` checks this for pytest cases (red-first): it refuses a case that already
  passes (`not_red`) or cannot run (`case_error`). Fix the case and freeze again. For other
  cases, run the `# run:` command once yourself and note the result in your report.

## After writing

- Every acceptance item in `ticket.md` names one of these files, and every file is named.
- Do not freeze until both hold. Then return to step 7 of the skill.
