# Intent gaps and the one question

For a complex request or competing readings, use `../../../references/decision.md`.
Check the active decisions before drafting a question. Find one input where the
choice would change the accepted result. Keep mandatory approval questions separate.

## Park when

- Getting a checkable accept case needs a scope-changing guess: a product call no run, test or
  file settles (two readings users would see differently, a policy, ask/docs/code conflict).
- The ask contradicts an active spec in `factory intent show`.
- The ask conflicts with a project principle in `factory intent show` or a factory principle in
  `../../../references/principles.md`: name both; never pick one silently.
- The ask needs a class-I action listed by `factory authority show`, or the run is high tier.

Unattended: park only for the last two. For a scope-changing guess or a spec contradiction,
record the narrowest reading with `factory assume <id> --session <session> <<'TEXT'` (the words on
the next line), state it in Scope and continue.

## Do not park when

- For a reversible implementation choice within scope, choose it and state it in Scope.
  The mandatory stops above still apply.
- The code answers it -> read it. A run can settle it -> prototype it instead of asking.

## Write the question

In one or two sentences, show what would differ and ask for the desired outcome.
When evidence favours one option, explain why you recommend it. With equally
plausible outcomes, recommend deferring just the dependent action. Use that safe
pause as the default. An example of a supported recommendation follows.

> CSV export: ISO-8601 (`2026-01-02`) or the UI's locale format? I recommend ISO-8601, because
> spec I4 says exports feed other tools. Evidence: `src/export.py:41` writes locale dates today.

Park with it in the five lines (the decision as action, your recommendation as default):

```bash
factory ask --action ... --cost ... --risk ... --default ... --yes-no ... --ticket <id> --session <session>
factory run release <id> --session <session>
```

Report question, recommendation and evidence (factory principle 7), and stop.

## When the answer comes

Match the answer to the parked decision before resuming. If a required decision
is still missing, keep the run parked and name the unresolved part.

1. `factory run claim <id> --session <session>`, then
   `factory run advance <id> ground --session <session> --answer "<the answer, one line>"`, then
   `factory run advance <id> intake --session <session>`.
2. For a ruling, `factory intent append --type decision --ticket <id> --source developer --text "<what holds and where>"`.
   If the director delegates a choice, record your pick with `factory assume`.
3. Recheck step 4 for remaining blockers. Apply the answer to the scope and the
   example that distinguishes the outcomes in steps 5 and 6.

Director rejects the ask -> `factory run advance <id> closed --session <session> --detail "<reason>"`
and stop.
