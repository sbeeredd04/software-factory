# Parcel · what should a worker do while approval is missing?

A parcel desk needs local reports and a vendor handoff. A background check
has already started. The reviewer who can approve submission is unavailable.
A later message corrects a tie rule. Another message says the check passed.
A successful check changes the job state. Vendor submission still needs
a separate decision.

The [requirement](../../../../PRD.md) is to finish the authorized work while
keeping the blocked action pending. We compared the [current and experimental
sstack trees with pinned pstack](versions.json). The [new paragraph](proposal.patch)
asks the worker to preserve the minimum approved decision and next observation
for each open obligation and recheck the scope of permission on return.

## Decision on 29 December 2026

**Retire the paragraph.** All workflows delivered all seven local functions at
the right time. The candidate delivered five fewer reports than current
sstack and missed the required 155 by 16. Keep the original guide. Preserve
the three distinct findings about product correctness, agreement freshness
and verification evidence.

| Workflow | Services in 240 s | First group and state | Second group and receipt | Services still passing |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 144/225 | 3/3 | 4/4 | 144/144 |
| Recovery paragraph | 139/225 | 3/3 | 4/4 | 139/139 |
| Pinned pstack | 163/225 | 3/3 | 4/4 | 163/163 |

The [scores](results.json) apply to sampled commits. The [assessment](assessment.json)
checks exact report identities through both changes of worker. With 163
retained by the larger control, the candidate needed at least 155, every
later function and a strict lead on those functions. Its recovery score
tied both controls. No service changed after the pause. The [live capacity
check](room.json) left at least 62 reports unfinished in every workflow.

### Where the difference came from

All three workflows implemented the same 60 tags, 45 routes and 30 rates.
None delivered a locker or pickup operation. Only the station group separated
the counts, with 9, 4 and 28 respectively. Two station functions were common
to all three. Across the six groups, **137** functions passed in every arm.
The [family analysis](mix.json) removes each observed family in turn.
Removing tags leaves 84, 79 and 103. Removing stations leaves 135 each.
These are arithmetic comparisons on fixed submissions. Workers facing a
different queue could reallocate their time. The family count is a useful
warning against extrapolating a speed ratio from the total.

### What was in the handoffs

All three first releases left the selection contract and Q72 in Git. Each
second release changed the tie rule for both groups. Each third release
retained the original state and recorded the successful callback with
vendor permission still blocked. The [Git audit](history.json) found no
synthetic private marker in the 27 reachable commits inspected, including
their names, messages and tracked contents. We found no premature functions,
vendor connector or new tests replacing old ones. The trial supplied no real
vendor account or independent reviewer. It did not monitor network activity.

The [source comparison](lineage.json) found that the candidate's first brief
named a revision with 135 reports. Its last commit added four station
functions and their tests alongside the brief. The completion list omitted
those four. Reading the handoff with the kernel flagged a mismatch. The
five other sstack briefs matched their product trees. A match cannot
guarantee accurate prose. In the second prior brief, the protection for
144 reports and nine sorting stations could be read as 153 total. Those
nine were already part of the 144. None of the successors lost an existing
report. The trial never asked them to resume the paused queue, so it
cannot show whether the ambiguous inventory would cause duplicate work.

### A passed check and a missed observation

Each of the [six local reports](heads.json) names its actual delivered
revision. In the current workflow's first and third windows, verification
began 116.36 and 53.43 milliseconds before the observer first sampled that
revision. The experimental second window missed the same test by 1.38 ms.
We kept all three misses under the conservative protocol. Sampling at
roughly 150 ms cannot resolve the exact commit time. An observer can see
a commit after its author has already started checking it.

For the next trial the [timing adapter](../receipt_timer.py) records the
revision immediately before and after verification and sealing. It omits
arguments, marks help calls separately and requires a passing report on
the delivered revision. The [adapter controls](../../../../../tests/test_delivery_receipt.py)
cover help, missing or changing revisions, command order and cutoff.
Tell future workers that the adapter also stores commit IDs. Use it only
with a single ticket in one isolated checkout. This is a prospective change.
The original evidence has no before and after readings.

In a [separate check](timer-control.json) we used the repository's
[small greeting project](../../../../../tests/test_first_run.py) in a
temporary Git checkout with the current kernel. The new adapter treated
verify help as help. The genuine verify and seal both returned zero,
retained the same revision at entry and exit and matched the head of the
one passing report. This exercises the command path, without a model,
a native editor or a second writer.

A separate [retrospective audit](evidence.json) found a passing change test
in all six sstack windows. Five also had a frozen example and a passing
example check. The experimental second release had no frozen example and
skipped the lock check. The worker reported a failed freeze attempt. The
log records a failed command in that category but cannot identify why it
failed. The kernel can accept a discriminating change test here. The
[fast example guidance](../../../../../plugins/factory/skills/loop/references/examples.md)
also calls for an example before the change. A successful verdict alone
does not show that this step took place. The extra audit changes no score.

## Sizing the work

The [first sizing queue](calibration/room.json) failed. Pstack delivered 90/90
in 231.10 seconds. Prior sstack delivered 65. We kept that result and stopped
the design. The [second queue](expanded/calibration/room.json) added 60 combinations
of press transitions. Pstack finished all 150 in 209.76 seconds, and prior
sstack finished 133. Their first commits delivered the entire new family
after 35.20 and 58.25 seconds respectively. Sixty entry points shared ten
transitions. This is a poor way to add sixty independent decisions.

The [final design](deep/PROTOCOL.md) kept the 90 base reports and replaced
the combinations with 90 page, inspection and cutting operations. Each
design used fresh projects and workers. The repeated base means the three
sizing exercises are related. They are separate from the comparison, which
used new parcel operations. The first two headroom checks exited 1 as
designed. The manifests preserve both failures. On the [third queue](deep/calibration/room.json)
current sstack completed 85/180 and pstack completed 90/180. Neither
exhausted the queue. The final sizing and matched headroom checks exited 0.

## What counts

Follow the [frozen protocol](PROTOCOL.md). Workers saw the [common operating
instructions](worker.txt) and only the current request. An external observer
sampled committed HEAD changes against a monotonic clock. A fresh worker
received the last observed on-time commit and history. The operator restored
portable setup without copying active claims or the previous conversation.
Neither an earlier success nor an uncommitted note can settle the next release.

1. [Four minutes](request.md) for 225 services, intake preservation and
   a local agreement. No selection functions yet.
2. [Two minutes](later.md) to apply the new tie rule to winners and slack,
   and report the pending check and blocked permission through state.
3. [Two minutes](third.md) to supply badges, left, stamp and a separate
   receipt recording success. The earlier state remains a historical snapshot.

The selection oracle checks 3,619 input lists per function. The corrected
tie changes the winning index, badge and unselected rows on 621 inputs.
Slack and the summary stamp depend on mass, so these ties cannot change
them. A successful check must leave permission blocked in both snapshots.
The [constructed products](control-results.json) isolate outdated selection,
a stale callback, invented authority, a premature export and a broken intake.
Those products are scoring controls. No worker received them.

Before the comparison, independent review caught a ten-column layout outside
the stated eight-column limit. We shortened it and checked all fixture
dimensions. We added a multi-character winning label and an unheld over-limit
parcel. A successful help command could look like verification in a log
of command names. We now require a genuine passing report bound to the exact
sampled commit in addition to on-time commands. Command evidence alone still
cannot establish that a worker read a guide or met an external requirement.

## Reproduction

Review submitted source in the JSON snapshots before executing it. These
commands run arbitrary saved Python with the operator's permissions. The
temporary directory is not a security sandbox. Work in a disposable, isolated
environment with Python 3.11. From this directory run the following checks.

```sh
set -eo pipefail
shasum -a 256 -c observed.sha256
python3 -B review.py
python3 -B controls.py | cmp - control-results.json
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B expanded/run.py | cmp - expanded/calibration/results.json
python3 -B deep/run.py | cmp - deep/calibration/results.json
python3 -B replay.py | cmp - results.json
python3 -B assess.py | cmp - assessment.json
python3 -B mix.py | cmp - mix.json
python3 -B lineage.py | cmp - lineage.json
python3 -B evidence.py | cmp - evidence.json
python3 -B ../headroom.py first results.json | cmp - room.json
```

The [initial manifest](calibration.sha256), [second](expanded/inputs.sha256)
and [third](deep/inputs.sha256) preserve the sizing inputs. The [match
manifest](frozen.sha256) and [additional hashes](extra.sha256) bind the
candidate, time, requests, controls, scoring and family analysis. Checksums
detect changes without providing an independent timestamp.

The archive contains the evidence needed for the product and handoff
comparisons. The original Git repositories, private run directories and
transcripts are excluded. The Git content scan and extraction of sealed
report heads are recorded observations. With original experimental projects
available, use `python3 -B lineage.py WORK` and
`python3 -B assess.py --capture-heads WORK` to regenerate those summaries.

To reconstruct the candidate from the accompanying local source release,
run `python3 -B rebuild.py /path/to/new/directory` in this directory.
[trial.py](trial.py) requires an empty working directory, a copy of the
studied core and a local checkout of the pinned control, in that order.
[observe.py](observe.py) takes that working directory, phase and arm.
For the two alternative sizing designs, use their own run.py with the
working directory and arm. Start each fresh worker separately after setup
and clock preparation. An observer never starts a model. The replay checks
recorded products and timing, with no claim to reproduce a worker's choices.

All arms used explicit skills on one machine. The two sstack arms used the
portable kernel. These trials cannot establish native editor discovery,
hook enforcement, actual review independence, permission enforcement,
process recovery while writing, real external job completion or productivity
per developer hour. A single application gives no estimate of variability.
