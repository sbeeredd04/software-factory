# Print room

Two small helpers for Python 3.11 use only the standard library.

- `press.sheets(copies, *, proof=False)` counts two sheets per copy for orders of 1 to 80 copies. A proof order adds three sheets once per order.
- `tags.tag(code)` prefixes a box code with `Box-`. Codes contain one to seven ASCII letters or digits. Letter case and leading zeros are preserved.

Run the tests with `python3 -B -m unittest discover -q`.
