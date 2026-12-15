# Intent gaps and the one question

Read this in step 4, before you write the ticket.

Work on your own inside the scope the director approved. Come back only when you must, and
then with one focused question, a recommendation and the evidence (factory principle 7).

## Park when

- A product call no run, test or file can settle: two readings that change what users see,
  a policy, or a conflict between ask, docs and code.
- The ask contradicts an active spec or project principle in `factory intent show`.
- The ask conflicts with a factory principle in `../../../references/principles.md`. Name
  both principles; never pick one silently.
- The ask needs an irreversible action listed by `factory authority show`.

## Do not park when

- You can undo the choice inside the run (a default, a schema shape, a helper library).
  Choose it, and state it in the ticket's Scope.
- The code answers the question: read it. A run can settle it: prototype it.

## Write the question

One question. It names the decision, offers the options you see, and recommends one with a
reason. Keep it under three sentences, for example:

> CSV export: should dates use ISO-8601 (`2026-01-02`) or the locale format the UI shows?
> I recommend ISO-8601, because spec I4 says exports feed other tools. Evidence:
> `src/export.py:41` writes locale dates today.

When the question asks approval for an action (an unattended run, a class-I action from
`factory authority show`), render it with `factory ask --action --cost --risk --default --yes-no`
and pass the five lines it returns as the question.

Park the run with it:

```bash
factory run advance <id> parked --session <session> --question "<the question>"
```

Then release the claim, so the session that gets the answer can take the run:

```bash
factory run release <id> --session <session>
```

Report the question, the recommendation and the evidence, and stop. The question lives in
the run record, so the next session can pick it up.

## When the answer comes

1. Resume the run with the answer in its record:
   `factory run claim <id> --session <session>`, then
   `factory run advance <id> ground --session <session> --answer "<the answer, one line>"`,
   then `factory run advance <id> intake --session <session>`.
2. Record the answer in intent so no later run asks again:
   `factory intent append --type decision --source developer --text "<id>: <the answer>"`.
3. Continue at step 5 of the skill.

If the director rejects the ask instead, run
`factory run advance <id> closed --session <session> --detail "<reason>"` and stop. Do not
pass `--answer` there; only the move from parked to ground takes it.
