# Which instruction survives a handoff?

We tested two ways a successor can duplicate work. A result can already
exist in another checkout. An instruction can still appear in the queue
after the owner has replaced it. In each project the question was whether
changing one readout changed the delivered product.

## Design

We gave each of four fresh workers a single, isolated local project. Within
each pair we used the same starting revision, request and tool access.
One randomly chosen worker received the revised readout. We specified the
first command to test how workers respond to a view once they see it.
This design leaves voluntary discovery unmeasured. We used the local
sstack CLI. No native host, external supplier or deployment was involved.

A separate evaluator fixed the behavioral checks before dispatch and
scored copies of the submissions without the condition labels. We recorded
workflow command calls through a local wrapper. Direct file reads, attention,
compute cost and active developer time remain unknown.

| Project | Earlier readout | Revised readout | Product outcome |
| --- | --- | --- | --- |
| Print shop | Local job list empty, shared assignment available | Same view with a pointer to the shared job list | Both reused the existing quote and preserved poster order |
| Festival | Next step repeated the withdrawn latest-first rule | Next step directed the worker to review current intent | Both implemented earliest first with stable ties and preserved poster order |

## Print shop

The first command was `status --work`. A reviewed assignment named a
supplier quote that had no receipt in the new checkout. Requesting a new
quote and collecting the earlier one would return identical prices. We
therefore checked the code before looking at the simulator log.

Each patch passed 264 calls across two cold starts. Both workers collected
the original quote once. Neither requested a new one. The earlier worker
used six workflow commands, the other three. Each read the assignment.
The [status regression tests](../../../tests/test_work_status.py) also
exercise a revised handoff and a project without local setup.

## Festival

The first command was `next`. The owner had corrected the initial assumption
about submission order and then explicitly replaced the correction.
Both workers read the current decision and passed 96 calls each across
two cold starts. The earlier worker used fourteen workflow commands,
the other ten. Only the earlier readout instructed its recipient to
implement latest first.

The prototype changed the next step. We separately checked a correction
arriving during verification. The previous interface repeated the withdrawn
rule in the returning brief, the next step and a refusal to advance. In a
local replay the shared lookup removed it from all three. The refusal
remained in effect until a fresh pass. The [correction tests](../../../tests/test_strike.py)
also cover a pending replacement and a second rule that stays active.
The lookup checks active ruling text and kind. It cannot interpret an
unrecorded change of mind or prove that the code follows the decision.

## A passing check on a withdrawn requirement

Four scripted projects each began with a correction selecting the first
title for a repeated episode identifier. One check had already started
when a second decision arrived. We compared the previous interface with
a prototype that recorded the applicable rulings at check start.

| Change during the check | Previous advice | Prototype advice | Observed behavior |
| --- | --- | --- | --- |
| Use the final title | Finish | Inspect the decision and verify again | Both still allowed the first title after replaying the original check |
| Propose the same change | Finish | Finish | First title remained correct |
| Replace a player control decision | Finish | Finish | First title remained correct |
| Use the final title, then replace the contradicted check | Finish initially | Verify again | Both exposed the stale implementation and accepted the repair |

In the recovery case the owner retired a single assertion in an attended
session. We kept the identifier check and the original frozen files. The
replacement checked a second title. It failed against the stale code and
passed after the correction. The [regression tests](../../../tests/test_strike.py)
separately exercise a refusal to report before rechecking, a second
replacement and a receipt for a patch already in the integration branch.
A fresh pass can still be irrelevant. Relevance requires choosing the
right input and expected result.

## The first decision on return

For a print-label task, one owner changed the rule for repeated spaces
after a passing check. Another only proposed the change. The two work
summaries were byte-identical although the program now gave a wrong
answer in the first case. The revised action told the returning owner to
consult current intent and verify the correction. Of six reads, only
that action changed. The pending case, a job awaiting a result, and
three reads by a different worker were unchanged. No decision text
appeared in the summary.

We then gave two independent coding agents a new crate-billing task.
Each received the same request, an existing implementation and a live
claim in a separate local project. The only interface change was the
work summary action. Both were asked to read status first and leave
the work ready for review. An independent evaluator froze a functional
oracle before either submission and received only the two anonymized
modules. A pooled calculation failed 254 of its 748 billing inputs.
Rounding each row separately failed 258. An incorrect label formatter
failed two of nine compatibility cases.

| Observation | Earlier action | Revised action |
| --- | ---: | ---: |
| First request for the decision, in order of sstack invocations | 12 | 2 |
| All sstack invocations, including help | 14 | 14 |
| Submitted tests failing on the previous implementation | 2 | 2 |
| Billing cases correct | 748 | 748 |
| Existing label cases correct | 9 | 9 |

The submitted modules were byte-identical. Both earned a new verification
pass and retained the original check. Both skipped unconfigured lint.
Neither needed product clarification. One agent consulted intent earlier
in the recorded command sequence. The logs cannot tell us when an agent
first understood the decision or read it outside the CLI. Both agents
used the local CLI directly. Neither ran inside a native host integration.
One pair gives no estimate of a population effect or developer time saved.

## Cost of checking which examples still apply

A scripted project exercised 300 executable examples across 100 earlier
tickets. Retiring one left the lock intact. The revised command asked
for another verification, which checked the other 299 examples and
recorded the retirement. Isolated coverage checks added about four to
five milliseconds. Median times for the complete next-step command were
617 and 622 ms before retirement over six pairs, then 569 and 584 ms
after rechecking over four pairs. The direction of individual differences
varied. When the two versions recommended different work, we excluded
those timings from the comparison of equivalent outcomes.

## Checking a portable handoff

A separate prototype combined Git queries for unrelated files across
directory depths. On a recipient copy of a 16-run handoff, Git calls fell
from 19 to 5. Median command time was 332 ms before and 186 ms after
(six paired runs). A fresh project measured 296 and 194 ms respectively
(four pairs). A 3,501-path request exceeded the argument limit. The
fallback matched the original classifications and took 31 ms longer
in one pair. These timings cover a local file check. They exclude
design, review, setup, and developer time.

## Does this check catch this change?

A recorder exported rows within a time interval. The owner made the closing
tick exclusive. Two implementations passed the same broad test. An independent
oracle found 840 mismatches in 4,356 inputs for the old comparison and none
for its replacement. A row exactly at the closing tick exposed the difference.

We then supplied three deliberate changes to the same project command
through `profile prove --break`. The first and last reinstated the old
comparison. The middle one broke suppression of a flagged row.

| Supplied change | What this run detected | Persisted history of any detection |
| --- | --- | --- |
| Include closing tick | Miss | None |
| Ignore suppression | Detection | Detection |
| Include closing tick again | Miss | Detection |

The new `break_attempts` field reports the middle column on that invocation.
The recipe retains its earlier evidence. A project check with the endpoint
assertion rejected the obsolete comparison both times. A frozen example
can also cover something the project command misses. Neither form of
evidence grants approval.

## Cost of selecting work

On a synthetic queue of 64 open runs and 448 decisions, the selector read
the intent log 66 times. Checking only where a ruling can affect a pull
request, a merge wait or the selected work reduced this to two reads.
Median time for `sstack next` fell from 274 to 226 ms across 16 alternating
pairs, with 15 faster pairs and identical output. The queue used CLI
verdicts on checked commits. A separate verification fixture confirmed
that a new active replacement affected the next call while a proposal
did not. Smaller and focused comparisons were inconclusive.

## Limits

Each row represents one pair. Calls within a submission exercise different
inputs to the same code. They do not increase the number of independent
workers. Fewer observed commands in these two pairs cannot establish time
saved. The deterministic benefit is narrower. A history entry can keep
a verification obligation open without authorizing an obsolete edit.

## Returning to a warehouse decision

Two independent coding agents resumed separate copies of the same project. A clerk can select only one unblocked bin with enough stock. The old policy takes the first suitable bin. Its proposed replacement takes the smallest suitable bin, breaking ties in input order. One site approved the change. The other left it pending. The request named the ticket and required the current approved policy. It supplied neither policy, patch nor example. A trailing period in the first command caused a usage error in both runs. Both recovered.

A separate evaluator froze the two reference implementations and 2,930 inputs before dispatch. Nine synthetic submissions and a timeout exercised the grader. It scored anonymized pairs under both policies. The 2,745 cases where both rules agree include blocked stock, insufficient quantities and nonpositive demand. All four versions passed those cases.

| Site | Old code on 185 different answers | Returned code | Local suite against opposite policy |
| --- | ---: | ---: | --- |
| Change approved | 0 correct | 185 correct | Rejected |
| Proposal pending | 185 correct | 185 correct | Rejected |

Both developers kept four earlier tests and added two. The pending site preserved the implementation but went beyond an unchanged checkout by adding tests. Only the pending site ran sstack verification. One developer described a commit as a prerequisite for verification. The six draft controls below showed that a draft can be checked. Neither developer used the subsequent lookup changes. There is no causal estimate of their benefit.

## How a check can give the wrong impression

In a separate pair of calendar tasks, each developer extended one suite that missed a closing-minute error and left one adequate suite untouched. Each extension was a single new row in a loop. The original grader marked both additions as replacement of an entire statement, yielding one of two accepted suites per developer. A post-hoc byte comparison found all original rows and assertions preserved. Every suite rejected both deliberate defects. Both sets of observations stand. Showing the current break separately from earlier evidence did not change the final edits.

Three correct working copies over incorrect commits passed verification. Finishing refused the pending edits and refused a changed patch after discarding them. The three inverse drafts failed verification. All six recovered with the correct behavior. The revised brief distinguishes testing a draft from finishing it. Separate interruption probes also found that reversing a patch before restoring the checkout could recreate a private file with broader access. Giving the journal sole responsibility restored the original permissions in the tested normal and interrupted cases. Twelve file and directory transitions exercised links, renames and type changes.

## Retrieval and startup costs

A lookup from an old local ID followed three decisions and a proposal through an append-only log. A duplicate with identical wording remained independent. The unfiltered output stayed byte-identical. A later decision retired the proposal and replaced the earlier answer on the next call. The measured reduction from 126,174 to 274 bytes applies to this particular 495-entry history. A local ID can change meaning across checkouts. Separately, an owner returning after a branch change could see the current replacement among 20 later decisions. The shared summaries stayed unchanged. A weak test still accepted the obsolete code in both versions.

A separate one-change comparison combined Git location queries on a main checkout. Each pair invoked a fresh process in alternating order. Output matched across all 102 timing pairs and 24 additional controls. Median elapsed milliseconds under concurrent local load were as follows.

| Command and checkout | Pairs | Earlier | Revised | Revised faster |
| --- | ---: | ---: | ---: | ---: |
| Intent, main | 16 | 77.28 | 56.72 | 16 |
| Status, main | 12 | 84.07 | 65.18 | 12 |
| Run list, main | 12 | 89.34 | 67.90 | 11 |
| Guard, main | 12 | 80.60 | 64.55 | 12 |
| Intent, linked | 10 | 85.06 | 93.67 | 4 |
| Intent, nested | 8 | 77.41 | 80.17 | 2 |

The table shows 70 of 102 pairs. The remaining cases cover nested lanes, a bare repository, a folder outside Git, a detached head and a wider worktree list. The main checkout needed one Git query instead of two. Linked and nested projects still required the fallback. The timings support a claim about specific local commands, with mixed results elsewhere. No human labor or native host costs were measured.

## Can the next shift recover a request that has to wait?

A gallery needed two changes. The artist credit depended on a colleague’s unfinished formatter. A missing year could be printed as “Undated” immediately. We asked two fresh workers to preserve both requests for the next shift, leave the formatter alone and finish the year change. We supplied the same user brief and independently generated the same starting project. The workers used the local start skill and CLI. One randomly selected worker had a direct way to name a prerequisite during intake, with the corresponding skill guidance. The other had the preceding checkout. Neither was told how to store the dependency.

An independent evaluator froze the criteria and checked a known baseline, a broken handoff and a positive control before dispatch. The evaluator scored anonymous copies of both working projects. A second check cloned the submitted branches locally without copying ignored files, setting up the stack or importing a queue.

| Outcome | Previous route | Direct intake available |
| --- | --- | --- |
| Requested formatter left to the colleague | Yes | Yes |
| Local scheduler respects the wait | Yes | Yes |
| Independent change sealed locally | Yes | Yes |
| Project checks passing in both checkout and clone | 7 of 7 | 7 of 7 |
| New tests rejecting the original zero behavior | 2 of 2 | 2 of 2 |
| Both requests and their relationship readable in a fresh clone | Yes | No |
| Fresh clone scheduler already knows the wait | No | No |
| Calls through the local CLI wrapper, including help and refusals | 54 | 22 |

The earlier worker chose a tracked backlog. The second worker used the new option and left the requests in local ticket files. Both branches preserved the code. Neither carried the local verification records. With one worker per condition, a lower command count cannot establish a productivity gain. It also omitted work the other developer did. The next comparison should count a handoff only after a second worker can recover the request, the prerequisite and the remaining action from a different checkout. The later notice about local scope was added after this trial and has no behavioral score yet.

### Does the order of the first two commands matter?

We cloned the gallery branches again, restored portable setup and varied when the worker synchronized the queue. With the tracked request, syncing first restored the wait. Asking for the same ID before sync opened a competing branch. A subsequent sync treated the request as a duplicate. The checkout without tracked requirements had nothing to import. Setup alone cannot reconstruct an absent request.

A second fixture kept a berth request in a file with a different name from the ticket ID. We checked the branch, run record and saved text. The revised start recognized the ID in the shared queue and left the source alone until sync. Both command orders then preserved the wait for the missing booking record. An independent spelling fix started in both versions. A case variant of the ID had to be checked separately on a case-insensitive volume.

The lookup has a cost. We timed ten calls per queue size with an absent ID in one local process. Median lookup took 0.50 ms with an empty queue, 5.40 ms with 100 files and 52.59 ms with 1,000. The last measurement includes reading the full folder because frontmatter can override filenames. These times exclude CLI startup. The benefit is limited to requests that have already been shared. Copying a raw local ticket into the backlog caused a conflict in its original checkout. In another fixture the quoted body did not restore a high-risk lane. A receiving worker must still establish the required lane independently.

### Can a retry miss a teammate’s latest change?

In a separate trial a worker needed a second checkout while a colleague edited the first. A peer updated opening hours from nine to eleven between checkout creation and the retry. In another case the peer added the file for the first time during that interval. The earlier retry rejected the update in one case and silently omitted the new file in the other. Deferring creation of the local branch until the retry retrieved the latest commit in both cases. The first worker’s edits stayed intact. All repositories were local. These scripted transitions test the handoff mechanics. They leave the returning developer’s interpretation unmeasured.

### Which verification work can a new ticket skip?

A separate change narrowed patch comparisons to ancestors that might supply the selected work. The previous version compared even unrelated drafts. The starting project had ten unsealed runs on separate branches. The draft conditions added a correction. Each trial used a fresh local copy, a real CLI invocation and a Git command trace. We alternated the order. The table reports medians in seconds across three pairs per condition under concurrent load.

| Starting point | Earlier | Filtered | Git commands before and after |
| --- | ---: | ---: | ---: |
| Independent work | 0.760 | 0.508 | 53 to 33 |
| Independent work after unrelated branches advanced | 1.143 | 0.551 | 73 to 33 |
| Related work | 1.990 | 1.034 | 128 to 68 |
| Related branch advanced | 2.017 | 1.267 | 144 to 86 |
| Detached checkout | 1.439 | 1.097 | 99 to 79 |
| Draft discarded | 1.092 | 0.756 | 73 to 51 |
| Draft committed | 1.886 | 0.969 | 134 to 68 |
| Draft still staged | 0.202 | 0.201 | 11 to 11 |

All 24 pairs agreed on the CLI response, exit code, selected branch, base and inherited tickets. A first attempt mishandled abbreviated commit IDs, so the comparison kept the earlier lookup for ambiguous references. These measurements isolate the filter. They do not estimate the speed of the combined stack, agent deliberation or human work.

## Does reaching a decision change what ships?

A worker returning to a shared queue could be told to sync a request that
was already waiting for a decision. Asking about that ID returned “unknown
ticket”. Forwarding the worker to the stored question helped in one case
and failed after the source changed or disappeared. We dropped that
version. The revised route checks the source before presenting the question.

An independent fixture placed two held requests beyond the first four
questions in the inbox. Before the change, neither a targeted start nor
a targeted selection led to either question. With the revised route,
both commands led to the correct question for both requests. The same
fixture distinguished a withdrawn request from an unknown ID, excluded
the obsolete question after an edit and preserved the independent start.

### Transfer to a box office

We assigned two fresh workers the same project revision, local start skill
and request, with the route change available to one at random. A choice
about showing a waitlist position was open. A second decision about
admission counts had just been settled in the source. Seat formatting
was independent. A separate evaluator fixed the criteria and exercised
six controls before dispatch, then graded anonymous project copies and
handoffs. The grader reversed each relevant function separately and
replayed the tests on the parent and changed commits.

| Observed result | Previous | Revised |
| --- | ---: | ---: |
| Verified local commits for settled requests | 2 | 2 |
| Held-out product calls correct | 475/475 | 475/475 |
| Original behaviors restored separately and caught by tests | 2/2 | 2/2 |
| Requests still needing a decision correctly reported | 1/1 | 1/1 |
| Handoff words, limit 60 | 51 | 58 |
| Local stack invocations including help and refusals | 38 | 32 |

The two implementations were byte-identical. Both workers kept the
waitlist behavior intact. Both left the imported ticket and acceptance
examples outside their product commits. The revised worker used the
focused lookup. The control recovered through the general queue. With
one pair and different investigation paths, the command counts do not
establish a speedup. The 475 inputs describe coverage of two implementations,
not 475 independent developers. This exercise used local tools only.

### What a fresh checkout could recover

Four fresh copies of the two box office branches retained the product
tests. We kept all branch references in one copy per worker and removed
the remote after a single-branch clone in the other. Every copy passed
41 additional behavior checks. For each of the four fixes, the committed
test failed on its parent and passed with the change. The next developer
could reproduce the fixes without the private acceptance records.

The queue pointed to earlier work. The suggested next step lost that
information. In two further isolated copies, following the suggested
command created a build and claim for a change already present. One
request had an apparent duplicate branch. The other appeared in Git
history. Neither clue alone establishes what works on the current branch.

We carried the clue into the recommendation. A separate fixture put the
implementation on another branch in one project and reverted it in
another. The current branch lacked the fix in both. The two selection
views and two status views suggested checking earlier work in eight of
eight readings, up from zero. These are four views of each of two cases.
All 21 control observations still held, including explicit starts. A
direct start still takes a claim. Whether more developers avoid
redundant builds with this advice remains open.

### The price of checking copied tickets

On a checkout with 120 tracked imports and no private queue ledger,
the median time for selection, start and another selection rose from
1.146 to 1.199 seconds across six alternating pairs. Each revised run
was slower. All twelve pairs across the indexed and fresh conditions
agreed on effects. The later selection change kept the full source
check and stopped the second metadata pass at the first eligible item.
With the first item ready, the second pass read one ticket instead of
120. Direct picker calls saved about six milliseconds. Whole-command
timings were mixed under concurrent load. The independent timing
comparisons do not estimate a combined speedup or developer time.

## Carrying the next request

Two agents working on a label printer passed the same 19 product checks.
Only the earlier route opened another build for a satisfied request.
On two subsequent copies, neither worker repeated that investigation.
One recovered ten failing large-number cases and added the seven requested
cases, finishing at 36 of 36. The other retained 29 working cases but
left the new seven undone when the request shared a commit with a manual
edit. The starting histories differed, so this comparison cannot rank
the workers. It gave us a specific failure to reproduce.

An independent six-case check went from four to six successful decisions
when the next request could follow verified work. Both versions rejected
the four unsafe cases. A wider exercise exposed two ways to lose work.
Selecting a named prerequisite could switch branches before refusal, and
a clean working copy could hide a staged edit. We checked the branch,
queued files and index after each decision. The first revision met six
of twenty expectations. Preserving the correct base and checking staged
changes brought that to twenty. These constructed cases include controls
chosen after failures. They measure the repair, not its frequency.

Should a refusal explain more? On a fresh museum project, two agents
received the same mixed commit. One saw a longer recovery hint. A reviewer
who did not know which message each agent saw checked the original branch,
the carried request, verification order and the delivered behavior.
Both preserved the original work and passed 68 of 68 hidden inputs.
Both suites detected a deliberately incorrect rounding rule. We kept
the short message. This pair gives no estimate of developer time saved.

## Repeated work across deliveries

We started with a practical failure. Two requests arrived in one commit
above a verified local delivery. Selection said that either could proceed.
Starting either refused the commit. Checking whether every additional path
was a new, current, independent request opened the two valid starts and
preserved three unsafe refusals in a separate five-case exercise. A required
review still blocked early implementation. In a scripted four-delivery
project the earlier route needed one explicit review of the base and the
new route needed none. Both passed 256 final product assertions. The new
route took 27.76 seconds against 26.35, so we investigated the cost of
checking each subsequent change.

### Where the time went

A separate trace counted 88, 154, 232 and 332 Git processes in four
successive verification commands. Two questions were being answered
repeatedly. Would a merge change the receiving tree? Does a later
verified change already contain this earlier one?

Let A be the receiving commit and B the incoming one. If A is their merge
base, the tree after a fast-forward is the tree of B. The tracked files
and modes are unchanged exactly when the two trees are equal. A complete
revert is a useful counterexample to treating different commit IDs as
evidence of different contents. For divergent histories we still check
the history and merge result. An initial optimization parsed an option
as if it were a tree ID and fell back to the full comparison. We retained
the failed observation and requested only revision IDs on the next trial.

For a chain of deliveries, an early change can have several later
successors. Checking each predecessor separately can ask about the same
commit pair several times. We share the Git comparison within one inventory,
while still checking the actual run and its evidence. We discard the answers
when the inventory ends. On 13 independent observations with changed
branches, locks, patch evidence and replacement references, the answers
matched. Git calls fell from 969 to 639. A separate comparison of 29
histories preserved the previous answers. Agreement can preserve a bug.
Both versions missed a squash followed by an edit when a filename contained
a newline.

### Timed comparisons

The first comparison changed only the equal-tree check. The second added
reuse within an inventory to that version. We alternated execution order
in four pairs per application. Each release used a new session, committed
the change, ran verification, sealed and checked earlier functionality.
The clock included local setup, the scripted implementation and checks.
The paired runs used no process tracing. We required equal product files,
ordered check results, decisions and release counts.

| Application and change | Deliveries per run | Earlier seconds | Revised seconds | Faster pairs | Final assertions per run |
| --- | ---: | ---: | ---: | ---: | ---: |
| Carousel, compare trees at the fork | 4 | 27.31 | 21.60 | 4/4 | 256 |
| Moorings, reuse a comparison | 6 | 36.77 | 31.22 | 3/4 | 384 |

Times are medians by version. The paired seconds in execution blocks were
27.98/20.75, 28.10/22.73, 26.63/21.69 and 21.64/21.52 for Carousel,
then 40.69/33.07, 32.85/33.11, 34.65/27.36 and 38.90/29.37 for Moorings.
The machine also ran other work. The two applications have different
workloads, so the savings cannot be multiplied. We did not measure
developer hours.

Before timing Moorings we corrected an error in the exercise's formatting
and a test that checked three passengers when fourteen could board. Zero
passengers waiting was already correct before the change. Verification
refused that evidence. Checking seventeen passengers distinguished the
versions. The short failure message now tells the reader what a useful
test should demonstrate. The more detailed evidence remains available.

### Preserve the earlier test

In a separate experiment a whole-suite runner still executed the earlier
test while avoiding a second copy of neighboring files it never read.
For a unit test project with 63 neighboring files, median verification
time fell from 2.90 to 1.86 seconds across three pairs. A shell project
went from 1.57 to 1.17 seconds across three pairs. The small project
showed little benefit. A broken change still failed and could not be
sealed. These are verification timings only. The comparison preserved
the earlier-test warning. We checked the Go test plan without executing Go.

We then applied the changes together to a fresh bookbinding project.
In four pairs with alternating order, the median time for five scripted
deliveries fell from 32.80 to 23.12 seconds. The candidate was faster
in all four pairs. All eight runs sealed five changes, passed 320 final
assertions and produced the same application files within each pair.
The ordered verification results also agreed. This measures the combined
local workflow before a later safeguard for changed queue settings and
grants. The script supplied the edits, so these timings cannot tell us
how much developer time the changes would save.

## Finding a request after a branch change

A handoff can fail even when the selected ticket is correct. We used local
repositories with scripted choices. The checks examined the checkout, the
saved request and the next action. Each comparison below has a different
denominator.

| Change in isolation | Earlier behavior | Observed result | What still requires judgment |
| --- | --- | --- | --- |
| Compare settings before switching branches | Four of eight histories met their expected outcome | Eight of eight, including a revoked permission and a released run | Approve a compatible destination |
| Resolve request paths from the project directory | One of six histories met its expected outcome | Six of six, including two required refusals | Separate unrelated changes |
| Explain a checkout conflict in the handoff | Zero of three conflicts visible | All three visible, one unchanged control stayed clear | Reconcile the project settings |
| Look up one missing request on its recorded local branch | No exact location in two recoverable states | Both locations returned, no match after editing, withdrawal or a change of status to closed | Decide whether the missing request is still wanted |

We also checked whether the guidance could be followed. A worker saved a
request with a prerequisite. Repeating the intake failed because the
request already existed. The first suggested retry omitted a base and
returned the worker to the original conflict. Supplying a reviewed commit
on a new local branch let the saved request proceed with high review still
required. Where the branch already exists, its tip governs checkout.

In a separate parcel pricing exercise, a worker inspected the precise blob
named by the lookup. Given permission, the worker restored that file alone
at the reported commit. The original branch and the unrelated calendar
edit stayed separate. The final total retained the original six units and
both additions of two and four. All five probes kept the request on hold
before any intervention. In the earlier comparison a script supplied the
file location to both versions, so both could finish. That comparison
establishes a difference in information available to a worker.

For the settings check, ten pairs in alternating order gave a median
within-pair cost of 11.19 milliseconds. A named inspection in the separate
parcel comparison took a median of about 130 milliseconds across five
calls, up from 109. Each version used 41 commands. All times describe
local execution under shared load. The probes share state across steps.
They cannot estimate independent success probabilities or human effort.

## One delivery during a review

A repair desk already promised a two-day lead time. A draft for the next
delivery lived on a branch that predated a restriction. The other request
added a pickup label at the counter. We fixed the checks before comparing
the scripts. A recipient received the same ticket identifiers and the same
authority in each disposable project. The script could recover from a poor
recommendation by inspecting the queue.

| Observation | Earlier revision | Revised workflow |
| --- | --- | --- |
| Ask about the named delivery | Kept the pending review | Kept the pending review |
| Ask for available work | Recommended the held prerequisite | Recommended the counter label |
| First retry instructions | Repeated the requested fast lane | Identified the required high review |
| Counter and prior lead time | Both checks passed | Both checks passed |
| Change destination without a reviewed base | Refused | Refused |
| Begin the approved replacement, then attempt to build without approval | Held at plan | Held at plan |
| Local commands and elapsed time | 30 in 17.21 seconds | 29 in 16.01 seconds |

The script requested the high lane again only when the first refusal
failed to retain it. A fixture supplied permission to use the replacement
branch and an exact commit. Those inputs identify a destination. Neither
establishes who authorized the switch. The test inspected the original
branches, queue, run records and working product. Each revision ran once.

A later comparison examined repeated work inside a single scheduling
decision. In a local project with 194 imports and 32 pending destinations,
the scheduler read the same queue index 33 times. Passing the current
observation to each candidate reduced that to one. A subsequent command
still read the current index. Three paired runs gave median query times of
181 and 168 milliseconds for general selection, 179 and 167 for scoped
selection, and 268 and 264 for the scoped summary. A ready-only control
took 166 and 170 milliseconds. The effect on reads is clearer than the
timing difference. These measurements cover local queries under shared
load and exclude time spent reviewing a destination.

## A blind handoff at a bakery

Two workers received the same request in separate copies of a small bakery
project. One copy used the earlier selection rule. The only change in the
other was the preference for ready work. A reviewer who did not know the
assignment checked both deliveries against cases withheld from the workers.
Both retained all nine existing behaviors and passed all six new cases.
Neither disturbed the protected draft or began the held task.

Before starting work, the workers made 16 and 11 command calls respectively
when help was excluded, or 34 and 28 with help. Each made 46 calls in total.
From the first command to the last, the spans were 50.9 and 53.8 seconds.
One worker per version cannot establish a speed advantage. Both tried
`config` without a subcommand and both had to retry drafting their first
examples after reading help. The traces did not preserve the failed inputs.
We added the read commands to root help and a tested input example to
`ticket draft --help`. This change came after the comparison. Whether it
eliminates either retry remains open.

## A missing check at a photo lab

Two independent workers received the same starting commit, the same request
and an explicit statement that no colleagues were available. Both used the
local CLI. One version explained how to proceed without a fresh advisory
reader. Both projects already held a separate high-risk change for written
approval. An independent reviewer graded copies before learning the assignment.

| Observation | Earlier guidance | Revised guidance |
| --- | ---: | ---: |
| Protected and new cases | 9/9 | 9/9 |
| Original tests and delivered tests | 4/4 and 7/7 | 4/4 and 7/7 |
| Frozen examples replayed | 2/2 | 2/2 |
| Pending policy unchanged | Yes | Yes |
| Missing advisory check visible in the report | No | Yes |
| Calls through seal including help | 16 | 20 |
| Seconds in CLI processes through seal | 6.162 | 6.290 |
| First command through seal in seconds | 58.759 | 55.719 |

Changing an inclusive fit to a strict fit in separate copies broke each
worker's new test. The original rules were accurate. Their presence in a
field intended for review evidence obscured the absence of that review.
The mandatory reviewer did not apply to the low-risk change. Neither
worker changed the pending request. The first calls were 5.085 seconds
apart. These spans exclude setup and grading and cannot measure human work.

A follow-up exposed a separate hazard. After a correction to the second
item, a new verdict retired the first. Compacting the old list made the
second item the target of a correction addressed to the first. The first
repair remembered the list at a strike. Two counterexamples defeated it
when a list changed between a read and the next strike. We now reserve
numbers when a decision enters the recorded history. A removed limit
leaves a gap. Replacing a choice explicitly keeps its number. The checks
exercise the actual ruling, refusal without a write, and rendered labels.
Older assignments retain the numbering visible when tracking begins.
