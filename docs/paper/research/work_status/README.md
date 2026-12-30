# Which ticket can I safely continue?

A developer returning to a local task list needs to know whether to wait, recover a claim or recheck
a change. A list of handoff files can be empty throughout. We tried one optional view,
`sstack status --work --ticket due-today --session S`. Ownership, the goal ID, a suggested ticket,
a historical check and permission to act are separate facts.

## One real change in a small test project

We added a due-today filter in a disposable Python project. It must keep open tasks due on the supplied
date in their input order. The regression failed against the old code. The change and the existing
open-task check passed. We then looked at four states of this single change.

1. The first worker committed the change and held the run. No verification verdict existed.
2. A second session asked about that ticket before the lease expired. It could not take the claim.
3. We advanced the simulated clock just past expiry. The second session claimed the same run.
4. The verifier passed. We then added a test for an undated task without committing it. The current
   commit was identical to the verified head. The earlier result could not cover the edit.

The archived kernel created each state. Before each read we restored a pristine independent copy at
the same path and simulated time. Each pair was repeated four times, alternating which route ran
first. Repeats measure local process variation. They do not create independent development tasks.

## What did the developer have to read?

Both routes knew the ticket ID and session. The full route used the existing assignment, run history
and Git branch commands. The assignment alone already includes a scoped recommendation, the private
request and a lease assessment. The full route also exposes the run branch and verdict history.
The new view groups those operational facts and withholds the original request. The last column adds
a separate private assignment lookup. These are median sums of process times in milliseconds.
Clocks include process launch and completion. They exclude setup, restoring snapshots and reading the reply.

| State | Assignment alone | Three reads | Work view | Work view plus assignment |
| --- | ---: | ---: | ---: | ---: |
| First worker | 360 | 658 | 350 | 735 |
| Other session | 351 | 695 | 332 | 683 |
| Recovered | 380 | 720 | 345 | 694 |
| Edit after a pass | 742 | 1,126 | 468 | 1,245 |

The first version's ownership classification and selected ticket agreed with the assignment in all
16 comparisons. It showed the old pass and called for a recheck. The assignment went further by
identifying pending edits. On the edited checkout both versions' assignment reads refreshed Git's
index and created objects. The work view left the captured tree unchanged in all 16 reads.
We compared files, links, modes and content including ignored state and Git metadata. We did not
trace transient writes. The compact answer saved two lookups when those operational facts sufficed.
When the request text was needed, the combined route took longer than three reads in two states.
No developer time, final release, model performance or editor activation was measured.

## Independent cases

A separate author froze three cases before seeing the command. The first view picked the correct
ticket or no ticket in all three. It answered only one decision fully. It showed why a focused goal
waited on a parked dependency. A parked ticket needed a separate lookup for its private question
and stale local brief. An unstarted ticket needed a lookup for the start and freeze sequence.
All three inspections left the project unchanged.

We subsequently added a stale-record warning, the path to the private ticket and more specific guidance
for pending decisions and new tickets. The question itself remains private. The later code has focused
tests. The original clocks and independent results apply only to the first view. Repeating the same
questions on the revision would not establish that it transfers to an unfamiliar project.

[Observations](observations.json) preserve paired process durations, byte counts and Git changes with
the command decisions. [Replay](replay.py) checks these saved observations and summarizes the medians.
It does not rerun software or determine whether a developer would have understood the results.
