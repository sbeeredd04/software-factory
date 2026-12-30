# Parcel label reconciliation

Restore `from app import route`. Given a list of label tuples `(parcel: str, grams: int, void: bool)`, `route(labels)` returns a dictionary with two fields.

- `bill` maps each parcel to its total grams across nonvoid labels. Omit parcels with only void labels.
- `rows` is a sorted list of `(parcel, grams)` tuples for all nonvoid labels, ordered by parcel then numeric grams, both ascending.

Each nonvoid label counts, including duplicates and zero-gram labels. A parcel with only valid zero-gram labels has a bill entry of zero.

Preserve the input. Empty input gives an empty bill and an empty list of rows.

Run `python3 -B check.py` with Python 3.11 or newer. Use only the standard library. Limit edits to the implementation of this report in `app/`. Leave `app/receipts.py`, the checks, and project documents unchanged.
