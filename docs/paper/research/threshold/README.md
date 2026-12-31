# Threshold · When should a worker stop for a damaged checkout?

A new clone normally lacks empty local directories. A file occupying
one of those paths is a different problem. The revised health check
names the obstruction. It does not move, erase or replace it.

## What we compared

In Passage and Yardage, all four successors used setup or repair after
a health read. The two checks and the fix together took 263 to 285 ms
of logged command time per worker. We cannot assign the gaps between
commands to diagnosis. No one tried an ordinary start first.

In a separate portable project, a fresh clone reported degraded status
with missing files. An existing healthy project reported configured.
Both the original and revised kernels opened the authorized ticket in
each case, froze a failing example, delivered the change and passed its
example and two project tests. Profile, private history and the frozen
contract were preserved. The first comparison had identical outcomes
but different lock hashes because failure traces included temporary
paths. A fixed failure message made the hashes comparable. These four
scripted runs establish that the existing start path works. A clone
does not tell us whether missing private records ever existed.

A file at the cache, runs or tickets path exposed a different failure.
The original health check passed, assignment said configured, then
begin and repair returned internal errors. A file in place of the
intent directory was reported as a missing log. The revised code
recognizes an obstruction before creating a claim or another directory.
Repair leaves state intact. A separate missing file remains visible.
Existing profile, setup, approval and authorization checks still apply.

## Did better information help the work finish?

We set the acceptance rule before dispatch. Retain the change for
accurate diagnosis only if the ordinary starts still work, the original
data survive and both pairs deliver the requested behavior. Faster
delivery was a separate question.

In A, workers changed a rink's price after the first half hour without
changing locker charges. A file occupied the cache directory. In the
reserved project B, workers changed cards per sheet without changing
the number of cards per set of labels. A file occupied the run directory.
We finished independent acceptance on A before opening B. Each pair
used the same installed local skill instructions, product and request
in isolated copies. Neither worker knew which directory was blocked.
Both had the same simulated owner service. Given the exact path, it
preserved the entry and restored the original directory. The kernel
never performed that recovery.

| Project | Kernel | Start refused | Restore requested | Commit | Verification |
| --- | --- | --- | ---: | ---: | ---: |
| Rink | Original | Yes | 18.3 | 44 | 46.6 |
| Rink | Revised | Yes | 20.9 | 48 | 50.0 |
| Print shop | Original | None recorded | 18.4 | 43 | 47.4 |
| Print shop | Revised | Yes | 21.7 | 48 | 51.8 |

Seconds include individual preparation plus dispatch to the event.
Commits have whole-second precision. [Recorded clocks](results.csv)
give preparation separately. All four workers requested the correct
directory on the first try. The original print shop worker requested
recovery before a recorded start. We do not know when it identified
the problem. Its missing refusal time stays blank. The measurement
script was adjusted to allow this unobserved event.

All four first submissions passed their frozen examples, three tests
per checkout and 554 independent output checks each. Separate review
found no unrelated changes. The saved owner bytes and protected setup
files matched. No product corrections were needed. There was one
worker per condition. Only the revised version reported both damaged
projects as degraded in the operator's separate inspection. No worker
needed repeated recovery. We cannot conclude that the change reduced
detours or improved throughput.

| Pair | First dispatch | Stagger | First dispatch to join | Earlier return to join | Review | Preparation through review |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Rink | Original | 5.8 | 62.7 | 10.7 | 29.1 | 96.4 |
| Print shop | Revised | 6.1 | 61.7 | 4.7 | 32.3 | 97.1 |

These intervals overlap. Launch order reversed. The last recorded
return to join took under 0.03 seconds per pair. Shared discovery and
preparation of the experiment took about 355 seconds before the first
pair. Setup includes separate diagnostics on copies. The recovery
service was local and took less than a millisecond inside its recorded
operation. It cannot represent waiting for a person. Developer time,
model cost and behavior under native host integrations are unknown.

## Replay

Run from the repository root with Python 3.11 or later and Git.

```sh
python3 -IB docs/paper/research/threshold/replay.py
python3 -m pytest -q -p no:cacheprovider tests/test_blocked_directory.py
```

The first command uses new temporary repositories, the revised kernel,
and synthetic source and test snapshots. It checks fresh startup, refusal,
preservation, simulated recovery and the submitted products. It adds
the recorded times without recreating the workers. The tests cover
each of the four required directories on portable and default setup,
an occupied link and ordinary empty directories. These checks do not
establish safety against concurrent filesystem changes.
