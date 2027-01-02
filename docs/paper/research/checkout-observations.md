# How often should a worker look up a checkout?

In the original implementation, discovering which work belonged to a worker could
ask Git for every checkout once per open run. We indexed the result by branch
for one ownership decision. Separate decisions still query Git independently.

## Paired observations

Each pair starts two fresh local CLI processes on the same synthetic project.
Order alternates. Times are milliseconds, with the earlier implementation on
the left of each slash. Medians use the unrounded observations. Setup, tracing
and grading are outside these intervals. Other local checks were running.
These are repeated measures on two fixtures.

| Operation | Earlier median | Indexed median | Pairs in run order |
| --- | ---: | ---: | --- |
| Resume | 1101 | 344 | 1243.5/383.2, 1101.9/325.1, 1101.1/318.0, 1048.2/343.9, 1036.3/353.9, 1125.4/389.7, 1100.6/333.8 |
| Checkpoint preview | 1050 | 323 | 1143.3/382.1, 1119.7/304.9, 961.2/306.6, 1041.0/323.1, 1142.4/389.6, 1049.7/304.6, 1017.0/360.5 |
| Stop, foreign session | 803 | 231 | 815.8/233.7, 777.5/231.3, 803.2/229.8, 784.3/231.4, 810.3/235.9 |
| Stop, owner | 1095 | 335 | 1146.0/363.0, 1013.8/336.9, 1066.8/334.9, 1175.6/330.8, 1094.6/331.0 |
| Stop, restarted worker | 1387 | 327 | 1099.6/309.0, 1139.5/298.1, 1387.1/326.5, 1491.7/366.6, 1500.1/368.1 |

For the first two rows, a worker returned to a linked checkout with 32 open runs.
The project had 26 deferred observations and two about the current objective.
The session-start and checkpoint hooks were invoked explicitly. The checkpoint
returned a note without writing a commit. Each hook went from 36 worktree
listings to four. Outputs and the contents of 187 files matched.

The second comparison added indexing inside the stop decision. Fifteen claims
were live. A foreign session in the main checkout could stop. Both the owner and
a returning session in its linked checkout received a continuation decision.
The 15 paired responses agreed. Turn charges were checked separately.

## A failure that timing missed

In separate local checkouts, a test switched the worker to another branch
after the lookup or during preparation of the checkpoint note. In both cases
the unchecked implementation committed another branch's draft. Rechecking the
branch before staging and again after preparing the note prevented both commits.
With no switch the two implementations produced the same commit. These checks
followed the timing study. They leave a race between the final check and Git
committing. A branch check and a commit are separate operations.

The observations measure local command latency. No native host, developer
throughput or cost of asking for help was measured. The regression tests in
[resume](../../../tests/test_resume.py) and [stop](../../../tests/test_stop_continue.py)
exercise lookup counts and branch changes independently of wall time.
