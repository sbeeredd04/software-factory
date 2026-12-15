# Build

Goal: the planned change on the run's branch, committed in small steps.

## 1. Be on the run's branch

- Read `branch` from `factory run show <id>`.
- `git branch --show-current`. If you are not on it, `git switch <branch>`, or create it
  with `git switch -c <branch> <base_sha>` when it does not exist yet.
- Never commit on the default or integration branch. The guard denies it; if it does,
  switch to the run's branch.

## 2. On a retry, start from the evidence

This section applies to every kind. If the last history event is a `verdict` with `fail`,
read its `evidence` first.

- Name the root cause in one line, then fix it where it starts. Do not hide it with a guard,
  a retry, a swallowed error or a clamped value.
- Do not weaken a test or touch the frozen examples; the guard denies writes to them.
- After two fails on the same check, stop fixing: write down the premise your fixes rest on
  and run a command that tests it. Fix again only once it holds.

If the run came back through ground only because integrate rebased the branch onto a moved
base, and nothing needs to change, skip to step 4.

## 2a. Bug: reproduce first

For `kind: bug`, before any fix. Skip this section when `git log --oneline <base_sha>..HEAD`
already shows a `reproduce <id>` commit (a retry or a rebase); never write a second one.

1. Write one test, in the project's test style, that reproduces the bug. Run it and see it
   fail for the reason the ticket states.
2. Commit it alone, test files only:
   `git commit -m "test(<scope>): reproduce <id>"`. `factory verify` checks that this commit
   fails without the fix and passes with it.
3. Then make the fix in step 3, in later commits typed `fix(<scope>): ...`.

If you cannot make it fail, do not guess a fix. Park with one question that says what you
tried and asks for the missing detail:
`factory run advance <id> parked --session <session> --question "<one question>"`.
When the director agrees it is not a bug, ground closes the run from the park with the
evidence as `--detail` (no-fix).

## 2b. Spike

For `kind: spike`, write no code. Investigate, then record the outcome:
`factory intent append --type decision --source event --text "<id>: <decision and why>"`,
then `factory intent render`. Go to step 5; integrate commits the intent record.

## 3. Make the change

- Follow the plan from the last `advanced` event into `build`.
- Prove the change with a test. Add or edit a test, in the project's style, that fails
  without the change and passes with it, and run it. `factory verify` runs each test file
  the diff adds or edits on the base and on the change (`change-test`). With no such test
  and no frozen example, verify fails with `discriminate`.
- Work in small steps. After each step that leaves the code working, commit:
  `git add <paths>` then `git commit -m "<type>(<scope>): <what>"`.
  Add paths by name. Leave `.factory/` files to integrate, which commits the ticket, the
  intent record and the run record together.
- Before each commit, run `git diff --cached` and read it for keys, tokens, passwords,
  private keys (`BEGIN ... PRIVATE KEY`) and `.env` content. If you find one, unstage it
  with `git restore --staged <path>`, remove the secret from the file (read it from the
  environment instead), and stage again. Never commit a secret.
- Run the project's checks as you go. Read the commands with
  `factory config get checks.test` and `factory config get checks.lint`, and run each.
  An empty list means none is configured; rely on the examples.

## 3a. Remove slop before verify

When the `factory-design:unslop` skill is in your skill list (the factory-design plugin
is installed), run it on this run's diff (`git diff <base_sha>`). Apply only removals that
keep behaviour the same: dead code, duplicate helpers, needless wrappers, comments that
repeat the code. Run the project's checks again; they must stay green. Commit the cleanup
on its own: `git commit -m "refactor(<scope>): remove slop"`. Skip this step when the
skill is not installed.

## 4. Move on

When the change is ready and committed, one command:
`factory verify <id> --session <session>`

Verify computes the tier from the diff and reports it. Size alone never parks. If the phase
comes back `parked`, the diff touches a protected path, a check could not run or the budget
is spent. Report the question and stop. Do not call `factory tier` yourself.
