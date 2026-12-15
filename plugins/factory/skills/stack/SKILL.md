---
name: stack
description: >-
  Splits a run's verified work into an ordered stack of small GitHub pull requests, each
  based on the one below, and keeps the stack current. Use when the director says "stack
  this", "split this into stacked PRs", "this PR is too big to review", "restack", "the
  bottom PR changed, update the stack", "PR 1 of the stack merged" or "what order do I
  merge the stack in", or when factory:loop reaches integrate with a change too large for
  one review. Not for opening a single pull request (factory:loop integrates that).
allowed-tools: >-
  Bash(factory *), Read, Grep, Glob,
  Bash(git status *), Bash(git status), Bash(git diff *), Bash(git diff), Bash(git log *),
  Bash(git show *), Bash(git branch *), Bash(git switch *), Bash(git fetch *),
  Bash(git rev-parse *), Bash(git merge *), Bash(git push *), Bash(git add *),
  Bash(git commit *),
  Bash(gh pr view *), Bash(gh pr list *), Bash(gh pr create *), Bash(gh pr edit *),
  Bash(gh pr checks *), Bash(gh pr comment *)
---

# Stack

A stack is an ordered list of branches, one pull request each. The bottom pull request
targets the integration branch; each one above targets the branch just below it, so each
shows only its own slice. Stacking is just a faster way to get a large change reviewed.

## Three rules

1. **Never rewrite a pushed branch.** Force pushes are denied. Restack by merging the
   lower branch into the upper one, then a plain `git push`. No `git rebase` on a pushed
   branch, and no tool that pushes with `--force-with-lease`.
2. **Split only at commits that already exist.** Rewritten code was never verified.
3. **The pull request bodies are the record.** Each body has a "Stack" section listing
   every pull request in order. Read the stack back with `gh`.

Every change to `.factory/` goes through a `factory` command. You never change the run's
phase here, except the one hand-back below.

## Pick the step

| The director or the loop wants | Read |
| --- | --- |
| To split verified work into a stack | `references/plan-stack.md`, then `references/create.md` |
| A lower pull request changed | `references/restack.md` |
| A lower pull request merged | `references/merge-order.md`, then `references/restack.md` |
| The merge order | `references/merge-order.md` |

Read a reference only when you reach its step.

## Steps in order

1. **Ground.** `factory run show <id>` for the branch, phase and tier;
   `factory config get run.integration_branch` for the bottom base; `git fetch origin`.
   To create a stack the phase must be `integrate`, `report` or `done`, so the work is
   verified. If it is earlier, hand the ticket back to factory:loop.
2. **Plan.** Group the commits into two to five slices, each reviewable and passing the
   checks alone. Read `references/plan-stack.md`.
3. **Create.** One branch per slice, pushed bottom up, each pull request based on the one
   below, with the Stack section in every body. Read `references/create.md`.
4. **Restack** when a lower pull request changes: merge each lower branch into the one
   above, bottom up, push, read checks. Read `references/restack.md`.
5. **Merge order.** Bottom first. After each merge, retarget the next pull request to the
   integration branch, then restack. Read `references/merge-order.md`.

Name slices `<run-branch>-1of<n>`, `<run-branch>-2of<n>` and so on; the top slice is the
run's branch. Never put `+` in a branch name or push command; the guard reads it as a
force push.

## Stop and ask

Ask one question, with your recommendation and the evidence, when one commit mixes two
slices, a restack merge conflicts (run `git merge --abort` first), a slice fails the
checks alone, or a denied command leaves no other approach. Run every command yourself.
Unattended: split a mixed commit yourself and record it with `factory assume`; for the other
cases park the run with one question from `factory ask` (advance to `ground`, then `plan`, then
`parked` with `--question`).

## Hand back to the loop

Only when the run's phase is `integrate`, finish with the session id the loop uses:
`factory run advance <id> report --session <session> --detail "stack: <url1> <url2> ..."`.
