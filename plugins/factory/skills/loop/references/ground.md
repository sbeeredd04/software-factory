# Ground

Goal: know the intent version, the ticket, the repo and base state, and hold the claim.
Ground runs at the start, after a conflict or moved base, and after a parked question is
answered.

If `factory begin` already returned this ticket, it created the run, claimed it and moved
to the lane's phase. Do not repeat status, intent, create or claim. Use the phase it returned.

## 1. Read state

Run these and keep the outputs:

- `factory status`: one line. If it says the factory is not set up, stop and hand back to
  factory:start, which routes to setup.
- `factory intent show`: `version`, `active[]`, `pending[]`. Note any active `principle`
  entries and any `pending` entry that touches this ticket.
- `factory run show <id>`: the run record. Exit 1 with code `not_found` means no run
  exists yet (idle for this ticket).
- `factory config get run`: `default_branch`, `integration_branch`, `max_attempts`.

## 2. Create the run when there is none

Create and claim before any `factory run advance`; advance refuses a run you do not hold.

1. `git fetch origin <integration_branch>`.
2. Base sha: `git rev-parse origin/<integration_branch>`. With no remote, or when the
   fetch fails, use `git rev-parse HEAD` and say so once in your report.
3. Branch name: `factory/<id>`. It must not equal `default_branch` or
   `integration_branch`. Exception, a follow-up ticket (PR feedback, `feedback.md`): when
   its `source` says `follow-up of <old id>` and that run's pull request is still open,
   use that run's branch and its pushed tip as the base instead:
   `git rev-parse origin/<old branch>`, then create with `--branch <old branch>` and switch
   to that branch rather than cutting a new one.
4. `factory run create <id> --branch factory/<id> --base-sha <sha>`.
   Pass `--max-attempts` only when the ticket names a budget.
5. Cut the run's branch now: `git switch -c factory/<id> <sha>`. Every record this run
   writes, and any lesson, then lands on its own branch, and the next ticket starts clean.
   If git refuses because of local changes, show `git status --short` and escalate with
   one question.

## 3. Claim

`factory run claim <id> --session <session>`.

- `claimed: true`: you hold the run. If `taken_over` is true, say once that you took over
  an expired claim, and check the branch for half-done work before you continue.
- `claimed_by_other`: another session holds the ticket. Report that and stop. Do not
  touch the branch.

## 4. Check the ticket is approved

- Read `.factory/tickets/<id>/ticket.md` and list `.factory/tickets/<id>/examples/`.
  Run `factory ticket show <id>` for its `kind` (default `feature`) and `after` list. `factory next`
  already holds a ticket back until every id in `after` has a run in `done`, so you need
  not check the order yourself; if you were handed one directly whose `after` ids are not
  all `done` (`factory run show <after id>`), say so and run `factory next` instead.
- Run `factory verify-lock <id>`. `ok: true` means the examples are frozen and the ticket
  is approved.
- If there is no ticket folder, no `examples.lock`, or `ok` is false, the ticket is not
  approved. If no ticket folder exists at all, report that and hand back to
  factory:start. Otherwise, with the record in `ground`, run
  `factory run advance <id> intake --session <session> --detail "<why>"`, then stop and
  hand the ticket to factory:intake. Intake freezes it and moves the run to plan.

## 5. Check intent against the run

Compare the record's `intent_version` with the version from `factory intent show`. If
newer entries exist, read them. If one changes what this ticket asks for, or contradicts
it, that is an intent mismatch: escalate (`escalate.md`).

## 6. Resume from the phase

- `ground`: run `factory run advance <id> plan --session <session> --detail "grounded at intent v<N>, base <sha>"`.
- `plan`, `build`, `verify`, `integrate`, `report`: check out the run's branch with
  `git switch <branch>`, then go straight to that step.
- `parked`: read the record's `question`. Look in this conversation for the developer's
  answer.
  - Answered with a decision: resume with the answer in the record:
    `factory run advance <id> ground --session <session> --answer "<the decision, one line>" --detail "answered"`.
    When the question was a spent verify budget and the answer is to retry, add
    `--max-attempts <N>`: the number the developer gave, or `run.max_attempts` from
    `factory config get run.max_attempts`. Attempts reset to 0. Then ground again from
    step 1; for a high tier, plan finds this answer and the kernel allows build.
  - When the answer also settles scope, a principle or what the ticket means, record it
    so later runs see it:
    `factory intent append --type decision --source developer --text "<id>: <the decision>"`,
    then `factory intent render`.
  - Rejected: `factory run advance <id> closed --session <session> --detail "<reason>"`,
    then report. Do not pass `--answer` here; only parked to ground takes it.
  - No answer yet: report the open question, release your claim, and run
    `factory next` (`report.md`, section "Next ticket").

## Base moved or branch already pushed

When integrate sent the run back here because the base moved, keep the record's branch.
Rebase it in integrate, not here. If integrate reported that the branch is already pushed
and a rebase would need a force push, which the permission profile denies, escalate with
that evidence instead of looping: advance to plan, then park from plan with the question
whether to open a fresh branch for the ticket.
