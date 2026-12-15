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

## Three rules

1. **Never rewrite a pushed branch.** Restack by merging the lower branch into the upper one,
   then a plain `git push`. No `git rebase` on a pushed branch, no `--force`, `-f` or `+`
   refspec, and no tool that pushes with `--force-with-lease`.
2. **Split only at commits that already exist.**
3. **The pull request bodies are the record.** Each holds a "Stack" section listing every pull
   request in order.

Change `.factory/` only through `factory` commands. Change the run's phase only by the
hand-back below.

## Pick the step

Read a reference only when you reach its step:

- Split verified work -> `references/plan-stack.md`, then `references/create.md`.
- A lower pull request changed -> `references/restack.md`.
- A lower pull request merged, or the merge order asked -> `references/merge-order.md`, then
  `references/restack.md` if one merged.

## Ground first

`factory run show <id>` for the branch, phase and tier;
`factory config get run.integration_branch` for the bottom base; `git fetch origin`. To create a stack the phase
must be `integrate`, `report` or `done`; earlier -> hand the ticket back to factory:loop.

Name slices `<run-branch>-1of<n>`, `<run-branch>-2of<n>` and so on; the top slice is the run's
branch. Never put `+` in a branch name.

## Stop and ask

Ask one question, with your recommendation and evidence, when one commit mixes two
slices, a restack merge conflicts (run `git merge --abort` first), a slice fails the checks
alone, or a denied command leaves no other approach. Run every command yourself.
Unattended: park only for a class-I action, a high-tier run or a principle conflict. Split a
mixed commit yourself and record it with `factory assume <id> --session <session> --text "..."`;
for a conflict, a failing slice or a denied command, leave the branches as they are, report it
and stop. To park from `integrate`: advance to `ground`, then `plan`, then `parked` with one
question from `factory ask` as `--question`. From `report` or `done`: do not park; report the
question and stop.

## Hand back to the loop

Only when the run's phase is `integrate`, finish with the session id the loop uses:
`factory run advance <id> report --session <session> --detail "stack: <url1> <url2> ..."`.
