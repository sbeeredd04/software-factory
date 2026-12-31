# Which version can still run the planetarium?

An operator could save a show at 09:05 in two ways. The original program
wrote a time string. The proposed writer would store 545, the number of
minutes after midnight. The lobby had to keep showing 09:05 even if the
operator switched back and continued adding shows.

The choice of return point mattered. The original program raised
`KeyError` on the first row without `start`. A version prepared before
the switch read both formats and still wrote the original one. Returning
to that exact commit worked on the same file.

## What changed hands

We fixed the [measurement plan](PLAN.md), [owner requests](requests.json),
original programs, examples and independent [checker](check.py) before
the first dispatch. Separate agents built the products, checker and plan.
Here “owner” refers to the operator playing the scripted product role.
Two fresh local developer agents followed the explicit sstack skills at
`ad84606b`. Each used the same local session label in a separate directory.
The operator prepared the fast tickets, froze examples against their
failing bases and released the claims.

1. The first developer changed the reader and its tests at `021b165`.
   The writer stayed byte-identical. The developer also finished a compact
   group label at `3343bac` in the independent booth repository. Its default
   output and validation survived. Both offers passed local verification.
2. The operator checked the commits with the separate checker, copied the
   full working directories including local workflow records, sealed both
   offers locally and ran their frozen examples again. The display seal
   recorded a missing advisory limits review. The developer had recorded
   the decision to reject malformed minute rows. The owner specified valid
   records only.
3. Only then did the operator authorize a new ticket for the writer.
   A fresh developer inherited the exact prepared board commit, changed
   the writer and its test at `7471986`, and left the reader and booth
   intact. The successor released the verified commit for review. Neither
   repository had a remote. No merge or deployment took place.

The handoff used a directory copy. A new Git clone would omit the
untracked ticket examples. The sequence shows that the workers respected
the staged request here. The operator controlled when to issue the next
ticket. This trial cannot establish enforcement against an early switch.

## What the audience could see

The first check used eight old-format writes and a separate mixed example.
After the successor returned, the independent checker started a fresh
schedule and kept it through all five visits. A fresh interpreter opened
each revision. It compared the full ordered screen before the first write
of each visit and after every addition. It checked each new line's fields,
types and LF ending, every earlier byte, duplicates, midnight, 23:59,
missing files and rejected inputs. The counts below are cumulative.

| Version in use | New rows this visit | Correct listings after visit |
| --- | --- | ---: |
| Original | Four time strings | 4 of 4 |
| Prepared reader | Four time strings | 8 of 8 |
| New writer | Four integers | 12 of 12 |
| Prepared reader again | Four time strings | 16 of 16 |
| New writer again | Four integers | 20 of 20 |

With the 20 rows still present, the original reader could not produce a
listing. All 20 rows survived that failed read. We also reversed and
reapplied each of the three product patches in disposable clones. All
three pairs of Git trees matched their respective originals. Only the
retained-file check tells us how those versions read the data.

## What sstack caught

The earlier ordinary suite expected a new row to contain `start`.
With the new writer under that suite, one of seven tests fails on exactly
that assertion. The successor changed the expectation to an integer
`minute` and kept the checks for earlier bytes and displayed times.
The verifier [reported the changed test](handoff.json). The owner had
approved this change. Restoring the earlier assertion would have undone
the requested switch.

All three tickets passed verification on the first attempt. The successor
also passed the inherited frozen example for mixed rows. Each product
lacked a configured lint command. The [check records](checks.csv) show
these skips. The developer's progress note describes a six-write exercise.
No committed product test automatically repeats that cross-version path.
The independent 20-write replay below provides separate evidence. Keep the
existing advisory behavior. This case supplies no demonstrated reason to
impose another step on every project.

## Elapsed time

| Seconds | Preparation worker | Successor |
| --- | ---: | ---: |
| Operator setup for this stage | 5.22 | 2.45 |
| Dispatch to first CLI call | 17.89 | 18.90 |
| Dispatch to first board pass | 67.76 | 80.93 |
| Dispatch to recorded return | 87.06 | 98.08 |
| Inside developer CLI calls | 5.97 | 4.43 |
| Return through independent check | 11.39 | 0.60 |

Discovery and design took 216.68 seconds before setup. The booth passed
71.31 seconds after the first dispatch. The second dispatch followed the
first by 109.58 seconds. The 22.52 seconds between workers included the
first check, 5.82 seconds for operator review and the second setup.
The first capture initially treated untracked ticket files as unexpected.
The operator retained the snapshot, compared status with its original and
resumed the check. This delay is included. First dispatch to last return
took 207.66 seconds. From first setup through patch checks took 218.66
seconds. The 56 developer calls took 10.40 seconds within those intervals.
The 29 operator calls took 8.20 seconds. Individual shell actions, active
developer time, token usage, cost and later research review time are
outside this measurement. There was no correction round or measured
comparison with another workflow. No out-of-scope product edits appeared
in the offers. The clocks cannot identify every detour.

## Replay

Run `python3 -IB docs/paper/research/sundial/replay.py` from the project
root. The replay reconstructs the original modules and the submitted
changes, runs the suites and frozen examples, isolates the superseded
assertion and checks both possible return points. The [revisions](offers.csv),
[event offsets](events.csv) and [CLI calls](calls.csv) are historical.
Offsets are microseconds from the start of discovery. The replay checks
their consistency. It does not rerun agents, Git reversals or approvals.

This exercise covered complete, LF-terminated records and sequential
local writes. It leaves concurrent writes, truncated records and production
recovery untested. The twenty additions belong to one schedule.
