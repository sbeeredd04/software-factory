# Reproducing the sstack studies

The [working paper](../README.md) combines analyses of saved trials, executable studies, Claude Code pilots and a timed delivery comparison. The [experiment register](../experiments.md) gives the original questions behind the H numbers. Run the commands below from the repository root with Python 3.11 or later. The scripts use the standard library and the local checkout. None calls a model.

## Where should a worker spend the next minute?

[Inventory and delivery](sprint/README.md) separates the cost of recording 204 features from the cost of a subsequent fix.
[Parcel](parcel/README.md) studies whether an inline observation changes a repair and [which work takes time](parcel/runtime.md).
[Compass](compass/README.md) compares a retry hint with ordinary guidance in twelve repairs.
[Detours](detours/README.md) varies the cost of diagnosis under four simulated policies.
[Switchboard](switchboard/README.md) measures command startup and challenges the scheduler with overlapping paths.

## What did removing the second interpreter save?

[Startup](startup/README.md) records 144 paired command launches on one machine.
[Recount](startup/replay.py) the paired differences and spread.

## What did the owner approve?

[Warrant](warrant/README.md) compares ordinary replies with explicit approval of a high-risk plan.
[Recount](warrant/replay.py) the bus and migration decisions separately from the protected edit and the later repair.

## Can a new worker resolve a short answer?

[Echo](echo/README.md) compares two ways of saving a reply on private run history.
[Recount](echo/replay.py) the paired evidence, transfer cases and rejected change.

## How much discovery did a shorter command index save?

[Latch](latch/README.md) separates correct changes and correct waits from command output.
[Recount](latch/replay.py) the four pairs and the original decision threshold.

## Which checks can the recipient reproduce?

[Carry](carry/README.md) follows a local pass into another checkout. [Recount](carry/replay.py)
the verdicts, two repairs, inherited fault and independent handoff.

## What can the new worker do while a job waits?

[Turnover](turnover/README.md) tracks seven changes of worker and the local job in each checkout.
[Recount](turnover/replay.py) both pairs and the separate fresh copies.

## Would another turn help?

[Signal](signal/README.md) compares continuation requests with open owner obligations.
[Recount the decisions](signal/replay.py) without running a worker or repeating the timing trial.

## Which ticket can I safely continue?

[Work status](work_status/README.md) compares one inspection with a full local lookup and a private follow-up.
[Replay](work_status/replay.py) checks paired observations and the limits of three independent decisions.

## Which part of a job is still waiting?

[Mosaic](mosaic/README.md) follows a policy decision and 15 interrupted prints.
[Replay](mosaic/replay.py) the submitted programs. Check [what the observer missed](mosaic/probe.py) separately.

## Which evidence can a successor reuse?

[Harbor](harbor/README.md) follows a scoped correction across two releases with fresh successors on each history. [Replay](harbor/replay.py) the six pairs of initial and final submissions.

[Crossing](crossing/README.md) tests which lines a local merge would introduce from an outstanding prerequisite. [Recount](crossing/replay.py) seven pairs from two projects.

[Workspace](workspace/README.md) follows a first installation, a linked checkout and a fresh clone. [Replay](workspace/replay.py) the saved Git observations.

[Beacon](beacon/README.md) compares local handoffs under changed project checks and unchanged code. Recount the 32 saved histories with `python3 -B docs/paper/research/beacon/replay.py`. The [two fixtures](beacon/README.md#what-changed) and [individual results](beacon/results.json) describe the paired comparison. The separate commit timing test came later.

## When does a fresh observation help?

[Glaze and Cove](glaze/README.md) trace the first safe change in two local products. The [verifier](glaze/verify.py) checks the frozen service observations, both independent audits and the distinction between a correct count and an authorized correction. Run `python3 -B docs/paper/research/glaze/verify.py` from the snapshot root.

## What survives an interruption during intake?

[Spool](spool/README.md) separates recovery of an interrupted import from ownership of a local file. Its [replay](spool/replay.py) reconstructs the Letterpress control before checking the earlier observations. Use this entry point with the current plugin. For the original Letterpress command below, use its archived snapshot.

## Where did the corrected requirement disappear?

[Letterpress](letterpress/README.md) follows a change from the queue through selection to the working branch. Its [replay](letterpress/replay.py) checks the saved decisions and reconstructs the earlier kernel on a temporary copy. Use the original Switchyard plugin snapshot for older pinned experiments.

## Does better advice improve decisions?

[Switchyard](staffing/switchyard/README.md) compares ticket and requirement hints as work changes. The [frozen plan](staffing/switchyard/PLAN.md), [response histories](staffing/switchyard/result.json) and [timings](staffing/switchyard/totals.json) separate advice, actual choices, report accuracy and verified delivery.

## Which receipt resolves a request?

[Bridge](staffing/bridge/README.md) compares the same recovered evidence with and without an optional matching tool. See the [lease audit](staffing/bridge/audit.json), [delivery decisions](staffing/bridge/scores.json) and [late receipt checks](staffing/bridge/freshness.json).

## Can both assignments start?

The [staffing preflight](staffing/README.md) uses a temporary queue to show how an unfinished prerequisite can hide an eligible assignment. The [Ferry comparison](staffing/ferry/README.md) follows an optional split over four releases. The independent branch became available after the target time had passed.

## When could someone else use the correction?

[Seed exchange](orchard/README.md) separates the first correct commit from the first tested offer, completed scope, final verification and local seal. The [three recorded histories](orchard/results.json) include the timing of each offer and independent scores at each observed revision.

## Which protected checks still have evidence?

The [execution study](execution/README.md) follows the report counterexample with 16 fresh paired histories. See the [saved decisions](execution/summary.json) and [method and subtest events](execution/results.json).

The [verifier study](failure_identity/README.md) compares named failures with the original command-level check. It separates the [paired decisions](failure_identity/summary.json) from two [apparent repairs](failure_identity/green.json) that both verifiers missed.

## Correcting a rule without hiding a regression

[Two new projects](expectations/README.md) compare current sstack with a read-only assertion comparison. See the [paired scores](expectations/results.json), [named failure transitions](expectations/transitions.json) and [five unchanged-policy verifier controls](expectations/control.json).

## Which rules survived the handoff?

[Six successor decisions](rulings/README.md) distinguish an archived
research comparison from the original report fields. The trial tests a
candidate reader under a partial change, conflicting rulings and a control.

## Delivery and supervision

[Coil](coil/README.md) crosses four inherited suites with four replacement implementations. [Priority checks](priority/README.md) replay named gains and losses. [River](river/README.md) measures an explicitly split assignment and an integrated solo submission under equal worker-second budgets.

[Relay](horizon/live/README.md) uses four fresh assignments per workflow
and a replacement worker during the last release. See the
[separate controls](horizon/README.md) for known failures. The
[paired progress diagnostic](activity/shadow/README.md) and
[earlier commit analysis](delivery/first_batch.json) address two different
questions, whether continued activity corresponds to the goal and how
long it takes to reach an equivalent first delivery.

## Can a correct ledger hide a duplicate action?

[Stage](delivery/stage/README.md) compares simulated print requests with
the committed slips, accepted reports and remaining queue over three
releases. Replay includes the independent scoring controls, a correction
for missing project data and a separate audit of historical briefs.

## What survives a delayed result and two changes of worker?

[Parcel](delivery/parcel/README.md) separates the product score, the
revision named by the brief and the checks recorded by the kernel. The
replay instructions cover all three sizing exercises, the nine worker
sessions, the independent scoring controls and the family breakdown.

## Reading mixed requests and moving between hosts

The [reading check and portable kernel rehearsal](intent-portability/README.md) separate two questions. Did a worker preserve a compound assignment? Can a fresh checkout recover a brief without inheriting permission? Neither experiment launched a native host.

The [obligation model](obligations/README.md) checks 41,472 transitions per version.
The [progress observer](progress-observer/README.md) reports development and fresh
labels separately.

[Ledger](delivery/ledger/README.md) compares the reasons a maintainer can recover
after a pricing correction. One shared clarification makes its second release assisted.

## Release and recovery studies

The [handoff pilot](handoff/README.md) includes 31 recorded outcomes. The [activity probe](activity/README.md) exercises the local hook with unrelated edits and timestamp changes. [Relay](horizon/README.md) covers four successive releases with positive and negative controls. The [live scores](horizon/live/results.json) come from separate worker sessions. The activity probe originally ran on the earlier version identified by its source manifest. The local review candidate reproduced its outputs without a host or model.

Review the saved Python before running these commands from the repository root with Bash and Python 3.11 or later. Replay uses normal local file and process permissions.

```sh
set -eo pipefail
root=docs/paper/research
(cd "$root/handoff" && shasum -a 256 -c SHA256SUMS && python3 -B replay.py | cmp - scores.json)
python3 -B "$root/activity/probe.py" plugins/factory/bin/sstack | cmp - "$root/activity/results.json"
(cd "$root/horizon" && shasum -a 256 -c frozen.sha256 && python3 -B score.py | cmp - results.json)
```

The [next benchmark](next-trial.md) describes a proposed repeated-release comparison. Its design is separate from the results below.

The [Folio study](delivery/folio/README.md) tests ordering by implementation and verification cost on four independent queues. The [Atlas stress test](delivery/atlas/README.md) uses five additional domains with a separate protocol and new workers. Inspect the archived Python submissions before replay. From the repository root run the following in Bash.

```sh
set -eo pipefail
for app in folio atlas; do
  d=docs/paper/research/delivery/$app
  python3 -B "$d/replay.py" | cmp - "$d/results.json"
  python3 -B "$d/breakdown.py" | cmp - "$d/breakdown.json"
done
d=docs/paper/research/delivery/folio
python3 -B "$d/loader.py" | cmp - "$d/loader.json"
```

The [critical review](../review.md) explains why the comparison remains open.
The [one-hour pilot](hour/README.md) includes a starter, operator card and scorer for an isolated pair of builds.

## How can we tell if an example exposes a design mistake?

- [Finite comparison](design_flow/grid.md) checks shortest separating histories for all 65,536 ordered pairs of two-state machines over the stated alphabets.
- [Reservation replay](design_flow/verification.md) varies the frozen example and the implementation independently in the verification kernel.
- [Worker pilot](design_flow/workers/README.md) measures whether a distinguishing example preceded the first policy edit. The oracle checks frozen inputs and replays the submitted data without invoking an agent.
- [Order replay](design_flow/workers/ordering.md) holds submissions fixed and varies whether the policy change is present at freeze.

```sh
d=docs/paper/research/design_flow
python3 -B "$d/grid.py" | cmp - "$d/grid.json"
python3 -B "$d/verify.py" | cmp - "$d/verification.json"
python3 -B "$d/workers/oracle.py" | cmp - "$d/workers/results.json"
python3 -B "$d/workers/ordering.py" | cmp - "$d/workers/ordering.json"
```

## Can a delivery advantage survive a change?

[Quay](delivery/quay/README.md) compares one proposed scheduling rule with the preceding sstack entry and pinned pstack. The recorder observed the same project for four minutes, then another two after releasing a change. Review the submitted Python files before replay. The [protocol](delivery/quay/PROTOCOL.md) specifies when to retire the change.

```sh
d=docs/paper/research/delivery/quay
python3 -B "$d/replay.py" | cmp - "$d/results.json"
python3 -B "$d/timing.py" | cmp - "$d/timing.json"
python3 -B "$d/stress.py" | cmp - "$d/stress.json"
```

The last command [deliberately breaks cancellation](delivery/quay/stress.md) in temporary copies. It evaluates the tests separately from the original deadline result.

## Does asking for a shared cause improve the first repair?

[Sixteen coding sessions](diagnosis/README.md) compare a base request with
a short diagnostic instruction on identical failure reports with different
underlying defects. The study separates first edits, final outcomes, two
missed observations and a subsequent test of each changed function.

## Can the investigator improve its own workflow?

- [Seven checkpoints](triage.md) test how a project history becomes a short list of contrasting tickets.
- [Nine real-model investigations](investigator/README.md) compare two indexes and a separate instruction set. The cases are synthetic. The study includes a sensitivity analysis for the host advisor.
- [The review decision](trial_gate.md) compares a hand derivation with 5,184 synthetic trial records.
- [Matching passing tickets](investigator/matching.md) checks whether the comparison used the same command as the failures.
- [Named outcomes](retention.md) compare two representations on 256 pairs of feature sets.

```sh
d=docs/paper/research
python3 -B "$d/triage.py" | cmp - "$d/triage.json"
python3 -B "$d/trial_gate.py" | cmp - "$d/trial_gate.json"
python3 -B "$d/retention.py" | cmp - "$d/retention.json"
python3 -B "$d/investigator/matching.py" | cmp - "$d/investigator/matching.json"
python3 -B "$d/investigator/score.py" | cmp - "$d/investigator/results.json"
python3 -B "$d/investigator/score.py" --trial | cmp - "$d/investigator/comparison.json"
python3 -B plugins/factory/bin/sstack improve --trial < "$d/investigator/comparison.json"
```

## Which prerequisite comes first?

The [large queue study](priority.md) tests the ticket selector against independent expectations when dependencies are shared, cyclic or missing. The [replay](priority.json) also traces a blocked decision through the next eligible action and back to the release.

```sh
python3 -B docs/paper/research/priority.py | cmp - docs/paper/research/priority.json
```

## What did the agent ask and do with the reply?

The [historical audit](desk/question_audit.md) distinguishes pauses, proposed choices and genuine questions. The [interactive comparison](questions/README.md) traces 40 conversations through the final policy. The [follow-up](questions/shadow/README.md) tests the wording of a recommendation on 16 new sessions. Run the two studies separately.

```sh
d=docs/paper/research
python3 -B "$d/desk/question_audit.py" | cmp - "$d/desk/question_audit.json"
python3 -B "$d/questions/score.py" | cmp - "$d/questions/results.json"
python3 -B "$d/questions/shadow/score.py" | cmp - "$d/questions/shadow/results.json"
```

## Which decision did the owner provide?

- [First delivery and one review](intake.md) compares the earlier matched requests. The public aggregates support the paired comparisons. Re-extracting the reader annotations requires the original archive.
- [The loan desk](desk/README.md) includes the [prospective design](desk/PROTOCOL.md), submitted edits, targeted questions and [scores](desk/results.json). Replay only reviewed source files.
- [The booking correction](correction.md) varies the active, checked principles across two implementations and eight histories. [The results](correction.json) test a conditional prediction for each verdict.

```sh
python3 -B docs/paper/research/desk/replay.py | cmp - docs/paper/research/desk/results.json
python3 -B docs/paper/research/correction.py | cmp - docs/paper/research/correction.json
```

## How much can each workflow deliver by the deadline?

The [timed benchmark](delivery/README.md) has a separate [protocol](delivery/PROTOCOL.md), per-commit code snapshots, a scoreboard and a differential check of existing APIs. Fresh agents implemented the product changes. Scoring the recorded submissions again requires no agent. The fixed-budget runs and the follow-up with a single shared deadline answer different questions. Keep them separate. A [deadline sensitivity analysis](delivery/deadlines.md) uses all 37 recorded revisions to compare a fixed clock with a hypothetical uniform interruption.

## Reanalysis of saved trials

Here the JSON files are **inputs**. The public commands recompute statistics from aggregate counts. Keep their output separate from those files.

### Which requests improved on the first delivery?

[paired.py](paired.py) compares methods on the same requests in H58 and H64 using [matched counts](paired.json). In H58, sstack passed 19 of 24 first deliveries and pstack passed 3. All 16 disagreements favoured sstack. After the exchange the totals were 21 and 20. Eighteen requests were used during development, and the two studies reused requests. The per-comparison intervals and tests are exploratory.

### How much extra reading accompanied fewer revisions?

[decisions.py](decisions.py) uses [aggregate counts](decisions.json) to study the information in a correction in H51 and the trade between reading and rework in H58. In H51 the reader flagged 40 of 49 initially incorrect deliveries and none of 23 correct ones. In H58 sstack produced 3,966 more words across opening and closing messages than pstack and reworked 16 fewer requests, about 248 extra words per revision avoided. This ratio describes the two groups. The capacity model assigns equal cost to a build and a revision and omits waiting time.

### Does a reader setting transfer to another project?

[adoption.py](adoption.py) chooses among four settings by the most decisions judged wanted on training projects. It uses [anonymous project counts](adoption.json) from H99 with project membership from H83. Training on one project and testing on another gave 1 win, 118 ties and 13 losses against the default across 132 ordered pairs. This retrospective rule reuses 123 decisions from 12 synthetic projects. The scores describe judged lists, and the pairs overlap.

```sh
python3 -B docs/paper/research/paired.py
python3 -B docs/paper/research/decisions.py
python3 -B docs/paper/research/adoption.py
```

### Optional verification against the original archive

Only this step requires the unpublished experiment rows. Set `EXPERIMENTS` to the archive root. The paired analysis reads H58 in `openings` and H64 in `no-adviser`. The decision analysis reads H51 in `read-back` and H58 in `openings`. Reader selection reads H83 and H99 in `stand-in`. Each script accepts `--check` to compare its aggregate with those rows or `--extract` to print the aggregate.

```sh
python3 -B docs/paper/research/paired.py --check "$EXPERIMENTS"
python3 -B docs/paper/research/decisions.py --check "$EXPERIMENTS"
python3 -B docs/paper/research/adoption.py --check "$EXPERIMENTS"
```

## Studies generated from the public checkout

Here the JSON files are **results**. Ten scripts print fresh results, including the correction experiment above. The commands compare them with the saved files using `diff`. The temporal study checks its own file. Its optional `--write` flag replaces that file.

### Can a change pass its tests and still break another feature?

[composition.py](composition.py) checks two edits against a common base and then together, using three disposable Git projects. All six current-ticket checks passed. [Replaying the earlier booking](composition.json) caught an incorrect cancellation only when the frozen example followed the booking through cleanup. A repair then passed both checks. The interaction and assertion were supplied by the experimenter.

### Which checks disappear when the map is incomplete?

[Removing reads](reach.md) from a 16-stage ring tests how far a correct traversal reaches when a declaration goes missing. The [driver](reach.py) compares 2,610 selections with analytical predictions. [Results](reach.json) count lost downstream checks separately from errors by the selector.

### Can two missing names authorize a release?

[The reporter study](ship.md) covers 46,656 input combinations, 18 malformed branch pairs and a local documentation change. The [driver](ship.py) records [current results](ship.json). The [earlier probes](ship-before.json) preserve a defect fixed after the first comparison. Pull request evidence is synthetic.

### Can a session resume the assignment it was given?

[handoff.py](handoff.py) runs a one-shot selection and a saved focus on six synthetic project copies with the same prerequisite and goal. A separate worker controls when the work advances. [The results](handoff.json) cover two orderings of older work and an empty-queue control per arm. The compact and Stop events are simulated. The repeated observations are dependent. No agent chooses what to do with the messages.

### Can a clean tree hide unfinished work?

[jobs.py](jobs.py) uses the temporary project helpers from handoff.py. It runs three local child processes that write to the same ignored log. [Reported starts and results](jobs.json) change the run history while preserving the prior verdict, claim, log and commit. The test measures whether reports survive a handoff. The kernel cannot infer a missing report.

### What does the feature map cover?

[graphs.py](graphs.py) enumerates small conflict and data-flow graphs. In [all 1,024 labelled five-job conflict graphs](graphs.json), the selector returned a group to which no further job could be added. A larger group existed in 246 cases. Across 16,384 single-feature edits on four-node directed graphs, the old one-hop rule omitted a reachable feature in 9,216 cases. The current traversal missed none and selected 30% more checks. The old baseline is reconstructed for these literal-edge maps. Four larger probes each change one source in a 250-feature map. Reachability describes a potential effect. The study assigns equal weight to every labelled graph and measures no defects.

### Does a larger first group finish sooner?

[schedules.py](schedules.py) compares ID order with repeatedly picking the job with fewest remaining conflicts. The [alternative](schedules.json) maximised first-round size on all 1,024 five-job graphs. It finished sooner on 30, later on 35 and tied on 959. All jobs start ready, have equal duration and can use unlimited workers.

### What changes under worker limits and dependencies?

[volume.py](volume.py) exercises the selector on [54 combinations](volume.json) of workload, size and worker count. Prioritising the longest remaining dependency path saved rounds in 12 cases, tied in 36 and cost rounds in 6. With 250 jobs and four workers, one workload went from 100 rounds to 70 and another from 70 to 90. The simulator supplies readiness and worker limits. Jobs each take one round, and larger staged workloads repeat the same pattern. These counts give no estimate of elapsed project time.

### Can concurrent sessions both advance one ticket?

[leases.py](leases.py) uses local factory processes in temporary Git repositories. [All 60 races](leases.json) had one winner who advanced. The kernel rejected 220 writes from losing sessions and 30 from former owners after expiry. This study requires Git and POSIX pipes. It fixes the clock and leaves crashes, expiry during a write, network filesystems and fairness untested.

### Does the retry budget force a stop?

[temporal.py](temporal.py) explores [78 finite graphs](temporal.json) from build to the first parked or done state. With only a failure budget, repeated flaky verdicts or returns from integration can each sustain an infinite loop. In all 24 cases with a hypothetical shared cap on these returns, the longest path took exactly `3B + 6K + 4` transitions for failure budget `B` and return allowance `K`. The model assumes gates permit each step and excludes waiting and resumption. Parking counts as a stop.

```sh
for study in composition graphs schedules volume leases handoff jobs reach ship
do
  python3 -B "docs/paper/research/$study.py" | diff -u "docs/paper/research/$study.json" -
done
python3 -B docs/paper/research/temporal.py
python3 -B docs/paper/research/delivery/deadlines.py | cmp - docs/paper/research/delivery/deadlines.json
```
