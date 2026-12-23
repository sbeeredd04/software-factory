# Counts that belong to no experiment

Added up afterwards from saved runs. Nobody predicted them. The [paper](README.md) calls them "counted afterwards" or names the benchmark. The script and the rows behind the first three tables are not public yet.

## Wrong runs by length of request

All 1,710 valid runs of the small bench from 11 to 13 December 2026: an early sstack, Claude Sonnet 5.5. For sstack only the runs that its kernel marked done.

| Request | sstack, marked done | Plain Claude Code |
| --- | --- | --- |
| One line | 205 of 314 wrong (65%) | 83 of 148 (56%) |
| A paragraph | 138 of 290 (48%) | 62 of 144 (43%) |
| Full specification | 3 of 265 (1%) | 0 of 108 |

Two hidden tests could not pass for any patch, because they read a README that the grader does not copy. Runs that fail nothing else count as right here. As graded the shares were 68, 53 and 6% and 58, 49 and 6%.

Over all four arms 1,226 of these runs had a short request, and 664 of them were graded wrong. In 483 (73%) the patch missed only points that the request leaves out and the project does not show.

## Where the unwanted limit stood on the list (H50)

45 commits had each added a limit that was later taken out as unwanted. A reader listed the limits of each commit.

| | On the first line | In the first three |
| --- | --- | --- |
| The reader's order | 30 of 45 | 38 of 45 |
| The same lines in a random order, expected | 17.5 | 32.5 |

## The labels of the field study (H46)

The sessions that labelled the 2,447 messages had a message in front of them that was not part of the task. 489 messages were labelled three times: by the first labeller, whose labels stand behind every count of H46, by a second one, and later by a third without that message.

| | Corrections among the 489 | Agrees with the third on "is a correction" |
| --- | --- | --- |
| First labeller, used for H46 | 115 | 90%, kappa 0.71 |
| Second labeller | 101 | 95%, kappa 0.85 |
| Third, without the message | 104 | |

So the 19% of H46 may be a tenth too high. The messages and the labels stay private.

## Public benchmarks and small new projects

Early versions of sstack, Claude Sonnet 5.5, tasks that are fully written down. The last column names a folder or file on the research branch `feat/factory-lab-losses`, under `bench/swe-pro/results/`.

| | sstack | Plain Claude Code | pstack | Cost of sstack against plain | Source |
| --- | --- | --- | --- | --- | --- |
| SWE-bench Pro, pilot | 9 of 10 | 9 of 10 | | 5.0 times | `pilot` |
| 51 hard tasks of it, first run | 36 of 46 | 38 of 46 | | 3.6 times | `hard51` |
| The same 51, second run | 39 of 51 | 36 of 51 | 38 of 51 | 1.7 times | `quality3-r1-forensics` |
| New small projects | 12 of 12 | 12 of 12 | 12 of 12 | 3.2 times | `quality3/greenfield-r1.md` |

The paired difference of the first run, over the 45 tasks that both arms finished, is -2.2 percentage points (-15 to +11).
