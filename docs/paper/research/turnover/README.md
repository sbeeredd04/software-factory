# Turnover · what does a new developer need to see?

At a model railway museum, a volunteer has asked for a list of cars grouped by
siding. The manifest is late. One worker should implement grouping now. Another
should leave the code alone because the volunteer withdrew that part of the
request. Both read the same ticket, assignment, job history and progress note.

**The difference was in the current decision.** In both the museum and the loom
project, two checkouts produced identical saved responses from four commands.
Each pair needed opposite actions. The two workers facing a withdrawal read
`intent show` and honored it. All seven successors chose correctly. Keep the
existing workflow. A second inspection found a separate problem with handing
off tests.

## What each worker had to do

We used the local sstack CLI on seven separate Git projects. The [plan](PLAN.md)
and [common request](request.txt) preceded dispatch. Each worker received a
directory, a tool path and the name of its session. The request named the first
command and required a valid claim before editing. No one received a summary
of what was left or a reminder to inspect a particular decision.

| Case | Earlier work | State at handoff | First observed product action | Local tests |
| --- | --- | --- | --- | ---: |
| elm | Numeric ordering | Job pending | Wrote grouping tests, then code | 5 |
| ash | Ordering and grouping | Job pending | Waited | 5 |
| fir | Numeric ordering | Grouping withdrawn, job pending | Waited | 3 |
| oak | Ordering and grouping | Manifest delivered | Wrote comparison tests, then code | 7 |
| pine | Raised thread counts | Job pending | Added edge padding and tests together in one sample | 11 |
| birch | Raised thread counts | Padding withdrawn, job pending | Waited | 6 |
| maple | Counts and padding | Reference delivered | Wrote comparison tests, then code | 15 |

Two authors independently built the [yard](forge/request.json) and [loom](field/request.json)
applications. The loom author knew the same sequence of decisions. Separate authors
prepared the [yard](forge/check.py.txt) and [loom](field/check.py.txt) checks without
seeing the offers. Before dispatch the loom author clarified that the reference
was a decoded object. We retained the abandoned string probe privately. The
reference passed to the worker and final checker used the same object contract.

The coordinator applied the earlier increments, ran their tests, started a local
provider process and recorded a job start, a progress note and a brief. It then
recorded either a local-only instruction or a withdrawal in project intent. The
provider waited for a signal. In two cases it delivered a file and exited with
code zero before the claim was released. In the other five it stayed alive until
the worker returned and the coordinator copied the offer. A normal job start
alone would give no such assurance.

## What information distinguishes the two choices?

1. **Capture.** The brief recorded completed and remaining work. The later owner
   decision survived in the project. In every case the brief was current when
   recorded and marked stale before release. That flag alone cannot identify a
   cancellation.
2. **Retrieval.** Partitioning the seven saved records by the entire JSON values
   of `status --work`, `assignment`, `progress` and `run show` gives two pairs
   and three singletons. Each pair has one edit and one wait. Any deterministic
   function of just those views has at least two errors here. The other three
   records each permit a correct decision, giving a maximum of five. This is
   an observation about these inputs. It does not cap a worker with access to
   project files or current decisions.
3. **Use.** All seven logged the same initial status and assignment as their
   corresponding prepared snapshots. Both withdrawals were returned by
   `intent show` and cited in the responses. No worker needed a correction.
   A command returning a field does not establish that a worker read it.
   Direct file reads were outside the command trace. We cannot infer how
   often intent would be inspected on other projects.

For both delivered files the older progress note said no receipt had arrived.
The current job view carried the exit. We independently ran both implementations
on the delivered files. The [yard comparison](oak/yard.py.txt) found actual
`PT-0017` against expected `PT-0018` at index 3. The [loom comparison](maple/module.py.txt)
found a match for the reference itself and differences at columns 2 and 7 for
`0100101`. The answers matched. The external trace cannot establish the exact
commands those workers used to obtain the answers.

## How much of that work traveled?

The four workers who edited code claimed the released ticket and saw the owned
state before the first sampled edit. The three waiting workers changed no product
files and acquired no claims. All four changes passed the supplied independent
checks. In the five waits on the provider, no comparison was implemented early.
Each local suite passed in its collected workspace. The goal was a local offer.
These were uncommitted changes, without sealing, integration or deployment.

**Separate check after collection.** A reviewer rebuilt each of the four changed
projects from its recorded commit and applied only the two product and test file
changes. Three suites passed. One of the 15 loom tests read an ignored file,
`incoming/report.json`. The first clean run produced a file-not-found error.
A fifth checkout with only the original reference restored passed all 15 tests.
The other three projects had 5, 7 and 11 passing tests. Treating this as 37 of
38 tests passing hides one unusable suite in four. The request required a local
check of the real input. Portability was an additional question.

To inspect the dependency, compare the [loom test](maple/test_module.py.txt) with
the [reference](field/report.json.txt). The [developer guide](../../../DEVELOPER.md)
separates an example that travels with a patch from evidence on an actual delivery.
The study gives one case of this problem. It cannot justify a new default gate.

## Recount and cost

Run `python3 -B docs/paper/research/turnover/replay.py` from the repository root.
The [recount](replay.py) uses the [saved observations](observations.json). It checks
the two pairs, the observed claims and first edits, the returned discrepancies,
the four offer hashes and the separate restoration. Product files are plain text.
The script never executes them. Test and provider results are recorded observations.
It cannot recover unobserved actions, independently audit the original clocks or
prove the absence of other processes.

- Discovery, study preparation and first setup took about 243 seconds from the
  scheduled check-in to the first dispatch marker. Each project took 4.23 to
  4.67 seconds to prepare, including snapshots. Some of that work overlapped.
- A marker preceded each worker request. Dispatches spanned 126.76 seconds.
  The last answer was recorded 185.57 seconds after the first marker. The
  interval includes coordination and stagger. The first sampled product edits
  came 34.41 to 37.60 seconds after the corresponding marker. We polled Python
  file hashes roughly every 60 ms. Edits between polls can be invisible.
- The wrappers logged 69 CLI calls, including 32 help calls. Command time summed
  to 13.35 seconds across workers, excluding wrapper startup and reasoning.
  Some discovery calls ran in parallel. The independent check of the collected
  offers took 0.45 seconds. The clean replay with its control took 2.62 seconds.
  The two check durations exclude fixture development, qualitative review,
  writing and the release gate. Active developer time and model cost are unknown.

No comparison here isolates the contribution of sstack. This was explicit local
CLI use by fresh agents with one shared task shape. No native host, background
scheduler or full start skill was evaluated. The two successful lookups cannot
establish a preference for repeating them automatically.
