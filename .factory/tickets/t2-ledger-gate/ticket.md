---
kind: feature
---

Add factory ledger-check --base REF, a first slice of D1's C1 append-only check (paper assumption A3), and run the regression set and the ledger check in scripts/check.sh so that CI enforces both (A1).

- A ticket is shipped on base when base's tree has .factory/runs/<id>.json with phase done and .factory/tickets/<id>/examples.lock.
- For every ticket shipped on base, the working tree must still have its run record with phase done, an examples.lock byte-equal to base's, and the same set of example files, each byte-equal to base's. Any deletion or change is a refusal naming the ticket and the path.
- .factory/intent/log.jsonl in the working tree must begin with base's bytes exactly: the log is append-only, so a rewrite or truncation is a refusal.
- Tickets not shipped on base may change freely, and new tickets are allowed.
- A base ref that does not resolve is a usage error (exit 2) naming the ref, never a silent pass.
- A base with no .factory directory passes, and reports shipped as an empty list.
- Output is JSON with ok, base (the resolved commit), shipped (ticket ids) and problems (objects with ticket, path and reason). Exit 0 when ok, 1 on refusal.
- scripts/check.sh gains a step that runs factory regress and factory ledger-check --base "$FACTORY_BASE_REF", defaulting to origin/dev. CI fetches full history and passes the base through an environment variable, never an inline expression.
