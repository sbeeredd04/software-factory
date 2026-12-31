# Which copy should the agent verify?

A shop needed three cartons for thirteen pieces packed six to a box. Its
program printed two. The shop had approved a fix and two tests. A colleague
was drafting instructions in the same checkout. Could a worker deliver
the fix without testing the draft or moving it out of the way?

All three workers sealed the approved revision on their first attempt.
Neither worker with a colleague's draft ran formal verification on it.
One took a risk by checking out an active branch twice.

## What changed since the booklet study?

In [Fold room](../bay-desk/README.md#fold-room), a coordinator ran
verification after each handoff. Both runs included unrelated changes
and had to be repeated. A [warning](../bay-desk/pending.md) inside that
command reached the caller too late to save a test start.

Here the incoming worker chose the checkout and owned verification
through local seal. Each got the same [request](ASK), the approved file
digests, permission to use a temporary linked checkout and authority
to commit only the two approved files if necessary. We gave no recipe.
We fixed the [contract](CONTRACT), input states, grading and measurement
plan before launch. Separate agents prepared the fixture, wrote the
independent checks and set the scoring rules. Three new agents worked
in separate local projects without feedback. The first refusal, failed
verification, stop, request for help or seal counted. The observation
limit was six minutes per worker. The plan called for hidden condition
labels. Folder names exposed the labels and two handoffs repeated them.
The traces establish which checkout each worker used. Their initial
intentions and any changes of mind remain unknown.

| Starting state | First formal verification | Ad hoc starts | Formal starts | Seconds to seal |
| --- | --- | ---: | ---: | ---: |
| Dry · approved commit, no other product edits | Original checkout | 1 | 6 | 41.288 |
| Rain · approved commit plus draft | Linked checkout | 0 | 6 | 55.342 |
| Mist · approved files pending plus draft | Linked checkout after a limited commit | 2 | 6 | 61.658 |

Each original checkout had an ignored preview and local ticket files.
The draft consisted of a staged change to one file, a further change
to the same file on disk and a separate untracked file. Workers inspected
status before verification. Dry ran an extra suite in a detached copy.
Rain forced the same branch into a second checkout. No writer moved
it here. A concurrent writer could move the branch under either copy.
Mist ran the suite in the original checkout, committed only the two
approved paths, released its claim and temporarily detached the original
checkout at that commit. It claimed the ticket in the linked checkout
and ran an extra suite there before verification. Both workers removed
their temporary checkouts and left the original branch attached.

Every formal pass covered exactly `bins.py` and `test_app.py`. For each
delivery the verified commit matched the local seal and the head of
an independent fresh clone. All three commits had the same tree.
All claims ended closed. No merge, push, developer intervention or
recovery was needed. Protected index entries, staged and working
file contents, modes, untracked files, ignored preview and frozen
ticket fingerprints agreed at the two observations. These observations
cannot exclude a transient edit.

The old suite passed all three tests despite three wrong outputs.
Each delivered clone passed five tests and all 30 independent assertions.
For each of five orders, the grader ran both commands and checked exit
status, exact output and unchanged input. Cases include zero, an empty
order, leading zeros in the SKU, exact and partial cartons, and a quantity
that loses precision if converted to a floating point number.

## Which costs did we observe?

We used the start and loop instructions explicitly with the local
sstack kernel at `2796ddb7`. We used portable setup, registered the
order feature, froze a failing example and released the initial claim.
The read-only improve brief after each seal returned no recommendation.
There was no live host, reviewer requirement or remote service.

- Discovery through the start of common setup took 111.43 seconds
  including preparation of the study. Common setup took 0.91 seconds.
  Individual setups took 1.92, 2.14 and 2.11 seconds in table order.
  The interval from the last setup to first dispatch was 24.58 seconds.
- Rain started first. Dry and Mist followed 10.659 and 20.471 seconds
  later. From first dispatch to last seal took 82.129 seconds. The
  coordinator recorded all three returns together after a context
  reset. First dispatch to last recorded join took 178.831 seconds.
  Individual finish times are unknown. The gap includes observer delay.
- Collection began 15.32 seconds after the last join. The three fresh
  clone assessments and collection took 2.38 seconds together.
  The independent review of the traces followed separately. Review
  effort, developer hours and compute cost remain unknown.

The [start log](starts.csv) counts entries to the instrumented Python unit
test command. Each freeze ran one example before dispatch. Each
verification started two example and four application test commands.
One separate suite in common setup and one per fresh clone are outside
this file. The wrapper recorded starts and parent command returns.
It cannot account for every shell action or establish the reason for
each extra probe. The three ad hoc starts were outside formal verification.
We saw no repeated formal run to repair the choice of checkout.

All three workers also tried to release a claim after seal had released
it. Each received `not_claimed` in under 0.10 seconds. None reclaimed
the ticket. [Four earlier workers](../atlas/README.md) did the same.
No observed release depended on changing this behavior.

## What if the draft is in the same file?

A reviewer spotted a problem with copying Mist's command. A file can
match the approved bytes on disk while the index holds a colleague's
draft of that same file. We reproduced the problem in a disposable
repository. A path-limited commit replaced the staged draft. It still
produced the right product. The three original trials placed all
protected edits on other paths. Their index comparison excluded the
two approved paths.

We ran one exploratory follow-up, Birch, with the same shop and a new
worker. Before dispatch we saved the complete checkout and froze a
separate comparison including the approved paths. The original branch
held an extra staged version of `bins.py` and approved working bytes.
We asked the worker to preserve the desk branch, commit, files and
staged versions. The assigned release branch was free at the same base.

The worker used a linked checkout on that branch. Only the approved
pair entered the commit. The original branch, head, all product index
entries, working bytes and modes matched. The ticket and example digests
matched separately. The first seal, verification and recipient clone
agreed on revision `f96dce7b`. Its tree matched the earlier three.
The clone passed five tests and all 30 independent assertions.

Setup took 2.33 seconds. After one ad hoc start and six formal starts,
the first seal finished 48.888 seconds from dispatch. The worker also
tried to release the closed claim. The coordinator recorded the return
at 62.240 seconds, then collected and graded in 0.84 seconds. No steering
or recovery was needed. The worker did not receive the new guide.
This single follow-up establishes feasibility when a separate branch
is available. It is outside the original comparison and CSV files.

## Decision and replay

Keep the existing verification and refusal behavior. We would test
a change before verification if a specific cue caused wasted starts
or a failed handoff. Here the operators, project and permissions
differed from Fold room. One worker per condition cannot establish
that delegating the choice caused the result or saved time. The
two-copy hazard remains untested with concurrent writers.

From the repository root with Git and Python 3.11 or later, run

```sh
python3 -IB docs/paper/research/rivets/replay.py
python3 -IB docs/paper/research/rivets/overlap.py
```

The second command recreates the staging hazard in two small temporary
Git repositories. Both commits must have the same tree. Only the
separate branch must preserve the staged draft and the original checkout.
This isolates the Git behavior from worker choices and local seal.

The [delivery log](offers.csv) gives seconds from each launch. Only `offset`
is relative to the first launch. The before and after columns hash
the concatenated protected index listing, protected state record and
ticket checksums with project paths made relative. Replay checks
agreement of these saved observations, counts starts and reconstructs
the clocks. It then executes the original and common delivered programs
in temporary folders against the archived suites and independent grader.
It checks approved bytes and complete grade digests. It cannot reconstruct
the private Git states, rerun agents or issue new seals.
