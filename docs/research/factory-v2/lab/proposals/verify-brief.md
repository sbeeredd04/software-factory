# Proposal: `factory verify` prints a one-line brief first (SPINE Kernel CLI table)

Status: implemented on the lab branch in d925c11 and b25087d, 2026-12-05. Wired and
unit-tested. In container run lab1-smoke the brief was on line 2 and the one verify call (a pass)
was read whole, once; the fail path is measured by run lab2-brief. It adds one key to the verify
JSON. The SPINE Kernel CLI table (the `verify` row lists `verdict`, `phase`, `tier`, `reviewer`,
`evidence[]`) would gain `brief`. Listed for the owner because it changes a kernel output.

## Problem

The kernel prints canonical JSON with sorted keys (SPINE, "JSON | 2-space indent, sorted keys,
trailing newline"). For verify that put `escalated` and the whole `evidence` list first and
`verdict` close to last. In run quality3-r1 agents read verify's output with `| head -30`,
then ran verify again with `| sed -n 30,60p` to see the rest. Each verify re-runs every check;
the second call either hit `wrong_phase` or, after a fail, spent another attempt. In one trial
a fixable fail parked that way. Reordering keys would break the SPINE format rule.

Counted in the r1 streams (`summarize.verify_reads`, 415e99b): the 51 factory trials made 70
verify calls. 57 of them were cut through `head`, `tail` or `sed`, 17 came with no edit or commit
since the previous verify, and 5 were refused with `wrong_phase`. 34 trials cut at least once.
The cut count is a lower bound (filters through `grep` or `python` are not counted). The re-read
count is an upper bound (edits made through Bash are not seen).

## Change

- A top-level `brief` string. It sorts first, so it is on line 2 of the raw output.
- After the checks run: verdict, phase, tier, attempts used of the budget and how many fails
  are left before a park, up to three failing checks and a count of the rest, the inconclusive
  checks, the park question when the run parked, the next step (seal, fix and verify again, or the question in
  `factory run show` and the release command), and the sentence that verify runs again only
  after a change because each run re-runs every check and a fail spends an attempt.
- A tier park: the question, that no check ran and no attempt was spent, and the release
  command.
- Each failing check's detail keeps the judge's words and the end of the output (b25087d). The
  kernel's `_clip` keeps the first 80 and the last 155 characters instead of the first 240, so
  pytest's `FAILED ... - assert` line and a traceback's last line reach the evidence and the
  brief.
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
- `factory verify verify-brief` and `factory verify verify-brief-actionable` both parked at tier
  high on the two untracked local setup files (as in I9) and printed the brief on line 2. Not
  self-approved. After b25087d, 19 of 20 lab examples pass; the 20th is the I11 scaffold flaw.

## Not in this change

- A verify that skips the checks when the tree has not changed since the last verdict. That
  changes the gate, so it is an owner decision.

## What the owner decides

- Whether `brief` joins the verify row of the SPINE command table.
