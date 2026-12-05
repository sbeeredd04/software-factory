# Proposal: `factory verify` prints a one-line brief first (SPINE AD-4 output row)

Status: implemented on the lab branch in d925c11, 2026-12-05. It adds one key to the verify
JSON. The SPINE command table (the `verify` row lists `verdict`, `phase`, `tier`, `reviewer`,
`evidence[]`) would gain `brief`. Listed for the owner because it changes a kernel output.

## Problem

The kernel prints canonical JSON with sorted keys (SPINE, "JSON | 2-space indent, sorted keys,
trailing newline"). For verify that put `escalated` and the whole `evidence` list first and
`verdict` close to last. In run quality3-r1 agents read verify's output with `| head -30`,
then ran verify again with `| sed -n 30,60p` to see the rest. Each verify re-runs every check;
the second call either hit `wrong_phase` or, after a fail, spent another attempt. In one trial
a fixable fail parked that way. Reordering keys would break the SPINE format rule.

## Change

- A top-level `brief` string. It sorts first, so it is on line 2 of the raw output.
- After the checks run: verdict, phase, tier, attempts used of the budget, up to four failing
  checks with a detail of at most 120 characters each and a count of the rest, the
  inconclusive checks, the next step (seal, fix and verify again, or the question in
  `factory run show` and the release command), and the sentence that verify runs again only
  after a change because each run re-runs every check and a fail spends an attempt.
- A tier park: the reasons, that no check ran and no attempt was spent, where the question is,
  and the release command.
- `references/verify.md` and the loop skill say to read the output whole, never through
  `head` or `tail`, and name `factory run release <id> --session <session>`.

## Evidence

- Ticket `verify-brief`, three frozen examples that assert on raw stdout. All three fail on
  the base 59d062e (line 2 is `"escalated"`) and pass on d925c11.
- `tests/test_verify_brief.py` (six unit tests) and one test in `tests/test_lean.py` that the
  pass path prints the brief on line 2.
- The earlier lab tickets' frozen examples, run by hand: 16 of 17 pass. The one that fails,
  `tier-from-the-diff/reject-repeated-failures-park-as-a-tier-raise.py`, fails the same way on
  the base 59d062e (the known scaffold flaw in I11).
- `bash scripts/check.sh` passes.
- `factory verify verify-brief` parked at tier high on the two untracked local setup files
  (as in I9) and printed this brief on line 2. Not self-approved.

## Not in this change

- A verify that skips the checks when the tree has not changed since the last verdict. That
  changes the gate, so it is an owner decision.
- Failure details keep the first 240 characters of a command's output (`_clip`). For pytest
  and tracebacks the useful line is near the end. Keeping the tail is a separate ticket.

## What the owner decides

- Whether `brief` joins the verify row of the SPINE command table.
