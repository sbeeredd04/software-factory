# Find the run

Goal: one ticket id, its run record, and the number of its pull request.

## 1. The ticket

- The director named a ticket: use it.
- Otherwise read the current branch with `git branch --show-current`, then run
  `factory run list` and pick the record whose `branch` equals it.
- No record matches: stop and report "No factory run uses branch <branch>. Name the
  ticket, or start the work through factory:start." Do not guess.
- More than one matches: report the ticket ids and ask which one to check, as one question.

## 2. The run record

Run `factory run show <id>` and keep the whole JSON object. You need its `ticket`,
`branch`, `phase`, `tier` and complete `history` with the last verdict's binding.

## 3. The pull request

Run `gh pr list --head <branch> --state open --json number,url`.

- One result: keep its `number`.
- None: keep going. The bundle gets `"pr": null`, `"checks": []`,
  `"review_threads": []`, and the report holds on `pr_open`, `ci_checks` and
  `verify_pass` at least. Skip the pull request commands in the next step.
- More than one: use the one whose base is the integration branch.

Next: `gather.md`.
