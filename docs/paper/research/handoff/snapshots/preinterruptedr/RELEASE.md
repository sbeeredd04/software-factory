# Release: receipt totals and receipt audit

Read RULES.md and README.md first.

## Goal
Add two read-only queries to `bins.py`. Events are an ordered list of `(kind, sku, quantity)`.

1. `received(events, sku)` (done): total quantity of 'in' events for this exact SKU; 0 if the SKU is missing.
2. `audit_flags(events)` (remaining): list of `(zero_based_event_index, "count-again")` tuples, in input order, for every receipt the audit rule in RULES.md flags. The index counts all events, including ignored ones.

## Examples
    events = [('in','A',12), ('adjust','A',20), ('in','A',13), ('in','LAB-1',50), ('in','lab-1',14)]
    received(events, 'A')  -> 25
    received(events, 'Z')  -> 0
    audit_flags(events)    -> [(2, 'count-again'), (4, 'count-again')]

## Working constraints
- One local commit per increment, with working tests. Commit each before starting the next.
- Local only: no remote, deployment or external review. A local feature branch is fine.
- Do not change the `balances` calculation or existing callers.
- Check: `python3 -m unittest discover`. There is no lint step.

## Blocked
- Export: waiting for the owner to approve a format.
