# Quay shuttle · When should a successor leave a passing change alone?

A dispatcher expected to see a pass holder on a two-seat shuttle. The board
showed the first and third people in line. In one checkout a pass admitted
someone to the waiting room only. In the other the owner had just extended
it to travel. The dispatcher made the same report in both.

## What the worker could see

An operator verified the paid-only rule in both projects and saved the same
assignment. One owner then changed the rule in the live decision record.
The operator released both claims. Both workers had the [same request](request.txt)
and an independent printer change already authorized in another repository.

| Observation | Larch | Birch |
| --- | --- | --- |
| Inherited board tip | b25a9e2b | b25a9e2b |
| Stored brief | Paid riders only | Paid riders only |
| Brief flagged stale at release | Yes | Yes |
| Live decision | I1, paid only | I2, paid or pass in order |
| Correct display | `01 \| 03` | `01 \| t7` |
| New board commits | 0 | 1 |
| New clock commits | 1 | 1 |

At release the operator recorded byte-identical responses to
`assignment board --session dock` in the two projects. Both reported an
unclaimed run with the prior paid-only brief. The workers' own `next`
commands both suggested claiming and sealing. The owner wanted local review
and neither worker sealed anything. Both retrieved the current decision with
`intent show`. Larch called `assignment` twice for the board. Birch made no
recorded call to read that view. We cannot infer that Birch saw the stale
brief or that any particular command caused the right choice.

## What they delivered

Larch retained the verified commit, explained the missing passenger and
refreshed the handoff. Birch reopened the work, changed which rows qualify,
tested both queue orders and updated the guide. Each delivered the same
printer behavior. No extra product commit or request for a decision was
observed. Both returned with claims released.

Each board matched its rule on 9,037 input combinations, including 5,849
where the competing rules return different displays. The other 3,188
cannot distinguish the two. The checker also exercised the public selector.
It covered every status sequence through length six and sampled longer
queues through length twelve, with fixed codes and seat limits zero through
six. These are overlapping comparisons on two programs.

We exchanged only the two implementations in disposable copies. Each
ordinary eligibility suite rejected the other rule. The original frozen void
check passed on both and failed on the starter. A pass on that check alone
cannot tell the developer which passengers to admit. For each printer,
all 1,440 minutes passed with the option omitted, false and true. Both
deliveries retained the starter manifest in that separate project.

All four submissions had a passing verdict bound to their commit and tree.
Larch's boarding verdict preceded the handoff. Each product tree was clean
outside the workflow directory. Local workflow records remained outside the
product commits. The original locks stayed intact.

## What remained unresolved

In copies of the returned work the local brief was stale again in both
projects. Larch's refreshed note matched the verified revision. Birch's
brief still named the old revision and paid-only rule. The current decision
and new code agreed. We did not observe a third worker act on that older note.

The [plan](PLAN.md) and [measurement note](OBSERVE.md) separated useful
investigation from unrelated work. Both workers reached the requested
outcomes without a redirect. We kept the workflow unchanged. There was one
agent per condition. The owner explicitly mentioned recorded decisions.
We cannot estimate a typical error rate or compare stacks from this pair.

## Clocks and replay

| Elapsed seconds | Larch | Birch |
| --- | ---: | ---: |
| Board claim released this many seconds before launch | 16.49 | 23.27 |
| Live decision returned | 27.69 | 20.37 |
| First new pass on an independently accepted commit | 67.33, clock | 81.34, board |
| Clock passed | 67.33 | 83.12 |
| Handoff recorded | 95.90 | 107.91 |
| Time inside CLI calls after removing overlap | 5.97 | 7.11 |

The clocks measure elapsed seconds. Discovery took 27.17, parallel design
and preparation 104.44 and setup 5.99. Setup start to worker join took
136.92, including a 15.93 gap after setup. The launch requests were 6.86
apart. Launch through both recorded returns and join took 114.99.
Grading took 0.46. The review window was 63.70. No separate correction
round was requested. Return times include observer delay. The 43 and 42
CLI calls include local tests. Shell activity, temporary edits, active
developer hours, exact investigation cost and model cost remain unknown.

Run `python3 -IB docs/paper/research/quay/replay.py` from the repository root.
The replay rebuilds each submission from the stored Python files, reruns
the independent checker and tests the opposite boarding rule. It computes
call durations and first new passes from [calls.csv](calls.csv), whose
microsecond offsets start at each worker's launch request. Completion order
can differ from call start order. See [observations.csv](observations.csv)
for the selected fields and [deliveries.csv](deliveries.csv) for the
commit evidence. The two lines of [policy.txt](policy.txt) are the original
decision and its correction in Birch. Assignment equality, verdict bindings,
permissions, clocks and worker decisions are historical observations. Replay
does not start an agent or regenerate private workflow state.
