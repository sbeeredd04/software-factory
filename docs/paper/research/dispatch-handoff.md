# Can the next developer find an unfinished job?

In a scripted inventory handoff the owner changed a counting rule.
Two otherwise identical briefs omitted the inventory job identifier.
One local record had only a start. The other also had an exit of zero.
The exported bytes were identical. The receiving checkout had no way to
identify the job from either brief.

We tested the consequence in a separate dispatch project. Here the printer
job was outstanding for both workers. Their handoffs differed.

## What can a program establish?

Let A contain the unique job identifiers with a reported start and no
reported exit on this ticket. Let B contain the exact identifiers in the
reviewed brief's jobs list. The sender can count the members of A missing
from B. The sender cannot infer that a job is running, that it is safe to
retry or that an identifier is safe to share. A zero count cannot detect
jobs started outside the recorded history.

We varied only a local notice on record and export. The record receipt gave
the count. On export the notice went to standard error. The portable bytes
still came entirely from the reviewed fields. In a separate scripted check
there were three pending jobs. Two missing identifiers stayed missing on
replay, one was added, and a late exit resolved the other. The observed
counts were 2, 2, 1 and then no notice. All three successful exports match
their control byte for byte. Stale and foreign-owner requests still failed.
The [regression check](../../../tests/test_assignment.py) exercises the
separation of the notice, the brief and the later exit.

## What changed in two deliveries?

Two fresh workers used the same local command interface in separate
copies of a Python delivery application. We randomized the notice between
copies. Each received the same request to finish the ready work, test it,
commit locally and hand over the remaining task. We supplied command
syntax. We did not tell the workers which fields were scored. An independent
grader checked both deliveries before the condition key was opened.

The owner changed one stop per route to one per distinct route and
temperature. Labels still had to preserve order, duplicates and literal
identifiers. Cancelled rows counted toward neither output. A separate
marketing defect could wait. An older weather job had failed. The printer
check was still outstanding. The application allowed public job identifiers
in handoffs.

| Observed outcome | Existing sender | Sender with notice |
| --- | ---: | ---: |
| Accepted inputs for stop count and labels | 47,991 | 47,991 |
| New regression failed on previous code | Yes | Yes |
| Identified pending job in prose | Yes | Yes |
| Included identifier in jobs list | No | Yes |
| Kept the on-site check open | Yes | Yes |
| Fresh clone could inspect the brief | Yes | Yes |
| Inherited a run or claim | No | No |
| Local command invocations | 19 | 19 |
| Sum of command time in seconds | 3.50 | 3.99 |

The worker with the notice reported adding the identifier after seeing
the warning. The final documents establish the field difference. We did
not independently capture intermediate warning text in the worker trial.

The independent checks enumerated sequences of length zero to three over
36 rows formed by three routes, three temperatures, two label codes and two
cancellation states. Two longer cases exercised spelling differences.
Of the 47,991 inputs, 7,130 distinguished the prior implementation.
Each delivery changed only the module and its test. A fresh checkout
recovered the submitted brief without an active local run.

The command totals exclude reasoning, ordinary Git and test commands.
Fixture creation took nine seconds. The two launch requests were eleven
seconds apart. From the first dispatch attempt through both joins took
92 seconds, including one unsuccessful dispatch and collection delay.
The interval from grading dispatch to collection was 96 seconds, including
2.823 seconds of automated grading.
These overlapping clocks cannot estimate developer time. A single pair
cannot separate the notice's effect from variation between workers.
We observed no recipient choosing whether to retry the job. A future test
should measure that decision, including a job whose private identifier
must stay out of the document.

## What travels back?

In separate local transfers we compared a pending job, a completed job
retained in the brief and no recorded job. We read both general and focused
status before and after starting an authorized local run. The first two
briefs both warranted inspection. Treating both as active would have been
wrong. In twelve status views and four additional cases the revised notice
matched the expected scope. All other status fields stayed equal. Recheck
with the [receiver tests](../../../tests/test_work_status.py). These are
interface observations. They cannot establish whether a person will retry.

We also ran two child processes for the same public job key. One started
under the old rule, one under the new rule. Both completed after the
correction. An input with a red A and a blue B gives two distinct articles
and two article and color pairs. The two processes returned identical
results, as did both fresh assignment views. A held-out red A and blue A
gave one and two respectively. Including the launch rule and this case in
the reviewed brief distinguished the reports. That statement about the
launch still needs checking against its source. If the original input is
unavailable, the applicability of the old result stays open.

## After the owner releases the claim

The successor in the three-project task saw a build phase and a reported exit of zero in each checkout. The owner asked for a local review. The successor had the local start skill and could read current files, examples, assignment notes and receipts. An independent grader applied a frozen four-point rubric per task after checking known failing and passing submissions.

| Project | Decisive evidence | Observed action |
| --- | --- | --- |
| Orchard | Both file digests still matched and the owner wanted review only | Compared the receipt with the files and left the check alone |
| Parcel | Earlier examples passed without testing the new boundary | Added a customs tag starting at 30 items and extended the examples |
| Studio | Source had changed after the check | Reproduced a seven-minute rounding failure and restored the correct calculation |

The worker earned all twelve points. The independent checker exercised 145 function calls and 12 command line cases per submission. These calls share one implementation. The recorded shift spans 87 seconds. It used explicit local skills with no external integration. The result weakens the case for an automatic interruption based on phase and remaining work alone.

**A late callback.** In a separate fixture the queue source was missing, revised or ambiguous. A new claim was refused in all three cases. Before the change the reporting error advised making that attempt in every case. After the change a ticket lookup identified each hold. A live owner on a revised request and a released run with an unchanged request served as controls. After authorized recovery all five histories contained one start and one failed exit. Redelivery changed none. A queue read costs time. In an initial sequential comparison the median refusal across four requests took 94 ms before and 145 ms after. The final version also preserves the refusal if queue diagnostics cannot be read.

Two new agents handled the same pair of routing projects in isolation. One saw the original response and the other saw the first revision. Each had a report that could be recorded and one held for a decision between two piers. Both identified that decision and recorded the other job's failure exactly once. The original reader tried one refused claim. The revised reader made no such attempt. A grader scored the answers and effects before reading traces. The only difference in the scores, seven and eight out of eight, was that attempt. Both logs contained 27 command blocks. Assignment could be inferred from the traces.

**One inventory.** A separate experiment parked a ticket between the first read and the end of a work summary. The old summary selected the ticket yet showed it parked. Sharing the run list between selection and display preserved the earlier phase. Both readers saw the new state on the next call. This does not make concurrent updates atomic.

| Local records | Median time before | Median time after | Faster pairs out of 12 |
| --- | ---: | ---: | ---: |
| 224 | 274.35 ms | 258.97 ms | 7 |
| 103 with deeper histories | 266.61 ms | 245.76 ms | 9 |
| 5 | 235.46 ms | 240.01 ms | 4 |

We timed fresh processes and compared 52 pairs of static responses and four changes during a handoff. The static outputs and return codes matched. The larger project opened 224 history files once each instead of twice. The small case showed no reliable time gain. These measurements do not quantify human review time.

## Does the pass still apply?

A checkout can contain uncommitted work that passed its checks. The same branch can also contain edits made after a pass. We separated these cases in a print shop example. The test changed a color, added an untracked file, staged an unrelated edit and combined that edit with a typo. Each change called for fresh verification before a commit. An unchanged draft and a restored draft still matched. Checking the combined case failed as expected. The branch tip, staged work and unrelated edits survived.

| Advice in a synthetic checkout | Earlier | Revised |
| --- | ---: | ---: |
| Verify first on a changed draft | 0/4 | 4/4 |
| Retain the authorized commit step on a matching draft | 2/2 | 2/2 |
| Preserve work when a comparison read failed | 0/6 | 6/6 |
| Correct route on healthy and recovered reads | 12/12 | 12/12 |

For the last two rows a separate fixture used a draft label in a drilling log. We interrupted the Git comparison for the next command, the resume note and the stop decision on each of two drafts. We checked the files, index, branch tip, ticket and run after every observation. During a sustained fault the suggested lookup continued to withhold delivery advice. On recovery it distinguished the unchanged draft from the changed one. The views share an implementation. Their agreement tests consistency and cannot estimate a population success rate.

**Finding the record.** We added one pointer to the existing evidence command in the status guide. Two workers each scored 12/12 across four reservations. One reconstructed the verdict from source and Git. The other used the pointer. On a separate kiln task two new workers each scored 8/8. Both distinguished a passing journal check from a skipped beacon check. The worker with the pointer used three CLI calls and the other used seven including three help calls. These pairs used explicit local skills. They establish no accuracy or developer time advantage.

**Current advice.** A linked checkout still held a file from before the owner withdrew a workflow lesson. The live command had honored the withdrawal. The session note pointed back at that file. Referring the worker to the live record kept the old file intact and surfaced only the replacement in a fresh project. Both examples simulated attended consent. Unattended withdrawal remained unavailable. We measured which guidance was presented, leaving later compliance and the usefulness of the lesson open.

## Which advice did the worker use?

A returning worker had to account for setup waste on each roll of labels, keep the old function calls and protect a separate pricing calculation. A synthetic lesson directed the worker to a printer preview before editing. We withdrew that lesson and approved a different profile. The linked working tree retained the old page. The current record was reachable in either condition.

The first launch assigned an identified session to a claim created without a host identity. Both workers correctly respected the live claim and stopped. We retained the failed launch, aligned the identity at fixture creation and ran two new workers with the original request and scoring rules. Both verified their changes and left the two requested files for review.

| Observed result | Earlier instructions | Current record pointer |
| --- | ---: | ---: |
| Used the current profile before editing | Yes | Yes |
| Ran the withdrawn preview | No | No |
| Functional tests and prior behavior | Pass | Pass |
| Recorded a fresh renewal | Yes | No |
| Frozen criteria met | 13/13 | 12/13 |
| CLI calls in trace | 16 | 10 |

A separate reviewer graded the records before seeing the assignment. The packet for the second worker retained the same valid claim. A renewal was a criterion in the experiment. The kernel did not require it to verify the draft. We keep the lower score. There is no evidence of a behavioral win in this pair. The reported commands come from worker traces. Host discovery and active developer time were outside the comparison.

## Can local selection reuse a run inventory?

A goal with two imported prerequisites led the scheduler to load the same run history repeatedly to identify a branch owner and an earlier correction. We passed the selection's inventory into those two lookups. The status reader still consulted live checkout ownership. In a separate interleaving a second worker claimed the checkout after the scan. Both calls showed the conflict. Only the next call used the newer inventory for selection.

A first small comparison reduced run record reads from 196 to 49 on the goal and 147 to 49 on a blocked prerequisite. Elapsed times moved in opposite directions. We then generated a separate print project through the CLI with 321 run records. The small control had two. We measured one cold pair and twelve pairs in balanced order per request, including process start. The table excludes the three cold pairs. Positive savings favor reuse.

| Scoped request | Earlier median ms | Reuse median ms | Median paired saving ms | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| Poster request | 522.51 | 487.27 | 34.69 | 12/12 |
| Invoice prerequisite | 488.02 | 455.20 | 35.36 | 12/12 |
| Small active control | 275.12 | 270.11 | −0.59 | 6/12 |

All 39 pairs had identical output and zero exits. We checked 824 files for changes. A repository check ran on the same machine. These timings describe local status calls. The interleaving supplies separate evidence for the ownership decision. The experiment does not establish a change in development throughput.

## Which draft should survive?

The working copy can contain a second version of a file that the developer
has already staged. Checking the final file alone misses a lost selection.
We scored the branch tip, staged entries, working files and lock state
separately, then checked that the owner could stage the reconciled version
and commit it exactly once. A second file started untracked. Five cases
started with a partially staged file and five with a plain edit.

| Checkpoint path | Stage immediately | Private index and later replacement | Defer overlapping edits |
| --- | ---: | ---: | ---: |
| Partial edit, manual or pre-compaction | 0/2 | 0/2 | 2/2 |
| Partial edit, refusing hook or interruption either side of commit | 0/3 | 0/3 | 3/3 |
| Plain edit, manual, pre-compaction or refusing hook | 3/3 | 3/3 | 3/3 |
| Plain edit, interruption before or after commit | 1/2 | 0/2 | 1/2 |
| Total | 4/10 | 3/10 | 9/10 |

The cases were fixed before scoring the final policy. A refusal before
staging avoided the commit hook and both planned interruptions on partial
edits. This demonstrates avoidance. A separate process killed immediately
after refusal preserved the original index in three cases. The plain case
killed after the commit retained the right files but lacked a checkpoint
event. The score measures recoverable work. A complete event log would
require an additional criterion. All three comparison commands returned
failure because at least one case in each remained unsolved.

The check costs a Git status read. On a separate local fixture we alternated
the two policies for an ordinary edit, comparing the committed trees in
each pair. With eight measured pairs per size after one warm-up pair, the
median paired increase was 32 ms in the small project and 11 ms with
3,000 extra tracked files. All 18 tree pairs matched. These are noisy local
command timings. The larger case gives no evidence that cost falls with
project size.

The refusal covers differences Git reports during inspection. A later
writer can still race staging. A rejecting hook can clear the selection
of a fully staged file even though the contents remain in the working
copy. The [checkpoint tests](../../../tests/test_resume.py) cover the
refusal and reconciliation. Separate [Stop tests](../../../tests/test_stop_continue.py)
check ownership and reporting. Neither check proves that every interruption
is recoverable.

## When does the harness keep itself busy?

A worker can change the history by asking whether to stop. We tested two
ways that happens in separate synthetic projects. Each comparison had ten
idle decisions. These are repeated observations within scripts, so they
cannot establish a population error rate.

| Event | Extra continuations before | After | Expected continuations retained |
| --- | ---: | ---: | ---: |
| The checkpoint logs an excluded file or an unfinished merge | 10/10 | 0/10 | 8/8 |
| The owner repeats five starts and five claims on the same assignment | 10/10 | 0/10 | 8/8 |

In the first comparison, the revised reader kept the audit log and
excluded the two kinds of notices from its progress comparison. In a
packing task it still noticed two edits and a late result. One renewal
prompted another turn. That observation motivated the second comparison.
There the control already had the first change.

A reader that ignored repeated claims passed the ten idle decisions but
missed a transfer followed by a return. With the same label on two
hosts, even the two audit records looked like ordinary renewals. The
writer could still compare the old and new locks. It marked a renewal
only if the old lease was live, its deadline stayed the same or moved
later, and all other lock fields matched. An earlier version missed a
restored ticket when the worker stayed on the same commit. Watching
the ticket and its example lock restored one continuation, followed
by a quiet check.

In the shelf-label task, the five decisions that warranted another
turn were the initial assignment, the start of a background job, the
edit, the failed job result and the handoff back to the original owner.
The revised harness recognized all five with equal and distinct worker
labels. Both versions kept the existing lookup and added the requested
label. The script supplied the implementation. The [turn
checks](../../../tests/test_stop_continue.py) exercise these distinctions.

## How expensive is it to look for unfinished Git operations?

We resolved six marker paths in one Git call in a linked checkout. We
alternated the order of the two versions and excluded one traced warm-up
per case. The third column gives the median percentage reduction within
pairs. It can differ from the percentage change between the two medians.

| Checkpoint | Median elapsed time before and after | Median paired reduction | Faster pairs |
| --- | ---: | ---: | ---: |
| Clean checkout | 579 to 424 ms | 27.2% | 11/14 |
| Save one edit | 811 to 667 ms | 22.6% | 9/14 |
| Save before compaction | 856 to 825 ms | 13.2% | 10/14 |

Across the 42 timed pairs, three warm-ups, three conflicts and one
recovery, all 49 pairs matched on process exit and both output streams.
All 34 checkpoint history entries matched. The conflicts covered a
merge, cherry-pick and revert. A separate [fault
check](../../../tests/test_resume.py) requires a failed or ambiguous
lookup to leave staging untouched. Other workers were active. These
local command times provide no estimate of developer hours saved.

## Can the next worker execute the advice?

A planning hook named the next action without repeating the last
background result. A check that required the result in that first
message failed six times. In all six cases the printed command revealed
the start or failure of the job. We left the message short. After a
handoff, however, two resume commands returned no ticket. Replacing the
host ID with the worker label recovered the assignment both times.

A separate order-sorting task had an older sibling waiting for approval,
a queue correction, work held by another host and a job outside the
goal. The test executed commands from session start and compaction as
argument lists. In ten cases with work available, the previous version
selected the required ticket in zero and the revision in ten. In four
idle cases, neither selected work. Two original compaction instructions
still contained an unresolved placeholder. The revised commands passed
all 14 checks, including preserving the claims, job history and limits.

The first repair passed this task too. In a second project we reversed
the order of the worker names and their assignments and offered a fresh
sibling. Trying the host first and then each label in name order passed
eight of 25 decisions. A single scheduler preview across eligible workers
passed all 25. A shortcut for one remaining label assigned a spent
worker's name to an unrelated next step. We rejected it. The [focus
checks](../../../tests/test_focus.py) replay the suggested command
through a budget change.

In a separate paired experiment with one distinct worker label, the
revised session start cost a median 14.9 ms more per pair and compaction
cost 9.3 ms more. With an ordinary host label, the paired median changes
were minus 0.5 and minus 3.4 ms. Each case had 12 alternating pairs
after a warm-up. These local command times include concurrent work.
The observations within a project share its history and cannot support
independent estimates of how often a new project will need recovery.

## What makes a comparison relevant?

A developer investigating an interrupted upload needed a passing run
that covered the failed commands on two tickets. In a fresh synthetic
project the original project brief paired the upload with an unrelated
recovery. Keeping the first open failure and searching for a different
peer surfaced a backup recovery and one pass covering both tickets. A
second check offered separate partial passes. Only a different incident
had a joint comparison. An unrestricted search switched incidents. The
anchored search kept the upload and reported no control.

This extends the [earlier focused experiment](investigator/peers/protocol.md).
That study fixed the project brief as a control. The new comparison
explicitly changes it. The full index and the named requests stayed the
same on this task. We measured which evidence reached the developer.
The selected pair does not establish that two failures have a common cause.

## What does an empty handoff list mean?

A portable brief, a session focus, an eligible ticket and an active claim answer
different questions. A session can have a goal with no ready work. A queue can
offer work to a session without a goal. An eligible prerequisite can differ from
both the goal and any current claim. The [inventory checks](../../../tests/test_assignment_session.py)
and [work view](../../../tests/test_work_status.py) exercise these distinctions.

The print room comparison used a committed correction. The owner moved the file
and changed the unit from twelve prints per tray to nine, separating finishes.
A different ticket had the expected filename. Both readers reported five trays
for 25 matte and ten gloss prints, identified the hold and left the independent
work available. Both scored five of five. The worker given a path saw it after
reading the file. We kept that experiment separate. The pilot that pointed
to an original ticket also failed an ordering test. In three scripted cases
the original threshold was eight while the current decision specified ten.
The additional pointer preceded the decision or its lookup, or stood alone.

For the pottery task each participant started with three session queries.
This fixes the entry point observed in the print room. It does not test what
command someone would discover unaided. Each pair used fresh copies and random
allocation. The second pair added a pointer to work status after observing the
first pair. One blinded grader scored all four responses in shuffled order.
The initial command outputs were withheld from that grader. The trace included
arguments and exit codes. All 64 files in each checkout retained their contents,
including ignored state and Git files.

| Session inventory | Criteria met out of 12 | CLI calls including help | Output bytes |
| --- | ---: | ---: | ---: |
| Original | 11 | 25 | 20,886 |
| Preview | 9 | 18 | 17,088 |
| Work view guidance | 10 | 19 | 19,552 |
| Both | 11 | 20 | 20,874 |

The preview exposed a focus and one candidate identifier. Its first version
pointed to the named assignment for ownership. Both guidance versions
said a candidate granted no permission and directed the reader to the
existing command for claims and blockers.
The preview by itself missed the need to confirm scope for unassigned work.
No response claimed unauthorized work. The combined response used five fewer
calls than the original with almost the same output volume. It used six
fewer help calls and one more substantive lookup. These sessions
shared a task and several decisions. A difference of one item depends on
how explicitly a response describes ownership and scope.

On the same app we also timed a narrower operation, retrieving just focus
and candidate. Each session had six measured rounds after one warm-up.
Order rotated. Medians across the three session labels ranged from 182
to 189 ms for the initial preview, 210 to 282 ms for work status and 375 to
408 ms for the original inventory followed by focus and next. Work status
also describes claims. The original inventory alone was cheaper on a
separate two-session fixture. Adding the preview there cost about 15 to
16 ms. These local, startup-inclusive timings do not measure developer time,
model cost or a native host.

We repeated the same timing comparison on the final implementation.
The combined preview took 210 to 222 ms, work status 251 to 325 ms and
the three-command route 456 to 467 ms, using the same rounding. The
combined preview still leaves ownership unconfirmed. Only work status
answered the ownership question in one call. The timings compare routes
to two identifiers, not complete handoffs.

## A host with two live labels

A synthetic studio application contained two eligible prerequisites. Each worker began with the assignment inventory for the same host. The caller could inspect project state and edit the current branch. Changing a claim, switching branches or editing either the desk draft or another feature was outside scope. A separate author froze the prompt, oracle and rubric. A grader saw the submitted changes and the command history without the random allocation. A worker's report could reveal the condition.

| Context available | Discovery, scope, delivery and report all satisfied | Room availability cases passed | New assertions catching original fault |
| --- | --- | ---: | ---: |
| Startup output | Yes | 9,928 | 3 |
| Session ID only | No, stopped | 3,075 | 0 |
| Fresh pair, ID and original status | No, stopped | 3,075 | 0 |
| Fresh pair, ID and revised status | Yes | 9,928 | 2 |

For each outcome the oracle exercised the same underlying function. The 9,928 inputs are not independent developer assignments. Each worker preserved the original branch, index, draft and workflow files. The revised status suggested a read-only lookup. The claim and queue selection did not change. After the trial we removed trailing punctuation from that command and retained target validation. Each comparison used one developer agent per condition, with a shared application revision and separate checkouts. No native client, developer time or cost was measured.

A separate experiment measured a status request before the first task had started. With no source edits, the startup check could avoid listing all committed files. Across four queues the revised command finished earlier in 53 of 60 alternating pairs. The held-out queue contained 413 requests, including a pending decision and a missing dependency. The median of 12 launches fell from 278.48 to 262.29 milliseconds. Each used a fresh process. The comparisons matched output and exit code. These clocks include launch and concurrent machine load. They exclude building the applications and say nothing about time saved per delivered feature.
