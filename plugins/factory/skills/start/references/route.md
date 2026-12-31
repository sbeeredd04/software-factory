# Find the ticket

Read when the ask does not plainly name new work: "the next ticket", "keep going", a parked
run, a ticket that may be finished, or a story from BMad.

## Which ticket

A one-ticket request stays in force through "keep going", retries, handoffs and suggestions
from a hook until the director changes it or opens the backlog. Follow the one-ticket rule
below first. If the ID is lost, recover it from the assignment or ask before choosing work.

1. A ticket id in the ask, a folder below `.factory/tickets/`: use it. A BMad story, named or "the next
   story", in a project with a `_bmad/` or `_bmad-output/` folder: `../../intake/references/bmad.md`, its first section.
2. None: Glob `.factory/tickets/*/ticket.md` and run `factory run list`; match only a plain
   match, such as "continue the parked run" with exactly one parked run.
3. "Pick up the next ticket", "what's next", "keep going": `factory next --session <session>` and use its
   `ticket`; `null`: report its `reason`, do what an `offer` beside it says, and stop.
4. Otherwise a new slug.

## A brief without a local ticket

For a named handoff in a fresh clone, inspect `factory assignment <goal> --session <session>`
before setting focus. With a portable brief but no local ticket or run, follow
[resume with a brief only](../../../references/assignment.md#resume-with-a-brief-only).
Keep the requested goal fixed. Set focus once that ticket exists locally.

## One ticket only

If the director says to stay on one existing ticket, keep its ID as `<goal>` until they change
it. Set `factory focus --ticket <goal> --session <session>`. On resume inspect
`factory focus --session <session>`. If the director names a new goal, reconcile open
claims and set that goal explicitly. Handle an answer to a parked question first as below. Before starting work, use
`factory next --session <session> --ticket <goal>`. For an existing local ticket without a run, begin with its own ID and no
`--ask`. For an existing run follow its `reason` and resume its phase. Keep the goal and the original acceptance check with the handoff.
For a null ticket report the reason and stop. If the director asks to work through the backlog,
run `factory focus --clear --session <session>` before using the ordinary queue.
An individual `next --ticket` call never changes the saved target.

## A run that already exists

`factory run show <id>` (`not_found` is normal: begin creates the run).

- **Parked.** Show the director the question and any `plan_request.plan` privately.
  For a protected diff or a reply, first return to the run's branch using
  `../../loop/references/ground.md` step 3. Review any protected diff together.
  Follow step 6 for the decision and retry budget. Without a reply, leave it parked.
- **Done or closed**: more work is a new ticket with a new slug, except "fix CI on X" or
  "address review comments on X / PR #n", which go to `factory:loop` whatever the phase.
- **Verify returns `mismatch`.** Read the failed check. For `approval` follow the parked
  path above. For `verify-lock` report the paths and stop. Changing a frozen example
  takes a new intent entry. Report any other mismatch with its evidence.

## Continuity

For external jobs, handoffs or unrelated findings follow the [continuity guide](../../loop/references/continuity.md).

## Workflow review

Use only [Review the workflow](../../loop/references/report.md#review-the-workflow)
for this ticket. Return to start step 5 to report and continue.
