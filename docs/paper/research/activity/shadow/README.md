# What changed since the last request to continue?

The current [Stop probe](../README.md) showed that an unrelated edit can
lead to another turn. The [new reader](../../../../../scripts/observe_progress.py)
runs outside the hook. It compares two observations for one named criterion
on an owned branch. Run the script from the checkout being observed with
the local ticket, criterion and relevant files. Only specify files you
trust the tool to read.

```sh
python3 scripts/observe_progress.py balance --criterion 'Ignore blank charges' --watch balance.py currency.py --seconds 30
```

The operator supplies the scope. The command reads the existing run, progress
notes and file contents. It does not write a checkpoint. It prints labels,
never the source, job names, owner decisions or private log text. An empty
comparison means only that the selected observations did not change.
Ownership changes, rewritten history and missing data can invalidate a pair.
A report of a result is evidence to check. It gives no permission to act.

## Paired observations

We used two fresh projects per phase. One used the original hook and one
also ran the observer. All 36 paired decisions agreed, as did product files,
Git status, phases, attempt counts and event sequences. The unchanged hook
requested another turn after every one of the 20 unrelated edits or
timestamp updates, including changes to timestamps on the watched file.
The reader found no new evidence in scope on all 20. It separated all four
same-size source changes, both job starts and both reported completions.
Two refutation notes produced a distinct signal without keeping the hook
active. These are controlled sequences, with no measured savings in time,
tokens or developer attention.

**Why the signal stays advisory.** In both phases a dependency outside the
watch list changed rounding from 1.23 to 1.234 without changing the watched
file. The reader could not distinguish that edit from churn. Reading a file
without recording a finding was also invisible. Missing evidence cannot
justify ending a session. Any future intervention must preserve discoveries
outside a partial feature map and useful investigation without edits.

The [plan](PLAN.md) preceded the implementation. The first test changed
a second file without importing it. This could not establish a missed
dependency. We preserved [the first output](initial.json), connected
the dependency and asserted both numerical results. We also restricted
the reader to the checked-out branch and current criterion. The
[fixture change](fixture.patch) and [reverse reader change](initial-observer.patch)
identify the revisions. The [second output](results.json) was byte-identical.
The two runs are one development exercise. They are not separate replications.

From here with Python 3.11 or later and Git, use a trusted copy of the project.

```sh
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
```

The [regression tests](../../../../../tests/test_observe_progress.py) check
repeated verdicts, malformed or unmatched receipts, owner changes and scope.
Test against fresh independent traces before considering enforcement.

## Using sstack on this change

A separate disposable checkout ran the same local sstack build. We froze
an example that failed on the baseline, then changed the reader and added
tests. The first verification passed. Three independent worker reviews
then reproduced six failures. The kernel returned the change to build.

| Reproduction | Revised behavior |
| --- | --- |
| A second criterion receives a note after a new refutation | Compare the retained observations for the watched criterion |
| A proposed next action changes without new evidence | Ignore proposal wording and timestamps |
| A replacement worker uses the previous session label | Invalidate the comparison across ownership transitions |
| Integration records a check directly | Recognize the integration verdict and keep observing later edits |
| The same answer resolves two separate questions | Keep the two answers as distinct events |
| A supplied watch list includes a missing file | Report unknown even when other files exist |

The retained note window is finite. A note can still be lost before
observation or can be a worker's mistaken account. The criterion is a
text match and the watch list is supplied by the operator. Run-level
verdicts and job reports may concern another task on the same ticket.
A new answer, failed check or external job report is a reason to inspect
the next decision. It cannot establish task completion.

A follow-up review found two failures in the new reader. A corrupt cache
raised an uncaught error. In a subdirectory the reader missed the enclosing
project's observations. The first repair still failed on a project without
an installation record. Using the same Git-root fallback as the kernel
resolved that case. All eight reviewer checks then passed. The paired hook
outputs remained unchanged. The examples are development tests written
after inspecting this implementation. They cannot measure field accuracy.

The [first six failures](pre-review.patch) and [two later failures](second-review.patch)
are reproducible against separate observer versions. The patches reconstruct
each version from the final script. From the root of a trusted copy, with
the development pytest environment, run the reviewer cases together.

```sh
python3 -B -m pytest -q -p no:cacheprovider docs/paper/research/activity/shadow/review/case_*.py
```

The [kernel record](kernel.json) preserves the sequence of decisions from
the disposable development checkout. Its final local seal covered this
milestone. It did not merge or publish the change. The separate Relay
workers never received the experimental reader. These findings therefore
cannot explain any difference in Relay scores.
