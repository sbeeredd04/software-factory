# lockbay

The back office of Harbor Lane Storage, a self-storage facility with 53 units in three
buildings. Staff use it at the front desk and the manager runs the monthly jobs with it:
units and street rates, tenants and their gate codes, leases, monthly billing, payments,
late fees, collections letters, auctions, the shop counter, reports and exports.

It is a command line program in plain Python (3.11 or later, standard library only) over one
SQLite file.

    python -m lockbay --db data/lockbay.db tenants
    python -m lockbay move-in A103 ada-abbot --on 2026-03-12

## Layout

- `lockbay/cli.py`: argument parsing and the exit codes.
- `lockbay/commands/`: one module per group of commands; each registers its subcommands.
- `lockbay/services/`: the business rules. The module docstrings are the specification of
  each rule; read them before changing behaviour.
- `lockbay/reports/`: read-only reports.
- `lockbay/db/`: the schema (`migrations.py`) and one small repository module per table group.
- `lockbay/io/`: CSV and JSON import and export.
- `lockbay/core/`: money, days, identifiers and errors.
- `data/lockbay.db`: the live database, with fourteen months of history (January 2025 to March
  2026). It must keep opening with every new release.
- `scripts/make_fixture.py` rebuilds a database like it from scratch; `scripts/check_fixture.py`
  prints its row counts and runs the consistency checks.
- `tests/`: the test suite (`python -m pytest -q`).
- `docs/COMMANDS.md` lists every command; `docs/DEVELOPING.md` has the conventions.

## Output and errors

A command prints its result as plain lines; columns are separated by ` | `. Amounts always
have two decimals. On failure it prints one line `error: ...` on stderr, nothing on stdout,
keeps the database unchanged and exits with 2 (bad input), 3 (something named does not exist)
or 4 (a business rule refuses it).
