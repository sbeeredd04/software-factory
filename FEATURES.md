# Find the checks for a change to sstack

From the repository root, preview a file you plan to change. No setup or host session is needed.

```sh
python3 plugins/factory/bin/sstack feature affected --file plugins/factory/factory_cli/feature_select.py
python3 plugins/factory/bin/sstack feature show verify
```

Changing the selector reaches verification, then the reviewers who read its verdict.
Look for `features` in `touched` and follow `reasons.review.via` back through `verify`. The preview lists commands
without executing them. Repeat `--file` for another path or use `--base HEAD`
to inspect working changes, including untracked files outside `.factory/`.

Starting with a reviewed inventory? [Add the entries in one operation](docs/DEVELOPER.md#map-an-existing-application-in-one-operation) and preview which readers a change reaches.

## A check disappears after a map change

An edit to a press layout can break billing even if someone has just moved
billing to a different input in the map. On a real diff, inspect
`coverage_gaps.lost_readers` for readers with checks outside the new path.
The list grants no verification credit. On this repository, the
[reader checks](tests/test_feature_evidence.py) exercise the path from
`features` to `verify`. The [integration check](tests/test_feature_chain.py)
exercises the path from `features` to `land` at a changed integration tip.

After a pass, a map change can also invalidate the result. The
[recovery checks](tests/test_feature_evidence.py) follow `features` into
`queue` and `land`. A refusal can name the checks that stopped applying.
A stale response from `feature evidence TICKET` keeps `checks` empty.
Only a current result can support a coverage claim.

## Open a project from a personal entry

Follow `hosts` from [the installer](scripts/entry.py) to the
[one personal skill](docs/hosts/personal/SKILL.md). The [installer checks](tests/test_entry.py)
cover collisions, equivalent entries, interrupted writes and removal.
Follow `setup` to [readiness](plugins/factory/factory_cli/readiness.py)
and [project inspection checks](tests/test_readiness.py). The graph distinguishes
declared relationships from valid check assignments and observed behavior.

## Upgrade portable skills

Follow `hosts` through the [portable installer](scripts/host_pack.py).
The [upgrade checks](tests/test_host_pack.py) compare a version change, an
edited skill, extra files and a same-name skill. Both version differences
and other conflicts prevent writes, even when another entry is missing.
Follow `host.skills` back into `hosts` for an upgrade. The preview compares
the old generated entries, the current project and the new release.
An edited retirement stays visible even when the current installation
check finds every expected entry. The [portable upgrade guide](docs/hosts/upgrade.md)
rechecks the starting point before staging a reviewed change.
After an interruption, `preview --staged` separates staged upgrades
from pending ones. The tests cover hidden index edits, competing paths,
a changed baseline and unrelated work.

## Return to a failed check

Follow `run.verdict` from `verify` into `status`. A successful packaging job
can follow a failed test. The [lookup checks](tests/test_work_status.py)
keep the saved failure visible without printing private commands.
[Brief and detailed views](tests/test_work_handoff.py) keep the same
goal, selected work and outstanding jobs. The [release checks](tests/test_release_status.py)
retain pending merge authority even when another person can repair a failed check.
The same [handoff tests](tests/test_work_handoff.py) follow `run.claim` from
`runs` into `status` across two homes. Changing the display leaves the owner
and next action intact. A private file supplies no project state or permission.

Before sharing, try to save progress with one local job and one portable
decision missing. The [handoff checks](tests/test_assignment_continuity.py)
locate the omissions without quoting them. A corrected save must keep the
completed work. Repeating a decision or job requires accounting for each copy.

Follow `handoff.brief` from `handoff` into `status`. A new clone
can carry an open question while the original run stays on the other machine.
[Status](tests/test_work_status.py) and [start context](tests/test_begin_advice.py)
point to a private lookup. The reminder appears after `start` has selected the
branch and recorded the ticket. Only the displayed context reads this signal.
Matching local evidence clears the reminder.
A changed question brings it back without parking the run.

Follow `run.verdict` from `verify` into `queue` and `unattended`. The
[next step](tests/test_next_step.py) gives the current owner a private way to
find that failure before another attempt. A [resume note](tests/test_resume.py)
uses the latest recorded outcome, including a flaky rerun. Neither display
executes a check or spends an attempt.

## Return to a busy checkout

A developer revises a report while a worker builds the import it uses.
Follow `intent.rulings` into `queue`. The [selection checks](tests/test_next.py)
look for a private review cue in `next`, the named assignment and the work
summary. A change to a sibling task leaves the worker alone. The cue
confers no authority and keeps the decision text private. On a long chain,
one review groups direct answers by their original ticket on each branch.
A new review picks up any later correction. A gap in one branch's history
still allows review of the other branch.

Follow `run.jobs` from `runs` into `start`. On [direct resume](tests/test_begin_advice.py),
`begin --context` distinguishes an earlier failure, a later success and
an outstanding job. If the installed version differs, [work status](tests/test_work_status.py)
retains readable prerequisites and their jobs while directing the developer
to check setup. An incomplete view points to the private run list.

Follow `installed.json` from `setup` into `handoff` and `start`.
The [version checks](tests/test_setup.py) distinguish a mismatched CLI from
a request to change the project. The [portable claim check](tests/test_portable_profile.py)
tries to resume an identified worker's ticket with only its session label.

A host and one of its workers can hold different prerequisites. The
[discovery checks](tests/test_worker_discovery.py) follow `runs → handoff`
and `runs → status` through `run.claim`. They use the suggested assignment
lookup and confirm that a foreign session cannot inherit the claim. The
[handoff checks](tests/test_assignment_continuity.py) follow a live extension
through export. A new job, release or expired lease still requires review.
The
[progress checks](tests/test_progress.py) verify that observing work cannot
renew or acquire a claim. The [startup checks](tests/test_work_status.py)
compare a clean project, uncommitted setup and uncommitted source.

The [loop](plugins/factory/skills/loop/SKILL.md) distinguishes closing a
ticket from stopping while it is open. A completed local seal or landing
releases the claim. A worker stopping with a live claim still releases it.
The [claim checks](tests/test_runs.py) cover refusals for other sessions.

The [skipped retry](tests/test_improve_skips.py) follows `run.verdict`
from verification into work status and the improvement review. Look for a
passing documentation change with zero tests passed. A history of failed
and skipped checks cannot establish recovery.

## Correct a first example without losing the ticket

The [draft checks](tests/test_ticket_draft.py) follow `ticket.text` from
start to intake and `examples.lock` from intake to verification. Check
that a missing command or an occupied `at:` path leaves the request
unchanged. Submit the corrected set on the same ticket and confirm the
original request survives the freeze. If edits block submission, check
that the fast path still runs project tests and plans retain approval
requirements. Only a published draft can use ordinary freeze. Once recorded, only the same
bytes can restore a missing draft. Freeze checks placement again. If another
file appears at that path, the example must leave it untouched.

The [failure checks](tests/test_freeze_check.py) compare the error shown
at freeze with the stored reason. The [command tests](tests/test_verify_shell.py)
check the full output separately. A concise failure can omit information,
including intermediate exceptions. Only the command result and the complete
evidence determine whether the example distinguishes the change.

## Check an existing Python suite

Before changing a local recipe, `sstack profile plan` shows which results a
new proof would omit. The [comparison](tests/test_profile.py) uses both the
command and its role. If a saved role is unreadable, preview reports that
comparison is unavailable. A fresh proof keeps only matching evidence from
valid entries. Saving recurring project checks is separate.

A [freshness check](tests/test_profile.py) reads a shared file once per view
and compares the committed contents with every recorded digest. A later
view checks the commit again, even when the checkout still looks the same.

Follow `profile.recipe` from `checks` to `setup`. The [diagnosis check](tests/test_diagnose.py)
keeps the warning when every counted test skipped. The [rerun checks](tests/test_planted.py)
separate an earlier detection from a miss after a test changes. The
[setup audit](tests/test_audit.py) follows the same data into `audit`.
An existing test failure must stay visible beside a prior detection. An automatic
refresh runs no fault experiment. Its carried detection belongs to an earlier run.

The [runner tests](tests/test_unrecorded_checks.py) follow `checks.config`
from `checks` to `verify`. An empty setting leaves test discovery to
verification. Check that a new passing test in `tests/` cannot hide an
older failure in another folder. The [command tests](tests/test_change_runner.py)
cover a folder named after another runner and a changed test outside an
explicit command. Compare discovery in a clean checkout with the direct
test. A passing focused check can sit outside the normal test paths.
Follow `run.verdict` from `verify` to `land`. The local brief names the
file. The handoff keeps the distinction without publishing its path.

The [delivery checks](tests/test_quick_suite.py) exercise the same link.
A new bulk price can pass while a single item costs too little. Keep the
single-item check even if its script takes `pytest` as an argument or
follows pytest on the same shell line. Check the exact command on both
revisions with the optional suite disabled.
A passing preview also needs a fresh comparison if an earlier step in
the delivery command list writes the export. Try a correct preview of
150 with both a correct export of 150 and a stale export of 200.
The [Go checks](tests/test_go_change_scope.py) still select the changed
test when a single command redirects output or computes its package list.
Keep a second command on the same line intact.

The [direct checks](tests/test_leftovers.py) cover a writer that temporarily
weakens another test and a test that rewrites itself on the base run.
Both versions restore the original bytes before cleanup. Verify must refuse
both, then accept the corrected work on the same ticket. The Go fallback
checks the inputs again before comparing the full package with the base.

## A successful check can leave work in the wrong place

Follow `checks.config` into `verify`. The [recovery tests](tests/test_leftovers.py)
exercise a project command that replaces a private file or changes only its access.
Compare the original bytes, ordinary permissions and index after the command.
An obstructed path must surface without damaging its neighbors.

A check may also rewrite or delete a test. Follow `feature.selection`
from `features` into `verify`, then `run.verdict` into `land`. When a
command replaces a test, the temporary result cannot certify the restored
checkout. The [recovery case](tests/test_leftovers.py) keeps the original
file and refuses the seal. Fix the command and verify the same ticket again.
A test may put itself back before the final comparison. Check both a
previously untouched file and one already edited in this ticket.
Compare the test contents at selection and before the direct check.
A temporary version cannot establish that the delivered test passes.

Follow `run.verdict` into `start`. The [primary checkout](tests/test_first_run.py)
can close a ticket with its branch still separate. The [linked checkout](tests/test_land.py)
can merge the verified change and check the result. Confirm both parents on the target branch.
The tests exercise the two paths. Selecting the one a developer requested is a separate skill evaluation.

Follow `run.verdict`, `examples.lock` and `autopilot.sessions` into `land`.
The [scoped merge cases](tests/test_land.py) compare both local branch names
and full commits, a change during the check, an unreviewed file staged by
a test and another marked session. Inspect the parents, tree and run after
a refusal and a renewed decision. An exact pair only limits one invocation.

## A new feature can fail when two changes meet

Follow `feature.selection` and `run.verdict` into `land`. In the
[batch example](tests/test_feature_chain.py) the previously verified
command fails after a concurrent limit change. A second command on the
same feature failed all along. The first stops the merge and the second
stays inconclusive. Check the unchanged target and the repaired result.
[Evidence controls](tests/test_feature_evidence.py) distinguish the latest
observation from a superseded or ambiguous pass.

Follow `review.findings` from `review` to `verify` and `land`.
The [replay checks](tests/test_findings.py) reuse a reviewer's test path
for a different assertion. Look at the original finding on broken and
repaired code, then check the replacement's contents, mode and staged
version. [Interruption recovery](tests/test_base_recovery.py) also
protects an edit made after a process exit. The [seal check](tests/test_review.py)
keeps an unsettled finding open even after an earlier pass.

## Check a refactor with more than one promise

The [invoice example](tests/test_plan_draft.py) follows a frozen requirement
from intake through verification and handoff. A zero invoice still costs
zero at any rate. The check for two units skips. Inspect
`unconfirmed_examples` in the verification result before relying on the
price. The handoff keeps the original decision number and shows the gap.

For an assigned relationship that skipped, use `feature evidence TICKET`.
An unassigned relationship has no dedicated observation. A command that
passes one test and skips another can still miss the change.

The [mean calculation](tests/test_run_earns.py) returns zero for every input.
A check on zero passes and the check on nonzero inputs skips. The command
still earns a pass. Read the count in the verification brief, in the returning
owner's status and in the handoff before relying on it. For a comparison,
read the base and change counts separately. A single test may skip twice.
Use the exact frozen check label with `run show ID --check LABEL` to find
the affected command. The counts cannot tell you which promise went untested.

After a handoff, use `status --work --session SESSION` and follow the
private `run show TICKET --check same-behaviour` lookup. Its recorded
paths identify the missing comparisons at each attempt. In an individual
test lookup, `passed_both` identifies a successful comparison that earned
no credit for changed behavior. Check the original outcome independently
when a sample input has moved. The [history tests](tests/test_runs.py)
trace this distinction from verification to the returning worker.

## After a file moves

A previous change may have moved an owned file without updating the map.
For a real edit, `feature affected --base HEAD` can show a `base_move`
reason. Read `from` and `path` to see why the current reader checks still
apply. The new path stays unmatched until its owner updates the map.
An unrelated feature can change while that move is waiting for review.
sstack checks each map revision for the same owner. Removing a declaration
and restoring it later breaks the match. A reader can update the file
argument of its test. Only the current command is eligible to run.
A hypothetical `--file` lookup uses the declarations alone. The
[move tests](tests/test_feature_sync.py) cover delayed edits and uncertain
history. When a file splits, inspect which copy supplies the reader and
use the whole suite or a specific reader check until ownership is settled.

For a split, use the [manual preview](docs/DEVELOPER.md#keep-ownership-through-file-moves)
with the revision before the split. Look for `splits`. Identical bytes narrow the
search. The public reader tells you which copy matters. A deployment choice
outside the repository can leave this question open. The [split
controls](tests/test_feature_sync.py) keep selection and ownership unchanged.

## Check a live dependency

```sh
python3 plugins/factory/bin/sstack feature coverage --file plugins/factory/factory_cli/feature_select.py --line 30
python3 plugins/factory/bin/sstack feature coverage --all
```

The second view includes every declared data link. On this project, inspect
`features → verify` through `feature.selection`. Its reader test includes the
case where an untested intermediate still feeds a broken export. A checked box
at both ends would miss that distinction. [Trace a change to a behavior](docs/DEVELOPER.md#trace-a-change-to-a-behavior)
to assign a check, review pending file moves and inspect current evidence.

The [changed test checks](tests/test_change_runner.py) follow
`checks → verify` through `checks.config`. A passing project script can
leave a new test file out. If the recorded commands leave that file's
inclusion uncertain, the verification summary names it for a focused
check. A wrapper can also run the file without saying so. Try a program
that takes `pytest` as data and a script followed by pytest on a different
file. An explicit test path in a redirected command identifies that file
alone. An output path or a selection filter does not.

A test can also leave a new file behind. The [checkout checks](tests/test_leftovers.py)
follow `checks → verify` and `verify → land`. They distinguish a new source
file from output that appeared during a test. Once Git tracks a generated
file, the next decision must include it. A failed integration must restore
the checkout.

The same reader depends on an accurate copy of the earlier files.
The [comparison checks](tests/test_fair_base.py) exercise binary data,
line endings and checkout filters in a subproject. A truncated response
or a mismatched object must cause a fresh individual read before any
project file changes.

A reader can exit successfully without testing the change. The
[reader checks](tests/test_feature_evidence.py) follow `features → verify`
through a skipped test and a later run that exercises it. The [handoff
checks](tests/test_say.py) follow `verify → land` and show which checks ran
no tests. A mixed suite can still hide a skip. Use a focused test for each
relationship.

The [investigation checks](tests/test_improve_focus.py) follow `verify → improve`
through `run.verdict`. After a handoff, a failure on another ticket should
not hide the one check that still fails here. Compare the ticket brief with
the project report. Their priorities can differ.

For a project brief, the [comparison checks](tests/test_improve_matching.py)
keep the first open failure visible when another recovery offers a better
comparison. A comparison requires one passing ticket covering both cases.

A successful project script can leave test coverage uncertain. The
[return checks](tests/test_work_status.py) follow `verify → status` through
`run.verdict`. The returning owner can use the historical count to find
the relevant pass. Only the private `run show ID --check change-test` view
lists its affected test paths among the filtered checks. A newer result
cannot rewrite the earlier list.

The [local history checks](tests/test_runs.py) follow `verify → runs` through
`run.verdict`. A check can disappear from a later successful attempt.
`run show ID --check LABEL` keeps that attempt visible alongside matching
commands. When comparing several tickets for that check, keep their order
and reject the whole request if a selected record is corrupt.
The [trial checks](tests/test_improvement_trial.py) distinguish a gain
concentrated in one fresh request from the same gain across two. Control
and handoff pairs count separately. A cost saving leaves a protection
failure visible and cannot authorize adoption.

The [approval checks](tests/test_improvement_proposal.py) follow
`intent → improve` and preserve the time of a lesson when a branch switch
changes its local ID. The guarded withdrawal command refuses an old
preview if a different lesson would return. An unrelated note leaves
the preview usable. The same tests follow a failed check from
`verify` to `improve`. Advice about an export must not displace a billing
check just because both commands ran under the label `test`.

When a change drops a shared path from a feature, compare `feature affected
--base HEAD` with `--file`. The [deletion check](tests/test_feature_evidence.py)
follows the old owner through its current outputs. The old command stays
retired. A `base_file` reason can coexist with an unmatched current path.

[Recovery checks](tests/test_next_step.py) follow `features → queue` through
`feature.selection`. A missing historical map can make a good draft look
stale. Preserve the draft while the read fails. A completed merge still
needs an exact match. The [comparison checks](tests/test_feature_evidence.py)
distinguish a missing comparison from incomplete branch history.

The [principle checks](tests/test_principle_checks.py) follow `intent → verify`
through `principle.checks`. They locate a real violation and check that a
command between text rules forces a fresh read of the change.

The [verification checks](tests/test_feature_chain.py) also cover a formatter
that exits successfully after a failed test. A failure on the change alone
blocks delivery. A failure on both trees stays inconclusive. Earlier evidence
for a pipeline needs a new run. [Timeout checks](tests/test_verify_shell.py)
exercise cleanup when a background launcher ignores interrupts.

[Branch switches](tests/test_intent.py) exercise `intent → start`. The
receiving branch can use different IDs. Resolving a proposal preserves
a decision or principle with the same words, even after another switch.
The switch reuses the checked log on the matching commit. A failed read
cannot by itself establish that the branch has no rules. A restart after
interruption must preserve the destination rules and local decisions.
A newer staged edit stays in place until the developer reconciles it.
The same [interruption test](tests/test_intent.py) covers `intent → unattended`.
A pending transfer keeps a checkpoint from committing the other branch’s
staged decisions. On POSIX, a concurrent writer waits for publication and
receives the next ID in the recovered log.

[Checkpoint checks](tests/test_resume.py) exercise discovery and publication
separately. A second observation sees a changed checkout. A different branch
at either write check prevents the checkpoint. [Stop checks](tests/test_stop_continue.py)
follow `runs → unattended` through `run.claim`. When the owner stages one
version and keeps editing, Stop preserves both versions. A repeated refusal
does not extend the turn. After reconciliation, a different session in the
main checkout still cannot checkpoint the owner's work. A failed lookup
of Git operations also leaves the index intact.

Renewing an unchanged live claim leaves an idle turn free to end. A
handoff and return between two checks still counts, even if both workers
use the same label. When `start` restores the ticket, work resumes even
without a new commit. The [focused task check](tests/test_queue_revision.py)
follows a correction from `queue` and a new example lock from `intake`.
Each change prompts one continuation. A second look without a change
lets the turn end.

The same checks follow `runs → unattended` through `run.jobs`. An excluded
secret or an unfinished merge can generate a new audit entry on every
Stop. The owner can still stop while idle. Both the start of a job and
its eventual result remain visible even when the hook writes another entry.

[Recovery checks](tests/test_focus.py) execute the focused next command
from status, checkpoint and Stop. The queue uses `run.claim` to find
the worker who can pick up a prerequisite. An older eligible assignment
comes before a new sibling. When its budget is spent, the next eligible
worker takes priority. The [command checks](tests/test_next_step.py)
follow the selected label through the return to the branch.

The same [recovery checks](tests/test_focus.py) follow `intent.rulings`
into `unattended`. If the original goal changes while a worker builds a
prerequisite, the focused session and checkpoint notes direct that worker
to private review before more work. A pending proposal or a change on a
sibling task leaves the note alone. The [status checks](tests/test_status.py)
compare the session message with the summary from the same read of the
run counts and intent version. A later request reads both again.

The [move checks](tests/test_feature_sync.py) also cover two owners of one
file with different spellings. A partial move would leave a downstream test
behind. Manual sync names the blocking features for each unique move.
Resolve those declarations before applying the move.

The [resume checks](tests/test_queue_revision.py) exercise `queue → unattended`.
When the source changes during work, the worker keeps its draft and late job
results. The hooks withhold the old instructions and can still point to a
ready prerequisite of the same goal.

The [direct decision checks](tests/test_strike.py) follow `intent.rulings` into
runs and queue selection. They distinguish an accepted change from a proposal,
an unrelated decision, an earlier reversal and a preference with identical words.
A passing replay can still leave the new behavior untested.

The [files view checks](tests/test_workspace_files.py) follow the intent log and
active rulings into `status --files`. Two checkouts can have identical file counts
while only one contains the live ruling in its commit. Review the log privately
if the command flags a difference or cannot compare the histories.

The [intent lookup](tests/test_intent.py) follows an entry through
replacements in the current log. The [assignment check](tests/test_assignment.py)
follows `intent.rulings` into the private handoff after a worker and branch
change. Before the first verification pass, a replacement can also change
the answer in a saved brief. The owner can compare the live candidates
with that brief. A shared status or an exported brief omits those candidates.
The [retirement checks](tests/test_retire.py) follow `intent.log` into
intake. Only a qualifying ruling can retire a frozen example.
The [report check](tests/test_say.py) keeps the original correction in
the history while a later decision stays private. The handoff and queue
checks cover contradictory rulings, a return to an earlier decision and
an unchanged decision with a new note. The [assignment checks](tests/test_assignment.py)
also exercise shared imports during a handoff.
The [draft check](tests/test_verify_draft.py) distinguishes a passing
working tree from the committed patch required to finish. It also follows
`run.verdict` from `verify` to `start`. A later ticket can inherit the exact
verified work after commit. Discarding the draft leaves the earlier branch
intact without crediting its unverified tip.
The [checkout checks](tests/test_git_reads.py) exercise the usual project
root and the cases where Git must resolve a shared worktree.

A [direct request](tests/test_begin_after.py) writes `ticket.text` for
`start → queue`. The next session sees the unfinished prerequisite and
can still start an independent ticket. The [imported counterpart](tests/test_queue_dependencies.py)
checks the same field when the queue writes the ticket. A held dependency
leaves a ready sibling available.

A [focused queue check](tests/test_queue_decisions.py) follows
`queue → status` and `queue → start`. It reaches the current decision
without exposing another ticket. Changed and withdrawn requests drop
out of the inbox. For an earlier attempt, the same paths carry the suggestion
to verify existing work before editing. An explicit start remains possible.
[Review handoffs](tests/test_queue_plan.py) trace
`ticket.text` into intake and run creation. A receiving checkout keeps
the review requirement and the dependency. [Returning to build](tests/test_queue_reentry.py)
checks the current source again, even after successful verification.

The [session inventory](tests/test_assignment_session.py) follows
`queue.selection` into the handoff. A goal and its next prerequisite may
differ. The preview leaves ownership unconfirmed. The
[live work view](tests/test_work_status.py) distinguishes a candidate
from a held claim without opening private ticket text.

The [dependency checks](tests/test_queue_waits.py) and
[assignment check](tests/test_assignment.py) follow `queue.selection` into
start, status and handoff. They separate a pending decision from an absent
request and preserve an eligible sibling. The same [handoff tests](tests/test_assignment.py)
check `ticket.text` from a direct start and a queue import. When another
goal has focus or the daily limit is spent, the decision still exists.
The handoff names its location without selecting work or quoting the question.
Follow `run.question` from `runs` into `handoff` for a parked prerequisite. Its
private lookup clears after plan approval while the missing sibling stays visible. The focused
session keeps its goal.

The [busy checkout checks](tests/test_lane_command.py) follow `run.claim`
from `runs` to `start`. Follow the suggested commands in a second working
tree and compare its actual branch, commit, lane and context with the request.
Check that a named checkout is reused and missing prerequisites still wait.
Create a conflicting branch after the retry was suggested. The new start
should leave the checkout and claim alone. Retry with a branch that contains
the requested commit and check that its later work survives.
On resume a supplied base must match the original verification range.

The [reply checks](tests/test_begin_reply.py) follow `run.reply` from
`runs` to `handoff`. Interrupt the session after an ordinary answer and
before recording a ruling. A new owner can distinguish identical answers
to opposite questions. No approval follows from that history. Check that
the reply stays out of work status and portable briefs.

The [branch checks](tests/test_queue_branch.py)
follow the choice into the status view. A different worker must still be able
to find the named goal, its intermediate requests and the work in progress. [Local starts](tests/test_queue_branch.py)
exercise new or updated assignments, batches of new requests, named prerequisites
and staged changes. The dependency checks distinguish a missing source after a
branch switch from a revision that sync can actually import.
A [project in a subdirectory](tests/test_folder_project.py) keeps a verified
batch with its source. A change outside the project stays on the original
branch for review. On a direct start or resume, [checkout checks](tests/test_queue_branch.py)
compare project settings and grants before moving. They also cover a tracked
relative policy link. A [shared lane](tests/test_lanes.py) continues to read
its main checkout's settings.

The [late job tests](tests/test_queue_revision.py) follow `queue.selection`
into `runs`. An owner with a live claim can record the result of work begun
before a correction. A successor without that claim needs the queue decision
before reporting. The [status tests](tests/test_work_status.py) change a
ticket after selection. Its new phase must appear on the next read without
contradicting the selection on the first.

A [missing request](tests/test_queue_source.py) stays held. On the
`queue → queue` link, named inspection can identify an unchanged source
on the recorded branch without publishing its body. On `queue → status`,
[focused views](tests/test_queue_branch.py) distinguish a checkout conflict
from staged work. On `queue → start`, a [retry by ID](tests/test_begin_recovery.py)
preserves the saved prerequisites and the requested level of review.
The same checks cover `start → runs` when a worker inherits only an ID.
A refused explicit destination stays visible on named inspection.
[Recovery checks](tests/test_begin_recovery.py) follow the same selection
into the work summary. They distinguish a pending checkout from an
independent request that can start now. The [routing grid](tests/test_priority_study.py)
exercises dependency selection with simulated records. Real repository
checks cover the destination and the current level of review. A
replacement request does not inherit the old destination. A routine
sync can locate an unchanged older import while its source is present.

A [first full plan](tests/test_plan_draft.py) carries imported ticket text to
an example lock and checks the resulting example during verification.

A [fresh clone](tests/test_queue_dependencies.py) exercises `queue → start`
through `queue.selection`. A direct ask cannot replace a shared request
before the first sync, even when the filename differs from the ticket ID.
A [delayed request](tests/test_begin_after.py) can also arrive after a lane
is created and before the retry.

A [revised list](tests/test_strike.py) exercises `intent → land` through
`intent.rulings`. An old number must never redirect a correction to an
unrelated limit. Check the [rendered numbers](tests/test_say.py) even when
a later assumption appears above an earlier limit. The
[partial comparison](tests/test_overturned.py) exercises `verify → land`
through `run.verdict`. Read the known failure and the incomplete comparison
together in the seal summary.

A [limits check](tests/test_limits.py) connects verification to the
handoff through `run.verdict`. If no fresh reader is available, the report
keeps the gap visible. A completed check can record an empty list.
Only the advisory check can be omitted here. Required reviews still apply.

The [answered build checks](tests/test_begin_reply.py) follow `runs → start`
through `run.claim`. A busy ticket stays with its owner before any project
recipe runs. The same checks follow `start → runs` through `ticket.text`
and `intake → runs` through `examples.lock`. Editing the ticket, freezing new
examples or asking the same question again invalidates the earlier reference.
These tests do not establish which earlier question a person meant to answer.

A [busy checkout](tests/test_begin_after.py) exercises `runs → start`
through `run.claim`. The retry must keep a teammate’s commit when it
contains the prerequisite and refuse an incompatible tip. In both cases
the occupied checkout keeps its original branch and edits.

The [branch cases](tests/test_verify_draft.py) preserve both conflicting local
tips. The [detached checkout case](tests/test_branch_state.py) keeps loose
edits with the original assignment. An [amended ruling](tests/test_strike.py)
travels along `intent → start` through `intent.rulings`. The unrelated task
can start without adopting the reopened change. The [Git comparisons](tests/test_git_reads.py)
exercise the same proof on a related branch after filtering unrelated history.
They check a changed tree, a complete revert and a later integration. A new
branch inventory must reflect changes on the receiving branch.

The [first action checks](tests/test_begin_advice.py) follow `intent → start`
through `intent.log` and `checks → start` through `checks.config`. On an
explicit context request, compare the snapshot with the direct queries.
Keep pending decisions distinct and fall back when a list would be incomplete.

The [retirement handoff](tests/test_retire.py) follows `examples.retired`
from `intake` into `start`. When a later ticket retires an earlier file,
the event stays on the earlier ticket. On resuming the later build,
`begin --context` identifies the file and a matching current ruling.
Two earlier tickets can have an example with the same filename. Keep
both ticket IDs with their files when checking what still applies.
Read the whole example to find checks the ruling left intact. An unrelated
ticket gets no such list. Taking back a retirement removes its entry.
When only a count fits, read the private run history for the full set.

The [branch checks](tests/test_branch_state.py) compare a fresh start,
a named branch and a resume. On an automatic start, confirm that a commit
left on the previous branch is reported. When both tips coincide there
is nothing to count. Check that [staged work](tests/test_queue_branch.py)
stays on the earlier run when a new request would carry it away.

The [direct handoff checks](tests/test_next_step.py) follow `intent.rulings`
from `intent` and `run.verdict` from `verify` into `start`. Compare two
openings of one ticket with identical current answers and phase. Only
the first still needs the correction. Keep a [pending review](tests/test_review.py)
open and [record a completed merge](tests/test_strike.py) before assigning
a follow-up.

When recording an answer, the [ticket scope checks](tests/test_intent.py)
follow `ticket.text` from `start` and `queue` into `intent`. An imported
ticket can receive an answer before a run starts. If its description
lives on another branch, `run.identity` from `runs` can still establish
which ticket exists. A name in the backlog alone cannot establish that.

The [review checks](tests/test_review.py) follow `verify → review` through
`run.verdict`. The reviewer returns the tree received at dispatch. Changing
the verified product while a review is in flight must leave the new review
open. A finding about the current version must still count.

The [earlier test checks](tests/test_overturned.py) follow `checks.config`
from `checks` into `verify`. When a suite must run in full, the verifier still
runs the old test and names a broken expectation. It can skip copying
unrelated files for a runner that never reads the extra copy.
The [proof checks](tests/test_proof.py) cover tests that pass on both versions.
The short verdict must explain how to demonstrate the requested change.

The [correction checks](tests/test_strike.py) follow `intent.rulings` into
`queue`, `status`, `verify`, `runs` and `land`. Replacing the decision behind a
correction while checks run or after a pass calls for verification again.
The [work summary](tests/test_work_status.py) points the owner to a private
assignment lookup when the decision changes during build or verification.
It keeps the decision text private. Check ownership first. An [unresolved job](tests/test_work_status.py)
keeps its reminder without hiding the next step on the selected ticket.
The [branch checks](tests/test_next_step.py) follow `intent.rulings`
into `queue` before a worker resumes. Compare an approved replacement on
the task branch with a proposal, an already corrected pass and two
incompatible replacements. Verify that a refused switch leaves staged work
intact. The [evidence checks](tests/test_feature_evidence.py) follow
`run.verdict` from `verify` to `features`. Only current results with
a passing feature point to the private history for that check.
Typed replacement records keep the link through branches that never
had the old ID. Proposals and unrelated decisions leave that pass usable.
A previously merged, identical patch can still receive its receipt. Track
the changed requirement separately.

The [retirement checks](tests/test_retire.py) follow `examples.retired`
from intake into verification and landing. Retiring or restoring a checked
example changes the coverage of a pass even when the example lock stays
intact. A [handoff check](tests/test_assignment.py) also compares paths at
different depths and separates a directory from its requested descendants.

The [recovery checks](tests/test_base_recovery.py) compare permissions
as well as file content after a stopped base check. A checkout patch
stays private and an edit saved during a mutation can be recovered. The
[profile checks](tests/test_planted.py) distinguish the current test of
a supplied patch from earlier evidence for the same command. When
the suite runs in scratch, its result covers the committed tests.
When a failing assertion is retired during verification, a fresh check
can be required without spending a repair attempt. Independent failures
still count. Queue selection reads the applicable rulings for pull
requests, merge waits and the chosen step.

The [recipe check](tests/test_lean.py) follows `profile.recipe` from
`checks` to `verify`. The same command can serve as a test and as lint.
The advisory names the role missing its own detection. Earlier proof cannot
replace a regression test for the change.
The [status check](tests/test_work_status.py) follows `progress.notes`
from `progress` to `status`. A stale brief is visible in the shared view.
The next useful check stays in the private assignment, even after a side
issue has been deferred.

The [progress checks](tests/test_progress.py) follow `verify → progress`
through `run.verdict`. When one failing feature command replaces another,
the two failures remain visible without a repeat warning. The warning
returns if the same command fails again.

The [handoff check](tests/test_assignment.py) follows `progress → handoff`.
After enough unrelated observations to fill the cache, the worker still sees
the last two on-task reports. A newer correction takes precedence.
When a different criterion took the foreground, `sstack progress ID --history`
shows the retained local observations in order. These notes stay private to
the project. Review them against the current ticket before acting.

Check `run.jobs` from `runs` into `queue`, `verify` and `review`.
The [next step](tests/test_next_step.py) and a [clean review](tests/test_review.py)
should mention outstanding results before suggesting closure. If the owner's
claim expired, renew it before recording the result. Once all results are
recorded, ordinary closure can renew the claim itself. Job reports grant
no permission to merge. A [late result](tests/test_run_job.py) on a final
run must leave the history and lease untouched. Reclaiming a completed
ticket cannot make it eligible to record that result.

The [background job checks](tests/test_job_handoff.py) follow `runs → handoff`
and `runs → status`. When a successful job finishes after a failed export, the
next worker sees both exits separately from any job still awaiting a result.

If a brief omits a job whose exit is unknown, [the record and export
check](tests/test_assignment.py) verifies the local notice and the contents of
the portable copy. It also checks that a late exit makes the old brief stale.

The [resume check](tests/test_next_step.py) follows `verify → queue` through
`run.verdict`. A draft that still matches its pass can proceed to an authorized
commit. An edit after verification calls for a fresh check first. A failed
check leaves the branch tip unchanged.

When the comparison cannot read the patch, the same check protects the
draft until the next successful read. The [reader report](tests/test_feature_evidence.py)
follows `verify → features` through `run.verdict`. A reader failure on both
versions stays inconclusive. The [linked checkout test](tests/test_begin_advice.py)
follows `intent.log` to start and status. A withdrawn lesson can survive
in an old file without remaining active.

In a fresh clone, the older branch can still offer the lesson. The
[review checks](tests/test_improvement_proposal.py) follow `intent.log`
into the private review. A matching withdrawal on the local destination
adds a notice. The local approval, eligibility, rollback and project files
stay unchanged. The [local file checks](tests/test_common.py) cover the
bounded Git read shared with queue lookups.

The same tests follow `intent → start` through `intent.switch`. Resume an
older ticket after committing a lesson, then after withdrawing it. Compare
the next advice, live intent and review. Keep unrelated rules, staged
drafts and a separate investigation intact. Interrupt the switch and
confirm that recovery uses the decisions checked before the interruption.

The [scheduler check](tests/test_next.py) follows `land → queue` through
`run.merge_ready`. Multiple tickets share a branch list for one selection.
A fresh read before the offer catches a branch that disappeared during the scan.
The [priority replay](tests/test_priority_study.py) checks the scheduler on
303 synthetic dependency decisions against the preserved results.
The [external merge check](tests/test_land_approve.py) confirms that the next
selection sees a merge and can return the ticket to its owner.

[Relationship evidence](tests/test_feature_evidence.py) keeps a disconnected
reader visible as a coverage gap. Check the data declaration before trusting
the old assignment. The reader has no new result until its check runs.

Follow `pr.state` from `pull-requests` to `queue`.
The [scheduler check](tests/test_pr_tend.py) makes an actionable request
for changes take priority over a ready sibling. An unavailable refresh
retains the earlier observation and allows the sibling to proceed.
Reading the choice claims neither run.

Follow `pr.state` from `pull-requests` to `status`. The
[release checks](tests/test_release_status.py) vary the job result while
the same pull request waits for a reviewer. A cancellation stays visible
after approval. The [mixed waits](tests/test_mixed_waits.py) keep the
selection of independent work separate from a pending review.

The [receiver check](tests/test_work_status.py) follows `handoff → status`.
A reviewed job list can travel without local execution receipts. Status
points to the shared assignment without exposing the keys or claiming a
job is running. A later edit to that handoff brings the reminder back.

The [focused status check](tests/test_work_status.py) follows `queue → status`.
Assignment and status each read the queue once per focused request. A
changed prerequisite affects the next request immediately. The inventory
also checks `intent → status` and `handoff → status`. A single view can
share the digest of an unchanged intent log across local briefs. A later
decision makes affected briefs stale on the next read.

A [concurrent claim](tests/test_queue_branch.py) exercises `runs → status`
through `run.claim`. Comparing local prerequisites uses the same run
inventory as the rest of the selection. A worker taking the checkout during
the scan still blocks the start. The next read sees the updated inventory.

## Where to look

Use `feature show ID` for the source paths, inputs, outputs and focused check.
To inspect the producer and consumer together, run `feature show pull-requests status`.
Both entries come from the same read. The next call loads the map again.
The [skill directory](docs/hosts/README.md) gives the invocation for each host.

| What changed | Feature IDs | Start reading |
| --- | --- | --- |
| CLI, plugin loading or project readiness | `kernel`, `hosts`, `setup`, `checks` | [Entry points](plugins/factory/bin), [host adapter](scripts/host_pack.py), [setup](plugins/factory/skills/setup/SKILL.md) |
| Request, choices or acceptance criteria | `start`, `intent`, `intake` | [Start](plugins/factory/skills/start/SKILL.md), [plan](plugins/factory/skills/loop/references/plan.md) |
| Ownership and resuming work | `queue`, `runs`, `progress`, `handoff`, `status` | [Developer guide](docs/DEVELOPER.md), [assignment](plugins/factory/references/assignment.md) |
| Permissions or unattended work | `guard`, `unattended` | [Hooks](plugins/factory/hooks/hooks.json), [authority](plugins/factory/factory_cli/authority.py) |
| Regression risk and review | `features`, `verify`, `review` | [Selector](plugins/factory/factory_cli/feature_select.py), [loop](plugins/factory/skills/loop/SKILL.md) |
| Integration and release checks | `land`, `pull-requests`, `ship` | [Landing](plugins/factory/factory_cli/land.py), [ship check](plugins/factory-ship/skills/check/SKILL.md) |
| Investigation and maintenance | `audit`, `improve`, `design`, `bugs`, `maintenance` | [Audit](plugins/factory/skills/audit/SKILL.md), [improvement](plugins/factory/skills/improve/SKILL.md), [gate](scripts/check.sh) |

## Coverage and upkeep

[The map](.factory/features.json) belongs to this checkout. Consumer projects have
their own maps. Each entry owns paths and names selected data dependencies such as
`progress.notes`. The names describe shared records or results. Several can live
in one file. The map omits research archives, most test files and many documentation
paths. Check `unmatched` and `skipped`, and look for missing readers even on matched paths.

For files, `./src/rates.py` and `src/rates.py` reach the same checks. A second
feature can own that file while the producer is missing its declaration.
An empty `unmatched` list then says nothing about the producer's readers.

Read `coverage_gaps` in both `feature affected` and `feature parallel`. The first
covers reached features, the second covers pending and active work. Trace each
`reads_without_writer` input to its source. For example, the director supplies
`director.grants` outside the map. Check `without_tests` manually. An empty map
or an unmapped feature leaves overlap unknown even if a group is suggested.

Here `verified` records that the listed focused check passed locally. Design and bug
reporting use static skill lint. Other entries sample behavior with offline fixtures,
including simulated pull requests. These checks establish neither live host behavior
nor deployment. The [full gate](scripts/check.sh) still applies before handoff.

When adding a skill or module, inspect its owner with `feature show`. Use
`feature add` or `feature update` to maintain the map. A repeated option such as
`--file` replaces that entire list on update, so include every path you want to keep.
Review test commands as executable code. Run the focused check, preview the changed
path and check the [map tests](tests/test_self_map.py). See [AD-17](docs/ARCHITECTURE.md#ad-17-feature-map)
for status transitions, selection and how verification treats red checks.
