# Gather

Read this in step 1. Every command here only reads.

## 1. Lessons and principles

`factory intent show` prints `version`, `active[]` and `pending[]`.

- Keep every active entry with `type` `lesson`. Its `id` and `text` are your main input.
- Keep the active `principle` entries too, so you do not propose one that already exists.

If `factory status` says the factory is not set up, stop and hand back to factory:start.

## 2. Run histories

`factory run list` prints `{"runs": [...]}`. Look closer at a run when any holds:

- `attempts` above 0 (it needed more than one try);
- `phase` is `parked`, or its history has a park;
- its history has a `rerun` event (a flaky check);
- a `verdict` event with `mismatch`, `environment` or `fail`.

For each such run, `factory run show <id>` and read its `history`: the `verdict` events'
evidence (which check failed and how), the `question` of any park, and the `answer` the
developer gave.

## 3. Checks already configured

`factory config get checks.test` and `factory config get checks.lint`. Keep both lists;
you need them to add a check without dropping one.

## 4. Keep it small

Read only what the steps above name. Do not open source files unless a repeat points at
one and you need a line to cite as evidence.
