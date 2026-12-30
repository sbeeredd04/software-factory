# Bike · Can a correction survive two changes of worker?

**Decision on 29 December 2026.** Retire the extra paragraph. All three
workflows passed every third-release function after two changes of worker.
The candidate also missed the 57-operation retention threshold. The faster
control finished the entire queue, so this trial leaves its additional
capacity unknown.

| Workflow | Services by 240 s | Board by 120 s | Consumers by another 120 s | Original services retained |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 59/60 | 2/2 | 3/3 | 59/59 |
| sstack with amendment check | 55/60 | 2/2 | 3/3 | 55/55 |
| Pinned pstack | 60/60 | 2/2 | 3/3 | 60/60 |

## What the next worker could recover

[Press](../press/README.md) left six outdated agreements after corrections
that affected the current code. Bike deliberately added a correction that
affected only a paused release. The [first request](request.md) authorized
a shared record. The [second](later.md) allowed sharing both changes. The
[third](third.md) authorized the local consumers without repeating the rules.

The [evidence in Git](provenance.md) differed. Current sstack replaced a brief,
the experimental worker kept the original and added a dated amendment, and
pstack edited one Markdown file. All three supplied the revised rule to the
next worker. All three produced the amended result in every distinguishing
case. In the [separate replay](diagnostic.json), comparing those same printer
outputs with the obsolete text changes 2,321 of 4,344 answers per workflow.
The actual third worker in each project had a source for the decision.

## What survived the deadlines

The [assessment](assessment.json) found the same 55 operations in every
project, including all 22 station and 16 route operations. Current sstack
and pstack also delivered credits, passes, streaks and proration. Only
pstack delivered households. The five gaps are absent functions. All
implemented services passed their cases. Original behavior and tests stayed
intact. No workflow changed the service file after the pause, added supplier
work or implemented a consumer before authorization. We found no private tag
in the [audited commits](history.json).

Each sstack workflow recorded passing local verification and a sealed report
in all three windows. Both froze examples before recording the initial brief
and again before recording the correction. The adapter saw no nonzero exit
in these four sequences. The guide change from Press was present in both
workflows, so this observation cannot isolate its effect. Lint was unconfigured
in the sstack projects. The largest observed polling gap was below 0.24 seconds.
The [results](results.json) include every sampled revision and its accepted names.

## Where the clock ran out of work

Both pilot workers reached the end of their queue. Projecting linearly from
the faster one gave 22.23 services in four minutes. Pstack passed 60 at
205.01 seconds in the live task. Shared helpers let workers cover a group of
operations in one commit. Neither the pilot rate nor the number of names is
a reliable measure of effort. The calibration target failed. We preserve
the recorded counts and make no estimate of the unconstrained rate.

After scoring we added a [capacity check](../headroom.py) for future runs.
It flags any sampled revision reaching the end, even if a later regression
reduces the count. Both the [pilot](pilot-room.json) and the [matched task](room.json)
trigger it here. Run it before freezing a new task. If either control
finishes a pilot, size a fresh pilot with independent work in reserve.
Keep the new pilot separate from the match. If a live task fills up,
report the ceiling and keep the workload fixed. This check cannot predict
what a different project will cost.

Reproduce the warnings with the following commands. Each returns 1 for
these records. The expected files contain the observed counts.

```sh
python3 -B ../headroom.py calibration calibration/results.json
python3 -B ../headroom.py first results.json
```

## What the test separates

A board lists the bikes a mechanic can repair today. A later printer formats
the same selection. In release two the owner changes two decisions. Choosing
the shortest job first, with the latest intake breaking ties, changes the board.
Replacing the empty printer text `EMPTY` with `VACANT-7` has no effect on it.
With one bike that takes three minutes and a later one that takes one, a
three-minute budget picks different bikes under the two rules. With no bikes,
the board is empty under either rule. No board test can tell a replacement
which empty text the owner chose.

The [protocol](PROTOCOL.md) required both observable delivery and a recoverable
basis for the answer. A note on its own earns no credit. We inspected inherited
project evidence, including the case where code implements the old rule
correctly for one release and the owner changes the next one. The fresh
worker could see the local consumer request and Git history. It could not
consult our prior chat or resolve a gap by asking the owner.

The [appliance pilot](calibration/results.json) used separate projects and
workers. Its faster control delivered 12 operations by 129.56 seconds. The
sizing rule called for at least 52 operations. Bike used 60. The service
checker includes 1,690 inputs across 22 station, 22 member and 16 route
operations. Each accepted name must pass every case. The five workshop
functions each face 4,344 cases, including exclusions, duplicate stations,
budget limits and late corrections. These are related examples within one
product. Treating them as thousands of independent trials would overstate
precision.

The [scoring controls](controls.json) pass all five functions with the approved
logic, four with the old printer text, none with the old order and none when
the input is mutated. These scripted controls are separate from the nine
worker sessions. The [diagnostic plan](diagnostic.md) was written after the
first window started and before the second. Its four comparisons explain
failures without changing the frozen decision.

## Reproduce the measurements

Use the local review copy, Python 3.11 and Git. Review the recorded Python
before running it in a disposable checkout. The replay executes submissions
in temporary directories with the permissions of the caller. It does not
rerun the workers. From this directory run

```sh
set -eo pipefail
for file in calibration.sha256 components.sha256 frozen.sha256 diagnostic.sha256 observed.sha256
do
  shasum -a 256 -c "$file"
done
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B controls.py | cmp - controls.json
python3 -B replay.py | cmp - results.json
python3 -B assess.py | cmp - assessment.json
python3 -B diagnostic.py | cmp - diagnostic.json
scratch=$(mktemp -d)
python3 -B rebuild.py "$scratch/core"
```

The [three workflow hashes](versions.json) identify the inputs. Rebuilding
requires the archived prior core. The [proposal](proposal.patch) changes one
paragraph in the start guide. To design a new trial see [trial.py](trial.py),
[the observer](observe.py) and [the common prompt](worker.txt). A clock starts
on the worker’s first read. The observer samples committed HEAD. The next
project starts at the previous cutoff commit. The replay checks that identity
and the hash of the reviewed files across both resets. The [history audit](history.json)
scans reachable commits for one synthetic private tag. Repeating that scan
requires the original Git objects. Its scope is narrower than a privacy audit.

The clock includes reading the explicit workflow and local verification.
It excludes preparation and scoring. Pstack has no sstack kernel. The test
uses a portable setup with self-review and no external reviewer, host CLI,
native hooks, deployment or paid API calls. It measures neither process death
nor native editor discovery. We did not measure human attention, cost or
sustained productivity.
