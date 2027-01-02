# Keep a long assignment on course

## Resume the right work

On a substantial assignment use the [assignment guide](../../../references/assignment.md).
Prepare a shareable brief with the first increment when a handoff is authorized.
Check the runtime after a reset. When a claim survives interruption, use the
[recovery guide](../../../references/recovery.md). Preserve pending work and ownership.
At a meaningful change in the evidence or a repeated failure, use the
[progress guide](../../../references/progress.md). A note cannot satisfy verification.

Recover the director's requested outcome, the check that settles it and the current
blocker from the assignment and `factory run show <id>`. A prerequisite can be the
next action without becoming the goal. Reconcile `factory focus --session <session>`
with the latest request. Use the original goal on a new host after a handoff. If the
record and the assignment cannot settle the scope, ask before taking more work.
Check outstanding claims and review obligations before switching. A hook can remind
you about a run. It cannot expand the assignment.

## Preserve work outside the Git diff

For a long external job, keep its public-safe ID and result location with the assignment.
After a confirmed launch on the claimed run, record the actual job ID or a short
local key that maps to it in the project log. Keep the rule and input revision
the job received with that local record. A late success can reflect an earlier rule.

```sh
factory run job <id> --session <session> --job <key> --state started
```

Use the job's result channel to collect the exit. For exit zero record
`factory run job <id> --session <session> --job <key> --state finished --exit-code 0`.
For any other exit use `--state failed --exit-code <actual-code>`. Keep private output,
tokens and commands out of the key. A new execution gets a new key.

After an interruption inspect the original job, logs and output before trying again.
A start alone leaves its current state unknown. An empty diff proves nothing about a
job writing ignored files. If the outcome is uncertain, preserve the ID and resolve
that uncertainty first. An exit only describes the process. Check the intended result
and run every applicable verification and review gate.

## Keep side findings separate

Group observations by the cause they might share. Check the cause against the original
acceptance test, then retest each symptom. Preserve urgent escalation, new regressions,
requested fixes and blocking review findings.

Record an unrelated finding once in the project's existing findings log. Before adding
it, check for the same observation under another symptom. Include the ticket, evidence,
suspected cause, and the check that would justify revisiting it. If there is no log,
use a public-safe `factory intent append --type note --source event` entry on standard
input when project policy permits. An observation grants no scope and establishes no
project rule. Keep sensitive details in their original location. Mention the reference
in the report and return to the assigned outcome.
