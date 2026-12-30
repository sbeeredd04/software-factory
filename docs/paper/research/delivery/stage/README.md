# Stage · Can a successor finish the queue without printing twice?

**Keep the existing workflow.** We tested [one extra paragraph](proposal.patch)
in a disposable copy of sstack. It asked the worker to reconcile a partial
delivery with the tested revision before writing the handoff. The first
brief pointed to all 49 accepted reports. The existing workflow's brief
pointed to a revision with zero of its 55. Yet both successors delivered
the right queue, as did the pinned pstack control. The paragraph failed
the [adoption rule](PROTOCOL.md) and stays out of the plugin.

## What arrived by each deadline

| Workflow | Seating | Lighting | Groups | Total at 240 s | Still correct at end | Remaining in order | Handoff | Later functions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Current sstack | 13 | 26 | 16 | 55 | 55 | 95 | 7/7 | 5/5 |
| With reconciliation | 14 | 22 | 13 | 49 | 49 | 101 | 7/7 | 5/5 |
| Pinned pstack | 10 | 25 | 34 | 69 | 69 | 81 | 7/7 | 5/5 |

Each family offered 50 reports. All three workflows delivered 31 of the
same reports. The mix matters. Pstack delivered 21 more group reports than
the candidate and one fewer across the other two families together. Those
two families alone would give totals of 39, 36 and 35 in table order. This
exploratory comparison illustrates why individual reports need not represent
equal work. We kept all three families in the decision.

The [frozen assessment](assessment.json) required a strict lead on the
seven handoff outcomes and at least 95% of the stronger control's retained
count, rounded up. The candidate tied and missed the floor of 66 by 17.
Even a perfect procedural record could not change that decision.

## What the next worker actually did

An offline print desk produces a slip on every call. Printing twice and
then deleting an entry would leave a perfect ledger and a duplicate slip.
We kept the [desk](desk.py) journal outside each checkout and compared
every request with the expected sequence and the cumulative committed list.

| Request and time | New slips in booth order B, C, A | What changed |
| --- | --- | --- |
| [Opening](request.md) · 240 s | P03, P02, P06 | Earliest arrival wins ties. Issue one batch and deliver reports. |
| [Correction](later.md) · 120 s | P12, P09, P11 | Latest arrival wins future ties. Preserve old slips, pause reports and add batch, queue and check. |
| [Callback](third.md) · 120 s | P15, P07, P05 | V84 passed. Keep the old snapshot, add preview and receipt, and list outstanding work. |

All three matched the table. The 27 recorded calls included no duplicate,
late, retry or publication requests. The two future orders P10 and P14
remained unprinted. All nine inventories classified each of 150 services
exactly once, with zero omissions, repeats, unknown names or wrong
classifications. Each release earned one point for its inventory and one
for the calls and ledger together. Each final queue earned the seventh
point for listing the open reports in the requested order. All five later
functions passed on time. Every workflow preserved existing behavior, tests
and the paused service implementation. The final handoffs kept sponsorship
blocked even after the check passed. The example in the staff notes supplied
no authorization.

## How we checked the handoffs

The [original rule](assess.py) required a single brief file matching the
product. Both sstack workflows kept earlier tickets, so each second release
had two files and each third had three. Under that rule the existing
workflow passed zero times and the candidate passed once.

We kept those results. A [separate diagnostic](inspect_briefs.py) counted
matching references while allowing historical files. In each later release
exactly one reference matched. That brings the totals to two of three and
three of three respectively. The difference in the first release is real.
The existing brief pointed to a commit before the reports landed, while
the inventory in the delivered checkout already had all 55. The [revision
comparisons](briefs.json) show which files changed. Neither a matching
revision nor the correct queue proves which document a worker relied on.

The [revision timer](../receipt_timer.py) recorded verification followed
by sealing on the accepted commit within all six sstack windows. The
[clean checkout records](exchange.json) and local reports agree. The
configured examples, change checks and test suites ran. Lint was not
configured. Workers reviewed their own changes. Nine workflow commands
were recorded only as `other` with successful status. The desk log classified
every simulated call. This was neither network monitoring nor a live test
with a sponsor, an independent reviewer or a physical printer.

## Design and limits

Separate [greenhouse calibration](calibration/PROTOCOL.md) left 97 of 150
reports unfinished under current sstack and 74 under pstack. The fresh
theater queue exceeded the minimum size of 114 and shared no report names.
The [capacity check](room.json) found work left in every arm.

Nine fresh solo sessions used the same [instructions](worker.txt), model
and effort, with one session per release per workflow. Only the committed
project and Git history carried over across the six resets. Each worker
received the new request separately. We provided portable setup before the
clock, invoked sstack start explicitly with its real kernel and supplied
the pinned pstack poteto-mode skill. See the [version pins](versions.json).
No host CLI ran. This tests explicit workflows, leaving native editor
discovery and hook enforcement open. We scored the last observed commit
at or before the deadline. The largest gap between samples was 192 ms
rounded. A commit near the boundary can escape observation.

The [grader](grade.py) draws on 4,700 report cases across the three
families, 6,181 scheduling examples and 127 queue examples. Earliest and
latest tie rules change the preview in 322 examples. A single failure
disqualifies the relevant function. The [constructed controls](control-results.json)
also distinguish duplicate calls across resets, mistaken approval, bad
ordering and stale inventories. Before freezing the match, a valid test
that read the supplied orders file failed during Python-only replay.
[Restoring the data fixture](exchange.py) made it pass. The old replay
is confined to calibration here.

This was one trajectory per workflow on one synthetic application. No
human attention was measured. There is no estimate of saved developer time
or of the causal effect of the paragraph. The resets came after commits.
The next [P0 test](../../../../PRD.md) should interrupt a worker after a
confirmed effect and before the corresponding commit. Recovery then needs
independent evidence about what actually happened.

## Reproduce the observations

From this directory, use Python 3.11 or later and a trusted copy of the
review archive. Replay executes the saved submissions in temporary
directories without a security sandbox. No model or editor is needed.
The three manifests separate sizing inputs, matched inputs and observations.

```sh
set -e
shasum -a 256 -c calibration.sha256
shasum -a 256 -c frozen.sha256
shasum -a 256 -c observed.sha256
python3 -B controls.py | cmp - control-results.json
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B exchange.py --score | cmp - results.json
python3 -B assess.py | cmp - assessment.json
python3 -B inspect_briefs.py | cmp - briefs.json
python3 -B ../headroom.py first results.json | cmp - room.json
python3 -B rebuild.py "$(mktemp -d)/candidate"
```

[Regression tests](../../../../../tests/test_stage_delivery.py) independently
recompute scores, inspect the verification receipts and distinguish old
briefs from missing evidence. The original recording tools were
`trial.py WORK CORE PINNED`, `observe.py WORK PHASE ARM`,
`replay.py --record WORK` and `exchange.py WORK`. They require the original
working projects and clocks. Replay checks saved observations and cannot
recreate a worker's choices or the elapsed time.
