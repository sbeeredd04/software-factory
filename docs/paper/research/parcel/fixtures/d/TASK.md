# Parcel scan report

Restore `from app import route`. Given a list of scans, `route(scans)` returns a dictionary with two maps.

Each scan is a tuple `(parcel: str, hub: str, seq: int)`. Scans may arrive in any order. Sequence numbers are unique within each parcel except for exact duplicate scans. Ignore copies of an identical scan. A return visit to a hub with a different sequence number counts again.

- `latest` maps each parcel to the hub of its highest numeric sequence.
- `counts` maps each hub to its number of distinct scans across all parcels.

Preserve the input. Empty input gives two empty maps.

Run `python3 -B check.py` with Python 3.11 or newer. Use only the standard library. Limit edits to the implementation of this report in `app/`. Leave `app/exports.py`, the checks, and project documents unchanged.
