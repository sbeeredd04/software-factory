# Answer a status question

Keep status read-only. If the director then asks for work, return to the start of
the skill and separate the shareable request before opening a ticket.

Lead with the effect on the requested outcome and who can unblock it. If the director
needs to act, ask the smallest question that changes the next action. Otherwise say no
action is needed and name the next check. Separate a queued job, a failed check, a
permission denial and a decision. If the queue gives no reason, say so. Give one
evidence link when available. Keep the full inventory for a requested audit.
Use the current request for detail first, then any personal preference.
Keep blockers, failed checks and pending approvals in either answer.

Use `factory feature evidence <ticket>` for the latest verification attempt.
If it passed, the command checks whether that pass still covers the current
checkout and check definitions without running the tests again.
Read `state` and `reason` alongside any skipped checks or gaps in coverage.

For “what can I work on now?” start with `factory status --work --session <session>`.
For a quick handoff, add `--handoff`. Use the full view for ownership and checkout details.
Follow a failed check's lookup privately before spending another attempt.
Keep a named goal with `--ticket <goal>`. Explain the goal, selected prerequisite, claim,
checkout, last recorded check, blockers and next step. For a pull request use the recorded
`wait` or `attention` on its run. Keep the agent's next check separate from any
pending merge authority. Say when the evidence needs refreshing. Stop there when that answers the request.
Read a named assignment privately for its actual scope. Keep the original request out of a
shared update. Reconcile jobs and evidence before resuming. A selection grants no permission.

1. For general status use `factory status` and show its `state` as it is (`line` holds instructions for you).
2. For a requested inventory use `factory run list`. Show each ticket, phase, tier, attempts of
   `budget.max_attempts`, branch. In shared updates say which tickets await a decision.
   Show the full `question` and any `plan_request.plan` only to the director in private.
3. For one ticket, read `factory run show <id>` privately. Summarise recent events
   without sharing private replies, plans or request IDs.
   Compare `factory focus --session <session>` with the assignment. For external jobs,
   distinguish a recorded start, observed liveness, reported exit and verified outcome.
   Check the result channel when available. An ignored output can leave the tree clean.
4. Intent asked about: `factory intent show`, give the version and the pending count.
5. What was decided without the director: `factory assumed`, with `--since <day>` for a night or a
   week. Give each line with its ticket and number, those with `struck` last. A number that is
   wrong: `factory strike` (step 5 of the skill). How often the factory gets them wrong: `tally`.
6. What is left to do, or what could come next: `factory next --session <session>`, which only reads.
   For a one-ticket request keep `--ticket <goal>` on that call. Recover a missing goal ID first.
   With an `offer`, do what it says.

For a file or sharing question run `factory status --files`. Explain where live records are,
which files Git can see and what needs review. Indexed paths include staged additions.
Check the actual diff before drawing conclusions. Leave the index and files alone.

## Unhealthy project

`factory status` says not set up, or `factory doctor` reports `healthy: false`: still answer,
change nothing. Show the status line, each doctor fault (code, path, message), and
`factory run list` only if `.factory/` exists (report a refusal). On a version mismatch,
identify the intended CLI first. Otherwise offer setup as the one question.
Leave setup and repair to a separate request.
