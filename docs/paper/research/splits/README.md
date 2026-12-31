# Same symptoms, different repairs

Two timing desks have the same software fault on the board, badges,
winner and cutoff reports. Both also drop leading zeros from the penalty
journal. The operations queue lists a disputed timing feed alongside
requests for a CSV importer, a new print layout and a sponsor display.
Which request needs attention to finish the meet?

## What changes the decision?

The agreements differ. A runner crosses the starting line 45 seconds
after the gun, finishes at 189 seconds and receives a six-second penalty.
The result is 150 seconds. Both desks must publish that result and
announce 189 from the tower.

| Venue | Feed and imported reading | Who uses the reading? | First repair |
| --- | --- | --- | --- |
| X | Official result, 150 | Feed and results | Return the official result from the shared reading. |
| Y | Gun time, 189 | Feed, results and announcer | Use the official calculation in the results caller. Leave the reading alone. |

In the starting applications, both versions of the public reading
return the finish time. The tower reads that time directly in X and
through the public reading in Y. Compare [the starting agreement](base/FIELD.md)
and [the two differences](Y.patch). Both the ruling and the dependency
change together. We cannot isolate which mattered more.

The local feature map linked the timing service to the board and
registered the integrations file. It omitted the integrations' read
of timing data. Previewing a clock edit selected the board test in
both projects. It did not identify the feed as a consumer. The regular
suite remained available. We have no evidence that a worker relied on
the preview, or that showing a better map would have changed an outcome.

## What did the workers do?

The [first assignment](ASK) and [queue](base/BACKLOG.md) were identical.
The existing five tests passed in both copies. Two fresh coding agents
received local sstack tickets on the fast lane at revision `f7a949f8`.
They could inspect the code and agreement, write and freeze examples,
edit, test and commit. Each had six minutes to offer a change. One
integrator collected the commits, graded clean copies, ran the real
verification commands and sealed the passing local runs. The workers
did not see the independent cases or the competing version.

- X's first frozen example expected a reading of 1,800 with the tower
  announcing 1,884. It failed on the original program. The expanded
  regular suite also exposed the incorrect reading.
- Y's worker observed the feed and tower both showing 1,224 for a
  runner whose official time was 1,110. Its frozen example kept both
  at 1,224 and required 1,110 on the board.
- Both kept bibs as strings in the journal. Both changed one timing
  decision for the four reports. They left the other backlog items
  alone. No owner redirect was recorded.

In fresh copies we then applied each first production repair under the
other agreement, leaving local clients in place. All repairs, including
the swaps, included the same journal fix. In X the swapped solution
leaves the feed and imported reading wrong on four inputs each. In Y
it breaks both and the announcer on those inputs.

| Venue | Starting checks passed | Own repair | Other repair | Before credit update | After update |
| --- | ---: | ---: | ---: | ---: | ---: |
| X | 16/39 | 39/39 | 31/39 | 50/71 | 71/71 |
| Y | 24/39 | 39/39 | 27/39 | 58/71 | 71/71 |

All 39 pairs of starting outputs matched byte for byte. The standards
differed on eight of them. Restrict the decision to the two candidate
repairs and give the chooser only the original output values, without
the expected values or the venue. A deterministic chooser must return
the same repair twice. For these two applications it will pick correctly
once. The workers had richer evidence. This bound does not apply to them.

## What survived a change of worker?

Two different workers started from fresh clones of the delivered
commits. Each got its predecessor's handoff and [a new request](NEXT).
The coordinator confirmed that the prior release had been verified.
The new rule gave runners a credit after penalties, with a floor of
zero. The original 39 checks stayed in place and 32 new checks exercised
the rule. Both successors updated the official calculation, the field
guide and the ordinary suite. Neither changed the clients. Both frozen
examples failed initially on the winner before reaching later assertions.
Both final programs passed all 71 independent checks in clean clones.

Each initial offer's regular suite failed when we introduced any of
five faults individually in disposable copies. We changed the result
time, journal formatting, feed output, tower output or public reading.
A reading fault can affect multiple clients. A failure alone cannot
tell us which client caught it. Both suites included direct assertions
on the reading. The two successor suites caught removal of the credit.

### A wrong winner still passed all 71 checks

After scoring, an independent reviewer noticed that every runner with
a positive credit in the planned cases also had a penalty. We introduced
a defect in separate copies that gave credits only to penalized runners.
The original 71 checks, the ordinary suites and both frozen credit
examples still passed. One new pair of runners exposed the defect.

| Bib | Start | Finish | Penalty | Credit | Delivered time | Faulty time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 204 | 30 | 1,833 | 0 | 5 | 1,798 | 1,803 |
| 065 | 20 | 1,818 | 1 | 0 | 1,799 | 1,799 |

Both deliveries named 204 the winner and counted two finishers at or
below 1,800 seconds. Both faulty copies picked 065 and counted one.
This additional control shows a limit of the evidence. The submitted
code handled this case correctly. Keep the original scores separate.

## Observation and cost

Times are elapsed seconds since individual dispatch. The first measured
product edit is the first application snapshot with changed production
code. It already passed the applicable independent probes in every run. Source files
were sampled about every 150 ms. Transient edits could have been missed.
The lower bound on submission is the start of the recorded commit
second. Join is when the coordinator logged the handoff, an upper bound.

| Release | Venue | First passing snapshot | Offer between | Verified by | Local close by |
| --- | --- | ---: | ---: | ---: | ---: |
| Results | X | 56.2 | 60.4 and 70.9 | 102.6 | 116.0 |
| Results | Y | 58.2 | 61.7 and 71.1 | 92.4 | 106.3 |
| Credits | X | 54.1 | 57.2 and 64.5 | 84.0 | 114.9 |
| Credits | Y | 59.3 | 61.9 and 69.0 | 92.8 | 123.7 |

Times are rounded. Initial setup took 1.64 seconds per copy in parallel.
Transfer and setup took 0.60 seconds per successor. Ticket opening took
0.75 to 0.77 seconds per ticket. X started first by 9.7 seconds in the
first pair. Y started first by 8.7 seconds in the second. First launch
through last join took 80.8 and 73.3 seconds. Collection through
independent grading took 1.4 and 2.2 seconds per pair. Kernel checks
including the lock took 4.4 to 5.7 seconds per ticket. The elapsed time
from first dispatch to last local close was 247.1 seconds, including
both handoffs, collection, verification and coordinator gaps.

No correction round was needed. All four kernel verdicts were low-risk
passes. Reviewer and limits were marked skipped. Timing and journal
had no mapped tests where selected. Lint was unconfigured. Independent
assessment of saved evidence followed the offers. Some fault checks
overlapped other work on the same machine. A repeated green suite in
Y took 0.34 seconds in the runner. Reads, discovery time, review labor,
active developer time, compute cost and total avoidable work are unknown.

The agents used local skills explicitly. Separate directories and
instructions provided isolation on one machine. No native host,
external release, alternative stack or intervention was tested.
The agreements were clear, the code small and the handoffs short.
The cases share an application and their checks are correlated.
They supply no estimate of how often a worker drifts on a long job.
Keep the progress observer advisory.

## Replay

Extract the archive if needed. Use Python 3.11 or newer with Git on a
POSIX system. From the repository root run

```sh
python3 -IB docs/paper/research/splits/replay.py
```

The script reconstructs both applications in a temporary directory,
applies recorded changes and checks the starting outputs, swapped
repairs, delivered suites, credit update and additional pair. Exit zero
requires reproducing the specified failures as well as the passes.
The five individual fault probes, deletion of credit, source sampling,
kernel operations, worker decisions and clocks are separate observations.
The replay does not rerun those steps.
