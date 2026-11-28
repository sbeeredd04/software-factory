# Plan the stack

Goal: an ordered list of two to five slices, each ending at an existing commit on the
run's branch, each reviewable alone.

## 1. Check that a stack is worth it

1. Read the tier: `factory run show <id>` returns `tier`. Read the size with
   `git diff --shortstat origin/<integration_branch>...<run-branch>`.
2. Read the commits: `git log --reverse --oneline origin/<integration_branch>..<run-branch>`.
3. Read the size per commit: `git show --stat --format=%h <sha>` for each commit.

A stack helps when the change is large (a medium or high tier, or many changed lines) or touches
separate areas a reviewer would read apart. Keep one pull request when the change has one
or two commits, or when its parts only make sense together. In that case, stop and hand
back to factory:loop's integrate step.

## 2. Group commits into slices

- Slices follow commit order. Slice 1 holds the oldest commits, the top slice the newest.
- Each slice ends at a commit. Its branch will point at that commit, so it contains every
  commit below it.
- Good boundaries: a refactor before the feature that uses it; a data or schema change
  before the code that reads it; tests and docs with the code they cover.
- Aim for slices a reviewer reads in one sitting, roughly under 400 changed lines each.
- If one commit mixes two slices, do not split or rewrite it. Make it one slice, or stop
  and ask with your recommendation.

## 3. Check each slice on its own

First run `git status --short`. The kernel rewrites tracked files under `.factory/`
(the run record, the intent log), and a dirty tree can block a branch switch. If any are
modified, commit them on the run's branch the way the loop's integrate step does:
`git add .factory/runs/<id>.json` then `git commit -m "chore(factory): record run <id>"`.
Never add `.factory/runs/<id>.lock`.

An older slice may hold an older copy of `.factory/`, or none. Run `factory` commands
only while the run's branch is checked out.

Then, for each slice below the top, from the bottom up:

1. Check out the slice's last commit without making a branch yet:
   `git switch --detach <slice-last-sha>`. Branches come later, in create, once the
   boundaries and the count are final.
2. Read the project's checks with `factory config get checks.test` and
   `factory config get checks.lint`, and run each command it lists.
3. A slice that fails alone means a later commit fixes an earlier one. Move the boundary
   up so both sit in one slice, and check again.
4. Switch back to the run's branch with `git switch <run-branch>` when done.

The top slice is the run's branch itself; the verifier already passed it.

## 4. Write the plan down

Write the plan as a short table in your reply: slice number, branch, last commit, one-line
summary, changed lines. Then go to `references/create.md`. The plan is recorded in the
pull request bodies once the stack exists.
