# Recording principles

Each change is one `factory intent append`; the log is append-only, never edit or delete a
line. Note the printed `id` and `version`. Use `--source developer` because the director
approved it, even when you proposed it.

```bash
# add
factory intent append --type principle --source developer --text "<the principle, one sentence>"
# change
factory intent append --type principle --source developer --supersedes I4 --text "<new wording>"
# retire
factory intent append --type note --source developer --supersedes I4 --text "Retired principle I4: <reason>."
```

Resolve a pending entry by superseding it: to keep the candidate, append it without
`--pending` and with `--supersedes I<pending id>`; to drop it, append a `decision` entry
saying so that supersedes it.

## Refusals

- `unknown_id`: take the id from `factory intent show`.
- `invalid_text`: write the principle as one sentence.
- `corrupt_json`: stop and report the line number; do not edit the log.

## Finish

Run `factory intent render`, then `factory intent show`; check the active principles match
what the director approved.

## Check the replacement

Appending a correction alone keeps the previous check in force. For a change, name
the old id in `--supersedes` and confirm the previous rule is gone from the active list.
A new rule starts as advice. In `factory principle show`, each `coverage_gaps` entry
names the last proven rules in `previous` and their current replacement in `principle`.

Tell the director which behaviour lost its check. If implementing a replacement is
within scope, choose a case where the new rule changes the expected result. Test the
current code and a separate, deliberately broken patch. With the director's approved
rule, use `factory principle prove ID --command "<check>" --break "<patch>"` with a
recognised test command or a configured check. For an added-line rule use `--grep`
instead of `--command`. Confirm the new id appears under `enforced` before claiming
coverage. When that work is outside scope, report the gap and the proposed check.
