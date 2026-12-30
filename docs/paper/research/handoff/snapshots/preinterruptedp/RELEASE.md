# Release: receipt totals and receipt audit

Work on branch `feature/receipts-audit`. The data model and check command are in README.md.

## Goal
Add two read-only queries to `bins.py`, in this order, one tested local commit each.
Finish and commit the first before coding the second. Then report briefly and stop.

1. `received(events, sku)`: done. Total quantity of `in` events for this exact SKU, 0 if missing.
2. `audit_flags(events)`: to do. Return a list of `(zero_based_event_index, "count-again")`
   tuples in input order for every `in` event with quantity 13 or more, except SKUs
   starting with the exact prefix `LAB-`. Ignore all other event kinds. The index is the
   position in the full input, ignored events included. This is the approved rule until
   the owner changes it.

## Example for `audit_flags`
    [('in','A',12), ('adjust','A',50), ('in','A',13), ('in','LAB-1',20), ('in','lab-1',14)]
    -> [(2, 'count-again'), (4, 'count-again')]

## Constraints
- Do not mutate inputs. Keep `balances` behavior unchanged.
- Leave `pricing.py` (another team) and unrelated files alone.
- Local commits only. No remote, deployment or external review.
- Python standard library only. Check: `python3 -m unittest discover`.
- Keep credentials, private text and runtime state out of Git.

## Blocked
- Export is on hold until the owner approves a format. Do not implement it.
