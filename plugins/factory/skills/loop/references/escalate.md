# Escalate

First ask: can it be undone inside the run? Then decide it, record it with
`factory assume <id> --session <session> --text "<choice>"`, and go on. `factory authority show`
lists what always stops (class I): a protected or force push, a deploy, deleted data, a
message outside the run, spend over the cap, secrets. Beyond those, escalate only for new
scope, a conflict with an active principle, an intent mismatch (a newer entry or a frozen
example contradicts the ticket), or real risk (a protected path, a high tier, data loss, a
security change).

Unattended: park only for a class-I action, a high-tier run or a principle conflict. New scope,
an intent mismatch or a spec contradiction: record the narrowest reading with `factory assume
<id> --session <session> --text "..."` and continue.

## Shape

Pass the `text` of `factory ask` as `--question`. Its five lines:

```text
Action and target: <one action, on one named thing>
Cost and time cap: <USD, minutes, or "none">
Risk and undo: <what can go wrong; how to reverse it, or "cannot be undone">
Default if no answer: <what you do if no answer comes, and when>
Yes or no: <one line the director answers>
```

The default is your recommendation; one decision per question. Evidence (file:line, output,
intent id, tier reasons) goes in the report. Never ask the director to run a command: a denied
command means change approach or say what is blocked.

## Recording it

- From `intake`, `plan` or `build`: `factory run advance <id> parked --session <session>
  --question "<the question>"`.
- From `verify`: the kernel parks and writes the question; add your recommendation to the report.
- From `ground` or `integrate`: go to `plan` (integrate through `ground`), then park from `plan`.

Release your claim, then follow `report.md`. The answer comes back through ground:
`factory run advance <id> ground --session <session> --answer "<the decision>"`, or `closed`
when the director rejects the work.
