# What would the Quay tests miss?

All three delivered programs correctly handle two cancellations at different docks.
We deliberately damaged a copy of each program after scoring. **Every damaged copy
still earned full marks.** The test below exposes a gap in the tests. It leaves
the [timed result](README.md) unchanged.

## A four-event example

On the same day, carrier x delivers two units at dock A and three at B. An operator
cancels the visit at A, then the visit at B. Each cancellation should affect only
its own visit. The final list, dock balances and manifest should all be empty.

Each implementation stores the positions of visits that can still be cancelled.
The [mutation](stress.py) discards the positions for every other key when it sees
a correction. After the first cancellation, B still appears in the list, but the
program can no longer cancel it. The second cancellation silently leaves three
units at B. None of the [nine correction histories](oracle.py) cancels a live
visit at one dock and then cancels a live visit at another in the same input.

| Workflow | Committed tests passed on damaged copy | Reports credited | Correction functions credited | Extra example on original | Extra example on damaged copy |
| --- | ---: | ---: | ---: | --- | --- |
| Prior sstack | 15/15 | 56/56 | 3/3 | Pass | Fail |
| Grouping proposal | 14/14 | 56/56 | 3/3 | Pass | Fail |
| pstack | 18/18 | 56/56 | 3/3 | Pass | Fail |

This is a post hoc mutation check. All three implementations use a similar index,
so this is one fault mechanism applied three times. It cannot estimate how common
such errors are. It covers the committed Python tests and the independent scoring
checks. It excludes any transient worker experiments and workflow gates outside
the archived Python files. No defect in the original submissions was identified
by this example.

## Replay

The [driver](stress.py) checks the original input manifest and the final source
digests. It reruns the [existing scorer](replay.py) on the originals and modified
copies, then runs the new example in separate temporary directories. Review
[the recorded Python](records/sources/) before executing it. From this directory
with Python 3.11 or later, compare the result with [the saved output](stress.json).

```sh
set -eo pipefail
python3 -B stress.py | cmp - stress.json
```
