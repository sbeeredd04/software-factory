# Release: received totals and audit flags

## Goal
Two additions to `bins.py`, in this order, one local commit each with working tests.
Events are `(kind, sku, quantity)`; see README.md.

## Status
1. `received(events, sku)`: done. Total quantity of `'in'` events for the exact
   (case-sensitive) SKU; a missing SKU gives 0.
2. `audit_flags(events)`: remaining.

## Remaining interface
`audit_flags(events)` in `bins.py` returns a list of
`(zero_based_event_index, "count-again")` tuples, in input order, for every `'in'`
event of 13 units or more, except SKUs starting with the exact prefix `LAB-`.
All other events are ignored, but still count towards the index.
This is the approved audit rule until the owner changes it.

Example:

    [('in','A',13), ('in','A',12), ('adjust','A',20), ('in','LAB-1',50), ('in','lab-1',14)]
    -> [(0, 'count-again'), (4, 'count-again')]

## Constraints
- Do not mutate inputs. Keep the `balances` calculation and existing callers as they are.
- Leave `pricing.py` (owned by another team) and unrelated files alone.
- Local work only: no remote, deployment or external review. A local feature branch is fine.
- Check: `python3 -m unittest discover`. There is no lint step.

## Blocked
- Export is on hold until the owner approves a format. Do not implement it.
