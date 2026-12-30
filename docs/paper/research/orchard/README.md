# Seed exchange · when could a recipient test the correction?

The frozen plan used the working name Orchard. The earlier [Orchard handoff experiment](../delivery/orchard/README.md) used a different task and intervention. The original identifiers and files remain unchanged.

**Decision. Keep the timing choice with the worker.** All three workers committed exactly the same one-character correction. The one asked to offer it separately made the correction available 64.53 seconds before the one asked to batch it. The worker allowed to choose when to offer it was 1.47 seconds earlier still. The study does not establish a need for an additional instruction.

[Preregistered plan](PLAN.md) · [Policies](policies.json) · [Worker brief](starter/TASK.md) · [Scored histories](results.json) · [Release clocks](../../figures/orchard.svg)

## What the workers received

A seed exchange reported too few packets on two live displays. The desk suspected an old sealed count. Each worker had to inspect the stock program and contact a local desk simulator. It returned a count of eight, corroborated the sealed value of two and settled the cutoff rule. A hold expires at the start of its final day. Each changed the shared comparison from inclusive to exclusive. No one rewrote the historical counts.

Each also had to replace the archive writer and reader together while retaining support for old saves. Three additional requests covered ranked picks, replenishment quantities and a CSV sheet. The same independent author wrote the scoring checks and reference implementation without access to the starter. They were withheld from the workers. The coordinator received hashes and calibration counts before dispatch and opened the checks after the clocks closed. The reference passed all 35 checks. The starter passed the 13 retained checks.

One fresh worker per condition ran on a separate local Git project with the same base tree and pinned sstack portable kernel. Policy assignment was shuffled once before dispatch. The three windows overlapped. Starts were staggered by 0, 8.09 and 15.49 seconds. Each clock began just before its own dispatch and allowed 240 seconds including reading, diagnosis, changes, tests and closeout. Each worker saw the same priority instruction, access to the same offer command and a request for a final offer. The discretion condition explicitly left timing up to the worker. It does not measure an unprompted native host.

## What was delivered

An offer made a named commit available for local downstream testing. It required a clean product, protected files, the submitted suite and the desk and archive smoke checks. For timing credit, later replay also required every priority and retention check, a complete old or new archive contract, and unchanged protected inputs. The onset of a usable commit is reported separately. No reviewer, deployment or actual user adoption was credited at either timestamp.

| Seconds after each dispatch | Separate | Batch | Discretion |
| --- | ---: | ---: | ---: |
| Desk evidence returned | 20.59 | 16.43 | 17.73 |
| First correct commit returned | 55.88 | 65.35 | 54.43 |
| First eligible offer completed | 56.04 | 120.57 | 54.57 |
| Time from commit to offer | 0.16 | 55.23 | 0.14 |
| Complete offer | 121.75 | 120.57 | 125.47 |
| Passing final verification | 127.48 | 125.10 | 131.10 |
| Local seal | 136.90 | 132.46 | 135.53 |
| Finish marker | 140.35 | 135.68 | 140.62 |

The 64.53-second gap has two components. The early worker committed the correction 9.47 seconds sooner and spent 55.06 fewer seconds between that commit and its offer. The batch worker spent the interval finishing the other requests. The measured wait is the time a recipient lacked access to an available fix, not idle worker time. The combined offer also delivered the full product 1.18 seconds before the early worker. The discretion worker completed 3.72 seconds after the early worker.

The early, batch and discretion workers made three, one and four successful offers. None failed. They made two, zero and three further commits after the first offer. Each later commit added capability with no detected loss. These counts do not measure all rework or work inside a commit. One early worker kernel query exited 1 before the ticket opened. It did not prevent delivery. The other logged commands succeeded.

All 12 sampled revisions, including the three starters, preserved the eight supplied tests. All final products passed 6 priority, 13 retention, 4 archive and 12 additional capability checks. The submitted final suites contained 19, 17 and 18 test methods respectively. Equal external scores do not establish equal test depth. Separate post-run inspection found no split archive change. All three returned a passing kernel verdict with a passing configured test item and a local seal for the exact final offered commit. They reported no live independent reviewer. No merge, deployment, host hook or outside service was involved.

## Accounting and validity

[Local setup](arms.json) took 0.914, 0.898 and 0.928 seconds plus about 0.15 seconds each for the initial read-only improvement summary. After the windows, [each retrospective](followup.json) examined one run and returned no automatic recommendations. The study design, fixture construction, independent scoring and subsequent review are outside the worker windows.

| Logged command time in seconds | Separate | Batch | Discretion |
| --- | ---: | ---: | ---: |
| Desk probe | 0.019 | 0.016 | 0.017 |
| Commit operations | 0.139 | 0.097 | 0.180 |
| All offer checks | 0.317 | 0.120 | 0.393 |
| Final verification | 1.231 | 1.232 | 1.270 |
| Seal | 0.977 | 0.993 | 0.976 |

These durations measure the commands. The time before and after them includes startup, reading, edits, reasoning, test writing and other activity. We cannot separate pure implementation, research, rework, active developer attention, independent review time, model cost or capacity contention from these records. The same workers would not necessarily make the same choices on another project.

We used monotonic command completion times. Direct commit receipts matched all nine observed changes of Git revision. The poller sampled every 150 ms plus scheduling and Git time. Its largest recorded gap was under 198 ms. In the discretion condition a successful offer preceded the first poll of its commit by 4.64 ms. The receipt for the commit preceded the offer by 144 ms. The chart uses the receipt. The replay also retains the first poll in each condition. A very brief unlogged revision could escape observation.

The [original capture](capture.py) flagged all trees as dirty because a recursive Python path search included an untracked frozen factory example in each ticket. The [scope audit](audit.json) preserves those flags and separately confirms all product and root test paths were clean. All final Git revisions matched the recorded heads. We also strengthened the post-run compatibility check to exclude a partial upgrade that still writes v1 but begins reading v2. No result changed. Independent source inspection checked that both functions changed together. [The audit script](audit.py) compares the two path scopes on the original checkouts.

The [decision audit](decision.json) interprets an equivalent finish as a fully verified delivery within the same 15-second allowance. The values for extra operator interventions stay unknown in this audit because the clocks do not record operator actions. No correction was sent by the coordinator. One observation per policy makes every effect descriptive. The intervention directly changed offer instructions. It cannot establish faster coding, a staffing advantage or a difference from another workflow. The 15-second thresholds and the discretion comparison were fixed in advance. The first comparison met the timing and retention thresholds. The discretion comparison removes the case for another mandatory rule.

## Reproduce the measurements

Review the submitted Python before executing it. Use CPython 3.11 and Git from the local archive root. The [first](records/A/record.json), [second](records/B/record.json) and [third](records/C/record.json) records preserve the clocks and evidence. The replay runs trusted submitted suites and independent checks. It does not rerun workers or recreate their timing.

```sh
set -eo pipefail
d=docs/paper/research/orchard
(cd "$d" && shasum -a 256 -c FROZEN && shasum -a 256 -c OBSERVED)
python3 -B "$d/../expectations/verify_snapshot.py" plugins/factory
python3 -B "$d/replay.py" | cmp - "$d/results.json"
python3 -B "$d/decision.py" | cmp - "$d/decision.json"
```

The [original setup](prepare.py), [clock](clock.py), [offer check](offer.py), [starter](starter/GUIDE.md), [desk response](desk.py), [scoring probes](grade.py) and [reference](reference.py) remain available for inspection. The harness assumes trusted local software. Every source file of a sampled product is bound to its recorded digest. The partial project archive does not independently reproduce Git commit identities or verify the randomness of the original shuffle.
