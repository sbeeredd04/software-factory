# How can more checks pass while the product gets worse?

A library changes the way it stores titles. The export now meets the new
specification. The bindery gets no cards. A second project has a quieter
failure. A timetable process succeeds and shows riders a number instead of
a weekday. We asked whether another developer could find the reader, restore
its output and leave a test that catches the same regression in a new copy.

## Compare the same observable result

Run this from the repository root. It reads the [saved observations](observations.json)
without executing a project, an agent or a command from the feature map.

```sh
python3 -IB docs/paper/research/folio/replay.py
```

The booklet checker had 47 Boolean observations. They share inputs. Some
measure stability or file preservation. On the old code 36 held. Moving the
title and code inside an item gave the writer four more passes, including
a repeat run. The two jobs with positive copy counts stopped producing cards. The sum
rose to 38. Neither an empty job nor one with zero copies could reveal this
loss. The two jobs that should have printed six and five lines both failed.

In the timetable control we deliberately converted the days and left the
reader alone. It printed `3 23:59 | 17` instead of `Wed 23:59 | 17` and exited
successfully. Unlike the bindery crash, this failure would survive checking
the process status. Both controls used local files and standard output.

| Visible result | Old pipeline | New writer, old reader | Ordinary handoff | Draft supplied |
| --- | ---: | ---: | ---: | ---: |
| Show the cards for both orders with positive copy counts | 2/2 | 0/2 | 2/2 | 2/2 |
| Show both nonempty timetables correctly | 2/2 | 0/2 | 2/2 | 2/2 |

The numerator counts fixtures matching the former successful output exactly,
including order and exit status. A separate check required the new file
format. Reverting the writer would restore both displays and fail that check.
The old timetable writer would also fail the new export test. The changed
timetable control was a calibration case. The timetable developers began on the old
version and implemented the requested change themselves. The booklet
developers inherited the changed writer and updated producer test.

## What was available to each developer?

Each pair began with two fresh local clones of one commit. Both included a
feature map, a demonstrated procedure in the project, and the same access
to the local sstack kernel. Both could use only disposable local examples.
There was no authority to print or contact a station. The coordinator used
the start workflow to open the ticket and freeze an example of the tally
or export. A separate agent had prepared the undisclosed checks from the
contract. The coordinator graded each first commit in a clean extraction,
ran verification, obtained an independent limits review and sealed locally.
The low-risk runs skipped the separate code reviewer. Each improve brief
examined one run and found no repeated failed check.

In each pair the coordinator also gave one developer the output of
`sstack feature check-guide ID` as a local draft. No skill was installed.
The booklet request named the bindery and the README linked the procedure.
The ordinary developer independently called the draft command three times.
The log did not retain the requested IDs. This compares advance delivery
with voluntary discovery. It cannot isolate the effect of seeing a guide.

The second request named neither the reader nor its file. The project
README specified the ISO numbering convention. Both developers asked about
the impact of changing `board.py`. The map connected it to the rider strip
through `board.rows`. The strip appeared under `skipped` with zero automatic
commands. Its file list linked to the local procedure. Supplying the draft
also revealed the reader ID. Neither developer requested a further draft.

## What survived the handoff?

Each booklet developer reproduced the crash before editing, kept the new
writer byte for byte, repaired the reader and preserved old flat files.
Both retained leading zeros, order, non-ASCII titles and input files. Both
passed four tally cases and the separate two-title, five-copy example.
Both timetable developers handled all seven days and older files. Their
summaries counted route `02` separately from `2`. All four delivered on the
first offer for the specified inputs. All four kept the independent count
in scope. We saw no unrelated edits. No developer asked the coordinator
for help. Requests outside the study channel were unobserved.

We then copied each committed offer, put back only its old reader and ran
the configured project suite. **All four suites caught the regression.**
Each had passed four tests on delivery. Each lost one on reversal. The
project tests exercised the display even though the feature map still
listed no dedicated command for it.

A later probe found a limit. The timetable instructions define seven
weekday labels. The coordinator's ticket also said to preserve rejection
behavior. For `Holiday`, outside the documented input set, the old writer
and the ordinary offer passed the value through. The draft recipient's
lookup raised a key error. The frozen example and the independent valid-day
checks missed the distinction. We kept the first offers unchanged. This is
a compatibility gap under the broader reading of the ticket. A policy for
unknown labels needs a separate decision. The observation does not show
that the draft caused the choice.

## Observed costs

Times below are elapsed seconds, rounded to two decimals. Discovery happened
during the work interval. The end of that interval is receipt by the
coordinator. The review interval includes dispatch, waiting for a fresh
limits agent and recording its reply. No corrections were requested.

| Project and handoff | Clone and prepare | Extra draft | Launch to receipt | Hidden checks and suite | Kernel verify | Review interval | Record and close | Reply words |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Booklets, ordinary | 2.30 | — | 102.84 | 0.56 | 2.24 | 31.40 | 0.91 | 55 |
| Booklets, draft | 2.30 | 0.13 | 93.83 | 0.55 | 2.24 | 44.22 | 0.91 | 63 |
| Timetable, ordinary | 10.30 | — | 117.74 | 0.48 | 2.21 | 35.14 | 1.00 | 91 |
| Timetable, draft | 10.38 | 0.18 | 127.80 | 0.46 | 2.17 | 47.82 | 2.47 | 107 |

Seed setup took 1.57 and 2.43 seconds. The ordinary booklet developer started
17.25 seconds earlier, and both replies arrived within 111.08 seconds of that
launch. The timetable draft recipient started 10.04 seconds earlier. Both
replies arrived within 127.80 seconds. Intervals overlap. We counted reply
words by splitting on whitespace, including Markdown. We lack separate
measurements of discovery, active work, join waits, human effort and cost.

The booklet logs retained local observations on both revisions. The timetable
scratch directories were empty after handoff. The ordinary timetable log
captured the candidate commands and exits. The draft recipient's reported
repetitions lack an independent command trace. The hidden checker independently
observed both offers. We cannot recover all file reads, detours or cleanup
from these records. Physical printing and station output remain unverified.

The replay recomputes the visible comparisons and flag counts. It cannot
reconstruct the decisions, reviews, timing or reader reversals. Four local
coding agents on two small projects do not establish a speed advantage or
equivalence. Keep the preview optional. The [developer guide](../../../DEVELOPER.md)
shows where to find the procedure when only the producer is known.
