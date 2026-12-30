# Supplementary experiments and operating details

This appendix to [From Developer Intent to Regression Tests](README.md) preserves the detailed mechanisms and earlier analyses. Its figure numbers are local to this file. For the new primary comparisons see the [paired analysis](research/intake.md), [loan desk protocol and results](research/desk/README.md) and [booking verifier experiment](research/correction.md).

[Assignment continuity](#keeping-an-assignment-through-interruptions) · [Regression selection](#how-much-more-verification-buys-coverage) · [Delivery trial](#how-much-could-each-workflow-deliver-in-four-minutes) · [Adoption](#how-should-the-workflow-change-itself) · [Replication](research/README.md)

## What changes for a developer?

Imagine directing the next release of a ticketing service. You want free reservations, expiry of abandoned holds, a printable venue map and an attendance report. You settle one product question. **A confirmed reservation remains valid even when nobody owes money.**

A developer should be able to put that answer to work in several places. An agent can prepare the venue map while another updates booking. The report and cleanup both interpret the reservation state, so their checks must cover that shared meaning. A future self-service kiosk should inherit the same example. If the kiosk introduces a genuine exception, the developer sees the decision and its consequence. Everything else can proceed within the authority already granted.

That last step is the research target. The current kernel records decisions, tracks declared file and data relationships, selects work that avoids known conflicts and replays frozen examples. A person or agent still has to recognize the important interaction and write the example. The kiosk is a proposed transfer test.

### Three meanings of success

For the booking service, a passing example means the particular reservation survived the particular cleanup we ran. A merge decision also needs evidence about the branch that will receive the change. Delivery to a customer adds rollout, adoption and the possibility that the next release undoes the fix. This paper measures the first two in controlled settings. Its last section proposes a test for the third.

We use three kinds of evidence. Local experiments exercise executable parts of the system on known inputs. Small models expose a policy's limits by considering every case in a stated domain. Timed trials observe published and local workflows as followed by coding agents under a common budget. The distinction matters. A proof about a finite graph cannot establish the content of an agent's next message, and a fast commit cannot establish availability a month later.

## Why coding agents acquired stacks

An issue benchmark such as SWE-bench asks whether an agent can repair a repository issue. The interface a model uses to inspect files, change them and observe tests is itself part of the system under study <sup>[1](references.md#research), [2](references.md#research)</sup>. We ask what happens when yesterday's repair becomes a constraint on today's release. Work on experienced developers' use of AI and the SPACE framework for productivity give reasons to measure developer effort alongside the software produced <sup>[3](references.md#research), [4](references.md#research)</sup>.

| Approach | What a developer can delegate |
| --- | --- |
| gstack <sup>[20](references.md#software-design-and-production-tools)</sup> | Question a product idea, review the implementation and prepare a pull request through named commands. |
| pstack <sup>[21](references.md#software-design-and-production-tools)</sup> | Delegate playbook selection and the steps needed to produce evidence. |
| Engineering skills <sup>[22](references.md#software-design-and-production-tools)</sup> | Record domain decisions, implement a specification as a task graph and review the integrated change. |
| Superpowers <sup>[23](references.md#software-design-and-production-tools)</sup> | Move from an approved design through a plan, test-driven implementation and subagent review. |
| BMAD <sup>[24](references.md#software-design-and-production-tools)</sup> | Break an initiative into architecture, epics and buildable stories. |
| Symphony <sup>[25](references.md#software-design-and-production-tools)</sup> | Run issues in isolated workspaces under a repository's workflow policy and observe concurrent agents. |

The [pinned sources](references.md#software-design-and-production-tools) document overlapping capabilities as reviewed on 28 December 2026. The timed comparison uses the pstack Claude Code adapter at `515153c48` on a common host. The historical developer-intent trials used earlier configurations. The other entries give context for the design.

## How the stack works

A developer can give the agent one job or ask it to keep working through a release. The [architecture](../ARCHITECTURE.md) places both behind the same project interface. The Claude Code marketplace contains one core plugin and three optional modules. The [`sstack` executable](../../plugins/factory/bin/sstack) forwards to the same Python kernel as `factory`. Both read the same project records under `.factory/`.

![Developer, core skills and separate readers feed work to the kernel. Delivery evidence returns to the project record and may motivate an approved change.](figures/workflow.svg)

*Figure 1. Who owns each decision. The arrows show handoffs. The dashed path requires a separate adoption decision.*

### One run for a change

1. **Ground the request.** In an initialized project, `/factory:start` can take “Keep confirmed free bookings through cleanup.” The agent reads existing decisions, identifies open choices and records its assumptions on the run. An explicit developer ruling goes into project intent. A later correction can overturn a numbered assumption without treating earlier silence as approval.
2. **Choose the work.** [Begin](../../plugins/factory/factory_cli/begin.py) records the ticket, branch, base revision and claim. The fast route can enter build directly. The full route includes planning and frozen acceptance examples. A high-risk route waits for a person before build. The route chosen from the request and the risk tier computed from the diff serve different purposes.
3. **Test the change.** For a new behaviour, the agent supplies a check that fails on the base and passes with the change. [Verification](../../plugins/factory/factory_cli/verify_run.py) also evaluates applicable prior examples, feature checks and project tests. Documentation can pass without a new behavioural test. A claim of unchanged behaviour for a code refactor calls for evidence that covers the code before and after.
4. **Review and integrate.** A reviewer can file a reproducible fault. The [kernel compares it with the base](../../plugins/factory/factory_cli/review.py). A new blocking fault returns the run to build. The [patch binding](../../plugins/factory/factory_cli/binding.py) prevents a later edit from inheriting an earlier pass when the change is sealed. A local lane can test the combined tree before landing. A remote workflow can still have an open pull request.
5. **Continue within scope.** The report distinguishes assumptions, limits, outstanding questions and where the verified work resides. The next selection respects the assignment and its prerequisites. A completed run can leave useful examples, a decision or a report even if no further work is authorized.

The [defaults](../../plugins/factory/defaults.toml) set a 60-minute lease. Project settings live in `.factory/overrides.toml`. The owner sets integration authority separately in `.factory/authority.toml`. The default unattended route stops at merge readiness. A grant still requires a pass bound to the patch.

### What to call once

A skill is a short set of instructions with detailed references loaded at the step that needs them, following the Agent Skills approach <sup>[19](references.md#software-design-and-production-tools)</sup>. A role gives a separate reader a question. The kernel enforces state transitions. The [skills guide](skills.md) links all 16 entry points in the current source tree, their evidence and their handoffs. Some routes, including `help` and `audit`, still await design approval.

| Plugin | Skills | Typical use |
| --- | --- | --- |
| `factory` | `help`, `setup`, `principles` | Diagnose the project, record its checks and settle standing rules. |
| `factory` | `start`, `intake`, `loop`, `stack` | Start or resume work, prepare a ticket, follow it through review or split verified work into ordered pull requests. |
| `factory` | `audit`, `improve` | Report cited problems or propose a trial based on repeated evidence. |
| `factory-design` | `design`, `smell-audit`, `refactor`, `pattern-judgment`, `unslop` | Select a design task, measure structural problems, change structure, assess a pattern or clean a diff. |
| `factory-bugs` | `report` | Reproduce a reported defect and put the failing check or missing evidence in an issue. |
| `factory-ship` | `check` | Assess one run and pull request. Leave repairs to the loop. |

For example, `/factory-design:unslop` can remove an unused import and rerun the tests. Removing a fallback that treats all unpaid bookings as abandoned would change which bookings survive. The cleanup reports it and leaves the product decision to the ticket. Design terminology draws on Fowler, the design-pattern catalogue and Refactoring.Guru <sup>[27](references.md#software-design-and-production-tools), [28](references.md#software-design-and-production-tools), [29](references.md#software-design-and-production-tools)</sup>. A one-off can have lasting effects. Filing an issue publishes evidence, and a cleanup changes source.

The [five roles](../../plugins/factory/agents/) answer different questions. The **stand-in** tests a guess against the developer's record. The **reviewer** seeks defects and submits evidence. The **verifier** offers a requested second reading. The **limits** reader identifies new restrictions. **Ahead** suggests possible next requests without starting work. The [hooks](../../plugins/factory/hooks/hooks.json) can protect tool calls, restore context, checkpoint a session and influence when it stops. Host support matters to both review and continuation. Each timed trial below used one worker per condition and no automatic hooks.

## One interaction we can reproduce today

In [three copies of one Git project](research/composition.py), change A confirmed a zero-cost booking without a payment. Change B expired stale bookings without a payment. They changed separate files. We ran the real verification command six times. The current ticket's own check passed every time. The two versions of A's frozen example differed by one assertion.

| Combined code | Earlier example replayed during B | Overall verdict | Free reservation after cleanup |
| --- | --- | --- | --- |
| A and B | Check confirmation at booking | Pass | Cancelled |
| Same A and B | Also check confirmation after cleanup | Fail | Cancelled |
| A and repaired B | Check through cleanup | Pass | Confirmed |

The repair expires only pending, unpaid, stale holds. Fresh holds and paid reservations still pass their checks. This [controlled example](research/composition.json) establishes that replay can block the interaction when the right property was recorded. It measures neither automatic discovery nor defect prevalence. The next experiment is to withhold the assertion and see whether an agent derives it from the product rule before seeing B.

## What a ship recommendation tests

We corrected one spelling error in a temporary project. The fast route passed verification and reached integration. With no frozen examples, the separate lock command returned `no_lock`. We supplied the real run and that response to the optional [ship reporter](../../plugins/factory-ship/bin/factory-ship-report), with favourable synthetic pull request evidence. The missing lock was the sole blocker. A documentation edit may be verified while the reporter still requires positive evidence of a matching lock.

In the [decision study](research/ship.md) we first held branch names and draft status fixed. The names matched and the pull request was ready for review. Six required items had three states each. The last verdict, example lock, pull request state, mergeability, thread resolution and distance behind the integration branch could each be favourable, unfavourable or absent. CI and review each admitted a fourth state. A skipped check and an empty review decision also qualified. Risk tier could be low, medium, high or absent.

The independent decision rule lists every unacceptable required item. An empty list means `ship`. Across **3⁶ × 4² × 4 = 46,656** [bundles](research/ship.json), all verdicts and complete blocker lists agreed. Exactly 16 received `ship`, from the two acceptable CI states, two acceptable review states and four informational tiers. These are counts of constructed inputs.

**The fields held fixed hid an error.** The original reporter held if just the run branch or just the pull request head was missing. When both were absent, equality between missing values passed. We varied both fields together across nine invalid cases and repeated the test on the target pair, the integration branch and pull request base.

![Before the repair, all nine invalid head pairs and three invalid base pairs received ship. All 18 received hold after the repair.](figures/branches.svg)

*Figure 2. Paired invalid branch evidence. “a b” denotes an embedded space. Head compares the run branch with the pull request source. Base compares its intended and observed targets.*

The [earlier reporter at `3daaa4ca`](research/ship-before.json) accepted 12 of 18 invalid pairs. The repair requires equal, nonempty string names without whitespace. All 18 now hold, and the valid control still ships. The [tests](../../tests/test_module_ship.py) exercise the decision program on supplied evidence. They cannot estimate how often a live collector would send these cases. Both decisions exit successfully. Consumers must read the JSON verdict. The skill never merges.

## What theory changes in the design

| Question | Method and consequence |
| --- | --- |
| What must still work? | **Program verification.** Preserve executable examples of behaviour across time. A passing test witnesses one case. Safe test selection identifies assumptions needed to omit a test <sup>[5](references.md#research)</sup>. Semantic merge analysis studies stronger guarantees about combined changes <sup>[6](references.md#research)</sup>. |
| Which features could interact? | **Graph theory.** Separate task prerequisites, conflicts over files or data, and effects flowing between features. Following all declared readers reduced [omissions from 9,216 to zero across 16,384 graph queries](research/graphs.json) at a cost of 30% more selected checks. |
| What should run next? | **Operations research.** Minimize completion time subject to dependencies and scarce workers. In [1,024 five-job graphs](research/schedules.json) the strategy that always filled a largest first batch finished sooner in 30, tied in 959 and finished later in 35 against the existing order. |
| Who can advance work? | **Distributed systems.** Ownership must survive competing writers and expired claims. [Sixty local process races](research/leases.json) each produced one advancing owner. Network partitions and crashes remain open. |
| What makes an agent stop? | **State machines, temporal logic and control.** A failure counter alone admits endless retries on other transitions. A hypothetical shared return limit bounded all [24 models that used it](research/temporal.json). A parked request still owes the developer a result. |
| When should the agent interrupt? | **Information and decision theory.** Estimate how much a reply could change the action and the expected cost of a wrong guess. Price review time and rework separately. In [H58](research/decisions.json), the 16 fewer revisions came with 3,966 more words across messages. |
| How can the workflow improve? | **Experimental design.** Compare one proposed adaptation with the current workflow on fresh tasks, handoffs and unaffected features. In [a retrospective transfer test](research/adoption.json), choosing a setting from one project beat the default once and lost 13 times in 132 overlapping project pairs. Keep scope, consent and rollback explicit. |

### Why a larger first batch can finish later

A **prerequisite** means a ticket must wait. A **conflict** means two ready jobs cannot share a round. A **data dependency** means a change may require a downstream check, even when implementation can proceed in parallel. Scheduling theory distinguishes targets such as the time to finish the whole batch and the weighted completion times of individual jobs <sup>[11](references.md#research), [12](references.md#research)</sup>. A choice that makes one result arrive sooner can delay the last.

In [all 1,024 conflict graphs](research/graphs.json) on five labelled jobs, the ID-order selector chose a maximal independent set. No further job could join that batch. A larger set existed in 246 graphs. Choosing first among jobs with the fewest remaining conflicts filled a maximum first batch in every graph of this size. Over the whole schedule the alternative took 2,857 rounds in aggregate against 2,852 for ID order. The per-graph optima summed to 2,762.

The study computes the optimum by colouring each graph with as few colours as possible, where one colour denotes a round. Equivalently, for any set S of ready jobs, F(∅) = 0 and F(S) = 1 + min F(S ∖ A) over nonempty conflict-free first batches A. Every schedule starts with such a batch. Appending an optimal schedule of the remaining jobs gives a feasible schedule and attains the minimum. This requires equal durations, all jobs ready and unlimited workers.

One [counterexample](research/schedules.json) has conflicts AB, AD, AE and BC. Starting with C, D and E leaves A and B in conflict, so completion takes three rounds. Starting with A and C leaves B, D and E able to finish together in round two. Even one conflict rules out a single round, so two rounds are optimal.

For a unit-duration workload of N jobs on W workers, at least max(⌈N/W⌉, L, R) rounds are needed, where L is the longest dependency chain and R the largest number of jobs sharing any one exclusive resource. Each bound holds separately. At most W jobs fit per round, successive jobs on the chain must wait for earlier ones and an exclusive resource admits one job at a time. Their maximum is therefore a lower bound.

With 250 jobs and 16 workers, [the simulator](research/volume.json) took 16 rounds for independent jobs, 32 with eight shared data resources and 250 for one chain. With four workers, prioritizing the longest remaining path cut one workload from 100 to 70 rounds and raised another from 70 to 90. These are constructed schedules. No estimate of production speed follows from them.

The [54 combinations of workloads, sizes and worker counts](research/volume.py) yielded 12 improvements, 36 ties and 6 slowdowns from prioritizing the longest remaining path. The examples hold job lengths fixed. Delayed review, unequal work and a scarce developer could each change the order.

### Who may advance a ticket?

An expiring claim lets a new worker recover a ticket after the original claimant disappears. It also raises the possibility of a stale owner writing after takeover, a concern familiar from lease protocols <sup>[10](references.md#research)</sup>. The [process study](research/leases.py) synchronized two, four or eight competing processes on a fresh or expired claim, ten times per combination. In [60 local races](research/leases.json) exactly one claimant advanced each time. The kernel rejected 220 losing writes and 30 writes from prior owners. We controlled the clock and used local files. It leaves crashes, expiration during a write, fairness and network filesystems open.

## Keeping an assignment through interruptions

A developer asks for a release report. One prerequisite remains. Another ticket is older and ready. The picker initially chooses the prerequisite. After a handoff, the same agent asks for the next ticket and receives the older one. An unattended Stop hook can then send the agent back to that unrelated work even when the original task is finished. The picker and the hook disagree about which assignment they serve.

**Intervention.** We copied the same synthetic project six times. In each pair the first selection used a named goal. One copy also stored that goal for the session using `sstack focus --ticket ID`. The first two pairs included an older run whose name sorted before or after the goal. The third pair omitted the competing run. At four states per copy, we replayed a compact event, requested an unqualified next ticket and simulated unattended Stop. A scripted worker advanced the prerequisite and goal independently of the response. The [driver](research/handoff.py) used the local kernel, Git and synthetic hook inputs.

| State with older work present | One-shot selection on resume | Session focus on resume |
| --- | --- | --- |
| Prerequisite available | Older run | Prerequisite |
| Prerequisite held by another worker | Older run | Wait |
| Prerequisite completed | Older run | Original goal |
| Goal completed | Older run | Stop |

Both name orders produced the same answer. On [eight checkpoints](research/handoff.json) per arm with older work, unrelated selections fell from 8 to 0. Stop instructions that continued unrelated work fell from 8 to 0. In the four held or completed observations, the focused hook allowed the turn to end every time. With no older work both methods chose correctly on all four observations. Another session retained its ordinary queue at all 24 observations. Clearing focus restored ordinary selection on all three focused copies.

These are correlated observations of deterministic routing. The experiment measures the instruction an agent receives. Whether a model follows it, how often real conversations lose scope and how much time this saves remain open.

**Second pass.** The [regression cases](../../tests/test_focus.py) exposed conflicts beyond the original comparison. An old active claim still produced a build instruction. A newly declared prerequisite could be ignored by the resume note. An unrelated queue write could count as progress. A heartbeat without a session ID could erase the previous launch's goal. The corrections preserve active work for handoff, consult the same dependency chain at each decision, narrow the progress check and carry the last identified goal into a relaunch. The wake test replaces process launch with a recorder. No model or scheduler was started.

## When a clean checkout hides the work

We ran [three local child processes](research/jobs.py) that wrote an ignored log. Two returned exit codes 0 and 7. The third waited for input. We compared what another session could recover from the same run before and after explicitly reporting starts and exits. The checkout appeared clean in both observations.

| Recoverable from the run | Before | After |
| --- | ---: | ---: |
| Distinct job IDs | 0 | 3 |
| Reported exits | 0 | 2 |
| Starts still awaiting an exit | 0 | 1 |

[Six reports](research/jobs.json) produced five events. Repeating a terminal result left the record unchanged. The hook identified the unfinished job as having unknown status and named the latest failure. The original claim, verdict, Git revision and ignored output were unchanged. A separate test checks that a new worker sees an unresolved job even after release of the original claim. A reported success cannot advance verification. A job whose start was never reported remains invisible.

## Does a retry budget guarantee a stop?

The preceding experiments ask whether an incorrect action can take place. Liveness asks whether something eventually happens <sup>[8](references.md#research)</sup>. A useful first property here is that every path from build eventually reaches done or parked. Parking stops this episode and leaves a question unresolved. The distinction is important when counting delivery.

![The main path runs from planning through build, verification and integration to done. Flaky reruns and returns from integration can bypass the failure counter.](figures/returns.svg)

*Figure 3. Selected phase changes. A failed check can consume an attempt. A flaky rerun or a decision to reopen a passing change can leave the attempt count unchanged.*

The [finite-state study](research/temporal.py) projects each state onto phase, charged failures and any separately counted returns. It uses the kernel's verdict helper and transition table, assumes other gates allow each move and stops at the first done or parked state. Following the finite-state method of checking temporal properties <sup>[9](references.md#research)</sup>, we begin with terminal states and repeatedly include each state whose successors are all included. A reachable cycle outside this set witnesses a path that need never stop.

We varied allowed failures B from 0 to 5 and a hypothetical allowance K from 0 to 3. With the default B = 3, the fourth charged failure parks the run. A repeated flaky verdict in verification consumes none. Another cycle goes from build through verification and a pass to integration, then back to build. Charging just one kind of return leaves the other cycle intact.

| Policy in the model | Graphs | Every path reaches a stop |
| --- | ---: | ---: |
| Current failure counter alone | 6 | 0 |
| Also cap flaky reruns | 24 | 0 |
| Instead cap returns from integration | 24 | 0 |
| Share one cap across both kinds of returns | 24 | 24 |

**Bound and proof.** Under the shared policy, the longest path from build takes exactly **3B + 6K + 4** accepted steps in this model. Assign distances 7 through 1 to ground, intake, plan, build, verify, integrate and report in that order. Give a nonterminal state a rank equal to its distance plus three times remaining failures plus six times remaining returns. Terminal states have rank zero. A normal forward step strictly decreases distance. A failure sends integration back at most two places, spending three rank units. A return that consumes no failure allowance can send integration back five places, spending six rank units from the shared allowance. A return beyond the allowance parks immediately. Every step therefore decreases a nonnegative integer rank. The starting rank is the claimed bound.

It is attainable. Repeat K six-step cycles from build through verification, integration, ground, intake and plan back to build. Then repeat B three-step cycles that pass verification but fail at landing. Four forward steps finish. The [enumeration](research/temporal.json) checked all 78 graphs and 168 distinct verdict inputs. At B = 3 and K = 2 the longest path is 25 steps. This shared cap is a proposal. The model omits waiting, refusals, tool duration and later resumption. It supplies no elapsed-time guarantee and no observed frequency of infinite runs.

## How much more verification buys coverage

The [selector study](research/graphs.py) assigns one runnable check to each feature. It enumerates the 4,096 directed graphs on four labelled vertices without self-links and changes one source at a time. Each edge has its own data name. An independent traversal computes all downstream readers. The earlier rule checks the source and its immediate neighbours. The revised rule continues through readers, retaining the original checks for other writers of the starting data. A visited set bounds traversal even when the graph contains cycles.

| Across 16,384 edits | Earlier rule | Revised rule |
| --- | ---: | ---: |
| Edits omitting at least one reachable reader | 9,216 | 0 |
| Downstream readers covered, of 36,864 | 24,576 | 36,864 |
| Commands selected including the edited feature | 40,960 | 53,248 |

The gain costs **30% more selected checks** across the enumerated maps. On [four constructed maps with 250 features](research/graphs.json) the counts depended on shape. One source edit on a chain grew from 2 checks to 250. A source already read by every other feature stayed at 250. An independent feature stayed at 1. Shared writers went from 249 to 250. These counts give no wall-time estimate. The experiment assumes the declarations are complete and checks are eligible.

**Can a missed path change a release decision?** Two [local Git tests](../../tests/test_feature_chain.py) exercised the verifier and integration path. In the first, a fare change passed its own test and broke an export through an intermediate receipt feature with no check. The old selector passed the change. The new selector ran the export, confirmed that it passed on the base and blocked the change.

In the second, a branch raised the fare from 1 to 2 under a limit of 2. The integration branch lowered that limit to 1 while its fare was still 1. Both versions were valid alone. The old selector accepted the incompatible merge. The revised selector rejected it, preserved the integration tip and returned the work to build. Two supplied examples demonstrate the mechanism. They cannot establish its frequency in production.

### What reachability guarantees

The [selector](../../plugins/factory/factory_cli/feature_select.py) uses a queue, as in breadth-first traversal <sup>[26](references.md#software-design-and-production-tools)</sup>. Start with data matched directly by changed paths and outputs of file-matched features. Add every reader of those data and follow each reader's declared outputs, even if the reader lacks a runnable test. Also include other writers of the starting data. Merely sharing a write does not start a new downstream traversal.

**Proof for a finite map.** Assume the index returns exactly the matches defined by the overlap rule. Each new name placed on the queue is either initial data or an output of a reached reader. Induction gives a declared path to every reader included. Each name enters at most once. When the queue empties, every output of every reached reader has been processed, so no declared reachable reader can be missing. Direct co-writers enter separately. Eligibility then partitions the reached features into checks and skips. The guarantee is relative to the declarations and matcher. Overlapping wildcard patterns need not be recognized as overlapping.

### How a correct traversal can miss every downstream check

We kept the intended system fixed and removed information from its map. In [two synthetic rings](research/reach.md) of 16 checkpoints, each stage connects one checkpoint to the next through one or two relay features. A route requires two reads. Relays lack eligible checks. Both intact maps still select 17 commands, covering the edit, its 15 downstream checkpoints and a direct co-writer. On the larger map, stopping at skipped features would miss all 15.

![At one stage both reads into parallel relays are missing, so neither route reaches the next checkpoint.](figures/routes.svg)

*Figure 4. A correlated omission breaks both routes at one stage. The downstream feature still exists, but the map can no longer trace a change to it.*

The [driver](research/reach.py) deleted every single read on the ring, then every unordered pair. An independent calculation from the positions of the missing reads agreed with the selector on all [2,610 maps](research/reach.json), including two intact controls. A loss below means a check reachable on the intact map disappeared.

| Routes per stage | Missing reads | Maps losing checks | Downstream checks lost |
| ---: | --- | ---: | ---: |
| 1 | One | 30 of 32 | 240 of 480 |
| 1 | Two | 495 of 496 | 5,080 of 7,440 |
| 2 | One | 0 of 64 | 0 of 960 |
| 2 | Two | 60 of 2,016 | 480 of 30,240 |
| 2 | Both inputs at one stage, a subset of the preceding row | 15 of 16 | 120 of 240 |

**Counting proof.** Number the edited checkpoint 0. To reach checkpoint j, each of the first j stages needs an intact route. This follows by induction because the preceding stage is the only entrance to each new checkpoint. With one route on an n-checkpoint ring, there are C(2n,k) ways to delete k reads. Exactly C(2(n−j),k) avoid those first j stages. Subtraction counts the deletions that lose j. With two routes, one deletion cannot sever a stage. Two can do so in four ways per stage, by removing one of two legs from each route. Thus 4j pairs lose checkpoint j, or j pairs if both deletions must be relay inputs. At j = 15 this gives 60 and 15 affected maps. Summing 4j from 1 through 15 gives 480 lost checks.

The second route represents a real dependency in the fixture. Adding fictitious ones would inflate the number of tests selected. The result motivates reviewing declarations together when a shared record changes. It cannot estimate the number of real defects that missing tests would have caught.

## What the earlier comparison settled

[H58](intent-study.md) used small Python projects, one model family, a simulated person who knew every answer and a common experimental harness. Eighteen requests informed development. Six were held out. The sessions used workflow instructions with restricted host capabilities. The pstack snapshot was `48669ee`. These results do not rank current installations.

| Same 24 requests | First delivery correct | Reworked | Correct after one review opportunity |
| --- | ---: | ---: | ---: |
| sstack | 19 | 4 | 21 |
| pstack | 3 | 20 | 20 |

The final difference was one request. The [paired counts](research/paired.json) leave substantial uncertainty. On the six held-out requests both ended at six. In H64 a [three-line instruction](three-lines.md) scored 18 of 24 initially against 19 for sstack. A stronger case for a stack must explain what happens across many releases, where the work of maintaining project knowledge could pay for itself or become a burden.

### What can be inferred from a pair?

On first delivery 16 requests passed only for sstack and none passed only for pstack. After review two passed only for sstack and one only for pstack. The [paired analysis](research/paired.py) uses the exact two-sided McNemar test <sup>[16](references.md#research)</sup>. Conditional on the number of disagreements and equal probabilities in either direction, the 16 initial results all pointing one way have probability 2/2¹⁶ across either extreme. The corresponding two-sided p-value after review is 1. The final difference of 4.2 percentage points has a conservative 95% interval of −23.1 to 29.7 points. We form two 97.5% Clopper–Pearson intervals <sup>[17](references.md#research)</sup> for the discordant probabilities and subtract opposite endpoints. The two error allowances sum to 5%. These are exploratory per-comparison calculations assuming independent, identically distributed request pairs. Repeated projects and development use constrain that interpretation.

### What does a developer pay to avoid a revision?

In H51 a simulated reader flagged 40 of 49 initially incorrect deliveries and none of 23 correct ones. The [binary error and correction counts](research/decisions.json) give 0.904 bits of initial uncertainty about error and 0.381 bits after observing whether the reader objected. The 0.523-bit difference measures association under the empirical distribution <sup>[13](references.md#research)</sup>. The value of asking also depends on whether an answer changes the action, what a bad decision costs and the cost of getting the answer <sup>[14](references.md#research)</sup>.

In H58 the opening and closing messages totalled 17,103 words for sstack and 13,137 for pstack. The difference was 3,966 words alongside 16 fewer revisions, about 248 additional words per revision avoided. A [capacity calculation](research/decisions.py) gives each build or revision one unit of work. Let R be the number of words a developer can read in one such unit. For a batch with C correct outcomes, W worker units and M words, the rate cannot exceed C × min(1/W, R/M) under those assumptions. Completing a batch consumes at least W units of worker capacity and M/R of reading capacity. The two estimated ceilings cross near 370 words per unit. No reading speed was observed. Waiting time, context changes and unequal costs of fixes could all move that crossing.

## How much could each workflow deliver in four minutes?

When a team can stop work at any moment, the first useful change and the last feature in a batch answer different questions. The [timed study](research/delivery/README.md) measured both. We asked a fresh coding agent to extend an existing application and counted **working capabilities on a committed revision**. Only a capability that passed the independent checks earned credit.

### One worker, the same clock

We prepared independent copies of each product with identical application code, existing tests, documentation and requests. Each arm used one fresh Codex worker of the same model, without prior conversation. We pointed one at [pstack's published entry skill](https://github.com/cursor/plugins/blob/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code/skills/poteto-mode/SKILL.md) and another at sstack's local start skill and kernel. Neither had nested agents, external integrations, automatic hooks or help from the developer. Each worker read its workflow, implemented the release, tested it and committed on its own branch. The clock started before reading. Setup and agent startup were outside the clock. Reporting and self-review could continue until the deadline.

The [protocol](research/delivery/PROTOCOL.md) fixed four minutes per product. An external recorder sampled Git HEAD about five times per second. We scored the last revision observed by each checkpoint. An outcome required every hidden assertion for that capability. A failed original suite, protected behaviour check or submitted test suite erased all credit on that revision. The results come from executing code, independently of the workers' accounts. Workers could not see their scores. They were instructed to stay in their checkout and assigned skill files. Isolation was by instruction.

| Product | Requested outcomes | sstack at deadline | pstack at deadline | First full passing commit, sstack | First full passing commit, pstack |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rentals, exploratory | 7 | 7 | 7 | 113.9 s | 130.7 s |
| Parcel dispatch | 7 | 7 | 7 | 129.8 s | 149.3 s |
| Store kiosk | 12 | 12 | 12 | 105.5 s | 155.1 s |

**The fixed-time result was a tie.** Across three separately timed products both workflows delivered 26 of 26. The difference in final count was 0%. We reached a ceiling. The rental clocks needed an early repair, detailed in the [trial record](research/delivery/README.md#timing-and-workflow-deviations). On the two subsequent products, the sum of elapsed times to a first complete passing commit was 235.3 seconds for sstack and 304.3 for pstack, a 22.7% reduction in this sample. This sums two separate clocks. It does not measure time to independent review or release. Spare time could fund more checks or work on another feature, which this result cannot establish.

### A proposed improvement that failed its test

In the rental pilot, pstack had three useful features at 62.7 seconds. The first sstack commit arrived at 113.9 seconds and covered all seven. We tried [grouping related changes into earlier working commits](research/delivery/candidate.patch). We fixed a decision rule before trying it on dispatch and kiosk. Keep the change under consideration only if each final count holds, protected checks stay green and the sum of counts across the three earlier checkpoints improves over the original workflow.

| Dispatch and kiosk combined | 60 s | 120 s | 180 s | 240 s | Sum at the first three checkpoints |
| --- | ---: | ---: | ---: | ---: | ---: |
| sstack | 0 | 12 | 19 | 19 | 31 |
| sstack with smaller commits | 0 | 11 | 19 | 19 | 30 |
| pstack | 3 | 13 | 19 | 19 | 35 |

The last column counts a feature again at each checkpoint where it remains available. Under an equally likely interruption at one, two or three minutes, divide the sum by three to get the expected combined number ready. On dispatch the proposed change gained four by the second minute. On kiosk it lost five. Its first complete commits took 256.6 seconds combined. We kept it out of the default. The result is sensitive to the clock. One dispatch commit arrived at 120.28 seconds, just after a cutoff. Small timing changes could reverse the decision.

![Dispatch and kiosk scores on their own clocks. The pstack curve rises first. Original sstack reaches 19 first and the smaller-commit variant finishes second.](figures/deadlines.svg)

*Figure 5. Two products with separate budgets. The vertical axis adds the working outcomes at the same elapsed time on both clocks. Triangles mark the smaller-commit variant. The strip compares the two original workflows.*

### What the preservation tests covered

All 24 observed revisions in these eight runs passed the original tests, the hidden legacy tests and the worker's own suite. The [scored snapshots](research/delivery/results.json) include intermediate and incomplete work. A [separate audit](research/delivery/preservation.json) replayed 50 sequences of 50 operations against each final submission. These included 17,666 API calls and 2,334 direct price changes, with the total checked after every operation. Across 20,000 paired comparisons we saw zero differences in returned values and types, exceptions or the running total. The audit repeated the same inputs for each workflow. These are dependent observations of three small applications, with limited input types. They cannot rule out regressions on untested inputs or interactions between new features.

This trial exposed a separate cost. With independent reviewers unavailable, sstack workers still tried to submit review commands. The kernel rejected missing or self-authored evidence. We clarified the handoff for that case while retaining the checks. Both workflow copies were frozen before this change. Its effect on productivity remains unmeasured.

### Three products sharing the same deadline

We reused the 26 requests in a single checkout, giving each worker one four-minute budget instead of three. The [follow-up](research/delivery/overload.json) included an alternative that asked for [a working commit per independent module](research/delivery/modules.patch). We used the same tests with imports adjusted to the new module names. All 15 original and hidden preservation tests and the submitted suite had to pass together.

| Single shared budget | 60 s | 120 s | 180 s | 240 s | First complete commit |
| --- | ---: | ---: | ---: | ---: | ---: |
| sstack | 0 | 7 | 26 | 26 | 155.1 s |
| pstack | 7 | 14 | 26 | 26 | 144.8 s |
| sstack with module grouping | 0 | 14 | 26 | 26 | 139.8 s |

**The order reversed.** At two minutes, pstack had twice as many working capabilities as original sstack. It completed the batch 10.3 seconds earlier. The module instruction moved sstack's first complete commit forward by 15.2 seconds. Original sstack also chose to commit by module. We cannot attribute the difference to the wording. All 13 observed revisions preserved the tested behaviour. The proposed change needed a higher final count to qualify, so it stays experimental. These are reused tasks with one worker per condition. The results do not measure changes deployed to real users.

![With one shared budget pstack reaches 7, 14 and 26 outcomes earlier than the original sstack run. The module variant reaches 26 first.](figures/shared.svg)

*Figure 6. One checkout and one four-minute budget. The original sstack worker never led on the observed trace. Triangles mark the module instruction. The strip compares original sstack with pstack.*

### What if work stops between checkpoints?

After seeing the results, we asked how the ordering changes if every instant of the four minutes is equally likely to be the last. We [replayed all 37 recorded revisions](research/delivery/deadlines.md) without rerunning the workers. We used the same elapsed time for both arms, adding product counts at that instant for the separate clocks.

| Mean number ready at a uniform stopping time | Available | sstack | pstack | Smaller commits | Module grouping |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dispatch and kiosk on separate clocks | 19 | 9.941 | 10.666 | 10.886 | — |
| All three on separate clocks, including the pilot | 26 | 13.618 | 15.031 | — | — |
| All three in one checkout | 26 | 12.425 | 14.592 | — | 13.932 |

**Why the calculation is exact for the traces.** Let tᵢ denote the first observation of revision i, cᵢ its score, c₀ = 0 and T = 240 seconds. The score at time D equals the sum of changes cᵢ − cᵢ₋₁ with tᵢ ≤ D, since intermediate scores cancel. Each change counts for a fraction (T − tᵢ)/T of the interval. A uniform stopping time gives the following expectation.

```text
E[C(D)] = Σᵢ (cᵢ − cᵢ₋₁) (T − tᵢ) / T
```

The formula allows a score to fall. The [analysis](research/delivery/deadlines.py) independently sums each constant score times its interval length in nanoseconds. The same intervals give time in the lead. On dispatch and kiosk together, original sstack led for 25.233 seconds, tied for 143.544 and trailed for 71.223. With a single shared clock it tied for 173.055 seconds and trailed for 66.945.

This weighting reverses the smaller-commit comparison. The experimental rule lost 30 to 31 at three fixed checkpoints yet averaged 10.886 against 9.941 at a uniform deadline. We retained the earlier decision because the new weighting came after observing outcomes.

**Polling sensitivity.** Allow each event to move earlier by at most its run's largest observed polling gap while preserving event order. At a deadline, any prefix of the additional events whose windows cover that deadline can be included. Moving just that prefix to the deadline realizes the corresponding score. Comparing extremes leaves [0.790 seconds](research/delivery/deadlines.json) with ambiguous ordering for dispatch and kiosk and 1.533 seconds in the shared checkout. The 120.284-second dispatch commit would still miss 120 seconds even under its largest permitted shift. The pilot's initial gaps were 15.2 and 24.0 seconds. This sensitivity check assumes all relevant revisions were seen. It cannot account for unseen commits, clock offsets or a worker changing strategy in response to a shorter deadline.

### What the submitted tests would catch

Research on mutation testing asks how well artificial failures represent real faults <sup>[7](references.md#research)</sup>. In a [post-trial experiment](research/delivery/faults.json) we replaced one method's successful return value at a time with Python's `None`, without removing state changes. The same method appears once per applicable submission. All 114 faults in the eight separate-product submissions were distinguishable by the original or independent checks.

| Which tests ran | Existing methods, out of 43 | New methods, out of 71 |
| --- | ---: | ---: |
| Inherited smoke tests | 38 | 3 |
| Tests added by the worker | 39 | 71 |
| Both together | 43 | 71 |

Inherited tests caught four faults that new tests alone missed. New tests caught five existing-method faults the inherited tests missed. This is a concrete reason to keep both suites. It measures simple return-value failures, including indirect calls between methods. It cannot establish protection against subtler arithmetic errors or prove correctness.

### Interpreting these observations

We observed a ceiling on small independent requests, a reversal in completion order when work was combined and a recurring advisory review failure on a one-worker host. The design does not separate variation in model responses, machine load, task shape, time spent on review and workflow effects. The eleven workers used the parent session's model settings. Per-worker inference usage and serving revisions were unavailable. Each workload had one worker per condition. The product and release sequence are the units to replicate. Treating 26 outcomes or 20,000 steps as independent draws would exaggerate precision.

## How should the workflow change itself?

Feedback can improve a system only when observations change the right decision <sup>[15](references.md#research)</sup>. A new command may make a first response faster while increasing later repair. A prompt learned in one project may erase an important distinction in another.

The [transfer study](research/adoption.py) asked whether to switch the reader setting used to infer likely developer preferences. It used 123 decisions in 12 synthetic projects, scored against four settings. The default agreed with 83 of the judged preferences. Choosing the best setting separately for each project after seeing the answers could reach 86. That difference leaves little room for a policy to improve.

We next selected the best setting on one project, breaking ties in a fixed order, and applied it to a different project. Across 12 × 11 ordered pairs we observed **one win, 118 ties and 13 losses** against the default. Each held-out decision appears 11 times. The selected policy gained two correct decision appearances and lost 15. With eleven training projects it always selected the default. These [reused judgements](research/adoption.json) concern choices on lists. They measure neither working software nor a person's experience.

### From observation to adoption

The [read-only command](../../plugins/factory/factory_cli/improve.py) `sstack improve` groups failed checks by distinct tickets and lists active lessons. Repeated attempts on one ticket count once. The [skill](../../plugins/factory/skills/improve/SKILL.md) considers a comparable success, a later repair and the possibility that two similar labels have different causes. It can recommend up to three changes. A durable project preference may belong in intent. A deterministic failure may need a check. A new skill, model or [host capability](../watch/README.md) calls for a comparison.

The [trial procedure](../../plugins/factory/skills/improve/references/trial.md) asks the developer to authorize a reversible comparison with one difference, equal budgets and equal permissions. It includes a fresh request, a handoff and an unaffected case. Record completed verified changes, developer time, returned work and regressions. Fix the rejection rule before testing. Approval to experiment covers the comparison alone. Adoption and publication require separate decisions. An adopted change needs a rollback path and a later check on its promised benefit.

Maintainers edit the [skill source](../SKILL-STANDARD.md), declare the capability in its module manifest, keep each entry within 120 lines and provide positive, negative and behavioural evaluation cases. An independent reader reviews the job and evidence. The [repository gate](../../scripts/check.sh) checks documentation, tests, skill lint and manifests. Live host evaluations run separately. A [release](../../CONTRIBUTING.md#versions-and-releases) keeps the marketplace, plugins and kernel on one version. These steps address maintenance and review. The timed experiments show why a promising proposal still needs a result on new work.

## The test that could change our minds

Give each workflow a copy of the same starting product and the same ordered batches of independently scored outcomes. Include changes that interact only after integration, explicit reversals of earlier rules and new features whose dependencies are withheld from the prompt. Fix the outcomes and their acceptance tests before splitting work. A split ticket earns no extra credit. Put all protected behaviour on an independent test path.

1. **Count delivery.** For each release cohort, count distinct requested outcomes deployed during the interval that still pass independent acceptance 30 days later. Exclude rollbacks and outcomes that caused unresolved protected regressions. For team i in release r with D retained outcomes and H allocated developer hours, use 40D/H outcomes per standardized developer-week. Report the raw counts and hours as well. Charge setup and maintenance of examples, maps and rules to the same budget. Report review time, waiting, rework, lead time, compute cost and all incidents separately. A sandbox run can measure integrated outcomes only.
2. **Make failure possible.** Fix budgets and quality limits in advance. Include pstack, a minimal agent with three instructions, and sstack with its shared record, feature map or workflow adaptation removed one at a time. Give each system its supported host and record the versions. Separately compare workflows under a common host where possible.
3. **Test growth.** Randomize comparable release sequences across independent project copies. Match batches by difficulty and interaction density. Compare early and late rates, including the change in that difference against each baseline. Require a rise in the absolute rate and a larger rise than the comparison workflow. If both slow down, report the difference in decline. Report uncertainty by project. A gain confined to familiar tasks, bought with extra review or accompanied by more serious failures would defeat the central claim.

A concrete next test would introduce the self-service kiosk after the booking and cleanup releases. Withhold the earlier interaction from its request and see whether the agent finds the rule, protects it under the new code path and explains any exception to the developer. Charge the cost of maintaining that rule and its example. The question is whether decisions made once can keep earning their place as the product grows.

## Evidence and attribution

The [replication guide](research/README.md) distinguishes analyses of saved counts, executable local experiments and replays of timed submissions. The [experiment register](experiments.md) records the earlier questions. The [workflow digests](research/delivery/versions.json) identify the copies used in the timed comparison. The [references and attribution](references.md) give full bibliographic entries, source revisions and reuse terms.

The [figure sources](figures/) use Graphviz's directed layout <sup>[18](references.md#research), [30](references.md#software-design-and-production-tools)</sup> for the workflow and graph diagrams. PGF and TikZ <sup>[31](references.md#software-design-and-production-tools)</sup> draw the branch and timing panels. The typeset paper uses New PX <sup>[32](references.md#software-design-and-production-tools)</sup>. These tools render the local study records. The sstack study is independent of the projects it compares.
