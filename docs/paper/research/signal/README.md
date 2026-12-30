# Signal · When would one more turn help?

A film archive asks for an index and a comparison with a conservator's proof. The proof is
late. Should the worker continue? Before it has written the regression tests, yes. After the
tests pass, it needs the proof. The local hook allowed a stop at both points. A second reader
saw no new evidence at either point. Both missed the first opportunity.

**Decision. Reject the proposed stopping rule.** It agreed with the scripted owner on 19 of
26 decisions, up from 16. An instruction to continue every time would also agree on 19. That
instruction would request seven needless turns. The proposal would miss six useful opportunities
and request one needless turn. The error costs need not be equal.

## How we tested it

We used real Git checkouts and the local sstack kernel with synthetic Stop events. The
[first project](first.py) corrected two alarm thresholds and rebuilt a report. We froze
the [candidate](candidate.py), [plan](PLAN.md), [rubric](RUBRIC.md) and [scorer](score.py)
before another agent designed the [archive project](external.py). The archive author received
the desired classes of events, including independent work while waiting. The application, data,
tool and sequence were new. This tests one unfamiliar application of a known problem.

The owner is simulated. An independent agent labeled each step using the request, policy
and observations through that step, before either result was available. The labeler received
each ordered account together and was instructed to consider only the prefix. A second reader
independently matched all 26 [first](first-labels.json) and [archive](external-labels.json)
decisions. The [review](review.json) contains reasons. Agreement on these scripts cannot
establish developer preferences.

Each checkout had an attended build, one live claim and a fixed clock for the simulated
session. We sent one initial Stop, then a follow-up after every event with the continuation
flag set. A block requests another turn. Allowing a stop need not end any actual session.
The [driver](runner.py) continued the script regardless. This measures decisions at fixed
points. It cannot establish the path either policy would cause.

The existing hook compares Git state and metadata including the size and modification time
of dirty files. In parallel with that decision, the proposed rule compared the bytes of **all**
explicitly trusted application files, a set of recorded observations for the criterion and
terminal job records. It requested continuation on a change to any of these. It had no access
to the owner labels. Its file list included the application dependency beyond the named
source. The researcher supplied that list. No automatic dependency discovery was tested.
A new job alone did not count. An unknown result fell back to the original request. The
reader ran immediately before the hook and never wrote its cache or altered a request.
No native editor, background worker, billing system or real external service was involved.

## What changed

| Project | Decision source | Agreed | Missed useful work | Requested extra turn |
| --- | --- | ---: | ---: | ---: |
| Pump monitor | Existing | 6 | 4 | 2 |
| Pump monitor | Proposed | 8 | 3 | 1 |
| Film archive, held out | Existing | 10 | 4 | 0 |
| Film archive, held out | Proposed | 11 | 3 | 0 |

All 26 rows were scorable. Neither method abstained on these valid inputs.
The proposal corrected five decisions and lost two that the existing hook got right.

- **Two newly recorded findings.** Both projects ran a counterexample without editing
  source. The worker recorded it against the active criterion. The reader noticed each
  new refutation. The current hook did not ask to continue.
- **Two dependencies.** Each project edited an already changed helper, preserving its
  size and modification time. The pump limit changed from 81 to 80. The archive used
  numeric reel identity so padded aliases could match. The reader detected both.
- **One wait.** The pump owner wanted one request for approval. The reader correctly
  proposed waiting after submission. Both methods requested a turn after approval even
  though the owner said to stop. In the archive a receipt did enable a required comparison.
- **Two losses.** The tools regenerated identical reports before either defect was fixed.
  The hook requested another turn in both projects. The reader proposed stopping in both.
  An unchanged output can be evidence that the requested behavior is still missing.

A room number and a staff credit also changed. Both decisions to continue were correct
because product work remained. Neither change established progress. The score concerns
whether an authorized next action existed, regardless of the reason the hook selected it.

## A finite limit on what these signals can tell us

Group the rows by just the original request bit and the reader's reason. Only three of
the six observed groups contain both judgments.

| Hook requested continuation | Reader saw | Useful | Extra | Minimum mistakes |
| --- | --- | ---: | ---: | ---: |
| No | No change in the selected evidence | 4 | 5 | 4 |
| Yes | No change in the selected evidence | 2 | 1 | 1 |
| Yes | A terminal receipt | 1 | 1 | 1 |

A deterministic rule restricted to those two fields must choose the same action for every
row of a group. It loses at least the minority count. Choosing each majority attains that
bound. [Enumeration](replay.py) of all 64 rules confirms at least **six errors on these
26 rows**. This calculation and the always-continue comparison followed the trials. The
bound applies to one fixed mapping of those two signals. It says nothing about methods
that can also see open work, the owner policy, task history or test results.

## Cost and failure conditions

We primed the hook in separate fresh checkouts of the pump project. Each pair measured a
real local CLI call and another call followed by the in-process observer. Order alternated
over 30 pairs per size. The hook allowed a stop in both arms throughout. Time differences
are signed within pairs. We sorted the differences and used the 29th for the 95th percentile.

| Initial tracked files | Baseline median / p95 ms | Combined median / p95 ms | Paired addition median / p95 / max ms | Direct reads per observation |
| ---: | ---: | ---: | ---: | ---: |
| 5 | 227.48 / 238.68 | 236.75 / 255.32 | 10.75 / 24.47 / 25.52 | 7 files, 2,479 bytes |
| 2,053 | 243.38 / 267.47 | 252.33 / 271.50 | 10.50 / 24.85 / 98.89 | 39 files, 264,623 bytes |

The larger checkout added 2,048 files of 8 KiB. Only 32 of them were dirty and added to the
trusted inputs. Times include Git and CLI overhead and local scheduling noise. Byte counts
include direct application, claim and run reads, excluding interpreter and Git I/O. The 50 ms
p95 and 1 MiB direct read targets held in the timing sample, with zero cap hits. They are
not worst-case guarantees. The behavior criterion failed on the pump owner's stop instruction.

Independent [boundary checks](guard.py) used scratch files and simulated state. The
[saved observations](boundaries.json) include 23 cases on Python 3.11. Missing, unreadable,
unstable, over-budget and linked files gave unknown in the ordinary cases. The observer
accepted a malformed lease date, missed a note when both metadata checks were simulated
as invisible and raised an exception on a cyclic link. These are failures of the proposed
reader, outside the scored histories. Link resolution can inspect metadata. No linked
target content was opened in the tested cases. Keep this prototype in the research folder.
It assumes trusted, single-writer test data and must never grant permission or stop a worker.

[Clocks](clocks.json) include coordinator joins. From the end of initial orientation to
first dispatch was 299.39 seconds, including preparation, isolated setup and labeling.
The two dispatches were 7.11 seconds apart. Both results had been collected by 343.11
seconds. The local trials took about six and five seconds including checkout setup of
1.97 and 1.44 seconds. Timing runs took about 16 and 18 seconds including setup and priming
of 1.95 and 2.90 seconds. Review overlapped the timing runs. The last recorded join was at
406.20 seconds. The driver used machine clocks. Initial discovery, later release checks,
writing, model cost and active developer time are outside those figures.

## Recount without launching a worker

Run `python3 -B replay.py` from this folder with Python 3.11 or later. It recomputes row
scores, paired differences, finite bounds and timing summaries from the [saved observations](observations.json).
The original checked application files and run records were disposable. The study scripts
recreate the cases. The saved decisions cannot independently attest to the original disk
state. [The timing code](costs.py) includes both orders. Two reviewers reproduced an isolation problem after measurement.
An inherited Git setting could select the caller's repository or index. The optional driver
now filters inherited Git settings for commands and for the frozen reader's branch lookup.
Run it in its own single-threaded process. The reader itself is unchanged. The archived
timings predate this wrapper repair. We did not run the histories or timings again.
