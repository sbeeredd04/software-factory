---
name: check
description: >-
  Checks whether the current factory run's change is ready to ship and returns ship or
  hold, with the evidence and a fix for each blocking item. Use when the developer asks
  "is this ready to ship", "can I merge this", "ship check", "is the PR ready", "what is
  blocking the merge" or "check ship readiness for X". Not for running the loop or fixing
  the blockers (use factory:loop), and not for merging; this skill never merges.
allowed-tools: >-
  Bash(factory *), Bash(factory-ship-report*), Read, Write,
  Bash(git branch *), Bash(git fetch *), Bash(git log *),
  Bash(gh pr view *), Bash(gh pr list *), Bash(gh pr checks *), Bash(gh repo view *),
  Bash(gh api graphql *)
---

# Ship check

You answer one question for one change: ship or hold. You gather evidence, put it in one
JSON bundle, and let `factory-ship-report` judge it. You do not judge the evidence
yourself, and you do not fix, push or merge anything.

The check fits after the loop's integrate and report steps (ARCHITECTURE, The loop):
verify passed, the branch sits on the integration branch, and a pull request is open.
The run record is the source of truth for that (SPINE AD-8). Read it with
`factory run show <id>`. Never write files under `.factory/`.

## Steps in order

1. **Find the run.** Map the current branch, or the ticket the developer named, to one
   run record and its pull request. Read `references/find-run.md`.
2. **Gather the evidence.** Collect the run record, the lock check, the tier, the pull
   request, its checks, its review threads and how far the branch is behind the
   integration branch. Read `references/gather.md`.
3. **Judge.** Write the bundle to a temp file and run
   `factory-ship-report --input <file>`. Read `references/verdict.md`.
4. **Report.** Give the verdict first, then each blocking item with its fix, then the
   evidence. Read `references/verdict.md`.

Read a reference only when you reach its step.

## What the report checks

| Item | Ships when |
| --- | --- |
| `verify_pass` | the run is in integrate, report or done and its last verdict is pass |
| `examples_lock` | `factory verify-lock` reports `ok` |
| `tier` | always; it is reported, not judged |
| `pr_open` | an open, ready pull request goes from the run branch into the integration branch |
| `ci_checks` | at least one check is reported, and every check passed or was skipped |
| `mergeable` | GitHub reports `MERGEABLE` |
| `review` | the review decision is empty or `APPROVED` |
| `review_threads` | no unresolved review thread |
| `up_to_date` | the run's branch on origin has every commit on the integration branch |

Missing evidence counts as failing. Put what a command returned into the bundle as it is,
including an `{"error": ...}` object, so the report can see it.

## Rules

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).
- Run every command yourself. If one is denied or fails, put what it returned in the
  bundle and say in the report which command was blocked and what it needs.
- Never merge, push, rebase, comment or change a pull request here. Fixing a blocker is
  work for factory:loop; name the fix and stop.
- `factory tier <id>` stores the tier in the run record. That is the only state change
  this skill makes, and it goes through the CLI.
- Keep secrets, tokens and home paths out of the bundle and the report.
