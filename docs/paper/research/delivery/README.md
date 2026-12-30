# Delivery at a fixed deadline

The [Folio experiment](folio/README.md) tests a different scheduling instruction on 160 new library operations and a later change. Its [protocol](folio/PROTOCOL.md) and observations are separate from the pilots below. [Atlas](atlas/README.md) tests the same proposal separately under a larger queue.

## Where the next delivery study should start

[First-batch timings](first_batch.json) compare earlier control runs by
exact report identity. Run `python3 -B first_batch.py | cmp - first_batch.json`
here to reproduce the exploratory analysis. In the three projects with
identical first batches, current sstack reached the sample 14.45 to 25.40
seconds later than pinned pstack. This motivates timing the route to
a fixed deliverable on fresh work. The main priority has shifted to the
[four-release study](../horizon/live/PLAN.md).

## Last short comparison

[Stage](stage/README.md) measured what a simulated desk actually received
across three releases. All workflows earned 7/7 on inventories, recorded
effects and the final queue. Current sstack retained 55 reports, the
reconciliation proposal 49 and pinned pstack 69. Retire the paragraph.
The [revision timer](receipt_timer.py) tied verification and sealing to
the final commit in all six sstack sessions. Keep earlier observers for
archived studies.

**Targeted recovery test.** Interrupt after a confirmed action and before its
commit. Vary whether the successor can obtain the authoritative receipt.
Measure duplicate, omitted and unauthorized actions, completion of unrelated
work and recovery after a repeated callback. Freeze a fresh workload and
check available capacity first. Score the current brief independently
of archived briefs and count work by family.

## Earlier permission decision

[Parcel](parcel/README.md) left unfinished work in every workflow. Current
sstack, an added recovery paragraph and pinned pstack retained 144, 139
and 163 reports respectively. They tied on all seven later functions.
One report family explains the entire count difference. Retire the paragraph.
The candidate's first brief described a product four reports behind the
commit that carried it. Its successor recovered the correct code anyway.

## Earlier correction decision

[Bike](bike/README.md) tested a third release after two fresh checkouts. Current sstack, an experimental amendment check and pinned pstack each delivered all three consumers and retained every passing operation. They finished 59, 55 and 60 of 60 operations respectively. Retire the amendment check. The controls already recorded both decisions. The faster control exhausted the work.

## Earlier storage decision

[Press](press/README.md) tested a checked write in the handoff workflow. It preserved the prior file under all six pre-rename failures. All workflows recovered the three functions from both reset points. With 340 retained reports the candidate missed the 342 threshold. Current sstack retained 320 and pinned pstack retained 360. Keep the proposed command out of the default workflow. We separately reproduced a stale export after freezing examples and updated the review sequence.

## Earlier recovery decision

[Gallery](gallery/README.md) tested a reminder to check whether the first useful commit preserved an agreement. Retire the reminder. All three early replacements recovered zero of three functions. The later replacement on the experimental workflow delivered all three, while the two controls still lacked the agreement. All three retained the same 207 of 208 reports. The initial candidate file contained an error that the kernel advertised as a handoff. We fixed discovery separately and checked the recorded files.

## Earlier export decision

[Orchard](orchard/README.md) tested a combined command for saving a brief and preparing a portable copy. Retire the patch. It retained 139 reports. Current sstack retained 152 and pinned pstack 158. All three replacements delivered the correction and preserved their earlier results. Each sstack worker spent under 0.4 seconds in first-release handoff commands. One used Markdown after two failed exports. A comparison of two successful command paths remains unavailable.

## Earlier handoff decision

[Marina](marina/README.md) tested the highest-priority handoff requirement in the [PRD](../../../PRD.md). Retire the extra reminder. All three workflows recovered the agreement and applied the correction. Pstack retained 163 reports, the current sstack release candidate and the proposal each retained 144. None reached the 204-report ceiling.

Marina left the cost of recording the contract unresolved. Orchard measured the command intervals separately. Whether a handoff prepared early can remain usable through an unrelated product edit without allowing stale facts to be exported remains open.

## Earlier scheduling decision

Keep the cost-ordering instruction out of the default skill. All three entries passed 160 of 160 in Folio. Atlas reached 250 for pinned pstack, 249 for prior sstack and 245 for the proposal. All three retained their earlier results through the release change. The [unittest loader repair](folio/README.md#when-a-failure-does-not-exercise-the-product) followed the comparison. Use the repaired kernel in both sstack copies for the next experiment.

For a new cycle, calibrate on separate disposable work before freezing the evaluation project. A comparison requiring a five per cent lead needs at least that much uncompleted work in both controls. Aim for enough work that even the fastest calibration entry completes at most two thirds in four minutes. Keep the calibration observations out of the comparison. Freeze a fresh workload, decision rule and late change before assigning new workers. If the measured workload still saturates, report the ceiling and keep the prespecified deadline.

One useful next question is whether checking the actual answer at a downstream consumer catches a contradictory filter like the missed [detour](atlas/README.md) at an acceptable cost in delivered work. A call that returns without an exception was insufficient in that case. Use different domains and independent checks to test whether this generalizes.

## Original pilot

[Design and decision rule](PROTOCOL.md) · [Candidate change](candidate.patch) · [Requests and independent checks](fixtures/) · [Observations](records/)

One worker per workflow received one release request for each small, existing Python application. The clock covered skill reading, implementation, testing and commits. The primary outcome was the number of complete features on the last observed commit at four minutes. The worker could finish early. No credit for extra commits or tests. Read the [paper](../../README.md) for findings and limits.

## A fresh two-release test

The [Quay study](quay/README.md) gives the workers a larger set of reports and a follow-up requiring existing behavior to survive. It uses a separate clock, clean projects and a new set of scoring checks. Its inputs and observations are independent of the trials below.

## Replay the scores

Run from this directory with Python 3.11 or later. Review sources before execution. The scripts execute the bundled Python applications and tests in temporary folders on the local host. No API key, network, model call or Git checkout of another workflow is required for scoring. Never use the runner as a sandbox for untrusted code.

```sh
set -eo pipefail
python3 -B study.py | cmp - results.json
python3 -B preservation.py | cmp - preservation.json
```

The first command reruns the submitted suite, original smoke tests and each private-at-run-time test class on the stored Python files. A missing commit earns zero. A broken submitted suite or either failed preservation suite removes credit for the snapshot. Each outcome is one independent class, with a five-second process timeout. The second command compares the previous API against the original product on reproducible sequences, separate from the deadline score. Neither command estimates a new worker's speed.

Each input in `records/` holds observed elapsed nanoseconds and a SHA-256 identifier of the committed Python files, including submitted tests. Files in `records/sources/` contain those snapshots. Two commits differing only in documentation share an identifier. The references omit private Git author and filesystem metadata. All observed submissions used top-level Python files. Setup, branch names, documentation, generated state and uncommitted files have no effect on the replay. The stopwatch observations are measurements, not reproducible constants. Check the largest observation gap before interpreting a near-deadline difference.

A separate [sensitivity study](deadlines.md) integrates these traces over all possible deadlines. Run `python3 -B deadlines.py | cmp - deadlines.json` after replaying both workloads.

## Run a fresh comparison

Use a new product, new worker sessions and temporary directories outside the project. Keep the tests away from each worker. Prepare the same Python and Git environment without remote credentials or hooks. Run [capture.py](capture.py) once per worker from the study directory. Each process prepares its repo and waits for the worker to start its clock. A worker may start when the recorder prints the base revision.

```sh
python3 -B capture.py "$TRIAL/one" dispatch --factory "$CORE"
python3 -B capture.py "$TRIAL/two" dispatch
```

Run the commands concurrently in separate terminals. CORE is a copy of the core plugin. For the second worker use the [pstack Claude Code tree](https://github.com/cursor/plugins/tree/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code) at the pinned revision. For an ablation use a third copy, changing only the [start skill](candidate.patch). The sstack copies in this experiment were made from the working tree based on 3daaa4ca before the later independent-review wording change. See [version identifiers](versions.json). Other revisions are new experiments.

Use a fresh Codex worker with no conversation history for each trial. The original worker messages followed the template below with paths substituted. The rental workers received the Python path and clock correction during the run. Other workers received the Python path at launch. Setup of the sstack CLI and the pstack source checkout occurred before timing.

> First run `cd WORK/repo && python3 ../clock.py`. Work in that checkout only. Read and follow ENTRY and linked workflow materials. Implement `../request.md` as a single release. Where present, the factory executable is in CORE/bin and setup is done. Use the supplied Python 3.11+ interpreter if necessary. Work independently with one worker, no nested agents, integrations, network, host CLIs or automatic hooks. Self-review when a helper is unavailable and report omissions. Read only the checkout, workflow files and the supplied request and timer. No pushing. Use judgement and ask no questions. You have 240 seconds including reading, planning, edits, tests and commits. Recheck the timer for time left. Deliver as many complete requested outcomes as possible, preserving all existing behavior. Scoring uses committed HEAD at 240 seconds. Commit as you go and include tests. Finish early if ready. Keep original tests unchanged. Stop at the deadline. Report tests, commit, workflow and limitations.

ENTRY was `skills/start/SKILL.md` in each sstack copy and `skills/poteto-mode/SKILL.md` in the pstack tree. Each worker could follow the indicated workflow and call local Git and test tools. Automatic hooks, nested review, model routing, external tools and publication were outside the comparison. A tool or skill that depends on those facilities may perform differently on its native host. Workers overlapped on one machine and had independent clocks. Agent inference latency, concurrent jobs and scheduling varied. We did not measure per-worker tokens, developer effort or deployment. The worker followed an instruction boundary, without enforced filesystem isolation.

After a recorder finishes, inspect every observed revision before executing it. For these one-module products capture a new record and score it with e.g. `python3 -B score.py dispatch "$NEW/dispatch-one.json" --capture "$TRIAL/one"`. Captures use new filenames. Keep new observations separate from this dataset. The base and submitted Python suites use standard-library unittest.

## Timing and workflow deviations

- Rental was the exploratory pair. The system interpreter's monotonic clock used a different origin across processes. Both recorders stopped before a product commit. We checked both HEADs against their starting revisions and the Git reflogs, anchored each clock to its original launch marker's file timestamp, and restarted observation without resetting the budget. This left initial gaps of 15.2 and 24.0 seconds. The first product commit came after 62 seconds. Only the next two products enter the comparison of all three workflows.
- Later clocks record the same epoch time across interpreters. The external recorder converts it to its own monotonic clock and polls Git about five times per second. It uses observation time rather than the commit's author date. The deadline includes both the time to produce code and time to make the commit observable. A transient revision between samples could escape observation.
- Independent review was unavailable to both workflows. A self-check cannot establish a fresh review. An advisory review request on a single-worker host caused rejected commands. We kept those costs in the trial and revised the local guidance after freezing both copies. The timing results cannot establish the effect of that later change.

## One deadline for all three products

The separately timed trials exhausted the request lists. We then reused the three products together under one clock. The [bundle generator](bundle.py) renames each application module for coexistence and concatenates the original requests. The [follow-up scorer](overload.py) changes only the import in each hidden suite. Every revision faces all six original tests and nine hidden preservation tests. The single run carries the same 240-second budget for all 26 outcomes.

Generate the workload in a fresh location with `python3 -B bundle.py "$TRIAL/bundle"`. Pass the absolute path of that folder as the product argument to the recorder. Prepare three workers as above, replacing the proposed smaller-commit rule with [one working group per independent module](modules.patch). Supply the same task and clock prompt. To score new runs use `python3 -B overload.py --records "$NEW" --capture "$ORIGINAL" "$PSTACK" "$MODULES"`. For the saved scores use `python3 -B overload.py | cmp - overload.json`. Keep pipefail enabled. The records and Python submissions are under `records/overload/`.

The bundle used the same products that informed the proposals. We report it as a follow-up on deadline pressure. These workloads have no external dependencies, slow CI, migrations, rollout or mandatory human sign-off. The three modules can ship independently. Further work should test new products with shared state and genuine release dependencies.

## Auditing preservation and test coverage

The [differential audit](preservation.py) uses the same deterministic sequences in each arm. Across eight separate-product submissions, 17,666 steps call a product method and 2,334 steps update a price directly. Each of the 20,000 steps ends with a check of the monetary total. It covers the original APIs only. The [return-value experiment](faults.py) asks a different question. It keeps the body and errors of one method intact and replaces a successful return with Python's `None`. A mutation counts only when independent or original checks distinguish it. We run the inherited tests, the worker's new test files alone and the whole submitted suite separately. Discovery does not include the hidden oracle. Run `python3 -B faults.py | cmp - faults.json` with pipefail enabled. Detecting an obviously wrong return says little about errors that return valid-looking numbers.

## Reconstructing the timed workflows

The model inherited the parent Codex session's model and effort settings in every fresh worker. The trial log lacks a separate serving revision, effective reasoning budget and per-worker usage record. The label names a skill workflow on the same host. The comparison does not cover native multi-model teams.

The former one-change [patch](timed-core.patch) depended on a moving worktree. Applying it to the current tree fails. Use the [recovery script](restore.py) from this directory with a new destination. It reads commit `3daaa4ca46cb7cf756c86118224fc3fc4512b5a4` from the local sstack Git repository, applies the [pilot delta](from-base.patch), reconstructs both pilot variants and then applies the [Quay delta](quay/from-pilot.patch). It uses a temporary Git index and scratch files. It refuses to reuse an existing destination or accept mismatched digests.

The kit can replay observations offline without Git history. To recover timed plugin trees from the kit, also supply `--source` with the path to a local sstack checkout containing that commit. For a fresh timing experiment, supply the pinned pstack adapter separately as PSTACK_PLUGIN. Original experiments used individual copies, without sharing state.

```sh
set -eo pipefail
out=$(mktemp -d)
python3 -B restore.py "$out/workflows"
python3 -B versions.py "$out/workflows/original" "$out/workflows/candidate" "$out/workflows/modules" "$PSTACK_PLUGIN" | cmp - versions.json
mkdir "$out/fresh"
python3 -B quay/prepare.py "$out/fresh" "$out/workflows/quay-prior" "$PSTACK_PLUGIN"
cmp "$out/fresh/versions.json" quay/versions.json
```

The digests cover file inventory and bytes, excluding Git metadata and Python caches. They do not identify the model serving revision, inference conditions or host.
