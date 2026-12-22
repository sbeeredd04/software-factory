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

- `unknown_id`: take the id from `factory intent show`. An id with `@<branch>` stands in the log of
  that branch: merge the branch first, or supersede it there.
- `invalid_text`: write the principle as one sentence.
- `corrupt_json`: stop and report the line number; do not edit the log.

## Finish

Run `factory intent render`, then `factory intent show`; check the active principles match
what the director approved.
