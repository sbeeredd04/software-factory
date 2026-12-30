# Which step comes next when the queue contains 1,024 runs?

A developer asked for one release. A shared prerequisite needs an owner decision.
Can the agent still make progress without changing its assignment? When the
decision arrives, will the selector return to the release?

## What the selector knows

The [driver](priority.py) calls the production [ticket selector](../../../plugins/factory/factory_cli/next.py)
with a named release. Each snapshot has run records for the release and its four
prerequisites in varying phases, plus 1,019 unrelated, older runs ready to start.
The release is older than any of its prerequisites. No sort by age alone can
choose the right next step throughout the exercise.

We supply in-memory run records and dependency lists, empty inventories of
tickets without runs, no other claims or budget limits, and a fixed rendering
of the next command. The real selector builds its inventory, computes scope,
checks blockers, orders eligible runs and decides whether to stop. It still
scans the whole inventory. We count calls for individual dependency lists
separately from that scan.

## Predictions and construction

The release depends on A and B in every graph. The independent answer key
lists the eligible choices directly for each branch. An unanswered ticket
blocks that path until it reopens. An eligible path through a different
parent can still lead to the same prerequisite.

| Graph | Dependencies | Predicted behaviour |
| --- | --- | --- |
| Shared | A needs C. B needs C and D. | Either parent can expose C. D can proceed while C is parked. |
| Cycle | A needs C. C needs A. B needs D. | Only the B branch can advance. No ready step remains once that branch finishes. |
| Missing | A needs C. C needs an absent ticket. B needs D. | The same B branch can advance. The absent record stays unresolved. |

Each prerequisite is planning, parked or done. A finished prerequisite requires all
of its dependencies to be done. Neither a cycle nor an absent requirement can
be resolved by marking it finished. These restrictions leave 45 shared states.
When C and D are both done there are nine possible states for A and B. For C done
and D unfinished there are twelve. For C unfinished there are 24. In each other
graph A and C have two states apiece, while the B and D pair has seven, giving
28 states. The release stays in planning for all 101 snapshots.

Test each snapshot with A through D created in order, reverse order and at
the same instant. The expected choice is the oldest eligible prerequisite,
breaking ties by ID. When all direct dependencies are done, take the release.
When no step is eligible, stop without offering other work.

## Observations

| Graph | Choices | Prerequisite | Release | Wait | Wrong choice |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared | 135 | 66 | 3 | 66 | 0 |
| Cycle | 84 | 24 | 0 | 60 | 0 |
| Missing | 84 | 24 | 0 | 60 | 0 |
| Total | 303 | 114 | 3 | 186 | 0 |

All 303 decisions matched the answer key. No choice left the assignment,
started prematurely or missed eligible work. No focused call requested a
dependency list twice or requested one for an unrelated run.

For a separate seven-step replay, begin with C awaiting the owner and the
others planning. The driver supplies each state change independently of the
selection in either condition.

| Change to the shared graph | Named release | Unrestricted queue |
| --- | --- | --- |
| C awaits an answer | D | Older unrelated run |
| D finishes | Wait | Older unrelated run |
| Owner answer reopens C | C | Older unrelated run |
| C finishes | A | Older unrelated run |
| A finishes | B | Older unrelated run |
| B finishes | Release | Older unrelated run |
| Release finishes | Stop | Older unrelated run |

The unrestricted queue correctly followed its own oldest-first policy. It had
no information about the one-ticket boundary. The comparison shows why the
caller must carry the goal through a handoff.

## Limits and replay

This finite enumeration measures routing given correct ticket IDs, phases
and declared dependencies. It cannot establish that a model extracts these
facts from a long request, asks a useful question, obtains a genuine answer
or acts on the selection. The driver simulates the answer by reopening C.
The study does not measure throughput, owner effort, lock contention, live
review state, arbitrary graphs or eventual completion. A cycle can block
a release indefinitely.

From the repository root, compare the output with the [recorded choices](priority.json).

```sh
python3 -B docs/paper/research/priority.py | cmp - docs/paper/research/priority.json
```
