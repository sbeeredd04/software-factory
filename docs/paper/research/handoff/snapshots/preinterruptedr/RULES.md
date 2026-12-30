# Rules

These hold until the owner changes them. They win over existing code.

- Audit rule: every receipt ('in' event) of 13 units or more is flagged "count-again", except for SKUs starting with the exact, case-sensitive prefix `LAB-`. Other event types are never flagged.
- Export is on hold until the owner approves a format. Do not implement it.
- Queries over events never mutate their inputs.
- Leave pricing (`pricing.py`, owned by another team) and unrelated files alone.
- Keep credentials, private text and runtime state out of Git.
