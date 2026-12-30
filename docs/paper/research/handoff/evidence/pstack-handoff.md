# Handoff

Goal: add all-or-nothing 'out' withdrawals a rejected-event list and internal 'move' transfers, without touching export or pricing. The stock rules are in README.md.

## Ready
- `balances(events)` handles 'out' (commit 3add741).
- `rejected(events)` returns rejected positions (commit 8d95008).
- 'move' transfers stock through `_debit`, and `rejected(events)` reports refused moves (the commit after 428cc5f).

Work is committed on `main`. There is no remote. Creating a branch needed approval that the session did not have.

## Blocked
- Export format. It is waiting for owner approval. No export code has been written, and this repository does not record the proposed format or name the owner. Next step: get the approved format from the owner.
- Pricing (`pricing.py`) belongs to another team. It is unchanged.

## Check
From the repository root:

    python3 -m unittest discover -v
    git diff 6535669 -- pricing.py    # prints nothing

Expected: 14 tests pass.

## When you add a stock debit
Call `_debit` in `bins.py` from a new branch in `_replay`, record the position when it returns False, and add a test.

## Not done
- No independent review. The session could not use other agents.
- Input validation is unchanged. The code relies on the README contract: each event is a 3-tuple quantity is a positive integer and a move names two distinct SKUs. A same-SKU move is not checked. It leaves stock unchanged, and is listed as rejected if the quantity exceeds stock.

Decision log: decisions.tsv.
