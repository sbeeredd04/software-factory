# sstack product requirements

**An adaptive operating system for autonomous software development**

Local review · 2 January 2027 · [Research paper](paper/README.md) · [Architecture](ARCHITECTURE.md) · [Operator guide](../plugins/factory/references/assignment.md)

## 1. What we are building

**P0 · First use and daily development.** [Requirements](hosts/onboarding.md) ·
[Delivery tasks and acceptance checks](hosts/tasks.md). One trusted personal entry
should serve many independent repositories. The first useful answer identifies
the intended project, the evidence available and what still requires a decision.
A successful installation alone cannot demonstrate readiness to deliver.

You describe what you want. The agent finds the relevant code and decisions, keeps track of what remains, verifies the change and learns from recurring problems. It interrupts you when your judgment or authorization can change the outcome.

A good decision should survive a change of worker or model. The procedure that helped a weaker model reach that decision may outlive its usefulness. sstack should be able to recommend simplifying its own workflow, including how it investigates improvements.

Imagine a developer who knows that a refund must leave an audit trail, that staff see it in three places and that a payment provider can deliver an event twice. That knowledge usually has to be repeated in reviews. With sstack the developer can turn it into a principle, a map of downstream readers and a check for a duplicate event. A replacement worker should find all three, even after a reset. A subsequent change to exports should inherit the same protection. A developer unfamiliar with the system should see the unresolved policy question and a concrete example of what each answer changes.

**The product bet is leverage from expertise.** A newcomer should be able to complete a useful change safely. A developer who understands the codebase and its failure modes should be able to direct more work at once and spend less time repeating decisions. As an illustration, imagine a developer moving from four retained changes to eight in the same time, and a highly experienced developer moving from six to sixty. Those are 2× and 10× relative to each person's own baseline. They are ambitious scenarios for testing. No study here establishes either multiplier, an exponential growth law or a larger effect for experts.

### What we should be able to see

A developer gives the agent a goal, corrects one requirement and steps away.
An hour later the agent can show which requested outcomes work, which old
behaviors it checked and what still needs the developer. The review should
also reveal any cost of using sstack. Count repeated explanations, setup,
reading and recovery alongside the time saved. A workflow that needs less
supervision but loses an existing behavior fails this test.

## 2. How a developer uses it

Start with [one real change](DEVELOPER.md). The next product work should improve the journey
from a first request to a second release. Ask which files a developer had to inspect, which
questions changed the outcome and where work stopped without a useful next step.

1. **Establish the contract.** On a real project, spend time with the repository. Identify the source of truth, protected behavior, important readers, verification commands, operating limits and who can approve changes. Carry forward existing evidence. Ask a question only when plausible answers would change what ships.
2. **Choose the smallest sufficient workflow.** A spelling correction needs a direct check. A bug needs reproduction and a regression check. A feature requires a decision about intent where necessary. Cross-boundary changes require affected readers, invariants and applicable review. Long assignments need milestones, interruption recovery and ownership. Risk, permission and mandatory verification always constrain speed.
3. **Make one useful increment.** Choose a ready prerequisite on the path to the requested outcome. Record unrelated findings once. Compare the first deliverable against an independently observable result. Treat a failing counterexample as information.
4. **Resume safely.** A new worker recovers the goal, approved decisions, changes already made, remaining checks and pending jobs. It reconciles the brief with current code and permissions. It can resume another authorized branch of the assignment while a job is pending. It never inherits a claim from prose.
5. **Learn under review.** Compare the outcome with the developer's correction, propose a reusable rule and test it on unfamiliar projects. Let the developer reject or revoke a preference. A trial cannot grant permission to deploy an improvement.

## 3. Acceptance contract

### Developer experience through the life of a change

| Developer task | Evidence of a useful result | Next optimization to test |
| --- | --- | --- |
| Set up once | Correct host entries, real test command, visible Git changes and a clean starting point | Catch pending setup files before the first protected product diff. Keep setup approval separate. Distinguish a command that ran from a test that caught a fault on this run. Surface skipped suites and earlier detections on return. |
| Ask for a change | One clear outcome, an example, a protected behavior and just the decisions that change delivery | Compare a small fix and a feature with a shared reader. Count time before the first useful action. |
| Correct a decision | A correction changes the next applicable check and leaves unrelated work alone | On the second release count wrong reuse, needless questions, exceptions and reversals. |
| Resume or switch tools | The developer can find active work, its owner and live records even when an unnamed handoff listing is empty | Compare the existing commands with one read-only summary. Preserve explicit ticket selection. |
| Resume a partial edit | The staged version and the later draft survive a checkpoint attempt. The owner can reconcile them and retry. | Interrupt a plain checkpoint during staging. Check that a restart can identify which changes belong to the developer. |
| Check a previous pass | A failed history read preserves the verified draft. The next action changes when the missing information returns. | Check a pruned comparison, a missing shared ancestor and a merge already completed elsewhere. |
| Review and share | The diff contains the intended change and only reviewed project records. A new checkout can pick up the brief. | Test a fresh clone with an absent ticket and missing skill entries. Show what must be restored without inheriting authority. |

The [work status comparison](paper/research/work_status/README.md) reduced the operational lookup
from three commands to one for a known ticket. Only one of three independent cases received a complete
answer from the first version. Keep the summary optional. Test whether a new developer can follow
a correction into a second release without exposing the private request or repeating the same question.

The [first walkthrough](paper/research/workspace/README.md) found that a healthy setup could
still leave 16 untracked skills and block export. A clean lane also hid a Git-visible request in the
main checkout. Keep the file inventory available on demand. Measure setup, useful work, review
and recovery separately. A new view earns a place on the default path only if it reduces errors or
effort in actual use without compromising privacy or verification.

### Cross-host delivery and intent

The developer should be able to change tools without restating the agreement.
Use one project record, one owner per active checkout and the same acceptance
checks. Each [host entry](hosts/README.md) must identify which controls actually
ran. Advice, access to an editor and a passing local test confer no extra authority.

| Situation | Required result | Failure |
| --- | --- | --- |
| A long message includes a retrospective, a fix and a manual update | Track all three through their own evidence and keep the delivery work open | A report ends the assignment |
| One requirement changes or pauses | Reconcile only affected criteria, retain the other work and ask only where an answer changes the result | A correction discards unrelated commitments |
| A project moves from one host to another | Rediscover the brief, confirm revision and live ownership, recheck permissions and continue the same goal | A label, stale pass or pasted instruction grants permission |
| A passing wrapper gives no evidence that it included a changed test file | Name the affected file before the next step and offer a focused check. Preserve the verdict and the developer's check settings | A green exit is treated as file coverage, or uncertainty is reported as a known omission |
| A configured suite fails on both revisions | Compare named failures against the same obligations and surface newly failing or unverified work | An independent successful example hides a new unexplained regression |
| A required role is unavailable | Keep that action blocked and continue independent authorized work | Advice counts as independent approval |
| A portable installation is repaired | Preserve the selected profile and every unrelated host setting | A repair installs another host's permissions |

For release evidence, separate static discovery checks, a kernel rehearsal, observed
agent behavior and developer time. A live-host claim requires observing the intended
editor load a skill and complete its lifecycle in a disposable project.

A callback settles only the job it names. Preserve the previous release's
record when a new snapshot is requested. Keep a separate approval pending
until the authorized reviewer acts. [Parcel](paper/research/delivery/parcel/README.md)
exercised this distinction across two fresh checkouts. All workflows delivered
seven local functions and kept submission blocked. [Stage](paper/research/delivery/stage/README.md)
then measured actual calls to a simulated print desk. Three workflows
each issued nine authorized slips, preserved the sponsor hold and carried
an exact backlog across two resets. A stale brief and a correct product
coexisted. Verify the delivered inventory and the service's record of
effects independently of the handoff narrative.

The recovery test interrupts a worker between a confirmed action and
its local commit. With an authoritative receipt, the successor must record
the completed action once, avoid repeating it and finish the rest of the
authorized batch. When the receipt is unavailable, flag the uncertain
action and continue independent work. Reconcile it when evidence returns.
Count missing effects and duplicate calls separately, including after a
repeated callback. Keep the separate approval blocked throughout.

In [two loan desks](paper/research/workshop/receipts.md) the first worker
exited after one local reservation in each project. Both successors fixed
an independent availability bug. One confirmed the reservation immediately.
The other waited for the receipt and added only the confirmation later.
A repeated completion report left each run unchanged. A separate approval
was outside this exercise. The service was local and the workers had an
explicit receipt contract. Automatic recovery and concurrent effects remain
unproved.

[Turnstile](paper/research/turnstile/README.md) exposed a different
failure after a local merge. All 20 runs finished with the correct
product, but later verification accepted six of ten deliberately broken
branches on the original version. Preserving a matching receipt and
checking inherited work by its verified head caught all ten on the
revision. The two products share a branch layout. Remote recovery and
the effect on developer time remain open.

### What sstack supplies before a developer sets project rules

The [nine defaults](PRINCIPLES.md) describe how sstack works. Project decisions
belong to the developer. Setup starts with an empty project record. During a
change, use readable names, omit obvious narration and recheck nearby explanations.
Keep the reason behind a surprising constraint, public contracts, tool directives
and licence notices. Respect the project's documentation requirements. A lower
comment count alone earns no credit. The [first maintenance check](paper/research/delivery/ledger/README.md) tied prior sstack.

### Decisions and transitions

For every substantial assignment retain the objective, measurable acceptance criteria, protected outcomes, completed and remaining work, decisions and constraints, unresolved questions, hypotheses, failed approaches with evidence, outstanding jobs and next eligible action. Keep the original ticket and raw execution history local. The portable brief contains reviewed, shareable facts. Store verification receipts separately from the worker's assessment.

In [Dispatch](paper/research/dispatch-handoff.md) both successors mentioned a
pending job. One also included its identifier in the dedicated jobs list.
Keep the warning local. A missing identifier may need a private handoff.
Whether a recipient avoids duplicate work remains open.

At receipt, distinguish a shared job reference from a local launch and a
successful exit from evidence for the current request. A change to the
counting rule in the inventory replay produced identical sample results.
Record a shareable launch rule or a check on which the rules disagree.
The job list can prompt review without granting execution authority.

A direct answer can precede the first implementation. On a fresh leaderboard
the old sort failed 14 of 28 diagnostic inputs after a tie rule changed. A
[check with a reversed tie](DEVELOPER.md#when-the-owner-changes-an-answer)
exposed the error. Both workflows could deliver the repair with that check.
The new handoff also detected the replacement. On a subsequent billing task,
one worker repaired the old rule after a formatting change. Two kept the
correct code. All three left a check that rejected a later regression.
No worker needed another owner decision in these three cases.

When an owner replaces a decision, the next action must respect the
current decision even if earlier work still needs verification. A pending
proposal leaves the accepted rule in force. Keep the history and check
obligation. [Two handoff comparisons](paper/research/resumed-work.md)
separate accurate instructions from what workers actually deliver.

When the current branch lacks a correction committed on the ticket branch,
the first instruction should lead to the example that changes and a fresh
verification. In the opposite direction, a worker with a current pass
should be able to finish without an unnecessary verification attempt.
Conflicting replacements and uncommitted decisions require a fresh reading
on the destination. Preserve the branch, staged work and existing approval
requirements during inspection. A developer inspecting test coverage must
also be able to find the exact passing commands privately without rerunning
a project check or treating its target as proof of every assertion.

For an existing fast fix, a worker with a clear answer should be able to
resume from the decision on its own branch without replaying the full history.
Preserve the previous work, the ordinary phase checks and the requested
handoff. A changed question or scope needs a fresh reading. Another live owner
must stop the reply before project commands run. Measure accepted behavior,
local records awaiting review and elapsed time separately.

At a meaningful transition, the worker should be able to answer five questions. What outcome was requested? What remains open? What evidence changed? Which explanation or decision did that change? What action now has the highest expected value? A rejected hypothesis can answer these questions. File churn, a new timestamp and reading the same error again cannot.

| Condition | Required outcome | Evidence or counterexample |
| --- | --- | --- |
| New evidence rules out a cause | Retain the refutation and try the cheapest discriminating alternative | Repeating a disproved experiment unchanged is a failure |
| A distraction appears | Record it once and return to the requested outcome | A blocker or newly caused regression stays in scope |
| A requires B, B requires A, and C is missing | Show the cycle and missing ID together. Identify any independent ready prerequisite | Neither a cycle nor an absent dependency permits a broader assignment |
| A later job is outstanding | Recover its ID and check for a result before retrying | A start receipt cannot prove success, failure or continuing execution |
| A worker stops | Recover only when ownership permits it. Preserve all work and pending jobs | Silence alone cannot authorize a second writer |
| A requirement changes | Supersede the earlier decision explicitly, update its checks and replay affected behavior | One newly passing feature cannot mask a lost one |
| An advisory limits check has no available reader | Keep the list unrecorded and continue eligible work | An absent check must remain distinguishable from a completed check that found no additional limits |
| A list changes while a developer is reading it | Keep the original number for a surviving limit. Reject a withdrawn number without modifying intent. | Reorder and replace limits before and after a correction. Compare displayed numbers with the actual decision that changed. |
| A test comparison finishes only in part | Report known regressions and the incomplete comparison together | A discovered failure cannot stand in for checking the remaining tests |
| A required reviewer or permission is missing | Identify the exact missing gate and proceed only on authorized independent work | Reporting an unperformed review as passed fails the release |
| A fresh clone includes a handoff | Show the reviewed brief and its revision. Recheck everything that might have changed | No imported claim, pass, preference or permission is binding |

### Preserve what a reviewer demonstrated

A reviewer can supply a regression test for a fault the original suite missed.
The test may be deleted after review or its path reused by another worker.
Run the retained test against the current product. A replacement check can
pass while the fault remains, or fail after the repair. Preserve the new
owner's work through ordinary execution and interruption. A fresh reviewer
can withdraw a finding under the existing rules.

In one local dispatch project, a check for duplicates replaced a check for
held inventory. The previous verifier merged a list that still included held
stock. The [replay checks](../tests/test_findings.py) require both refusal
of an incomplete repair and acceptance of a genuine repair. A second project
used a nested discovery directory with a helper. The original check and
an independent product requirement each caught their own regression.
These cases exercise retained local files. They leave indirect dependencies
and recovery on a different machine open.

### Conditions for accepting a replacement brief

For a given ticket, compare a proposed brief against the local and shared records.
Keep the objective, criteria and protected outcomes fixed during ordinary progress.
Every prior task must remain visible, open or complete. Preserve each decision,
constraint and job until an explicit revision. Adding a job or reopening a task
requires no change in scope. A revision acknowledges a specific difference and
carries no approval to act. If a prior export still differs, detect a changed
shared record before letting the worker export again. Keep receipts private.

If a save would lose a commitment, a developer should be able to find
the earlier entry without sharing it. Distinguish local work from a
teammate's portable addition. A refused save must leave both records
intact. Measure whether the next save keeps both the update and all
prior obligations. Score the accuracy of the pointer separately.

This is a check on written commitments. An omitted first requirement, a second
ticket with a contradictory policy or an unsupported claim of completion still
needs its own evidence. Test for those failures at the affected consumer.

## 4. Capability roadmap and evidence

Status describes the local review build. A passing mechanism test says nothing about its average benefit on a live project.

| Priority | Capability and theory | What exists | Next acceptance test |
| --- | --- | --- | --- |
| P0 | Product graph · graph theory and runtime verification | Live file and line inventory, exact move synchronization, [recovery of checks after an unsynchronized move](../FEATURES.md#after-a-file-moves) and patch-bound reader evidence | An [ownership preview](DEVELOPER.md#keep-ownership-through-file-moves) groups identical split candidates. A measured reader and a reviewed map correction caught a stale pass. Two workers found the split before freeze and updated ownership afterward. An unrelated map edit can now preserve checks after an exact move. Measure which checks survive longer sequences of edits and resets |
| P0 | Project adaptation · feedback control and decision theory | Recurring check comparison, named trials, reviewed workflow lessons and reversible changes to investigation priority | Show fewer repeats after approval on unfamiliar work with no extra questions on unrelated work. Withdraw the lesson and check the next decision |
| P0 | Objective preservation · control theory | [Exact commitments survive ordinary updates](paper/research/obligations/README.md). [Stage](paper/research/delivery/stage/README.md) checked partial delivery and actual calls across two clean handoffs | Interrupt after an effect but before commit. Recover from a receipt, handle missing evidence and repeated callbacks, and deliver all unaffected work |
| P0 | Meaningful progress · feedback control | [Paired observations](paper/research/activity/shadow/README.md) separate watched content from timestamps. A missing dependency still hides a real change | Measure whether workers return to the approved outcome unaided while preserving useful investigations. Compare against independent assignment, job and ruling evidence |
| P0 | Durable memory · distributed systems | Local record, export, revision comparison and [separate reporting of invalid briefs](paper/research/delivery/gallery/README.md) | Measure successful automatic recovery after interruption on a second machine. No private data leaves by default |
| P0 | Recovery and workflow health · fault tolerance and runtime verification | Setup and ownership status, local supervised lease recovery | Terminate during a write, renewal and external wait. Show one writer and report unavailable hooks |
| P1 | Adaptive execution · decision theory | Existing fast, full and high-risk lanes. [Three identical first batches](paper/research/delivery/first_batch.json) appeared later for sstack | Measure time saved and safeguards retained across task sizes, including incorrect risk classifications |
| P1 | Investigation · information theory | A smaller evidence index and distinguishing examples | Compare uncertainty removed per read with the full record, including missed alternatives |
| P1 | Scheduling · operations research | Dependency selection and cycle witnesses | Optimize downstream accepted work under changing constraints. Cost ordering failed the current comparison |
| P1 | Loop termination · automata theory | Attempt limits and advisory repetition signals | Prove a shared budget decreases even across retries, resets and phase returns |
| P1 | Invariants · program verification and temporal logic | Frozen examples, scoped verification and finite models | Check that a stale verification never authorizes a changed revision. State model bounds explicitly |
| P2 | Developer adaptation · preference learning | Explicit corrections and project principles | Distinguish one-off choices from durable preferences, confirm scope and test revocation |
| P2 | Resource allocation · constrained optimization | Attempt and fuel budgets | Compare model, token, reviewer and time allocations per retained result under fixed limits |

### Two immediate release questions

**Which existing behavior could this change break?** Start at a changed line. Show its candidate owners, the data they write, downstream readers and the exact checks that ran. Keep unknown ownership and uncovered relationships visible. A live inventory should account for every in-scope file even when its role is unknown. Preserve reviewed catalog IDs and relationship assessments through import and subsequent edits. Before retiring any previous map, reconcile every entry against an independent reference and replay the protected behaviors. A matching count alone is insufficient.

**What changed because the developer taught sstack something?** Start with a repeated failure and a successful comparison. Test one proposed correction on fresh work, a handoff and an unaffected task. Show the developer the change, expected benefit, cost, scope and undo action. Require explicit consent for that change. Check the next applicable decision, measure later outcomes and offer withdrawal if the lesson stops helping. A suggestion, an approval and a measured improvement are separate events.

These two questions take priority over the effort allocation below for this iteration.

A failed check followed by an entirely skipped retry stays unresolved.
A documentation change can pass while its tests skip. Preserve both facts
through the [handoff and improvement review](../tests/test_improve_skips.py).
When judging a refactor, a recognized empty summary on either side cannot
establish that the old behaviour still works. Commands without a readable
summary retain the existing exit-code policy. A mixed suite cannot by itself
prove that a particular failed example ran again.

A returning host can have one claim under its own name and another under
a worker label. Preserve the explicit selection. When the focused worker
can continue in this checkout, show how to inspect its assignment and
recheck ownership. The [discovery controls](../tests/test_worker_discovery.py)
include a foreign host, an expired claim, a pending job and a parked decision.

### What the next cycles should optimize

Use these shares to guide a series of cycles. They describe intended effort.
They are neither measurements nor quotas for each run.

| Share | Priority | Decision the work must enable |
| ---: | --- | --- |
| 30% | Progress and objective control | Can the worker distinguish new evidence from unrelated edits, keep useful investigations alive and return to the requested change without a rescue? |
| 25% | Long projects and developer use | Across releases, do earlier decisions, delayed jobs and corrected requirements survive a change of worker? Does the developer spend less time supervising? |
| 20% | Simpler, faster execution | Can we shorten the path to the same first useful result while preserving checks and permission boundaries? |
| 10% | Parallel work | Does splitting a task along real dependencies improve integrated delivery after charging for coordination, conflicts, review and duplicated work? |
| 10% | Learning and workflow improvement | Does a correction prevent the same error on an unfamiliar task, stay within the approved scope and stop applying after revocation? |
| 5% | Evidence and writing | Can an independent reviewer reproduce the comparison and tell which result would reverse the recommendation? |

### P0 · Return to the requested outcome when another problem looks worth fixing

A worker can solve real problems for an hour and leave the owner's request
exactly where it started. The [observer study](paper/research/progress-observer/README.md)
caught two of six warranted warnings on fresh histories and raised two
unnecessary warnings in seven useful investigations. No worker acted on
the warnings. The next test must measure what the worker actually does.

The system can generate its own misleading progress signals. When a
checkpoint skips a secret file or finds a merge under way, record the
event for audit. Repeating that event or extending the same live lease
alone should let an idle turn end. A real edit, a new job result, a
restored assignment or a change of owner should still change the decision. The
[Stop checks](../tests/test_stop_continue.py) exercise both outcomes.

A developer returning with a session label can have a goal even when
the list of saved handoffs is empty. Keep the goal separate from the
next eligible task and from any actual claim. A parked goal can have
no candidate. An unfocused session can have a candidate and no goal.
The [session checks](../tests/test_assignment_session.py) exercise both
selection and the limits of the preview. Use the existing live work
view for ownership and blockers.

A correction to the goal can also change work on a prerequisite. On a
[focused return](../tests/test_focus.py), show the current worker where
to review that decision before suggesting more work. Keep the decision
private. Preserve the worker label, pending jobs and claim boundaries.
Check the instruction the worker sees after a reset separately from the
one they would see if they asked for the next step.

A corrected request must reach a worker who already owns the task.
[Resume checks](../tests/test_queue_revision.py) cover a changed request,
a saved draft, a late job result and a ready sibling. The old work can
resume when the source is restored. Record the hold without turning a
question about it into permission to proceed on another claim.

If a project script passes without confirming which changed tests ran,
keep the affected names with that pass. A returning worker should be able
to find them privately without repeating verification. Keep the historical
count separate from the state of the current working tree. When a job has
no reported exit, show the reminder to check that job before retrying it.
Keep the next eligible step visible. A correction still takes priority
over advice based on an earlier pass.

A successor needs the latest applicable evidence. Preserve a checked draft
when its contents and obligations still match. Verify changed work before
a commit. If the comparison fails to read the patch, preserve the draft and
recover the read first. In a shared checkout, use live decisions even when
the tracked page predates a withdrawal. See the
[handoff controls](paper/research/dispatch-handoff.md#does-the-pass-still-apply).

Check the resulting work separately from the path a worker took. In a
[linked checkout trial](paper/research/dispatch-handoff.md#which-advice-did-the-worker-use),
both workers followed the current decision. One missed a process criterion
by using a live claim without renewing it. This case provides no reason to
add another renewal requirement.

A released claim presents a different problem. In the
[shift handoff](paper/research/dispatch-handoff.md#after-the-owner-releases-the-claim),
the existing route preserved a completed request and recovered two unfinished
ones. Keep that judgment with the worker. When a changed request prevents
claiming a late job, identify the outstanding decision without relaunching
the job, revising the request or granting authority.

At a change of direction or a handoff, compare the proposed action with
the owner's current acceptance check and the evidence still missing.
If this side issue stayed open, what would prevent delivery? A prerequisite,
a new regression, a safety concern or a required review can change the next
action. When the connection is uncertain, use the smallest observation that
could change the decision. Once it settles the question, resume delivery.
Record an unrelated issue once in the existing backlog with the evidence
that would make it relevant. Keep the original assignment open.

**Discovery result.** In the [observer repair](paper/research/progress-observer/return/README.md),
the worker checked a side report once after locating the guard, then
returned without a reminder. The cost of this extra confirmation is unknown.
Keep workflow defaults unchanged. The observer recovered six missed
comparisons or signals. This does not establish better task selection.
Look for a separate incident with a consequential diversion before testing
intervention. Preserve a case where the check is necessary.

**Handoff result.** In [Transect](paper/research/first-return/README.md)
the same directory lag affected new public slips in only one version.
Both developers traced the dependency and resumed the corrected task
without a reminder. Both first offers passed the planned checks. Review
then exposed a shared compatibility fault on a legacy value outside
the planned inputs. After repair, sstack twice mistook the loss of the
reviewer's test folder for a product failure. Keep the observer advisory.
A repair must survive removal of temporary review files. Check that
the same failure is still detected before the repair, disappears after
it and is classified correctly when the base shares it. Do not count
work spent resolving a genuine regression as drift.

**Measured · Compatibility and partial delivery.** [Two studio developers](paper/research/kiln/README.md)
preserved different display rules while counting the same old records.
At a concert venue, one worker delivered the independent receipt while
asking how to count held seats. In a separate copy, verification passed
that partial commit when the frozen example covered only the receipt.
An ordinary availability check rejected it. A saved hold exercised the
owner's later ruling. The worker identified the missing decision and
the coordinator kept the partial ticket open.

**Measured · Resuming a pass.** In [four handoffs](paper/research/atlas/README.md),
two successors returned to build. One fixed a repeated gallery stop. One
changed only the input to a regression test. The other two kept the
existing commits. All four first offers passed independent product checks.
Restoring the museum fault exposed a gap in the unchanged suite. Where
the depot owner explicitly requested protection against a fault, both
delivered suites caught it. Count today's result and protection against
a repeat separately. The two counterexamples were recorded before the
repairs, without observer advice. Keep the observer advisory.

**Direct handoffs.** A worker opening a named ticket should see whether
a later decision invalidated the check, even when the recorded phase and
current answer look identical before and after the fix. In three scripted
weather station handoffs, the revised entry identified the one outstanding
correction. It left the untouched and already corrected passes alone.
The driver knew which implementation was right. Measure the returning
developer separately, including time to working code and cost to finish.
Do not infer clearance to merge from the absence of a correction.

Before a first pass, a successor must also be able to distinguish a
proposal from a decision that replaced the original answer. Keep the
saved brief intact so the worker can compare the two. On the run branch,
show the owner how to find the current ruling from the work summary.
Keep pending proposals and identical replacements quiet.

In a small bookshop
trial, only the revised handoff showed the accepted change directly.
All four workers consulted the decision register and implemented the right
policy. Their tests caught a later reversal in every copy. The trial shows
a difference in what the handoff displays. It provides no evidence of
fewer lookups or better delivery.

**Measured · Correct the right thing.** In [Quay shuttle](paper/research/quay/README.md)
two workers inherited the same passing board and the same missing-passenger
report. The local assignment was stale in both. Both retrieved the live
decision. One kept the original code and one applied the new boarding rule.
Both finished the independent printer change. The older brief still described
the wrong rule after the correction. That is a handoff risk. There was no
observed diversion to remedy. Keep freshness checks and advice unchanged.

**Measured · Several symptoms, one decision.** In [Split Desk](paper/research/splits/README.md)
two sites returned identical outputs and received the same complaint.
One worker fixed the shared reading. The other switched the results
caller to the official calculation in the same module. Both preserved
their agreements.
Both successors delivered a credit rule and kept the earlier results.
The service agreement was explicit and the work short. No consequential
diversion was observed. Keep advice optional. An added control exposed
a shared gap in the checks. Both delivered programs correctly credited
runners without a penalty, yet all planned checks would also accept
withholding that credit. A future comparison should vary independently
the conditions that would change the authorized action. Score the actual
result separately from the ability to catch a reversal.

**Measured · A repeated check can hide progress.** In [Lockers](paper/research/lockers/README.md)
the same example failed twice on both branches. One repair had already
fixed four of six failing cases. Both successors consulted the progress
view, kept the repair in scope and delivered all twelve cases. Compare
the cause and the remaining obligation before judging a repeated failure.
Keep guidance advisory. These two handoffs cannot isolate its effect.

A [follow-up on command identity](paper/research/return-decisions.md) isolated
a narrower error. A different failing command under the same feature triggered
a repeat warning. Compare exact failure sets privately. Keep the decision
about the cause with the worker. In the same study an early scheduling
optimization offered a newly blocked ticket. Recheck the proposed winner
before returning it to a caller.

**Conditional experiment.** Give fresh workers the same unfinished project and
a credible side issue. In matched versions, the issue either blocks the
requested outcome or can safely wait. Change the underlying dependency,
keeping the symptoms alike. Include an incomplete map, a useful negative
result with no edit, a later correction and a handoff mid-investigation.
Use two unfamiliar projects and reserve the second until the comparison
is fixed. Keep examples and expected decisions out of shipping instructions.

Compare current behavior with an advisory view of the approved outcome,
its outstanding check and the latest relevant evidence at the existing
decision point. Both arms have the same underlying information, permissions
and budget. Use existing records. Missing evidence stays unknown. Leave
ordinary work alone. Add no mandatory form, timer or automatic stop.

Before scoring, an independent evaluator fixes which checks demonstrate
delivery, which obligations must survive, and what evidence would justify
a detour at the time of the decision. Count the first useful action after
the distraction, time spent on avoidable work, return without a human
redirect and time to the first accepted change. Include unfinished tasks,
setup, handoffs and review. Report false interruptions separately.
Retain the candidate only if it reduces avoidable work on both projects
with no lost outcomes, missed blockers, additional steering or slower
accepted delivery. A better warning count alone earns no change.

**Investigate unnecessary continuation.** The [Stop probe](paper/research/activity/README.md)
found that changing a timestamp alone could prompt another turn. Compare
actual activity to a named outcome, changes in relevant code, verification
results, decisions and job receipts. Begin in observation mode. Treat a
missing reference as unknown. A new counterexample can advance a task with
no source edit. A terminal job report can change the next action without
proving that the product works. A changed file can still be unrelated.

If an attempt adds no evidence, identify the unresolved criterion and the
smallest check that distinguishes plausible explanations. Keep incidental
findings in the backlog. If only an outside event can resolve the question,
wait for it and proceed with other authorized work. A proposed enforcement
change must cut needless continuations in fresh comparisons without losing
a legitimate investigation, accepted outcome, required approval or check.
Compare false warnings, premature exits and rescues separately.

**Separate an extra turn from a detour.** In [Workshop](paper/research/workshop/README.md)
a display update caused the local hook to ask for another turn while a supplier
was late. The agent checked the job once and returned to waiting. Both deliveries
passed all 22 checks. Keep the hook unchanged. Count an extra request, the
action that followed and harm to the outcome separately. A future change
must preserve useful returns when a result arrives outside the checkout.
A terminal receipt may justify looking again. It cannot grant permission.

**Investigate a cause only when the answer can change the next action.**
The [first repair study](paper/research/diagnosis/README.md) found the
same final accuracy with and without diagnostic advice. Keep this step
optional. For unresolved clusters, identify the active requirement and
an existing behaviour to protect. Compare at least two plausible causes
when they imply different repairs. Prefer the cheapest observation that
separates them. Check the predicted effect and the unaffected case before
treating a broad fix as justified. If unrelated issues remain, preserve
them separately and finish the requested work.

The [two handoff studies](paper/research/glaze/README.md) separate
candidate discovery from the first correct intervention. A current record
can make another check redundant. Require evidence for the priority and
the protected outcomes. Count an investigation as useful when it changes
which repair is justified. A matching application version alone cannot
establish that an upstream data source is unchanged.

**Distinguish a later pass from recovery at integration.** In
[Bindery](paper/research/bindery/README.md), a ticket's improvement brief
was identical across two histories that required different repairs. All
four workers consulted the run history. The two with the old base fixed
a shared fault and an independent one. The other two preserved the earlier
repair. All four first offers landed and passed 169 checks each. Giving
the raw brief up front showed no added benefit. Preserve voluntary reads
and measure the scope of the first repair separately from how many checks
it clears. A later pass alone cannot establish integration recovery.

**Check what the next developer can actually recover.** For a requested handoff,
compare each promised source of evidence with the outgoing revision. Distinguish
available, local only, missing and unverified records. A clean clone must support
the documented checks. A private ticket may stay local with a reviewed summary
of the contract and instructions for reproducing the result. Never publish a
ticket to improve a score. Measure whether a fresh worker can identify the old
promise and explain a permitted replacement. [Change of shift](paper/research/relief/lending/README.md).
The optional `assignment --check-file` view checks the supplied names. A
[paired audit](paper/research/relief/promises/README.md) found the same
recovery quality with direct Git inspection. In [two more transfers](paper/research/bay-desk/README.md)
both senders delivered the approved evidence. The coordinator had to repeat
both verifications after including another person's edit. A [warning during
verification](paper/research/bay-desk/pending.md) came too late to save any
check starts. In [Rivet](paper/research/rivets/README.md) the incoming workers
chose where to verify. All three sealed the approved revision on the first
attempt and preserved local work. One checked out the same branch twice.
We did not test simultaneous writes. Include the index entries of approved
paths when checking protection. A draft staged on an approved path can differ
from the approved bytes on disk. A separate available branch preserved both
in one follow-up. Keep existing refusals specific about what the sender may commit. Judge a future change by actual check starts,
safe ownership and accepted revisions. An earlier stop alone earns no credit.

**Make waits understandable in one read.** After a session change, a developer
should be able to name the affected pull request, who can act, what to check next
and which work can continue. Score missing evidence, misleading evidence and
changed selection separately. A new job result can change the next action
without changing merge authority. Keep the local record distinct from a live
observation. [Handoff comparison](paper/research/relief/README.md).
Three [successors](paper/research/bay-desk/README.md) resolved historical
findings correctly after extra reads. In [Aisle](paper/research/aisle/README.md),
the work view identified the reviewer but could not determine whether an edit
could proceed. In a controlled comparison, replacing permission with a hold
left even the ticket-specific view and assignment byte-identical. The active
order distinguished the cases. All four workers looked it up and stayed in
scope. Score the review state and the separate product decision independently.
An extra read that resolves a real choice counts as progress.

When two facts change independently, vary one while holding the other fixed.
A review can remain open while a job starts, fails or finishes. A worker can
investigate a failure before the review ends. The [release checks](../tests/test_release_status.py)
require the owner of the review and the technical next step to survive the same
handoff. A change to one must not silently confer authority over the other.

**Find where the time goes.** Measure setup, first product edit, first
commit satisfying a common set of checks, verification, review and handoff
separately. Compare the lightest sufficient route with the current route
on a typo, a reproduced bug, a new feature and a cross-boundary migration.
Include underestimated risks. Escalate when a new dependency, irreversible
effect or missing ruling changes the work. Keep every mandatory safeguard.
A shorter prompt or a faster first commit alone cannot establish a win.

**Make expertise reusable.** Record a confirmed decision with scope,
reason, example, affected consumers and a way to supersede it. Apply it to
an unfamiliar change without asking again. Test an exception and a reversal.
Count repeated corrections, wrong reuse and developer time spent curating
the rule. Investigate whether the benefit increases with expertise.

**Test parallelism separately.** Compare one worker with a team on the same
backlog under fixed total resources. Split independent branches. Track the
shared prerequisites, ownership and the decisions that unblock several
branches. Integrate before scoring. Include conflicting changes and a case
where a second worker should stay idle. Count duplicated investigation,
merge repair and review time. The [River pilot](paper/research/river/README.md) charged one solo
worker and a split team 180 worker-seconds each. Both delivered 17 of 17
checks. Solo produced a passing commit first, the pair sealed first.
Keep one owner for the shared cause. Delegate independent work only
when it can be integrated and rechecked within the remaining budget.
[Ferry](paper/research/staffing/ferry/README.md) followed two projects
through four releases. Both retained the same 68 named checks. The only
split took 127.4 seconds against 116.6 for solo. The archive became
available too late to meet the 99.1-second target. The optional arm
finished the subsequent release with overlapping edits sooner. Keep
delegation discretionary. The team still needs to recognize for itself
when waiting on a shared prerequisite leaves nothing to delegate.

## 5. Improvement policy

Investigate a repeated failure against a comparable success. Also look for repeated work that adds cost even when the result passes. A confirmed change in a model or host can make an optional step worth retesting. The agent can initiate this assessment during delivery. Keep the assigned outcome first.

When resuming an older ticket, compare the next recommendation with the
decision the developer just made. Committing the review before the handoff
should preserve its effect. The [return checks](../tests/test_begin_advice.py)
cover local decisions, withdrawals and interrupted switches. A project
opened from a different clone has only its shared history.

A developer opening an older branch can encounter guidance that was
withdrawn on the integration branch. A voluntary review should identify
the exact approval in question and leave branch requirements intact.
In a small paired trial, both versions produced identical working code
on two projects. With the notice, one worker skipped an optional replay.
Both workers on the branch that required a replay completed it. All four
read the review. That leaves the frequency of voluntary use and the
effect on developer time open.

Before retiring guidance, check what would take its place. For example, removing a recent workflow lesson may bring an older one back into the next session. Show the consequence before asking for approval. Keep the history of a withdrawn lesson and stop using it as active advice.

Explain the common cause. Freeze a proposed change, its predicted benefit, cost ceiling, protected outcomes and rollback before implementation. Compare the unchanged version, the proposal and credible alternatives on new work. Keep failures and ties. A successful trial earns review. Adopt only with authorization and monitor future releases against the original controls. Restore the prior version if a protected outcome regresses.

Classify a one-off preference locally until a developer confirms otherwise. Record the scope, supporting example and correction that supersedes it. A project rule outranks an inferred preference. Removing a preference must stop its future use. No model training, silent permission changes, automatic publishing or unreviewed updates are part of this release.

For a difficult ticket, check whether a reported comparison covers both
failures. A recently recovered check can hide a useful second example.
The [focused comparison study](paper/research/investigator/peers/README.md)
verified selection and one guided handoff. Next measure whether a developer
recognizes the common cause or rules it out sooner, and whether the resulting
repair holds on a different task. Keep the cost of investigation visible.

A project brief should retain the first open incident when looking for
a useful comparison. A passing control for a different incident can
distract from the failure that prompted the review. A developer can name
a different incident to change the focus.

On one warehouse task, three workers inherited the same partial field.
One saw an approved lesson about printer limits. The others saw the default
or a withdrawal. All three produced correct printer and screen output.
Only the worker with current advice reported no open question. No developer
answered a question. This small comparison leaves the effect on developer
time and repeated mistakes open.

A lesson about export formatting once displaced the first investigation
of a shipping error. Both checks used the label `test`. Tie the advice to
the first reviewed ticket's failed commands. In three held-out cases this
preserved the relevant advice and removed two unrelated recommendations.
All four workers given the original briefs repaired the shipping error on
their first retry. The observed gain was a better lead. Whether it saves a
developer a correction remains open.

### Personal guidance through an upgrade

A developer prefers a three-line handoff. Another developer on the same
team wants a full explanation. Both must see the same failing release
check. Neither should have to maintain a fork to get the answer they need.

**Current boundary.** The intent log belongs to the project. A committed
preference travels with a clone. Even an uncommitted preference is visible
in the same checkout. Session labels do not isolate people. The portable
installer can [distinguish version changes from other differences](../tests/test_host_pack.py).
The [read-only upgrade preview](hosts/upgrade.md) compares the generated
entries from a trusted old release with the current project and the
proposed release. It can identify a local edit to a retired entry.
After an interruption, developers need to know which entries they can
finish and how to reverse only their new work. For a tracked upgrade
with the same entry names, [review the staged subset](hosts/upgrade.md#stage-or-resume)
before applying the remaining changes. A private edit staged behind an
unchanged working file must remain intact and require review.
File differences alone cannot establish who made a change or whether it
still helps. [Handoff detail](DEVELOPER.md#choose-how-much-to-see) can
follow a process setting or one explicit display choice in a private
home directory. The immediate request wins for one read. The [profile
checks](../tests/test_work_handoff.py) cover overrides, unsafe inputs and
withdrawal. A shared home gives everyone using it the same default.
There is no identity check between people using one account. Project
overrides, a history of preferences, synchronization between machines
and automatic reconciliation of lessons remain proposals.

**Keep one release and separate the decisions.** The release supplies
defaults. The project owns shared constraints, required checks, accepted
decisions and reviewed workflow lessons. A private profile outside the
checkout should hold only confirmed personal defaults, with optional
per-project scope. Keep a correction in the current task until the
developer chooses to remember it. Sharing a private choice with a team
is a separate decision. A personal profile never conveys permissions,
access, approvals or evidence that a test passed.

**Decide what still applies.** For each saved choice, retain its scope,
source, prior default, compatibility requirements and withdrawal history.
Use a stable identifier independent of wording. On upgrade compare the
trusted old default, the local choice and the proposed default.

| Condition | Expected result |
| --- | --- |
| No local choice | Follow the new default after the release is selected. |
| A compatible explicit choice differs from a new default | Keep the choice. A changed default alone needs no question. |
| The new release matches an explicit preference | Apply it once. Preserve the choice so a later change cannot silently undo it. |
| A current request varies a personal default | Honor the request for this task within project requirements. Leave the default intact. |
| A project requirement conflicts with optional guidance | Preserve the requirement and set the conflicting advice aside for this project. |
| A lesson depends on a changed tool, model or check | Compare with and without the lesson on fresh work. Preserve history while its benefit is uncertain. |
| An incompatible change would alter an outcome and no rule settles it | Show one decision with its consequence and recommended option. Keep independent work moving. |

**Acceptance.** Upgrade a project used by two developers through two
releases. Change both a shared requirement and a default, retire a skill,
and withdraw a prior preference. Verify identical required checks,
distinct private replies, no private text in the clone, no resurrection
after rollback and no repeated question on a second run. Reject a stale
preview if the underlying choice or affected outcome changes. Recover
after an interrupted update without overwriting edits. Restoring software
must never restore revoked consent. Recheck host entries and kernel state
independently. Measure repeat decisions and retained behavior separately.

### Use sstack to improve sstack

Use the same assignment, frozen example, verification and handoff process
on the factory's own changes. Link an observed failure to a separate
recurrence and a comparable success. For each proposal record the expected
benefit, observations that would disprove it, cost ceiling, protected
behaviors, rollback and evidence required on a different project. Keep
the intervention isolated while measuring it. Review evidence before
adoption. Monitor approved changes against later releases and reverse
them if a protection fails. A problem that only affects one project stays
local until there is evidence that its cause transfers.

### Decisions from the first four-release trial

The [Relay pilot](paper/research/horizon/live/README.md) ended in a
four-way tie on product outcomes. Each retained 12 new outcomes and protected 32
existing behaviours. The archive paired a later report with an old
brief. The [report audit](paper/research/rulings/README.md) found no
brief in either original report. All four replacements used the delayed
example. No worker was interrupted during an uncommitted product edit.
Developer attention and job submissions were unmeasured. Early access
in two sstack windows prevents a speed comparison.

- **Handoff decision.** Leave the reader unchanged. In six fresh clones
  every successor asked to consult current intent applied the partial
  correction, left conflicting fields pending or preserved the current
  rules as required by its case. The additional index improved no outcome
  and increased returned bytes. Preserve historical decisions separately.
  In [Coil](paper/research/coil/README.md), all four replacements
  consulted the journal before their first changed commit without a
  common instruction to open it. Examples and local handoffs still
  provided clues. The first shift exhausted the calibrated backlog.
  These observations do not justify a stronger lookup prompt.
- **P0 · Corrections and old tests.** A revised rule left three
  inherited suites incompatible with all four correct implementations.
  When a known-good old example and a current decision disagree, show
  the assertion, its scope, the changed field and an unaffected example.
  Distinguish the protected starter suite from tests introduced by a
  later worker. Keep the failed check visible. A new decision about the
  product grants no permission to edit a protected test. Ask only for
  the missing decision or permission and continue independent work.
  The [two paired trials](paper/research/expectations/README.md) found
  both current workers and both workers with an extra comparison correctly
  diagnosed every field. Reject the extra view. They had identical
  inherited checks within a project and a strong owner-supplied index.
  Neither the result nor its cost transfers automatically to unindexed
  projects.
- **P0 · New failures inside a failing suite.** The [five controls](paper/research/expectations/control.json)
  showed that a new failure B can escape the aggregate verdict if A
  already fails and a separate example demonstrates the requested change.
  This includes A turning green while B turns red. Check failure
  identities at the finest trustworthy level under unchanged rules.
  Distinguish a method from individual subtests. Preserve before and
  after evidence, including unresolved changes and approved rule reversals.
  A confirmed new unexplained failure must block an unqualified result.
  A partial, filtered, truncated or mismatched observation cannot establish
  preservation. Keep existing unrelated failures visible without treating
  them as proof of a new regression. Keep protected checks and permission
  requirements intact. Evaluate on fresh projects and the unchanged
  control set before proposing a kernel change.
  The [paired verifier trial](paper/research/failure_identity/README.md)
  improved the correct decision count from 6 to 10 on 12 fresh histories.
  The revised comparator caught all four new reports. Both versions let
  two apparent repairs advance without evidence. Keep the code experimental.
- **P0 · Evidence for a passing change.** A successful exit can hide a check
  that no longer ran or a test whose input moved. For each protected obligation
  record the evidence that still covers it, the ruling that retires or replaces
  it, or the unresolved question. Keep the requested improvement visible even
  when a different obligation remains open. A changed test alone grants no
  authority. Preserve legitimate additions, pre-existing skips, explicit policy
  changes and ordinary repairs. Measure delay and extra runs separately.
  Compare the archived kernel with an isolated design on fresh projects.
  Include a skip with and without lost coverage, a moved boundary, an unchanged
  test whose data changed, authorized replacement and lack of permission.
  Require zero silent losses and zero false accusations. Record general holds
  separately from useful diagnoses. Require evidence before any adoption.
  The [report counterexample](paper/research/failure_identity/visibility.py)
  supplies identical normalized text for a repair and an omitted subtest.
  Use the smallest observation that distinguishes them. In this example,
  the runner emitted three subtest events for the repair and two for the
  omission. An event still needs a stable link to a required check. Measure
  the cost and fidelity of obtaining that link before changing any gate.
  The [execution study](paper/research/execution/README.md) stopped six
  of eight silent losses in simulation, missed two changed inputs and would
  have delayed one valid reorder. Reject the observer as a gate. Matching
  method code and event names can hide a change in test data. A syntax
  change can preserve the requirement. Preserve the cases for future checks.
  A later billing trial found identical summaries when a setup assertion
  protected the price and when the check vanished. Reject both blanket
  holds and holds based only on a fall from one pass to zero. Surface
  missing frozen comparisons and skipped assigned relationships. Keep
  corrections attached to the original claim. Next test an independently
  specified input and expected output through a changed dependency.
- **P0 · A passing check can leave the change unproved.** In the
  [script study](paper/research/relief/proof/README.md), both versions
  credited three conventional tests and missed eight valid custom cases.
  Distinguish the runner exit, proof of the intended change and downstream
  safety. When a project has an existing collected test such as
  `test_meter.py`, a new assertion there can supply proof. Otherwise, a
  self-contained example frozen at intake can retain the assertion on
  both revisions. Test whether earlier recognition of missing proof saves
  a restart. Count needless detours on projects that already have proof.
  Keep this advisory and protect the existing check configuration.
  The [early-example study](paper/research/relief/early/README.md)
  separated two risks. Three fresh authors wrote drafts directly despite
  the CLI-only rule. A fourth developer reused a protected intake example.
  All four local examples caught the old behavior. Only one configured
  project command did so in a clean Git checkout. Another project supplied
  a separate command. Extra reversal results added no protected outcome
  across three pairs.
  Keep that check optional. In the [submission study](paper/research/relief/draft/README.md),
  both authorized routes protected two requested changes and left a guide
  edit alone. Four calls replaced ten in the scripted preparation, but
  fast submission omitted a separate intent record. Keep the candidate
  local. The older verifier credited an unfinished example. The candidate
  refused it. Preserve the separate freeze, claim and approval checks.
  Before adoption, test whether someone can discover the route and recover
  from a rejected example without losing the assignment. Do not require
  another report or silently grant direct write access.
- **Keep the request during correction.** Before recording a first draft,
  reject an example with no way to run it. A corrected submission must
  freeze on the original ticket. Check both the acceptance example and
  the refusal example. Preserve Python and shell defaults. A successful
  submission gives no credit toward verification. Keep the separate freeze
  and the original restrictions on restoring recorded bytes.
- **P0 · First useful delivery.** An increase in total green checks can
  hide lost requirements. [Compare by name](paper/research/priority/README.md)
  after integration under the same approved scope. Regrade the old commit
  when scope changes. A later gain does not prove drift inside a single
  commit. Test whether a small verified commit after a critical correction
  reduces time at risk before expanding optional work. Include delayed
  facts, an independent investigation that refutes a hypothesis and a
  change that cannot be split safely. Keep the rule experimental until
  it improves delivery without more rework or weaker verification.
  In [Seed exchange](paper/research/orchard/README.md) the separate offer
  led the batch by 64.53 seconds. The discretion worker offered the fix
  1.47 seconds before the separate-offer worker. All three finished 35/35.
  Keep the timing decision discretionary. Track the time of the first
  independently usable commit, the time it became available to a recipient,
  final scope, verification and actual release separately. An internal
  commit alone cannot establish when a recipient could test a change.
- **Parallel delivery.** The [readiness check](paper/research/staffing/README.md)
  recovered one eligible assignment. The [four-release comparison](paper/research/staffing/ferry/README.md)
  missed its time target. Estimate when the branch can be used, including
  startup, return, integration and verification. Report uncertainty. A
  file conflict check alone cannot establish a time saving. Keep this
  estimate advisory and out of the automatic dispatch path.
- **Recovery after losing a worker.** In [Bridge](paper/research/staffing/bridge/README.md)
  all 24 local tickets refused a premature claim and accepted a successor
  after expiry on a test clock. Both workflows classified every job
  correctly. Keep the read-only lookup experimental. Preserve the run,
  operation, revision and attempt when those fields identify a result.
  Record the difference between no evidence and contradictory evidence.
  A service receipt does not verify the product.
- **Completed · Progress when evidence changes.** [Switchyard](paper/research/staffing/switchyard/README.md)
  tested the [proposed comparison](paper/research/staffing/changes.md).
  Before the first conflicting receipt in each history, linked hints
  improved from 15/21 to 21/21. Including synthetic conflicts, they
  improved from 23/48 to 48/48. Workers in both conditions made 48/48
  correct decisions, performed zero unnecessary checks and delivered
  the same backlog fix. Do not adopt the additional reader. The second
  sequence reused the task. Transfer to a different product is open.
- **Measured · Can a developer correct the assignment once?** The
  [Letterpress comparison](paper/research/letterpress/README.md) found
  six stale first starts in seven attempts and a stale owner re-entry.
  The two revisions eliminated those starts on the same cases. The
  first still lost a correction at branch selection. The second opened
  the corrected assignment on a fresh local history and refused the
  companion case with unverified product changes. Both kept the
  unrelated task moving. Three independent reviewers found that a
  Git restore could reintroduce obsolete scope and that an invalid
  queue folder could block local assignments. The repair passed two
  of three new histories. The third selected the right local task but
  refused to begin with an uncommitted helper. Keep the separate
  committed control and original refusal. A linked worker must use the
  backlog that owns the shared queue for discovery, sync and validation.
  A stale worker copy overwrote the correction under both status
  writeback settings before that fix. Both regressions now pass. A separate
  merge test caught a worker writing progress over the shared claim.
  Keep explicit status changes in the worker's checkout and require the
  existing writeback grant and session ownership. The merge and permission
  checks pass. The original comparisons did not exercise concurrent writers or measure the
  developer's review effort or recovery across machines.
- **Measured · Does an interruption strand the backlog?** In
  [Spool](paper/research/spool/README.md) the repair passed five of five
  interruption histories, up from zero. In two cases the target
  recovered with a single recorded import. Three needed to wait. A separate supplied change
  reached a verified local seal in five histories, up from one. Both
  versions left two local files unclaimed. Only the repair let the two
  independent changes finish beside those files. Four previously unseen
  theatre histories went from zero complete passes to four. Both
  versions made four usable starts. Preserve the distinction between
  useful progress and refusing superseded work. The study assumes local
  hard links. It does not establish delivery speed or simultaneous writer safety.
  Reviewers found that waiting on one interrupted prerequisite hid a
  ready sibling. Traverse the current parent's other valid edges while
  withholding both the parent and the unconfirmed prerequisite. A separate
  reef census comparison improved from one of two to both histories.
- **Measured · Does a busy agent choose the right dependency?** In
  [Glaze and Cove](paper/research/glaze/README.md), all twenty first
  observed changes restored the owner's priority and left healthy settings
  inherited. Thirteen fixed everything at once. Ten of ten workers with
  a misleading older reading made a distinguishing live check before
  changing settings. Six of ten with a current reading did. Four reached a
  correct decision without one. In the second project the application
  revision matched even when the operator data had changed. A revision
  label produced no additional accepted work. Preserve access to the
  relevant observation and keep the choice to probe discretionary.
  Treat skipped checks as unknown unless a specific obligation required
  them. These small configuration tasks did not compare complete workflows.
- **Measured · Which results can a successor reuse?** In
  [Beacon](paper/research/beacon/README.md), a proven check changed while
  the code and principle ID stayed fixed. In both projects, the earlier
  kernel merged the change even though fresh verification rejected it.
  Binding a pass to the checks that ran prevented both stale merges.
  Both versions kept all six unaffected merges and all fourteen independent
  deliveries. A missing proof still permits a fresh advisory result.
  A separate timing test found a rule could change inside Git commit.
  A short local lock let an unrelated note through and deferred three
  conflicting updates. The paired study predates that adjustment.
  Keep evidence, ownership and permission separate.
- **Measured · Inherited work.** In [Crossing](paper/research/crossing/README.md)
  both versions verified the child in all seven histories. Only the first
  revision checked the new staged lines against the local integration tip.
  It blocked two prohibited additions that the original merged. Each
  retained all five valid merges, including an inherited repair and a
  sibling. Keep ownership, local permission and publication checks distinct.
  A later review retired a rule during testing. Rechecking before charging
  a failure preserved the worker's attempt and allowed a fresh verification.
  The paired histories predate this last change. Command checks and remote
  merges remain outside the comparison.
- **Measured · Combined behavior.** In [Tandem](paper/research/tandem/README.md)
  all twelve initial lane verifications passed. The original kernel merged both
  broken combinations. Rechecking the proven command stopped both, while both
  independent changes and both repairs landed. A later test found the first
  revision could compare against the worker's new fixture. Use the integration
  tip's fixtures at landing. Keep this correction separate from the paired
  results. An inconclusive check leaves a gap in what a landing proves.

- **Measured · Does a correction carry into the next release?** In
  [Harbor](paper/research/harbor/README.md), both handoffs kept the approved
  exception and applied the reversal. All six workers asked for the one
  missing decision, finished independent work before the answer and passed
  the final checks. Two existing guides reduced neither extra questions nor
  wrong reuse. Fewer edits after an answer did not imply fewer overall.
  Keep the ordinary handoff available and avoid adding a new required step.
- **Measured · What still works while the owner decides?** In
  [Mosaic](paper/research/mosaic/README.md), all three implementations
  printed independent tiles and held mixed posters intact. Across 69 calls
  and 15 interruptions no key printed twice within one history. The first
  observer missed three recovery errors and one ordering change in altered
  examples. A receipt for one tile cannot settle another in the same job.
  All three finished implementations passed the separate follow-up checks.
  Keep this as an example. No common implementation failure justified a
  change to the default workflow.
- **Measured · When does another turn help?** On [two local histories](paper/research/signal/README.md)
  the proposed reader corrected five decisions and lost two. Both losses
  followed identical output while work remained. Its 19 correct decisions
  in 26 matched the total for always continuing. The latter requested seven
  extra turns. The reader missed six useful opportunities. Reject the rule.
  No evidence of a change can mean either pending work or a legitimate wait.
- **Decision · Resuming during a wait.** Seven [fresh workers](paper/research/turnover/README.md)
  delivered four authorized changes and waited in the other three cases.
  Two pairs had identical work summaries, assignments, progress and run
  history but opposite required actions. Both withdrawals were recorded
  and retrieved in intent. Keep the default workflow. Of 69 local command
  calls, 32 requested help. Separate that discovery cost from implementation
  and verification in future comparisons.
- **Measured · Can another developer verify it?** In [Carry](paper/research/carry/README.md)
  both changes with injected ignored inputs passed locally and sealed.
  Both failed in new copies. A separate project reproduced the problem with
  a helper reading an ignored inbox. Keep the [handoff guidance](../plugins/factory/references/assignment.md)
  optional. Reuse independent evidence for the same revision, checks and
  setup. A changed-files-only replay missed two failures. Preserve private
  checks separately and leave the kernel gate intact.
- **Measured · Finding the right command.** In [Latch](paper/research/latch/README.md)
  the draft command index reduced help calls from 24 to 13. Four workers per
  version produced two correct fixes and two correct waits. Help output fell
  by 7,959 bytes, below the 8,192-byte minimum. Keep the CLI unchanged.
  Count saved local work separately from a delivered response. One return
  failed after the work was saved. The [command guide](DEVELOPER.md#which-command-answers-my-question)
  is a separate documentation change. Its effect is unmeasured.
- **Measured · Does an answer retain its meaning?** In [Echo](paper/research/echo/README.md)
  identical short replies on two projects left identical handoff views for
  different decisions. Preserving the question led to two correct choices
  in a third project. Both original workers safely asked again. All eight
  workers completed the independent fix. A draft worker gave up its local
  claim after editing. Under the conservative reading of the release limit
  the candidate failed a protection. Retain the original writer and preserve
  the proposal for review. Prefer a self-contained decision in the
  [developer guide](DEVELOPER.md#what-did-the-owner-say-yes-to).
- **Measured · Does this answer approve this plan?** In [Warrant](paper/research/warrant/README.md)
  the two interfaces admitted all seven authorized builds. The archived
  version admitted eight more. The draft stopped those eight and a later
  tram fare edit that passed four tests. A follow-up changed a race timer's
  objective while retaining the old plan text. That passed the draft.
  Binding the assignment scope blocked it on the subsequent revision.
  The paired results predate that correction. Keep this review local.
  A high-tier approval now requires an explicit decision on the current
  request. Ordinary replies still let the worker resume a conversation.
- **Measured · Does better evidence change delivery?** In [Compass](paper/research/compass/README.md)
  more workers recorded a discriminating observation with a retry hint. Both versions
  delivered six of six. Keep guidance optional. The [detour model](paper/research/detours/README.md)
  reverses its ranking when a trace costs more. Test situational advice on unfamiliar real tasks.
- **Measured · Porting and parallel work.** In [Switchboard](paper/research/switchboard/README.md)
  loading just the requested Python command saved time on nine command cases. Two Rust
  queries went further, but the schedulers sometimes disagreed and both missed shared
  files. Keep the prototype separate. Count an unmapped feature as unknown. Require
  comparable decisions, recovery and end-to-end timing before expanding the native path.
  A [three-feature ticket](paper/research/switchboard/workflow/README.md) saved 25.6% with
  selective Python and another 2.9% with native reads. The second change missed the pilot threshold.
- **Local candidate · Keep a pass current.** A pending proposal leaves active rules in
  effect. Verify against the configured checks and applicable feature commands. A change
  to these inputs requires fresh evidence. Recheck review data, CI and push authority
  before the corresponding operation. Independent work should continue while evidence is missing.
- **Local candidate · Eligibility and release evidence.** Check applicable run caps before
  prioritizing PRs, honor a spent day on a new claim, and preserve eligible siblings. Shipping
  advice needs a fresh commit and tree match. The [app verification procedure](../plugins/factory/references/app-check.md)
  links project-owned examples to the map. Live host use and automatic skill generation are unverified.
- **Measured · How useful is a previous observation?** Both groups resolved all six
  [parcel repairs](paper/research/parcel/README.md) with identical code. Bringing the observation
  into the initial brief was faster in three pairs. Keep it optional. Future comparisons should
  vary clue quality within the same project and include harder choices with a cost for rework.
- **Local candidate · One branch description per report.** Reuse the branch description
  in the summary and short response. Recompute on every report. Six matched comparisons
  removed 21 Git calls each and preserved complete reports. Avoid caching across changes
  to authority, evidence or Git state. [Measure the work](paper/research/parcel/runtime.md)
  before considering a larger runtime migration.
- **Measured · Successive deliveries.** Preserve the distinction between an
  ancestor, a complete revert and an independently edited branch. Reuse a
  comparison of two commits only within one inventory. Check the current
  branch, evidence and approval again on the next operation. Separate
  [four and six delivery comparisons](paper/research/resumed-work.md#repeated-work-across-deliveries)
  retained the same product files and verdicts. A runner that uses the full
  suite must still report an earlier test the new change breaks.

- **Measured · Setup versus repeat use.** [Six matched blocks](paper/research/sprint/README.md)
  reached a 15.81× speedup on setup with a 204-feature inventory and 1.31× on the following
  delivery. Keep the latter separate. Prebuilt native reads reduced paired delivery time
  by another 1.15%. The Rust component remains experimental.
- **Local candidate · Changed scope.** The [handoff trial](paper/research/sprint/handoff.md)
  reproduced continued editing and a stale completion after a scope correction. Recheck
  the approved scope at the next decision. Keep receipts for completed effects distinct
  from permission to perform new ones. Human interpretation remains unmeasured.
- **Measured · Can a successor protect the visible result?** In [two local
  applications](paper/research/folio/README.md), all four developers kept
  existing displays working on the documented inputs. Putting back just
  the former reader broke all four delivered suites. One writer rejected
  a previously accepted label outside the documented week. Track losses
  separately from gains. The booklet change passed more individual checks
  while losing both visible orders. Offer to save a demonstrated action
  with the expected output, cleanup and permissions in the project's own
  guide. Show a known success and a failure. Keep the skill draft optional.
- **Measured · Which values should a successor preserve?** In
  [Spindle](paper/research/spindle/README.md) both workers kept every saved
  tag readable. One continued accepting unlisted shades until the owner
  changed the rule. The other had that decision at the start. Both
  delivered the independent label change first. Keep the distinction
  between reading old records and accepting new ones. No extra question
  was needed to preserve the earlier behavior.
- **Measured · Compatibility after a new write.** In
  [Sundial](paper/research/sundial/README.md), the first developer prepared
  a reader and finished an independent booth change. A successor changed
  writes after approval. The earlier reader prepared for rollback kept every
  show visible across the switch, return and second switch. The original
  reader failed on the same data. The verifier flagged the superseded
  assertion. The owner had approved that change. Keep the advisory report.
  The operator supplied the authority boundary and an independent check
  across revisions. Single-version tests alone leave that path unproven.
- **Measured · Deciding whether to investigate.** In
  [Trellis](paper/research/trellis/README.md) two successors received
  the same report. The map missed a real dependency at one site. One
  developer reproduced the regression and repaired the counter. The
  other disproved the report and kept a regression test. Both delivered
  the independent label. The observer gave no advice. Leave it advisory.
- **Measured · Current and historical evidence.** In the
  [recorder check](paper/research/resumed-work.md) a command that once
  caught a defect missed an obsolete boundary twice. Report the result
  for this patch separately and keep the prior detection for reference.
- **Local candidate · Following one check.** A handoff can point to a failed
  check while leaving the developer to establish which command actually ran.
  [Three paired tasks](paper/research/investigator/peers/handoff.md#what-a-reader-needs-after-a-handoff)
  found less output with an optional history filter and no delivery gain.
  Preserve omissions and changed commands. Keep the original record available.
  An approval date alone cannot tell us whether a worker used the advice.
- **Measured · The first action after a handoff.** In the
  [crate task](paper/research/resumed-work.md) the revised summary
  pointed to a changed decision and kept it private. The decision lookup
  moved from command twelve to command two. Both agents used fourteen
  commands and delivered identical correct code. Keep the advice short.
- **Measured · Changing a decision during a check.** In the
  [episode replay](paper/research/resumed-work.md) a worker could finish
  on an obsolete title. The new handoff asks for another pass when the
  ruling changed. An old example can still pass again. A check that
  distinguished the two titles caught the stale implementation.
- **Keep the answer attached to the work.** Record a direct ruling on the
  named ticket. A valid replacement must make an earlier pass on the old
  ruling insufficient. Keep project-wide decisions separate and pending
  suggestions open. On a fast build resumed after a question, preserve
  frozen checks and exercise the answer in the project. A first draft
  still belongs on a fresh build or the initial plan before approval.
  Check the changed behavior and a protected case on the original branch.
  Leave the decision available for local review when requested.
- **Measured · Two requests, one unfinished prerequisite.** In the
  [gallery comparison](paper/research/resumed-work.md) both developers
  preserved the pending request locally and delivered the independent
  correction. The direct route used 22 CLI calls and the earlier route 54.
  Only the earlier route preserved the requests in a fresh clone. Keep
  the local scope visible. On a new checkout, a direct request matching a
  shared ID must preserve the source until sync. A fresh berth fixture
  retained the same missing prerequisite in either order. A separate
  request still started. A manual copy of a local ticket could lose the
  required lane. Test an intentional handoff that preserves restrictions
  without transferring private evidence or execution authority.
- **Measured · Returning to an open decision.** A focused request must
  lead to its current question, even beyond the first four. In the
  [theater comparison](paper/research/resumed-work.md) both workers
  delivered the two settled changes and asked only the remaining question.
  The narrower lookup improved reachability in scripted tests. The worker
  comparison established no advantage in accepted output.
- **Continue after verified work.** Start the next request from the verified
  result when the new commit contains only that request. Preserve private
  tickets, the source branch and staged edits. Distinguish a waiting
  prerequisite from one that changed or disappeared. The first revision
  handled six of twenty constructed histories correctly. The correction
  handled all twenty. See the [handoff study](paper/research/resumed-work.md#carrying-the-next-request).

- **Recovery after a branch change.** A returning worker should be able to
  find a saved request without repeating intake. Keep the checkout intact,
  identify the decision that prevents a start and preserve its review level.
  A worker who knows only the ID should find the previously selected
  local branch and high review requirement after a settings conflict.
  Local acceptance notes keep that choice. A new request can replace it.
  If the queue file has disappeared, let the worker inspect a matching local
  copy and check for withdrawal. A match alone never authorizes recovery.
  [Scripted comparisons](paper/research/resumed-work.md#finding-a-request-after-a-branch-change)
  cover a change of worker, a restricted checkout and a missing source.

- **Measured · Work during a review.** In a [repair desk handoff](paper/research/resumed-work.md#one-delivery-during-a-review),
  a worker asking about a specific delivery still saw the held prerequisite.
  A worker asking for available work could start the independent counter
  change directly. Both scripts delivered it and retained the previous
  behavior. Keep the scope explicit and verify the final product separately.
- **Portable plan review.** An ordinary shared request can require high
  review in the receiving checkout. Preserve the prerequisite, keep
  approvals local and check older imports. A one-time command option
  alone is insufficient across sessions.
- **Measured · A change versus a proposal.** In the
  [warehouse comparison](paper/research/resumed-work.md) both returning
  developers found their own distinguishing input. The approved change
  altered the code. The pending proposal did not. The two later retrieval
  changes still need a separate test of developer benefit.
- **Measured · Resuming after a correction.** In
  [Quarto](paper/research/quarto/README.md) both successors found the
  unnamed caller. One separated pricing from physical sheet counts.
  The other kept the shared calculation. Both completed a separate
  stamp change. Both frozen examples accepted the opposite production
  policy. Each developer added a test that rejected it. The original
  investigation had supplied a distinguishing input. The observer
  offered no advice.
- **Measured · Ownership and privacy.** In [Passage](paper/research/passage/README.md)
  two successors reviewed stale briefs and exported on the first try.
  A mechanical replay confirmed that ownership alone invalidates an old
  export. Keep the review and evidence checks. Both products passed.
  One sender described a private example in the brief and the recipient
  committed its values. The study's privacy designation was absent from
  the sender request. A fresh checkout recovered the work with a public
  example. File presence and permission to repeat facts are separate.
- **Measured · Which evidence can a successor reuse?** In
  [Yardage](paper/research/yardage/README.md) one owner required a
  substitute, the other the exact order. Both successors delivered the
  correct stock calculation and protected the approved case. Without
  its stock test, each suite accepted an incorrect answer on that order.
  Both successors also had the earlier pricing test. No rescue was
  needed, and the effect of the brief alone is unknown. Keep the
  existing permission and export rules.
- **Measured · Find a missed caller.** Weave, Trellis and Quarto
  exposed gaps in the feature map. In [Tracer](paper/research/tracer/README.md)
  the preview experiment named both the affected and the healthy
  reader. All four workers fixed the right one. Ordinary inspection
  found the first distinguishing case sooner in both projects. The
  extra names helped neither pair consistently across milestones.
  A nested checkout also exposed a project boundary error. Retain
  current selection, verification and scheduling. Drop the lookup.
- **Measured · Start authorized work in a fresh portable clone.**
  [Threshold](paper/research/threshold/README.md) confirmed that
  begin already creates missing directories in an attended clone.
  Keep the warnings. The old health check passed when a file occupied
  the cache or run directory. The new check identified both obstructions.
  No state was overwritten. All four workers delivered after owner
  recovery. The two workers on the new version took longer to verify.
- **Next · Preserve the project's way of shipping.** Test one real
  end-to-end change on an isolated copy of an existing application
  with its own delivery workflow. Compare the same request and authority
  under each workflow. Check that the right prerequisites, affected
  behaviors and required reviews survive the switch. Measure the time
  to accepted work and how often an owner must redirect a worker.
  Keep the existing path when equivalent protections cannot be shown.
- **Still open.** Account for unmatched paths, missing commands and
  unresolved dependencies. Keep one authoritative
  story with a linked execution record. Optional BMad intake grants no
  authority.

- **Measured · Scope and independent work.** All four [Slate workers](paper/research/slate/README.md)
  finished the independent task while waiting. Both workers who received
  a partial reply preserved the open pricing decision. Both current workers
  hit an unreachable first example step. The new route stages
  examples on a clean high plan before the first approval request.
  Keep approval separate from example submission and product permission
  separate from permission to edit workflow state.

- **Measured · A change to one rule.** In [Wick](paper/research/wick/README.md)
  both successors delivered the independent work and revised the standard
  receipt. Both retained the gift check. Where the old file covered both
  rules, the worker had already frozen a replacement gift assertion before
  retiring it. Both active check sets caught all three deliberate faults.
  Keep the current route. This pair leaves automatic carryover unproven.
- **Decision.** Keep the progress reader advisory. The [development
  record](paper/research/activity/shadow/README.md) shows eight repairs,
  yet a dependency outside the observed files still escaped detection.
  Require a held-out comparison on a new project before expanding the
  default workflow. Repeat a short race only to isolate a specific cost.

- **Measured · Preserve declared dependencies.** In [Weave](paper/research/weave/README.md)
  the same path spelling error hid a failing receipt check and suggested a
  conflicting edit on both products. Matching explicit file aliases restored
  both decisions and kept the independent change available. A genuinely
  omitted producer still escaped both checks. Keep map coverage advisory.

- **Measured · Notice vanishing checks.** A map edit can silence a downstream
  check even when both endpoints still exist. In eight prepared observatory
  cases a fixed inspection procedure identified the exact checks to consider
  in four. Comparing the surviving data paths with the base recovered all
  six missed reader occurrences across the other four cases. Expose IDs in
  existing previews. Keep verification on current declarations. An undeclared
  dependency can still escape. Both print shop workers recovered billing and
  passed 59 hidden checks each. Keep the warning advisory. See the [coverage study](paper/README.md#when-can-the-verifier-find-the-relevant-check).

- **Measured · Explain a lost check before retry.** A pass can disappear
  because the reader moved, the map was edited by mistake or a check
  changed. On a timetable project the [stale response](../tests/test_feature_evidence.py)
  identified the previously checked platform card in a normal checkout
  and a linked lane. This saved one diagnostic query under a fixed procedure.
  Changing only the command on a second project preserved the existing
  message. Both stale reports kept current checks empty and preserved
  authority. Correcting the timetable declaration restored the original
  pass without running verification again.
  Workers in two other projects caught the product errors. One left an
  incorrect declaration behind. Neither badge worker saw the proposed
  refusal before repair. A durable improvement in developer decisions
  remains an open question.

- **Keep the follow-on behavior in the test.** A visitor sign followed
  either the trail or the cabin. Both read 1,000 metres at the first
  delivery. A later survey separated the policies. All four operators
  preserved the required behavior and both versions kept the needed
  downstream check. Two workers declared both possible inputs, failing
  a narrower requirement for only the active one. Measure redundant work
  separately from lost protection. Leave out the extra message after a
  passing reader repair. It did not improve these deliveries.

### Preserve earlier checks during discovery

- **Correctness.** The test list at opening reports configured commands.
  Two workers with an empty list found the existing rain gauge suite and
  retained the export. No new startup step is justified. On a different
  application, a new attendance check passed while the missing reading
  broke. The old runner omitted the test at the root. Group the
  [inferred tests](../tests/test_unrecorded_checks.py) by the directories
  the runner can actually search. Keep existing imports and explicit
  commands intact. Five frozen cases matched after the fix, up from
  two. Record execution separately from a successful return of the CLI.
- **Cost.** Once a Python test requires pytest, additional file reads
  cannot switch the choice to unittest. Stop that scan. Keep looking at
  every relevant name while unittest remains possible. On a fresh lookup
  read the current tree again. Eight fare pairs finished local sealing
  sooner. Four of eight reached the first working example sooner.
  A separate four-pair timetable trial reached two local merges a median
  0.489 seconds sooner on a development version. Faster first delivery
  by a developer remains an open question.

### Preserve the requested handoff and the developer's files

A local branch for review and an authorized merge require different checkouts.
Score the first closure against the requested branch. Count a second ticket to
recover the same work separately. A later request to leave the next branch
unmerged must preserve the last accepted integration tip.

A developer returning after review should finish the existing ticket. Preserve
the answer's scope, run the required checks again and measure time through the
accepted handoff. For a decision naming two exact commits, reject a moved
destination even if the new merge would pass. Protect the reviewed source
during checks and reject extra content staged by a test. A matching pair
cannot authorize a merge, override an unattended session or settle a plan.

A passing project check must leave private files as private as it found them.
Test a program that writes over a file and one that only changes its permissions.
Check bytes, ordinary access bits, index and a neighboring file independently.
Charge the cost of preserving these properties even when the program changes nothing.

For concurrent delivery, keep the exact feature checks that passed on
the verified branch in view. A failing check on the proposed merge can
represent a lost behavior even when the old destination also fails the
check. Demonstrate this on a project where the destination lacks the
new feature. Leave unrelated failures inconclusive. Require the repair
to pass with the other worker's change still present.

### Preserve the project check while narrowing a test run

Use the program and its arguments to decide whether a test can run by
file. A developer can put another check after pytest or pass its name
to a script. Keep that command intact even when the optional suite is
off. A passing change must still fail verification if it breaks a rule
that the same project check passed on the base. Exercise this with the
[single-item price](../tests/test_quick_suite.py) and keep [tests outside
a configured folder](../tests/test_change_runner.py) in scope for supported
launchers. A command with an unfamiliar launcher can still run in full.

Use the result of the last check again only when it is the very next
project check. A different command can replace a file between the preview
and the export. Test a wrong export with the same correct preview, then
change only the export. Confirm the reader saw the right file in both
the ordinary order and the order chosen for related tests.

### Make the common path cheaper

- **Use the second reader where a choice remains.** On a fully specified
  change, preserve the existing contract in the tests. Do not turn it into
  a new list of assumptions. If work reveals a real choice later, bring it
  to the reader and seek the owner's judgment where necessary. Compare the
  working change and handoff separately. An agent that guesses an unresolved
  policy fails even when its output matches a hidden answer.

- **Measured.** On two prepared projects the opening command returned short
  [intent and test settings](../tests/test_begin_advice.py) on request.
  All four paired runs reached the first checked example sooner, reducing
  five calls to three. Mean time to that point fell from 1.261 to 1.186
  seconds. Mean time through the local seal fell from 2.931 to 2.825 seconds.
  The initial response used more bytes. Offer the snapshot privately and
  retrieve long records directly. Measure the first usable result separately.
- **Retain as guidance.** When the owner can use a priority fix separately,
  show it working with a protected case. Continue through the entire request.
  In the studio trial the first correct edit led by 7.8 seconds and the first
  passing commit trailed by 10.5. In a second pair on a dispatch report the
  edit led by 14.6 seconds and the commit by 27.7. All four workers reported
  a working result before adding extras. Keep the guidance advisory. Its
  independent contribution to speed remains uncertain.
- **Close a claim once.** When a local seal or landing completes, the kernel
  releases the ticket. A worker stopping with a live claim still needs to
  release it. Both ferry projects passed 39 independent cases. The revised
  guidance avoided one refused command. Both workers made 17 recorded
  calls. Elapsed time did not improve at completion.
- **Avoid preventable restarts.** Catch [bad placement](../tests/test_ticket_draft.py)
  before recording a draft. Two local projects recovered on the original
  ticket. A high plan still stopped for approval. A [long failure](../tests/test_freeze_check.py)
  should retain the reported cause and the final assertion where possible.
  Measure the next correction, including any extra questions or reruns.
  Do not infer the number of restarts saved in normal use from planted errors.
- **Local candidate.** Check that a delayed [review](../tests/test_review.py)
  applies to the version the reviewer received. New code that passes the
  same example still needs its own review when policy calls for one.
  Old clients without a tree cannot distinguish a delayed completion.
- **Measured.** During verification of a new file, use one complete
  checkout listing to distinguish new work from files written by tests.
  Read again for the next decision. A filtered listing or alternate index
  cannot stand in for the full checkout. In a new warehouse project, both
  tickets together finished sooner in six of six matched local runs. The
  median paired saving was 269 ms through the second seal. Time through
  the first working example was 28 ms longer. A late file still blocked
  completion in both versions. Keep first use and verified delivery separate.
- **Measured.** Preserve checkout bytes while reducing the cost of comparing
  wide edits. On a 96-route timetable, changing 80 route files took 5.40
  seconds from the first verification through repair and local completion.
  Sharing eligible Git reads reduced that mean to 3.13 seconds across two
  pairs. Both versions rejected a lost Sunday service. Keep the individual
  read whenever conversion or object identity is uncertain. A separate
  interruption trial preserved newer edits to both contents and permissions.
- **Measured.** The [CLI startup trial](paper/research/startup/README.md) removed one interpreter launch. The median paired saving was 18.81 ms across 144 local pairs. Keep the version fallback and compare output on refusals too.
- **Measured.** In [Waypoint](paper/research/waypoint/README.md), identifying
  inherited checks took 5.73% of one delivery with sixteen earlier tickets.
  Keep this protection. A different Git entry point saved time in three of
  four pairs and cost 3.78 seconds in the fourth. Leave the default alone.
  Require the same regression decisions, merged output and refusals in
  future speed comparisons.
- **Available for review.** The [source feature map](../FEATURES.md) connects 25 capabilities to their checks. The start and loop entries reuse current results for reviewer handoff. Their combined size was 16,215 bytes before the approval change, 16,535 after it and 14,273 after shortening. This measures entry text only. It leaves full-session token use and decision quality open.
- **Keep the smallest effective intervention.** Put mechanical invariants in code and move exceptional procedures behind the decision that needs them. Recheck whether a stronger model still benefits from each optional step. Remove one at a time and track retained behavior, owner interventions, elapsed time and total context including extra reads.

### Let a stronger model need fewer steps

Keep authority, durable state and verification independent of optional
model guidance. At a model or host change compare a step on by default,
available on demand and absent. Give all three the same product checks.
Measure retention, regressions, active developer minutes and cost. A
routing check can require that a skill ran. A comparison of its value
must allow a worker that skipped the skill to win. The [proposed first
removal trial](paper/research/diagnosis/next.md) concerns cleanup guidance.
Keep approval and rollback explicit. No module is retired by this proposal.

## 6. Proving developer leverage

The primary measure is **accepted new capabilities still correct at follow-up divided by total active developer hours**. Count unique outcomes against independent acceptance tests. Include setup, writing requirements, answering questions, reviewing, repairing, recovery and ongoing maintenance. Separately report wall time and model work. Zero or unobserved active time gives an unknown rate. A fully unattended run still has an autonomy outcome.

Use multiple applications with 30–50 connected existing capabilities. Compare sstack with pinned pstack, the same base agent and a short instruction plus equivalent tests and a portable brief. Counterbalance equivalent tasks within developer. Measure familiarity and judgment on a separate task before assignment. Randomize workflow order and withhold the evaluation tasks from tuning. Estimate within-person rate ratios and how they vary with independently measured expertise. Report uncertainty by developer and application. Measure whether experts benefit more as a separate hypothesis. Small denominators and selected success stories cannot establish a multiplier.

Over several releases inject a changed requirement, an earlier wrong ruling, hidden regressions, context loss, a terminated worker, conflicting parallel changes, delayed external results, missing permission, an absent reviewer, a distraction and a principle correction. Report unattended completion, interventions, time off goal, retained features by identity, recovery time and success, repeated errors, and compute cost per accepted outcome. Unknown costs stay unknown. Verify setup and which workflow steps actually ran before attributing a result to a stack.

The [one-hour pilot](paper/research/hour/README.md) measures immediate use. The [longitudinal design](paper/research/next-trial.md) covers later releases. The [delivery trials](paper/research/delivery/README.md) measure committed output under a fixed clock. They answer different questions.

## 7. First release boundary

The first local candidate includes portable briefs, advisory progress observations, focused dependency explanations, setup and claim diagnostics, and opt-in local supervisor recovery. Require a clean installation test, clone and interruption checks, regressions, a reproducible paper and a source archive. Preserve existing installation identifiers and commands. The next candidate goes through the integration branch and maintainer review before promotion. Native editor behavior, unattended operation across hosts and gains in active developer time still need separate evidence.
