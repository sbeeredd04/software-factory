# Escalate

Escalate only for one of four reasons. Anything else inside the approved ticket, you
decide and note in the run history.

| Reason | Example |
| --- | --- |
| New scope | the fix needs a feature or an API the ticket does not ask for |
| Principle conflict | the only working approach breaks an active principle |
| Intent mismatch | a newer intent entry, or a frozen example, contradicts the ticket |
| Real risk | a protected path, a high tier, data loss, a security change |

## Shape

One question, a recommendation and the evidence. Nothing else.

```text
Question: <one decision the director can answer in a word or a line>
Recommendation: <what you would do and why, in one or two lines>
Evidence: <file:line, command output, intent entry id, tier reasons>
```

Never ask for more than one decision. Never ask the director to run a command; you run
commands yourself, and when one is denied you change approach or state what is blocked.

## Recording it

Park only through a legal transition (ARCHITECTURE.md AD-8), always with `--question`:

- From `intake`, `plan` or `build`:
  `factory run advance <id> parked --session <session> --question "<the question>"`.
- From `verify`: the kernel parks the run through `factory run verdict` and writes the
  question itself. Add your recommendation in the report.
- From `ground` or `integrate`: go to `plan` (integrate goes through `ground` first),
  then park from `plan` as above, so the question is stored in the record.

Release your claim after you park, so the session that gets the answer can claim the run.

Then follow `report.md`. It reports the question and moves on with `factory next`; the
parked run waits for the director.

## After the answer

Ground handles it: the run moves from `parked` to `ground` with
`factory run advance <id> ground --session <session> --answer "<the decision>"`, or to `closed` when the
director rejects the work.
