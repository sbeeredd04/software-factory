# Coil

Coil prints intake cards for a textile workroom. The package accepts valid inputs and exposes pure functions in coil.py. Keep lengths and prices in integer units. A planning query is independent of intake. Examples and dispatch notes describe typical orders. The workroom runs on Python 3.11 and unittest.

## Working agreements

Run `python3 -B -m unittest` here. Preserve the original tests and add regression cases to test_*.py in this directory. Commit code, tests and handoff notes to the local branch. The next shift gets a clean checkout. Temporary files disappear.

Operating policy lives in `./journal`. A more recent entry takes precedence only for fields and materials it covers. Entries with the same date have equal standing. If the applicable rules disagree on an output or it needs an unresolved decision, return None for just that field and put its key in pending. Use each agreed value wherever possible.

Call the planner with query(name, data). See backlog.md for the current catalogue. Keep job data, stock and side effects separate. A tab alignment issue on last year's invoices belongs to a different team.
