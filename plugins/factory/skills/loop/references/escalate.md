# Escalate

Check mandatory stops below first. For a reversible implementation choice within
scope, decide it, record it on standard input, and go on.
Never put the words in double quotes: the shell would run what stands in backticks, and the pull
request shows the result.

```text
factory assume <id> --session <session> <<'TEXT'
<the choice, one line>
TEXT
```

`factory authority show` lists what always stops (class I): a protected or force push, a deploy,
deleted data, a message outside the run, spend over the cap, secrets. Beyond those, escalate only
for new scope, a conflict with an active principle, an intent mismatch (a newer entry or a frozen
example contradicts the ticket), or real risk (a protected path, a high tier, data loss, a
security change).

Unattended: park only for a class-I action, a high-tier run or a principle conflict. New scope,
an intent mismatch or a spec contradiction: record the narrowest reading the same way and continue.

## Shape

Park with `factory ask --action --cost --risk --default --yes-no --ticket <id> --session <session>`:
it parks the run with these five lines as its question.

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

## High-tier plan approval

In `plan` or `build`, record any scope decisions in intent first. Use the five
fields above with `factory ask --plan`, `--ticket <id>` and `--session <session>`.
Put the complete one-line plan in `--action` with single spaces and at most 400
characters. Explain the risk and ask whether to approve that exact plan.
You can also park directly with a question and a separate plan.

```text
factory run advance <id> parked --question '<question>' --plan '<exact plan>' --session <session>
```

Check `plan_request.id` and show the full `plan_request.plan` with the question.
For a protected change, `verify` returns this request itself. Review the actual
diff with the director. A new protected path or changed protected content needs
a new decision even after approval of the original build plan.

## Recording it

- From `intake`, `plan`, `build` or `integrate`: the `factory ask --ticket` above.
- From `verify`: the kernel parks and writes the question; add your recommendation to the report.
- From `ground`: advance to `plan` first.

Release your claim, then follow `report.md`. Resume through `ground.md` step 6.
