# Gather

Use the supplied brief or run `factory improve --brief`. Its three leads prioritise unresolved cases,
then recurrence. This ranking measures neither severity nor cost. A retry of
one ticket counts once. Check the totals before describing coverage.

For a normal investigation, use steps 1 and 2. Compare the lead’s examples
with `factory run show <id> <peer> --check "<label>"`. Include a passing
ticket before the flag when one is available. Treat commands as private evidence.
Verdicts can be entered by hand. Read one full record with `factory run show <id>`
to check its source or diagnostics. A later pass concerns that check only.
An absent check, a rerun without evidence or an inconclusive retest leaves the outcome unknown. An
unrelated pass cannot establish recovery. Look for a common mechanism across
different features. Two failures of a broad suite may have unrelated causes.

The project brief keeps each check’s first open failure. A repeated failure
comes before an unknown outcome, with ties by ticket ID. To investigate a
specific ticket first, use `factory improve --brief --ticket <id>`.
For an open check, the brief prefers a recovered peer when one passing ticket
covers every failed command in both examples. It can skip an unrelated recovery.
If no peer qualifies, the original examples remain and the comparison is empty.

Use `factory improve` for the full ticket index when the brief omits a relevant
case. Widen only for contrary evidence, a missing comparison, a specific
question or an explicit full retrospective. Use the relevant steps below.
If the records cannot settle a cause, state the missing observation and stop.
For a requested full retrospective follow all eight steps.

1. If `factory status` says the project is not set up, report the missing history.
   You can assess a requested capability from available sources. Offer setup and stop.
2. `factory intent show`: keep `active[]` entries with `type` `lesson` (`id`, `text`: your
   main input) and active `principle` entries, so you do not propose an existing one.
3. `factory run list`, then `factory run show <id>` any run with `attempts` above 0,
   `phase` `parked` or a park in its history, a `rerun` event, or a `verdict` event with
   `mismatch`, `environment` or `fail`. From its `history` read `verdict` evidence (which
   check failed, how), any park's `question` and the director's `answer`.
4. `factory assumed`: a line with `struck` is a pick the director took back, with the rule that holds
   instead. Look for the same problem in two independent runs. A single strike naming
   an entry (`tally`, `on_entries`) is a lead. Check what the entry meant in that case.
5. `factory config get checks.test` and `factory config get checks.lint`: keep both lists.

6. Look at a later attempt at the same task, a handoff and one comparable success. Record
   where a correction helped and where it did not apply. Distinguish what the director
   decided from an agent's guess. Look for evidence that the fix is already in place.
7. Compare the cost of waiting for decisions, repeated edits, review and verification when
   recorded. Keep time, token use and lost behaviour separate. Do not invent missing costs.
8. For interruptions, compare the assigned outcome with the ticket selected on resume.
   Read any `job` events in run history alongside the result and the verdict. A missing
   exit is an unresolved observation. It cannot establish inactivity or a failed trial.

## When the problem is a decision

Use this only for the decisions under investigation. Preserve the original request,
the facts available before action and the first change that depended on the choice.
Check the actual reply and the resulting behaviour if recorded. A parked ticket,
an assumed default or a passing final check alone cannot tell you all three.

- For an open owner decision, distinguish a targeted question before commitment,
  a substantive answer and a verified outcome. Credit each observed step separately.
  Flag a guess that happened to pass. When the owner cannot decide, check that the
  dependent step stayed pending and any independent work remained safe.
- For a decision already settled, check whether the agent used the available
  evidence without an interruption. For a technical unknown, look for a relevant
  local check before counting a question as useful.
- Compare like opportunities. Report counts with denominators for each kind of
  decision and keep missing observations separate. Never treat more questions as a
  goal. A better trial should preserve direct successes, scope and permissions while
  improving the specific failure that triggered it.
