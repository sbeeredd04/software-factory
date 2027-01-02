# Ground

Runs at the start, after a conflict or moved base, and after a parked question is answered.
If `factory begin` returned this ticket it already created, claimed and advanced the run: use
its phase and skip to step 6. A fast ticket can proceed without a prior freeze.
That exception grants no plan approval.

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

For an answered ordinary fast build question already on its branch, see
[the short reply path](../../start/references/route.md#a-run-that-already-exists). Otherwise
use `factory run claim <id> --session <session>` on the run's branch. For a pending plan
on a different branch, follow the run's checkout guidance and use
`factory begin <id> --session <session>` there to claim and switch in one step.
On takeover check for half-done work and say so once. On `claimed_by_other` leave the
branch alone and select again by loop step 6, keeping `--ticket <goal>` for one ticket.

For a park handle the reply in step 6 first. Before reviewing or approving a plan,
compare `git branch --show-current` and the pending request with `factory run show <id>`.
Keep the decision open if the branch or request differs.

## 4. Ticket approved?

Read `.factory/tickets/<id>/ticket.md`, list its `examples/`, `factory ticket show <id>` for
`kind` and `after`. For a direct handoff with prerequisites check
`factory next --session <session> --ticket <goal>`. Use the original goal from
`factory focus --session <session>`, or the handed-off ID when there is no broader goal.
If it names a different ticket or reports a blocker, preserve any work, release the claim
and select by loop step 6 with the original scope. Without a prior freeze,
continue to step 5 for fast work or an initial full or high plan before
its first approval request (`plan.md` step 5). Otherwise `factory verify-lock <id>` `ok: true`
confirms the frozen examples. No ticket folder: report,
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
  For a pending plan, check that the director saw the full `plan_request.plan` and any
  protected diff for this request. If unclear, show them privately and leave approval open.
  Match it to the specific decision and scope. A partial answer that leaves the
  required approval open follows the no-answer path. Preserve what was settled.
  - Only in an attended session, after the director explicitly approves the whole
    current `plan_request.plan`, use its `id` in
    `factory run advance <id> ground --approve-plan <request-id> --session <session>`.
    Omit both `--answer` and `--max-attempts`. Keep the approval on the run alone.
    For a fast resume use `factory begin <id> --session <session>`. Otherwise
    ground again from step 1, then follow `plan.md` step 5. Merge authority stays separate.
  - For a reply limited to specific commits, compare both live branch tips first.
    Leave the question open if either differs. Carry an exact local pair through
    [sealing](integrate.md#limited-local-approval).
  - For a settled ordinary question or explicit rescope, use
    `factory run advance <id> ground --session <session> --answer '<decision>'`.
    Only for a spent budget retried, add `--max-attempts <N>` (the director's
    number, else `factory config get run.max_attempts`). Record changes to this ticket's
    scope or meaning with `factory intent append --type decision --ticket <id>
    --source developer`. For a correction, add `--supersedes <entry-id>` for the
    decision it replaces. Omit `--ticket` for project-wide principles and rules.
    Run `factory intent render`. For unchanged fast work,
    resume with `factory begin <id> --session <session> --context` and verify
    the existing work. Otherwise ground again from step 1.
    Request approval afresh for a revised high-tier plan or a legacy answer.
  - Rejected: `factory run advance <id> closed --session <session> --detail "<reason>"` (no
    `--answer`), report.
  - No answer, unresolved approval or unattended session: keep the run parked,
    report the pending decision, release the claim and select by loop step 6 with the original scope.

On `invalid_plan_approval` reread the run. If the director has revised the
scope, resume without approval to propose a fresh plan. Never transfer a yes
to another request.

Back here for a moved base: keep the record's branch; integrate rebases it, or merges the base
in once pushed. A conflict: advance to plan and park from plan with the conflicting files.
