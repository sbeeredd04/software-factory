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

## 3. Make the change

- Follow the plan from the last `advanced` event into `build`.
- Work in small steps. After each step that leaves the code working, commit:
  `git add <paths>` then `git commit -m "<type>(<scope>): <what>"`.
  Add paths by name. Do not add secrets, and leave `.factory/` files to integrate, which
  commits the ticket, the intent record and the run record together.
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
