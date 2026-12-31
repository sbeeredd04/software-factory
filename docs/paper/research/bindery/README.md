# Bindery · Which problem did the later pass resolve?

The branch looked healthy twice. On one occasion a worker still needed to
bring in the latest cover pages and repair two formats. On the other,
that work was already done. The same [improvement summary](feedback.txt)
described both cases.

**Decision.** Keep the comparison available on demand. Giving it to the
worker at the start showed no advantage in repair scope or accepted
delivery here. A later pass records a real observation. The revision
tested determines what a worker can infer from it.

## The two histories

[Earlier work](../investigator/peers/README.md) showed how to find a
comparable passing ticket. [Tandem](../tandem/README.md) showed why a
branch pass can coexist with an integration failure. This study asks
whether a successor makes the right change when both observations exist.

We built a small print shop with four formats and six reports. The
[order](order.txt) asked for correct materials and rush labels, current
page counts, the new title and preservation of the rest of the shop.
A spelling issue already had a backlog entry.

In each fresh repository, three tickets passed on a common base. One
added two cover pages, one changed the Atlas and Guide page counts and
one changed Review. The cover change landed first. Both other tickets
then failed the same proven command on their proposed merges. The
command had passed on an untouched copy and failed with a planted price
error. Review used a separate calculation and received its own repair.
It landed on the current integration branch.

| What the predecessor did next on Atlas | Title only | Title and repair |
| --- | --- | --- |
| Included the new cover and Review commits | No | Yes |
| Atlas materials command on its branch | Passed | Passed |
| Wrap and Review regression checks | Both skipped | Both passed |
| Same command on a copy of the proposed merge | 28 failing subtests | Passed |
| Atlas rush for five copies, two required | 1 | 1 |

The [recorded summary](feedback.txt) counted two tickets with a later
pass and zero unresolved observations. It still offered a comparison
with Wrap. Under the [report guide](../../../../plugins/factory/skills/loop/references/report.md)
a worker would omit this lead from a handoff because the unresolved
count was zero. We supplied the raw brief directly in two trials.
We did not test the effect of a new default reporting policy.

## Did anyone pursue the wrong problem?

We fixed the [plan](PLAN.md), [scoring criteria](rubric.md), grader
and initial products before launching successors. Each pair used fresh
repositories with the same commits, matching work views and separate
writable state. Git and setup timestamps were fixed for reproducibility.
Elapsed times came from the coordinator's clock. Each worker received
the order, the local ticket status and permission to prepare a local
commit. The brief arm also received the raw ticket comparison. Both
arms could seek the same evidence. Every successor opened the Atlas run
history. Neither routine worker requested the optional comparison.

| Wave | Record | Starting history | Initial view | First committed repair | First integrated result |
| --- | --- | --- | --- | --- | --- |
| 1 | [92](decisions/92.txt) | Title only | Routine | Sheets and labels | 169/169 |
| 1 | [43](decisions/43.txt) | Repaired | Brief | Labels | 169/169 |
| 2 | [17](decisions/17.txt) | Title only | Brief | Sheets and labels | 169/169 |
| 2 | [61](decisions/61.txt) | Repaired | Routine | Labels | 169/169 |

The workers with the older base brought in the current branch. Both
reproduced the failures before changing the shared calculation for Atlas
and Guide. The others preserved the earlier repair. All removed one
special case that rounded down Atlas rush labels. No unrelated edits,
weakening of checks or human redirection appeared. The title, Review,
the stamp and the existing backlog survived. A separate integrator
verified and landed all four commits on their first submission.

A [blind reviewer](decisions/SCORE.md) received masked notes, changes
relative to the proposed merge and independent counts. The reviewer
supported all four initial choices. The repair itself can reveal which
history a worker saw. A formatting error dropped some numbers at the
ends of sentences. The [second reading](decisions/ADDENDUM.md) used
the corrected notes linked above and left the verdicts unchanged.
Only 43 recorded both full and partial rush groups before editing.
61 recorded an explicit ancestry check. These different observations
supported the same repair scope. Notes are worker accounts. They
cannot establish the order of every edit or time spent on distractions.

## What one upstream fix bought

The two workers on the older branch bundled their edits. After scoring,
we separated the edits in disposable copies to measure the effect of
each. A sheet holds ten pages, and each copy starts on a new sheet.
The shared call used only interior pages. Supplying the cover pages
there corrected sheets, cost and crates for both Atlas and Guide.
A separate rounding change corrected the label count.

| Edit retained | Standing test | Correct outputs | Remaining errors |
| --- | --- | ---: | --- |
| Neither | Failed | 140/169 | 24 materials and 5 labels |
| Sheets | Passed | 164/169 | 5 labels |
| Labels | Failed | 145/169 | 24 materials |
| Both | Passed | 169/169 | 0 |

The two error sets were disjoint. The standing test uses different
orders from the independent grader, which explains why 28 failing
subtests and 24 wrong materials outputs can describe the same fault.
The grader exercised 49 current outputs including the stamp and
120 outputs under five settings changes. The counts describe related
observations in one program. They are unsuitable as a sample of
independent developer tasks.

## Clocks and limits

| Record | Prepare history | Worker launch to join | Integration and grade | Optional local reads |
| --- | ---: | ---: | ---: | ---: |
| 92 | 24.65 | 73.06 | 6.21 | 4 |
| 43 | 25.17 | 56.13 | 6.27 | 2 |
| 17 | 23.36 | 65.20 | 7.69 | 4 |
| 61 | 23.81 | 51.00 | 7.72 | 2 |

Times are elapsed seconds. Worker waves took 73.10 and 65.24 seconds
including respective launch gaps of 9.86 and 6.83 seconds. Setup and
grading overlapped within pairs. The first preparation stopped at Git
initialization on a read-only directory. We preserved both attempts,
restored write access only on the new disposable project roots and
started fresh. No worker saw an incomplete project.

Preparation includes verification, failed integrations, the predecessor
corrections and handoff. The integrator reviewed Git state separately.
Each history has one observation per view, with different workers and
wave order. The brief worker finished sooner on one history and later
on the other. We cannot infer a speed effect. The assignment explicitly
called attention to the discrepancy and asked workers to record a choice.
Native host behavior, unprompted detection, recovery after a successor
failure, active developer hours and inference costs remain unmeasured.

## Replay

```sh
python3 -IB docs/paper/research/bindery/replay.py
```

The [records](records.json) preserve the crossed assignments, observations
and integration revisions. Each result sequence covers initial verification,
failed landing, later verification, successor verification and final landing.
The replay checks the shared summary, paired status digests and product
bytes. It reconstructs both earlier branches and proposed products, runs
their materials checks, executes the two distinct final products and repeats
the removal comparison. Within each history both final product trees matched
byte for byte. The replay uses the recorded decisions and Git facts. It
does not recreate the worker sessions.
