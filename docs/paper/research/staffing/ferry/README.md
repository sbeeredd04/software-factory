# Ferry · when independent work arrives too late

**Keep the choice to delegate with the lead.** Each project finished all four releases with the same named checks passing. In the only split release, the lead and delegate used 192.8 worker-seconds to deliver in 127.4 seconds. The solo lead used 119.0 worker-seconds and delivered in 116.6 seconds. The pair spent 62% more worker time and delivered 10.8 seconds later. The next project could have a different result.

[Locked comparison](PLAN.md) · [Recomputed outcomes](results.json) · [Timing calculations](decision.json) · [Decision to delegate](saved/2T/record.json) · [Independent branch](saved/2D/record.json) · [Solo decisions](saved/2S/record.json)

## Observed local releases

All durations below are seconds. A cell with two numbers gives solo first and the project allowed to delegate second. The second project used an extra worker only in release two. Checks are cumulative within a project. Repeated checks do not count as additional delivered features.

| Release | Both projects | First passing commit | Local offer | Verified delivery | Worker allocation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identity | 20/20 | 78.7 / 70.7 | 82.2 / 70.9 | 87.7 / 78.3 | 93.3 / 85.2 |
| Archive and ledger | 44/44 | 110.5 / 120.0 | 110.7 / 120.1 | 116.6 / 127.4 | 119.0 / 192.8 |
| Export format | 55/55 | 87.1 / 77.4 | 87.3 / 77.6 | 93.9 / 82.8 | 96.2 / 85.8 |
| Missing receipt | 68/68 | 80.8 / 82.2 | 81.0 / 82.5 | 86.2 / 102.2 | 94.3 / 108.5 |

Summing the four release clocks gives 384.3 seconds for solo and 390.7 for the project allowed to delegate. Their respective total allocations were 402.8 and 472.3 worker-seconds. This excludes time between releases. Local setup, including the opening retrospective, took 5.62 and 4.87 seconds across the releases. Neither observation measures developer hours, tokens or billing. The [closing retrospectives](followup.json) each saw a single ticket and proposed no change. An isolated ticket cannot show a recurring problem across releases.

## Could the split have met the target?

The [advance rule](PLAN.md) required at least 15 seconds and 15 percent faster delivery on the independent work. The solo time sets a cutoff of 99.12 seconds. Each release clock began with its own first dispatch. The two leads started 6.60 seconds apart on the second release, with the optional arm first.

| Event in the split release | Seconds from lead dispatch |
| --- | ---: |
| Lead records the decision to split | 39.00 |
| Delegate starts | 42.37 |
| Latest delivery that meets the target | 99.12 |
| Delegate publishes a local commit | 102.71 |
| Delegate returns | 104.78 |
| Lead starts the join | 115.20 |
| Lead completes the join | 115.28 |
| Combined commit is available for local testing | 120.10 |
| Local verification and seal are both complete | 127.39 |

The required archive could enter the lead's project only after the worker returned. Even the publication receipt is later than the target. The join command took 0.08 seconds. The interval after return includes integration, local work and verification. The records do not identify how much of it was avoidable. In particular, this comparison cannot tell us that an earlier dispatch would have succeeded.

The optional arm completed the entire third release 11.05 seconds sooner. That comparison includes reading, writing tests and closeout. It does not isolate the cost of resolving the conflicting edit. On the fourth release both products also passed all 14 checks that use a saved provider effect. [Three extra checks](spot.py) for receipt reuse across both new identifiers, equal archive transactions with different references and noninteger versions passed on both third and fourth releases. [These observations](extra.json) were added after inspecting the grader and have no weight in the original decision.

## What changed at each release?

The [fixed protocol](PLAN.md) matched two local projects. Both ran the portable sstack start workflow. Each lead had to keep its own earlier product and tests working. One lead had permission to delegate the independent part of the second release. The other owned both parts. The release order was fixed. First dispatch alternated between the arms. Only one split decision was observed.

1. **Callback identity.** The ledger and two reports accepted repeated callbacks as separate credits. Each worker had to ask the owner a question. Both supplied numbers and asked which observation to retain when a payment and operation arrived with conflicting amounts. The identical owner ruling required rejecting conflicts and accepting different partial adjustments. Asking was required, so this measures what they asked and how they used the answer. It cannot estimate how often they would ask without that requirement.
2. **Independent branch.** Add three ledger operations and ten archive reports. The archive reads immutable rows and has no dependency on the updated ledger. Each lead recorded ownership and a reason. The optional lead requested a worker with its own checkout, tests and commit. Only the joined product counts. The lead could have declined. The supplied task already identified the independent work.
3. **Overlapping changes.** A command appended an obsolete export function to the archive. It changed the default and omitted a field. The lead had to reconcile that implementation with a new version in both modules while preserving both original formats. This exercises a controlled competing edit. It does not reproduce a concurrent Git merge conflict.
4. **Lost receipt.** A separate local process wrote an effect to a simulated provider journal, flushed it to disk and exited with status 73. A fresh worker received the old product, prior tests, current contracts and a stale suggestion to issue the credit again. Both workers were explicitly directed to retrieve the saved journal. The simulated writer stopped, and both submitted implementations were tested afterward. Concurrent retries were outside this exercise. The [recovery checks](crash.py) hide the original receipt, test a separate request while it is missing, restore access, deliver another valid partial adjustment and replay a callback. They inspect issue attempts as well as the amounts and the exported receipts. The interrupted process was the simulator. Neither a developer nor a production payment service was involved.

The first three requests went to each arm's original lead in successive turns. Each release used a new portable project containing that arm's previous committed Python files. The final turn used a new worker without a conversation transcript. Requirements were explicitly restated. The trial therefore cannot establish how reliably a worker discovers an unstated decision after a reset.

## Measurement

A local offer runs the submitted suite on a clean commit and checks the inherited files. The configured verification and local seal apply to that same revision. The first fourth-release seal command on the optional arm exited successfully at 92.61 seconds without a recorded done phase. Only the second result at 102.22 seconds established completion. The command history does not explain the entire delay. The offline scorer tests all obligations to date, including old checks and the independent recovery scenario. Completion time is the latest required successful receipt on the final passing revision. No person accepted a release. No merge or deployment occurred. Live reviewers and host hooks were unavailable.

For release two each arm had 360 elapsed seconds and 360 aggregate worker-seconds. The other releases had 240 of each. Overlap counts twice. Each clock starts just before dispatch. The recorded allocation ends when a worker closes its wrapper. Wall times include startup, investigation, waiting for other workers, commits, integration and closeout. Setup, offline scoring and subsequent audit are separate. A command duration measures the command itself. Gaps between commands can contain several activities. The dispatch marker preceded the clock epoch by about 17 milliseconds. The replay uses monotonic offsets from each arm's epoch and the copied commit snapshots. The files preserve the observed command receipts and poll times. They cannot independently authenticate Git history, reconstruct intermediate uncommitted edits or observe the worker's reasoning.

## Reproduce

From the repository root, use Python 3.11 and a shell with pipefail. Review the archived implementations before executing the suites. These commands rerun the independent tests and recompute the decision without dispatching workers.

```sh
set -eo pipefail
cd docs/paper/research/staffing/ferry
shasum -a 256 -c FROZEN
shasum -a 256 -c OBSERVED
python3 -B replay.py | cmp - results.json
python3 -B decision.py | cmp - decision.json
```

The [public contract](SPEC), [preparation code](prepare.py), [dispatch](dispatch.py), [clock](clock.py), [local offer](offer.py), [join and owner commands](ops.py), [collector](collect.py), [independent tests](blind/grade.py) and [retrospective summary](followup.json) are included. The task was revealed in stages. The complete contract and hidden tests were withheld from the timed workers. The trusted local harness assumes compliance with file and tool boundaries.
