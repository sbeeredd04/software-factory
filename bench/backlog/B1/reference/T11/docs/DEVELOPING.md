# Developing

## Conventions

- Money is integer cents (`core/money.py`). Parse user amounts with `parse_amount`, show them
  with `fmt`. Percentages are rounded half up unless a rule says otherwise.
- Days are ISO strings (`YYYY-MM-DD`) in the database. Every command that depends on the date
  takes `--on DAY`; without it the command uses today.
- Identifiers (tenant ids, unit ids, codes) are checked in `core/ids.py`.
- A command handler receives `(conn, args)` and returns its output lines. It raises
  `BadInput`, `NotFound` or `Refused` (`core/errors.py`); the CLI turns these into the
  error line and exit code, and the session rolls back.
- Services record what they change with `audit.record` (see the `audit` command).

## Schema changes

`db/migrations.py` holds the schema as numbered steps. A database records the last step it
ran in `PRAGMA user_version` and every newer step runs when the file is opened. Add a new
step at the end for any schema change; never edit a step that has shipped, since
`data/lockbay.db` and the copies at the desk already ran it. A step has to carry the existing
rows over: a new column or table must be filled from what is already stored.

## Tests

`python -m pytest -q` runs the suite in `tests/`. Tests build a database from scratch or copy
`data/lockbay.db` into a temporary directory; they never write to `data/`. Each test is marked
with the area of the system it covers, `@pytest.mark.feature("S04")`; the areas are listed in
`tests/conftest.py`.

## Housekeeping

`scripts/check_fixture.py data/lockbay.db` must print `doctor: ok` after any change that touches
stored data.
