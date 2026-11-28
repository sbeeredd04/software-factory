---
name: stack
description: >-
  Splits a run's verified work into an ordered stack of GitHub pull requests, each based on
  the one below, and restacks the upper pull requests when a lower one changes or merges.
  Use when the developer says "stack this", "split this into stacked PRs", "make a PR
  stack", "this PR is too big to review", "restack", "the bottom PR changed, update the
  stack", "PR 1 of the stack merged" or "what order do I merge the stack in", or when
  factory:loop reaches integrate with a change too large for one review. Not for opening a
  single pull request (factory:loop integrates that) and not for choosing what to work on
  (use factory:start).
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

You turn one run's verified work into a stack of small pull requests, and you keep that
stack current. A stack is an ordered list of branches. The bottom pull request targets the
integration branch. Each pull request above it targets the branch just below it, so each
one shows only its own slice.

## Three choices you always keep

1. **Never rewrite a pushed branch.** The permission profile denies force pushes, so you
   restack by merging the new base into the upper branch, then a plain `git push`. You do
   not use `git rebase` on a pushed branch, and you do not use the `gh stack` extension,
   because it pushes with `--force-with-lease`.
2. **Split only at commits that already exist.** A slice is a commit on the run's branch.
   You never rewrite history to make slices, because rewritten code was never verified.
3. **The pull request bodies are the record of the stack.** Each body carries a "Stack"
   section listing every pull request in order. You read the stack back with `gh`.

Every change to `.factory/` goes through a `factory` command. Read the run with
`factory run show <id>`. You do not change the run's phase here; factory:loop does.

## Pick the step

| The developer or the loop wants | Step | Read |
| --- | --- | --- |
| To split verified work into a stack | Plan the stack, then create it | `references/plan-stack.md`, then `references/create.md` |
| A lower pull request changed (new commits, review fixes) | Restack | `references/restack.md` |
| A lower pull request merged | Retarget, then restack | `references/merge-order.md`, then `references/restack.md` |
| The order to merge in, or what to do after a merge | Merge order | `references/merge-order.md` |

Read a reference only when you reach its step.

## Steps in order

1. **Ground.** Run `factory run show <id>` for the branch, `base_sha`, phase and tier.
   Run `factory config get run.integration_branch` for the stack's bottom base.
   Run `git fetch origin` so every comparison uses current remote branches.
   To create a stack, the phase must be `integrate`, `report` or `done`, so the work is
   verified. If it is earlier, stop and hand the ticket to factory:loop.
2. **Plan the stack.** Group the run's commits into two to five ordered slices, each one
   reviewable alone and each one passing the project's checks.
   Read `references/plan-stack.md`.
3. **Create the stack.** Make one branch per slice at its last commit, push each, and open
   each pull request against the branch below it. Write the "Stack" section into every
   body. Read `references/create.md`.
4. **Restack** when a lower pull request changes or merges. Work bottom up: merge the new
   base into each upper branch, push, and read its checks. Read `references/restack.md`.
5. **Merge order.** Merge bottom first. After each merge, retarget the next pull request
   to the integration branch, then restack. Read `references/merge-order.md`.

## Branch names

Name slices `<run-branch>-1of<n>`, `<run-branch>-2of<n>` and so on. The top slice is the
run's own branch. Never put `+` in a branch name or a push command; the factory guard
reads it as a force push and denies it.

## When to stop and ask

Stop and ask one focused question, with your recommendation and the evidence, when:

- the commits do not split at clean points (one commit mixes two slices);
- a merge during restack conflicts (abort it first with `git merge --abort`);
- a slice fails the project's checks on its own;
- a push or a `gh` call is denied, and the deny reason leaves no other approach.

You never ask the developer to run a command. If a command is denied, say what was
denied and what you need, in one line.

## Hand back to the loop

When the stack is created from factory:loop's integrate step, finish with the loop's own
next command, so the run record names every pull request:
`factory run advance <id> report --session <session> --detail "stack: <url1> <url2> ..."`.
Do this only when the run's phase is `integrate`, with the session id the loop already
uses. Otherwise, do not advance the run.
