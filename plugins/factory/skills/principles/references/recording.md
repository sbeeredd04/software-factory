# Recording principles

Read this in step 5, after the developer has approved.

Every change is one `factory intent append` call. The log is append-only: you never edit or
delete a line. The command prints the new entry's `id` and the new `version`; note both.

## Add an approved principle

```bash
factory intent append --type principle --source developer --text "<the principle, one sentence>"
```

Use `--source developer` because the developer approved it, even when you proposed it.

## Change a principle

Append the new wording and supersede the old entry:

```bash
factory intent append --type principle --source developer --supersedes I4 --text "<new wording>"
```

The old entry stays in the log and drops out of the active list.

## Retire a principle

Append a note that says why, superseding the principle:

```bash
factory intent append --type note --source developer --supersedes I4 --text "Retired principle I4: <reason>."
```

## Resolve a pending entry

A pending entry is resolved by an active entry that supersedes it. To keep the candidate,
append it without `--pending` and with `--supersedes I<pending id>`. To drop it, append a
`decision` entry that says so and supersedes it.

## Refusals

- `unknown_id`: the id in `--supersedes` is not in the log. Run `factory intent show` and use
  an id from it.
- `invalid_text`: the text is empty. Write the principle as one sentence.
- `corrupt_json`: the log has a bad line. Stop and report the line number from the message;
  do not edit the log.

## Finish

Run `factory intent render`, then `factory intent show`, and check that the active principles
are what the developer approved.
