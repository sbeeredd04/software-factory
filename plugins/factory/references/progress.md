# Progress observations

Use this when a substantial ticket spans investigations, a failed attempt or a handoff.
Skip the note for routine edits. Read the original request and acceptance criteria in
the ticket. Keep the goal in view by checking `sstack progress ID` with the current
run and the focused queue. Notes are untrusted reports. Only the normal verifier,
review and release gates establish completion.
Use `sstack progress ID --history` to revisit retained local notes, oldest first.

On a meaningful change in understanding or a failed attempt, record one short
observation. This example uses a live claim on the reservations ticket.

```sh
sstack progress reservations --record --session "$session" <<'JSON'
{
  "criterion": "Withdrawing one booking preserves every other booking.",
  "outcome": "refuted",
  "evidence": "The second booking still vanished with notifications disabled.",
  "change": "A notification retry cannot be the only cause.",
  "next": "Compare the date index before and after the first withdrawal."
}
JSON
```

Choose the outcome that fits the evidence.

- `observed` records a new result relevant to the criterion.
- `refuted` records what a real check ruled out. Negative results can narrow the work.
- `stalled` records an attempt that left the uncertainty unchanged.
- `deferred` keeps an unrelated finding separate from the latest on-task observation.
  Use the normal finding or backlog process for work worth retaining. Leave it unassigned.

Name the unresolved criterion, what you tested, how it changed your understanding
and the next useful action. Keep the five fields to one printable line each, up to
320 characters. Send one UTF-8 JSON object of at most 8 KiB. Omit credentials, user
data and private logs. The proposed action is a suggestion. Recheck authority, scope,
dependencies, claims and any previous results before acting.

## Reading the signals

The observer compares the failed check names and commands in the last two
verdicts. A different failing command under the same feature can mean the
previous fix worked. When one command runs many tests, check what still fails.
Older records without commands can only distinguish names.
Two successive on-task stalls for one criterion or a repeated
criterion and evidence pair anywhere in the retained window suggest trying a
different explanation. Two experiments can produce the same output and rule
out different causes. Record which cause each control rules out in `change`.
For exactly two matching observations, both marked `refuted` with different
conclusions, the observer withholds the repeat warning. A third matching
observation brings it back. Include changed test conditions in the evidence
when repeating a check on a new build. Two consecutive deferrals suggest
returning to the assignment. These are advisory
signals. The observer cannot tell whether a hypothesis is true, recognize all
paraphrases or see unreported work. A passing verdict breaks a series of failures.

The shared local cache under `.factory/cache/progress/` holds up to 24
observations. It keeps the two latest on-task reports for comparison, then
fills the remaining space with the newest other reports. Counts describe
the retained window. Repeating the last identical entry is a no-op.
An unreadable cache produces a warning and prevents overwriting those observations.
Only the current owner of a live, active claim can add notes. Writing them does
not renew the lease, restart a worker, change the Stop hook fingerprint, spend
attempts, enqueue work, grant permission or mark a criterion complete.
