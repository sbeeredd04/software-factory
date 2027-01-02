# Build

## 1. Branch

Use begin's `branch` and `base_sha`, or `factory run show <id>` if missing or stale.
Switch as needed with `git switch <branch>` or create a missing branch with
`git switch -c <branch> <base_sha>`. Never commit on the default or integration branch.

## 2. On a retry, start from the evidence

Any kind, when the last history event is a `verdict` `fail`: read its `evidence` first.

- Name the root cause in one line and fix it where it starts, not with a guard, a retry, a
  swallowed error or a clamped value. Never weaken a test or touch the frozen examples.
- Two fails on the same check: stop fixing, write down the premise your fixes rest on and run
  a command that tests it. Fix again only once it holds.
- Back from ground only because integrate rebased onto a moved base, nothing to change: step 4.

## 2a. Bug: reproduce first

`kind: bug`, before any fix, unless `git log --oneline <base_sha>..HEAD` already shows a
`reproduce <id>` commit (never write a second).

1. One test in the project's style that fails for the reason the ticket states.
2. Commit it alone, test files only: `git commit -m "test(<scope>): reproduce <id>"`. Verify
   checks it fails without the fix and passes with it.
3. Fix in later `fix(<scope>): ...` commits.

Cannot make it fail: do not guess a fix. Park with one question naming what you tried and the
missing detail: `factory ask ... --ticket <id> --session <session>` (`escalate.md`).
If the director agrees it is not a bug, ground closes the run with the evidence as `--detail`.

## 2b. Spike

`kind: spike`: no code. Investigate, then `factory intent append --type decision --source event
--text "<id>: <decision and why>"` and `factory intent render`; go to step 4.

## 3. Make the change

- Follow the plan from the last `advanced` event into `build`.
- Add or edit a test that fails without the change and passes with it; run it. Verify runs each
  test file the diff adds or edits on the base and the change; with none and no frozen example
  it fails `discriminate`, unless only documentation changed or the change keeps the behaviour (`verify.md`).
- Work in small steps. When authorized to commit, `git add <paths>` by name (leave `.factory/` to
  integrate), read `git diff --cached` for keys, tokens, passwords, private keys
  (`BEGIN ... PRIVATE KEY`) and `.env` content (found one: `git restore --staged <path>`, read
  the secret from the environment instead, stage again), then
  `git commit -m "<type>(<scope>): <what>"`.
- Run the commands from `factory config get checks.test` and `factory config get checks.lint`
  as you go; empty means rely on the examples.

## 3a. Remove slop

`factory-design:unslop` in your skill list: run it on `git diff <base_sha>`, apply only removals
that keep behaviour, rerun the checks, commit alone as `refactor(<scope>): remove slop`.

## 4. Verify

`factory verify <id> --session <session>`. Phase `parked`: report the question and stop.
