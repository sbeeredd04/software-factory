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

When `next` flags `verify_existing`, check the earlier work against the request before
opening a run. A branch name can describe an attempt that never landed. If the current
behavior already meets the request, report the evidence and any limits. Leave the run
history alone. Otherwise begin only the remaining work. If you started directly and
`begin` returns the same flag, check before editing.

## A brief without a local ticket

For a named handoff in a fresh clone, inspect `factory assignment <goal> --session <session>`
before setting focus. With a portable brief but no local ticket or run, follow
[resume with a brief only](../../../references/assignment.md#resume-with-a-brief-only).
Keep the requested goal fixed. Set focus once that ticket exists locally.

For a backlog decision before a run exists, check `factory next --ticket <goal>`
and read `factory queue show --ticket <goal>` privately. If the source
changed, inspect the revision before asking. Keep private notes local. To carry required
plan review with an ordinary shared request, use `review: high` in the backlog frontmatter.
Leave high-risk intake holds in place. A one-time option only travels in the retry command.

## One ticket only

If the director says to stay on one existing ticket, keep its ID as `<goal>` until they change
it. Set `factory focus --ticket <goal> --session <session>`. On resume inspect
`factory focus --session <session>`. If the director names a new goal, reconcile open
claims and set that goal explicitly. Handle an answer to a parked question first as below. If `begin --context` already returned a correction for this ticket,
use its `next_step`. Otherwise use `factory next --session <session> --ticket <goal>` before starting work.
For an existing local ticket without a run, begin with its own ID and no
`--ask`. For an existing run follow its `reason` and resume its phase. Keep the goal and the original acceptance check with the handoff.
For a null ticket report the reason and stop. If the director asks to work through the backlog,
run `factory focus --clear --session <session>` before using the ordinary queue.
An individual `next --ticket` call never changes the saved target.

## A run that already exists

For `context.retired_examples`, read each whole file at
`.factory/tickets/<ticket>/<example>` privately. Retiring a file stops
every check inside it. Compare the current decision with any protections
that still apply. If only `retired_example_count` fits, inspect the
owning tickets in `factory run list` privately for retirements by this run.

For an ordinary fast build question on its own branch, read
`factory run show <id> --question` privately. Keep the reference with the question when
asking. Match the director's answer to that exact decision and ticket. If the reference
changed, the answer is ambiguous, or a claim is held elsewhere, leave the decision open.
For a settled answer in an attended session use
`factory begin <id> --session <session> --reply <reply_id> '<decision>' --context`
once in place of claim, advance and begin. Continue from the returned phase. Keep the
goal fixed and record the ruling once in start step 2 before editing. On interruption
inspect the saved phase and claim before continuing. For a missing reference, changed
scope, approval or budget decision use the full run below.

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
