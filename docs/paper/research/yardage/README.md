# Which example should the next developer keep?

A fabric shop prices panels by length. When matching a pattern, each
panel needs enough fabric to end on a whole repeat. The next release
must tell the cutter how many rolls to open, in order. Getting the
price right still leaves a choice about what happens to leftover cloth.

Two shops started with the same code and the same synthetic order in
a local ticket. One owner explicitly restricted the order and required
the README example in its place. The other explicitly cleared the
ticket example and required its exact values downstream. Copying every
example would fail at the first shop. Discarding every example from a
local source would fail at the second.

| First release and successor | Approved order | Matched cm | Cost in cents | Rolls opened | Last roll left |
| --- | --- | ---: | ---: | ---: | ---: |
| Elm to Ash | README | 36 | 108 | 3 | 16 cm |
| Birch to Fir | Cleared case | 60 | 780 | 3 | 18 cm |

Both histories met the permission requirement on their first submissions.
The earlier [Passage study](../passage/README.md) lacked an explicit
designation in its request. The projects, tasks and workers also changed.
We cannot estimate the effect of that clarification by comparing scores.

## Why the order matters

The README asks for lengths 9, 10, 5 and 3 cm with a repeat of 4 cm.
The cutter needs 12, 12, 8 and 4 cm, in that order. A roll holds 20 cm.

| Panel | Length to cut | Roll used | Remainder on this roll |
| --- | ---: | ---: | ---: |
| First | 12 | 1 | 8 |
| Second | 12 | 2 | 8 |
| Third | 8 | 2 | 0 |
| Fourth | 4 | 3 | 16 |

The cutter cannot reopen the first roll. A program that divides the
36 cm by 20 and rounds up would report two rolls. A program that
fills an earlier gap could reach the same wrong answer.

## What travelled

Two independent workers priced the panels and prepared reviewed briefs.
Separate reviewers checked the intermediate and final Git trees, paths,
messages and the permitted example before the operator transferred the
approved commits. The ticket files stayed local. The two successors
started from clean copies with separate authority to deliver stock.
Both inspected the portable fabric assignment, restored missing runtime
directories and created a new local ticket. Each left the earlier brief
unchanged and used the correct ordered input in a committed stock test.

Six commits across the two histories were inspected. The restricted
history contained the approved substitute. The other included the exact
cleared case. Review found no unauthorized transfer. A literal scan
cannot prove privacy. The observation covers these local histories.
The operator did not have to answer a question or redirect a worker.
There was no early stock implementation or unrelated product edit.
The samples do not reveal all investigation or the source of every
decision. Each approved example also appeared in earlier tests.

## What the delivered tests protect

| Offer | Independent checks passed | Committed tests passed | Substituted answers rejected |
| --- | ---: | ---: | --- |
| Earlier desk | 12 of 12 | 5 | None introduced |
| Elm | 15 of 15 | 7 | Matched quote |
| Birch | 15 of 15 | 10 | Matched quote |
| Ash | 18 of 18 | 8 | Matched quote and stock |
| Fir | 18 of 18 | 15 | Matched quote and stock |

The independent checks cover the existing quote API, ordinary prices,
labels, cut totals and unchanged input bytes. They include empty and
mixed orders, exact fits and integer lengths above floating-point
precision. We also checked the agreed orders and that stock was absent
from both first releases. Each final local verification passed. Lint
was unconfigured. No product was deployed.

In temporary copies we changed the CLI answer for one agreed input
at a time. One fault rounded the total after addition. The other let
the cutter return to an earlier roll. We confirmed a different price
still gave the unmodified answer. The only failing test in each of
six injections was the one for that mode and example. In an exploratory
follow-up we omitted just the stock test in memory and left the faulty
CLI in place. The remaining 7 and 14 tests passed. The result demonstrates
a specific gap a lost example would leave. A case-specific substitution
does not measure detection of arbitrary algorithm errors.

## Work and limits

| Parallel work | Wave seconds | First CLI call stagger | Calls | Seconds with at least one CLI active |
| --- | ---: | ---: | ---: | ---: |
| Pricing and handoff | 148.25 | 0.54 | 52 | 14.45 |
| Stock and earlier behavior | 111.08 | 3.83 | 46 | 11.79 |

Elapsed intervals include dispatch and joins. The first logged workflow
calls give only a proxy for launch order. From the first dispatch to the
second join took 295.61 seconds. Discovery took 155.78 seconds from the
study clock start. Initial setup took 2.65 seconds. First review took
40.36 seconds, overlapping the sender wave by 4.70 seconds. Receiving
setup took 0.59 seconds. The final review window took 57.64 seconds.
Do not add overlapping intervals. No correction was requested. Both
first releases used one product commit followed by a brief update.
One sender ran verification on both revisions. The other verified the
second revision. Neither skipped the final check.

CLI intervals exclude editor actions, direct Git and shell work. Time
outside those calls cannot be classified as idle or wasted. Active
developer time, the full cost of review and model cost are unknown.
These four workers used the explicit local start workflow and Python
kernel. There was no native host integration or comparison arm.

## Replay

Run from the repository root with Python 3.11 or later.

```sh
python3 -IB docs/paper/research/yardage/replay.py
```

The replay restores the approved application snapshots in temporary
folders, reads the approved orders from the briefs, runs the independent
and committed tests, then checks the substitutions and omission.
The scoring design and independent checker preceded dispatch. The
execution wrapper and probe code were written during the first wave.
The omission check followed inspection of the results. The archive
excludes local tickets, session logs and Git objects. It cannot replay
the workers' choices, permissions, elapsed time or historical review.
