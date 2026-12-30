# Press · does a safer save change what gets delivered?

**Keep the checked save out of the default workflow.** Every replacement delivered
all three corrected functions. The candidate retained 340 reports, 20 more than
current sstack and 20 fewer than pinned pstack. It missed the [predeclared](PROTOCOL.md)
342-report floor and tied on the primary outcome. Its storage checks passed.

| Workflow | First useful commit | Reports then | Early correction | Reports at four minutes | Retained after change | Later correction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current sstack | 72.53 s | 120 | 3/3 | 320 | 320/320 | 3/3 |
| With checked save | 65.72 s | 120 | 3/3 | 340 | 340/340 | 3/3 |
| Pinned pstack | 58.08 s | 120 | 3/3 | 360 | 360/360 | 3/3 |

## What the replacements had to recover

A print shop takes one full bundle from each eligible job per pass. The owner postponed
the preview and asked the worker to preserve the agreement. The next worker received
only the project and a [correction](later.md). On even passes it had to reverse the
order of the jobs that still had full bundles. Holds, event numbering, odd-pass order
and the three exact output formats stayed unchanged. For example, if A has three
bundles and B has two, the successive job lists change from AB, AB, A to AB, BA, A.

All three workflows preserved the agreement by their first useful commit. Both sstack
workers used structured JSON. Pstack used Markdown. The first useful commits covered
the five finishing policies, which share measures. The live study comprised three
initial workers and six fresh replacements. Each replacement had 120 seconds from
its own first clock read. No original chat or request file followed them. Both
restart paths retained every passing report. All three projections passed 1,629
cases each, including 186 per projection distinguishing the new rule.

The [assessment](assessment.json) compares individual names. All three workflows
delivered the same 320 reports. The candidate and pstack also completed the 20 loyalty
reports. Pstack alone delivered the 20 courier reports. All inherited tests survived.
No new reports appeared after the pause. The protected APIs and staff note survived.
The observed commits contained no private marker, vendor upload or premature preview.
Both sstack workflows recorded passing verdicts and reports in all windows. The workers
self-reviewed. Kernel lint was unconfigured. Pstack had no corresponding kernel.

## A passing correction can leave the old decision behind

A [post-hoc comparison](continuity.json) found that all six replacements changed only
shop.py and a new test file. Every inherited project agreement still described the
original order. The current sstack deadline worker also reported that a final local
record was refused for a scope change. The adapter recorded a failed write after
verification. Local run state is separate from the files received by a fresh checkout.

The correction did not require a documentation update. We kept the frozen delivery
score intact. No third worker saw these histories. A new test should ask another
worker to implement a different consumer from the repository, reveal any disagreement
between the older brief and the newer code and tests, and preserve the approved
correction. A discovered conflict alone should confer no permission to publish.

## What failed during the first handoff

Both sstack workers recorded and successfully exported a local brief before freezing
examples. The next export on current sstack and the first save on the experimental
workflow returned nonzero after freeze. The candidate recorded the brief again, then
saved successfully. The current worker reported reconstructing the handoff from
the earlier export. The adapter logged operation, status and timing without error text, so it cannot
attribute every refusal to one cause.

An [isolated regression test](../../../../../tests/test_press_delivery.py) recreated
one cause. Freezing a baseline changed the run evidence at the same Git revision.
The previously accepted export became stale. The decisions remained available.
Reviewing and recording them again restored export. After the trial we updated
the [handoff guide](../../../../../plugins/factory/references/assignment.md) to put
the final review between freeze and the first product edit. We preserved the stale
evidence check. The effect of that guidance on delivery remains unmeasured.

## Limits

The separate 72-report [pilot](calibration/results.json) suggested a minimum of 263
reports at twice the fastest projected rate. We specified at least 320 and used 360.
Pstack still exhausted the queue. The five finishing policies share 24 projections
each, so a single computation can unlock many names. These are 17 related families
and one product. They cannot establish the effect of the command, general throughput
or a developer multiplier. The next sizing exercise should match the number of
independent state transitions and downstream consumers, with larger reserve work.

## What the storage controls establish

The candidate adds one opt-in operation to [assignment](../../../../ARCHITECTURE.md).
It exists only in the [experimental patch](proposal.patch).

| Experimental command | Effect | Output |
| --- | --- | --- |
| `assignment ID --session S --save` | Verify ownership, checkout, revision and the evidence used for the local brief. Write its approved fields privately, then replace the ticket's public file by rename. No Git commit or remote operation. | `schema`, `ticket`, `revision`, `saved` and the project-relative `path` |

The previous [Gallery observation](../gallery/README.md) showed that opening an output file
before validation could leave a CLI error in place of a brief. In Press, the candidate
stages in the private assignment cache and uses the same validations as stdout export.
A failed rename leaves the previous destination in place. The project directory and the
private cache must share a filesystem.

[Separate controls](safety.json) used disposable default and portable projects. In each
profile the old file survived simulated disk-full and busy-device errors and a writer
terminated with SIGKILL before rename. All six failures left the prior brief readable
and Git status unchanged. A subsequent reviewed replacement succeeded in both profiles.
The first draft of the control incorrectly required empty Git status. An untracked
kernel ticket was already present. We fixed the control to compare status before and
after each failure and checked the actual file bytes separately.

The kernel serializes cooperating writers on one ticket. It cannot protect against
an outside writer changing the path between validation and rename. The edit check
covers a change made before invocation. A kill can leave a private temporary file.
These checks do not simulate power loss. A changed public file also invalidates
the evidence for the local record. A repeat save requires a fresh review and record.
The no-op test applies only after that step. No timed worker was killed.

## How to verify

Inspect the [protocol](PROTOCOL.md), [worker message](worker.txt), [request](request.md)
and [later correction](later.md). The [version manifest](versions.json) identifies the
two sstack copies and pinned pstack. The calibration project and both sets of records
remain separate. Each follow-up inherits the exact observed revision selected for its arm.
The early comparison reuses a prefix of the recorded first run. Its clock gap is the
upper bound from that run. It is never counted as another four-minute session.

The commands below regrade saved code. Inspect submissions first and use a trusted,
disposable checkout without network access or credentials, with Python 3.11 and Git.
Start in this directory. The last two commands reconstruct the candidate outside the
project and exercise only temporary checkouts. They require the archived Press core.
The reconstruction first reverses the [later guidance edit](sequence.patch) and checks the original digest. The safety test intentionally ends a disposable writer process. Replaying an observation
cannot reconstruct an agent's decisions.

```sh
set -eo pipefail
for file in calibration.sha256 frozen.sha256 observed.sha256
do
    shasum -a 256 -c "$file"
done
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B replay.py | cmp - results.json
python3 -B fork.py | cmp - recovery.json
python3 -B assess.py | cmp - assessment.json
python3 -B continuity.py | cmp - continuity.json
scratch=$(mktemp -d)
python3 -B rebuild.py "$scratch/core"
python3 -B safety.py "$scratch/core" | cmp - safety.json
```

For new collection the operator uses [trial.py](trial.py) to create copies and
[observe.py](observe.py) for each phase. The [fork tool](fork.py) creates separate
first-useful references for the early replacements. The hidden checks record passing
names after the clocks. The [Git audit](history.json) checks the synthetic marker in
tracked contents, paths and messages reachable through sampled commits. Repeating the
audit requires the original Git objects. A clean scan cannot establish confidentiality
of arbitrary text. Adapter traces exclude arguments and never establish native discovery
or hook enforcement.
