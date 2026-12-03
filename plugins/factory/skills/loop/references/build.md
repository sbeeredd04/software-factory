# Build

Goal: the planned change on the run's branch, committed in small steps.

## 1. Be on the run's branch

- Read `branch` from `factory run show <id>`.
- `git branch --show-current`. If you are not on it, `git switch <branch>`, or create it
  with `git switch -c <branch> <base_sha>` when it does not exist yet.
- Never commit on the default or integration branch. The guard denies it; if it does,
  switch to the run's branch.

## 2. On a retry, start from the evidence

If the last history event is a `verdict` with `fail`, read its `evidence` first. Fix what
it names. Do not weaken a test or touch the frozen examples; the guard denies writes to
them, and the verifier would report `mismatch`.

If the run came back through ground only because integrate rebased the branch onto a moved
base, and nothing needs to change, skip to step 4.

## 2a. Bug: reproduce first

For `kind: bug`, before any fix. Skip this section when `git log --oneline <base_sha>..HEAD`
already shows a `reproduce <id>` commit (a retry or a rebase); never write a second one.

1. Write one test, in the project's test style, that reproduces the bug. Run it and see it
   fail for the reason the ticket states.
2. Commit it alone, test files only:
   `git commit -m "test(<scope>): reproduce <id>"`. The verifier checks that this commit
   fails without the fix and passes with it.
3. Then make the fix in step 3, in later commits typed `fix(<scope>): ...`.

If you cannot make it fail, do not guess a fix. Park with one question that says what you
tried and asks for the missing detail:
`factory run advance <id> parked --session <session> --question "<one question>"`.
When the developer agrees it is not a bug, ground closes the run from the park with the
evidence as `--detail` (no-fix).

## 2b. Spike

For `kind: spike`, write no code. Investigate, then record the outcome:
`factory intent append --type decision --source event --text "<id>: <decision and why>"`,
then `factory intent render`. Go to step 5; integrate commits the intent record.

## 3. Make the change

- Follow the plan from the last `advanced` event into `build`.
- Work in small steps. After each step that leaves the code working, commit:
  `git add <paths>` then `git commit -m "<type>(<scope>): <what>"`.
  Add paths by name. Leave `.factory/` files to integrate, which commits the ticket, the
  intent record and the run record together.
- Before each commit, run `git diff --cached` and read it for keys, tokens, passwords,
  private keys (`BEGIN ... PRIVATE KEY`) and `.env` content. If you find one, unstage it
  with `git restore --staged <path>`, remove the secret from the file (read it from the
  environment instead), and stage again. Never commit a secret.
- Run the project's checks as you go. Read the commands with
  `factory config get checks.test`, `checks.lint` and `checks.types`, and run each.
  An empty list means none is configured; rely on the examples.
- Before you move to verify, run `factory gate <id>`. It runs the frozen pytest cases and
  every configured check, and prints `ok` and `failing`. The Stop hook runs the same gate
  and keeps the session going while it fails.

## 3a. Remove slop before verify

When the `factory-design:unslop` skill is in your skill list (the factory-design plugin
is installed), run it on this run's diff (`git diff <base_sha>`). Apply only removals that
keep behaviour the same: dead code, duplicate helpers, needless wrappers, comments that
repeat the code. Run the project's checks again; they must stay green. Commit the cleanup
on its own: `git commit -m "refactor(<scope>): remove slop"`. Skip this step when the
skill is not installed.

## 4. Re-check the tier

Read `tier` from `factory run show <id>` first, then run `factory tier <id>` after the last
commit. It reads the real diff.

- `low` or `medium`: continue.
- `high`, and the record was already `high` before this call: plan was approved at high
  tier. Continue.
- `high`, and the record was `low` or `medium` before: the tier rose during build, so the
  developer decides before verify. Park with one question that names the `reasons[]` it
  returned (`escalate.md` gives the shape):
  `factory run advance <id> parked --session <session> --question "<one question>"`.
  Then report and release your claim. The answer resumes the run through ground and plan,
  and the kernel then allows build again.

## 5. Move on

When the change is ready and committed:
`factory run advance <id> verify --session <session> --detail "<commits, short>"`
