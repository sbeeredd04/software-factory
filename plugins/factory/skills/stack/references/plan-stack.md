# Plan the stack

Goal: two to five slices, each ending at an existing commit on the run's branch, each
reviewable alone.

## 1. Check that a stack is worth it

- Size: `git diff --shortstat origin/<integration_branch>...<run-branch>`; `tier` from
  `factory run show <id>`.
- Commits: `git log --reverse --oneline origin/<integration_branch>..<run-branch>`, then
  `git show --stat --format=%h <sha>` for each.

Stack when the change is large (medium or high tier, many changed lines) or spans areas a
reviewer reads apart. One or two commits, or parts that only make sense together -> keep one
pull request and hand back to factory:loop's integrate step.

## 2. Group commits into slices

- Slices follow commit order, oldest first. Each slice's branch points at its last commit, so
  it contains every commit below.
- Good boundaries: a refactor before its feature; a schema change before its readers; tests
  and docs with their code. Aim under 400 changed lines per slice.
- One commit mixes two slices -> do not split or rewrite it; make it one slice, or stop and ask
  (see SKILL.md, Stop and ask).

## 3. Check each slice on its own

`git status --short` first: modified `.factory/` files can block a switch. Commit them on the run's branch as the loop's integrate step does:
`git add .factory/runs/<id>.json` then `git commit -m "chore(factory): record run <id>"`.
Never add `.factory/runs/<id>.lock`. Run `factory` commands only with the run's branch
checked out; an older slice may hold an older `.factory/`, or none.

For each slice below the top, bottom up:

1. `git switch --detach <slice-last-sha>` (branches come later, in create).
2. Run every command listed by `factory config get checks.test` and
   `factory config get checks.lint`.
3. Fails alone -> a later commit fixes an earlier one; move the boundary up and check again.
4. `git switch <run-branch>` when done.

Skip the top slice (the run's branch); the verifier passed it.

## 4. Write the plan down

A table in your reply: slice, branch, last commit, summary, changed lines. Then go to `references/create.md`.
