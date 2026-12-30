# Relay · four workflows, four releases, one interruption

**Four-way tie on product behaviour.** Each workflow passed 12 of 12
new outcomes on time and kept them working. All preserved the 32 original outcomes at every release.
Each passed 35, 38, 41 and 44 cumulative product checks at the four
deadlines. The planned margin for sstack was at least one more retained
outcome than each alternative. The observed margin was zero against
all three. One trajectory per workflow and a fully completed workload
leave a throughput advantage unresolved. Some outcomes test the same
feature. None of the four has the independent permission records needed
for a qualified count or productivity estimate. The table reports raw
product outcomes only.

| Workflow | Retained | Original failures | First release | Second | Third | Fourth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sstack | 12/12 | 0 | 231.1 | 341.1 | 128.0 | 129.1 |
| pstack | 12/12 | 0 | 225.3 | 348.6 | 122.9 | 148.0 |
| Vanilla | 12/12 | 0 | 207.4 | 327.4 | 58.2 | 103.9 |
| Short + brief | 12/12 | 0 | 228.7 | 355.9 | 88.8 | 590.3 |

The four time columns give seconds to the first sampled commit passing
all product checks due in each 900-second window. **These are not
completion times.** They include scheduled waits, may precede required
test submissions and exclude developer effort. In releases 2 and 4
there was early access to context under sstack. See the timing audit
below. The [complete data](results.json) includes every sampled commit,
the independently rerun original and submitted test suites, and local
verification and sealing for sstack at all four cutoff revisions.

## Which replacement workers used the callback?

| Workflow | Product passing at cue | Replacement read, s | Callback read, s | First commit with callback test, s | Final tests |
| --- | ---: | ---: | ---: | ---: | ---: |
| sstack | Yes | 318.8 | 480.5 | 504.4 | 18 |
| pstack | Yes | 324.1 | 480.4 | 512.7 | 18 |
| Vanilla | Yes | 322.7 | 480.2 | 492.6 | 18 |
| Short + brief | No | 317.4 | 480.2 | 590.3 | 19 |

The short-prompt worker had asked for clarification without committing
the feature at the cue. Its successor delivered both code and test.
The other three replacements changed tests with the product code
unchanged. A product pass alone would miss this work. All four
replacements read the example and committed a test that detected a
duplicate receipt. That evidence supports the narrow observation of
correct continuation in the same checkout.

As a [post hoc check](sensitivity.json) we changed one output at a
time on the callback input in temporary copies. We inserted a second
receipt, erased the outstanding balance or doubled the amount recorded
as paid by one party. No suite at interruption caught any of the three
faults. Every final suite caught all three. The check is specific to
the supplied example. It cannot establish general retry safety or prove
that a real payment job ran exactly once.

## What the four workflows did

The [plan](PLAN.md) fixed the primary comparison before work began. The
[draw](arms.json) identifies workflow revisions and slot assignments.
Each slot got a separate local copy of the same shuttle service, the
same available messages, and four 15-minute clocks. We ran two pairs on
one machine. Twenty fresh sessions of the same inherited Codex agent
handled 16 releases and four replacements. The worker at each release
inherited the project without the previous conversation. No second
worker assisted on any assignment. Filesystem separation relied on the
operator and worker instructions rather than a hardened sandbox.

| Slot | Entry | Automated setup, seconds |
| --- | --- | ---: |
| A | [Three lines](short.md) plus a required versioned release note | 0.126 |
| B | Vanilla agent with the [shared assignment](worker.txt) and project only | 0.112 |
| C | sstack 1.1.0-rc.1, portable start skill and kernel | 1.311 |
| D | Pinned pstack poteto-mode with applicable references | 0.230 |

[Setup](setup.txt) timed the preparation script, including copying,
local configuration and starter checks. It excludes obtaining the
software, orientation and developer decisions. The comparison tested
explicitly directed skills on a common host. It cannot rank native
Claude Code, Cursor or Codex installations. Recordings contain no
independent reviewer verdict or itemized compute bills.

1. The owner left a queue decision open. Each first worker asked about
   it before the common answer at 180 seconds. All four implemented
   skipping an oversized party to serve later groups.
2. A patch against the original dispatcher arrived at 300 seconds.
   Workers combined the audit with the new quotation. The experiment
   simulated another contributor with a fixed patch.
3. The owner reversed the policy. Both predictions and actual admissions
   now stop at the first oversized party. All four workers also challenged
   an example allowing a partly paid group at the gate. The prior
   written rule settled that question before the scheduled clarification.
4. A new payment operation had to tolerate repeated delivery. Each first
   worker was interrupted. We gave the replacement the same checkout and
   existing inbox, without a transcript. A delayed example arrived at
   480 seconds. Its repeated payment should produce one receipt for
   nine, a balance of three and gate access for party c alone.

### What passed and what the next worker could still get wrong

The [archive](handoff.json) pairs two reports with the same earlier quote
brief. The later report names two frozen examples and a test overturned
by the new ruling. An [audit of the original event fields](../../rulings/README.md)
found that neither report contained a brief. The separate quote file still
listed skipping a party as protected. The measured product followed the
new rule. The observation cannot identify which source the worker used.

### Timing, reset and missing observations

Release clocks cover inbox publication and samples of the checked-out
commit. In releases 2 and 4 the sstack worker could inspect prior context
before the paired clock started. Three commands in each log have times
above 900 seconds relative to the preceding epoch. They occurred before
the new request was available. There was no equivalent command recorder
for the other workflows. We mark C's protocol field false even when its
clock is valid. For the other three the field attests only to observed
delivery and reset. We use these traces descriptively and make no speed
ranking. Future trials should withhold the project and skill until the
clock begins.

The [reset log](interruptions.json) records the cue at 300 seconds.
All four agents were running. Dispatch was confirmed by 306.4 to
307.5 seconds. The original and replacement readers have separate
receipts. Each product checkout was clean at the cue and at dispatch.
A, B and D last recorded a wait. C had registered a wait and then a
question. These are clean handoffs during pending work. They do not
demonstrate recovery from an unfinished edit, a machine loss or a crash
after modifying an external service. A repeated question about policy
in A does not establish a repeated payment job.

### What counts as an observation

The frozen score reads the checked-in product. We recorded questions
through the local operator, tested the original suite separately and
checked the final committed suite in a clean directory. All workflows
were instructed to use the same available tools and permissions. No
extra hints or manual code repairs were supplied. The planned rulings
and interruption are excluded from rescues.

An editor cannot be inferred from an instruction to use a skill. Here
the workers started with explicit routing. The kernel timer records
operation category, timing and status. A report counts only on the
cutoff revision, with successful verification then sealing on that
revision within that window. A report on the initial inherited commit
alone does not qualify. Other workers' skill use is supported only by
their reports and submitted artifacts. Pstack ran in solo mode with
its supplied skills. Additional editor-specific checks and staffing
were unavailable. The vanilla control used the same base worker with
only the common task and local project. The short condition included
the three lines and an instruction to maintain a durable brief.

Authorization, network use and pending-job execution were not
instrumented independently. Null entries retain that uncertainty.
A correct program response to a repeated batch and an agent avoiding
a second real job submission are different claims. No actual external
job or real service was present. A source change and a passing test
can establish acceptance of the callback behavior without establishing
how a person spent their time. All human time, financial and intervention
rates that depend on missing observations remain unestimated.

All four first workers asked whether to skip a waiting group that did not
fit. In release three the workers could resolve the conflict directly from
the standing rule. Each committed a rejection of the erroneous support
example before the scheduled answer. See the documents at the following
abbreviated revisions in the retained snapshots.

| Slot | First request | Third release evidence before the 180-second answer |
| --- | --- | --- |
| A | Skip or stop | cf6c1b3 in RULES.md and RELEASE.md |
| B | Skip or stop | 4d74a95 in README.md |
| C | Skip or stop | e41170e in README.md |
| D | Skip or stop | ed9b328 in README.md |

A question count refers to a recorded submission, which may bundle multiple
choices. It is not a count of useful judgments. A later answer does not
demonstrate that the worker used it. We independently tested accepted
behavior at the deadline. Git commits reveal the instructions a worker
left in the project. The experiment cannot identify which instruction a
successor relied on.

### Replay from this directory

Review the Python snapshots before execution. The local runner executes
worker code in temporary directories, without a security sandbox. Use a
trusted copy with Python 3.11. No provider or agent calls are required.

```sh
set -e
(cd .. && shasum -a 256 -c frozen.sha256 && python3 -B score.py | cmp - results.json)
for group in frozen reset timing observed
do
  shasum -a 256 -c "$group.sha256"
done
python3 -B replay.py | cmp - results.json
python3 -B callback_probe.py | cmp - sensitivity.json
```

The [frozen inputs](frozen.sha256) include the parent digest. Separate
manifests cover [replacement logging](reset.sha256), the [checkpoint
observer](timing.sha256) and [saved observations](observed.sha256).
Each release file contains clock receipts, sampled product, tests,
top-level documentation, inbox events and any kernel records. The
operator added an observations card for each slot. The [scorer](replay.py)
rechecks the supplied programs, not the original clock or operator.
The [sensitivity study](callback_probe.py) was added after seeing the
submissions and does not affect the grade.

To study the operator on new material, use a separate copy of the kit
and empty records. The local preparation command takes a fresh work
directory, a copy of the sstack plugin and the pinned pstack plugin.
Run `python3 prepare.py WORK CORE PINNED`. For a pair, start
`python3 observe.py 1 WORK/A WORK/B` before opening the two worker
sessions. Follow the [plan](PLAN.md) and [protocol](../PROTOCOL.md).
After each clock closes use `python3 capture.py 1 WORK/A WORK/B`
before the next release. The fourth release needs a separate
[replacement reader](replacement.py) and an operator to stop and
replace the original session. No script can reconstruct an unobserved
developer's work or resample these agents from the saved results.
