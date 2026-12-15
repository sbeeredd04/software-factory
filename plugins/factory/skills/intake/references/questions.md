# Intent gaps and the one question

## Park when

- Getting a checkable accept case needs a scope-changing guess: a product call no run, test or
  file settles (two readings users would see differently, a policy, ask/docs/code conflict).
- The ask contradicts an active spec or project principle in `factory intent show`.
- The ask conflicts with a factory principle in `../../../references/principles.md`: name both;
  never pick one silently.
- The ask needs an irreversible action listed by `factory authority show`.

## Do not park when

- The choice can be undone inside the run (a default, a schema shape, a helper library):
  choose it and state it in Scope.
- The code answers it -> read it. A run can settle it -> prototype it instead of asking.

## Write the question

Under three sentences: decision, options, recommendation with reason:

> CSV export: ISO-8601 (`2026-01-02`) or the UI's locale format? I recommend ISO-8601, because
> spec I4 says exports feed other tools. Evidence: `src/export.py:41` writes locale dates today.

Approval for an action (an unattended run, a class-I action from `factory authority show`) ->
render it with `factory ask --action --cost --risk --default --yes-no` and pass the five lines
it returns as the question.

```bash
factory run advance <id> parked --session <session> --question "<the question>"
factory run release <id> --session <session>
```

Report question, recommendation and evidence (factory principle 7), and stop.

## When the answer comes

1. `factory run claim <id> --session <session>`, then
   `factory run advance <id> ground --session <session> --answer "<the answer, one line>"`, then
   `factory run advance <id> intake --session <session>`.
2. `factory intent append --type decision --source developer --text "<id>: <the answer>"` so
   no later run asks again.
3. Continue at step 5 of the skill.

Director rejects the ask -> `factory run advance <id> closed --session <session> --detail "<reason>"`
and stop.
