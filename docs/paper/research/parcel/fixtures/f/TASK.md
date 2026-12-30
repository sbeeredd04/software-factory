# Parcel manifest totals

Restore `from app import route`. Given a list of manifest tuples `(parcel: str, zone: str, boxes: int)`, `route(manifest)` returns a dictionary with two maps.

- `by_zone` maps each normalized zone to the total boxes in that zone.
- `by_parcel` maps each normalized parcel to its total boxes across zones.

Normalize each key with `.strip().upper()` before grouping. Every row contributes, including repeated rows and zero-box rows. Keep keys whose total is zero.

Preserve the input. Empty input gives two empty maps.

Run `python3 -B check.py` with Python 3.11 or newer. Use only the standard library. Limit edits to the implementation of this report in `app/`. Leave `app/rack.py`, the checks, and project documents unchanged.
