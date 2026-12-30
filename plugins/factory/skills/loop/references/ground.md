# Ground

Runs at the start, after a conflict or moved base, and after a parked question is answered.
If `factory begin` returned this ticket it already created, claimed and advanced the run: use
its phase and skip to step 6; a fast run without `examples.lock` counts as approved.

## 1. Read state

- `factory status`: not set up, hand back to factory:start.
- `factory intent show`: `version`, active `principle` entries, `pending` entries touching this ticket.
- `factory run show <id>`: `not_found` means no run yet.
- `factory config get run`: `default_branch`, `integration_branch`, `max_attempts`.

## 2. No run: create it

1. `git fetch origin <integration_branch>`; base sha `git rev-parse origin/<integration_branch>`
   (no remote or a failed fetch: `git rev-parse HEAD`, said once in the report).
2. Follow-up ticket (`source` says `follow-up of <old id>`) whose PR is still open: use the old
   run's branch, `git rev-parse origin/<old branch>` as base, `--branch <old branch>`, and
   switch to it instead of cutting a new one.
3. `factory run create <id> --branch factory/<id> --base-sha <sha>` (a branch never equal to
   `default_branch` or `integration_branch`) (`--max-attempts` only when
   the ticket names a budget), then `git switch -c factory/<id> <sha>`. Local changes block
   it: show `git status --short` and escalate with one question.

## 3. Claim

`factory run claim <id> --session <session>`. `taken_over` true: say so once and check the
branch for half-done work. On `claimed_by_other` leave its branch. Select again by loop step 6,
keeping `--ticket <goal>` for a one-ticket request.

If the claimed run is parked, go straight to step 6 for its answer before checking prerequisites.

## 4. Ticket approved?

Read `.factory/tickets/<id>/ticket.md`, list its `examples/`, `factory ticket show <id>` for
`kind` and `after`. For a direct handoff with prerequisites check
`factory next --session <session> --ticket <goal>`. Use the original goal from
`factory focus --session <session>`, or the handed-off ID when there is no broader goal.
If it names a different ticket or reports a blocker, preserve any work, release the claim
and select by loop step 6 with the original scope. `factory verify-lock <id>` `ok: true` means approved. No ticket folder: report,
hand back to factory:start. Otherwise unapproved: `factory run advance <id> intake --session
<session> --detail "<why>"`, stop, hand the ticket to factory:intake.

## 5. Intent

Record `intent_version` older than `factory intent show`: read the newer entries; one that
changes or contradicts the ticket is an intent mismatch: escalate (`escalate.md`).

## 6. Resume from the phase

- `ground`: `factory run advance <id> plan --session <session> --detail "grounded at intent v<N>,
  base <sha>"`.
- `plan`, `build`, `verify`, `integrate`, `report`: `git switch <branch>`, go to that step.
- `parked`: find the director's answer to the record's `question` in this conversation.
  Match it to the specific decision and scope. A partial answer that leaves the
  required approval open follows the no-answer path. Preserve what was settled.
  - Decision: `factory run advance <id> ground --session <session> --answer "<the decision, one
    line>" --detail "answered"`; for a spent budget retried, add `--max-attempts <N>` (the
    director's number, else `factory config get run.max_attempts`). Then ground again from step 1.
  - It settles scope, a principle or the ticket's meaning: `factory intent append --type
    decision --source developer --text "<id>: <the decision>"`, `factory intent render`.
  - Rejected: `factory run advance <id> closed --session <session> --detail "<reason>"` (no
    `--answer`), report.
  - No answer: report the question, release the claim and select by loop step 6 with the original scope.

Back here for a moved base: keep the record's branch; integrate rebases it, or merges the base
in once pushed. A conflict: advance to plan and park from plan with the conflicting files.
