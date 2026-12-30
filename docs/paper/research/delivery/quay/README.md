# Quay, delivery with a later correction

**Retire the grouping proposal.** All three workflows reached 56 of 56 by four minutes. The frozen criterion required the candidate to finish at least three reports ahead of both alternatives. Earlier availability cannot turn this tie into an adoption result.

| Workflow | 60 s | 120 s | 180 s | 240 s | First full commit | Retained | Correction APIs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior sstack | 0 | 0 | 56 | 56 | 147.75 s | 56/56 | 3/3 |
| Candidate | 0 | 42 | 56 | 56 | 132.41 s | 56/56 | 3/3 |
| Pinned pstack | 14 | 42 | 56 | 56 | 150.63 s | 56/56 | 3/3 |

[Recorded scores](results.json) and [commit timing](timing.json) separate the primary deadline from the descriptive earlier checkpoints. The first full commit is the earliest sampled revision passing all report checks. It predates some testing and review. Across hypothetical uniformly distributed interruptions, the mean number of available reports was 21.53 for prior sstack, 33.53 for the candidate and 32.96 for pstack. These are secondary measures computed after launch.

The 56-report workload proved too small to measure a throughput advantage at the chosen deadline. The reports share a data model, and the request already arranged them by category. Both the candidate and pstack delivered groups of fourteen. This is weak evidence about a workflow's ability to discover useful boundaries unaided. Only one session per condition was observed. Treat this as a ceiling finding. A fresh workload should vary the data structures and include multiple independently maintained components. Keep the deadline fixed and use a disjoint calibration set to decide how many changes will leave unfinished work before starting another comparison.

### How the finish line changes the result

For the first release the candidate reached a fully credited commit about 15 seconds earlier than prior sstack. [Local event times](receipts.json) put its kernel pass at about 157 seconds versus 149 for prior sstack. Its report came at about 163 versus 153. The lead reversed when verification or reporting defined completion. The event stamps have one-second precision, with a different clock from the independent recorder. Neither comparison covers an actual deployment. pstack did not emit these kernel events.

A [post hoc coverage test](stress.md) also found that the official scorer missed a deliberately introduced defect on every submission. The unmodified programs passed the extra case. We retained the frozen scores.

## Following the change through verification

When a correction arrives for a dock, carrier and day, only the most recent remaining matching visit should disappear. The ordinary list could still look right after a faulty implementation that cancels every match. Nine additional input lists test the three revised functions, including zero-unit visits, repeated matches and unmatched cancellations. Each workflow preserved every report on the original inputs, kept both original APIs passing and passed the three correction requirements. This test cannot exclude interactions outside those inputs.

Both sstack workflows also issued an early baseline record in each release. The candidate withdrew one draft in its first release before recording its replacement. Both sessions finished both local verification runs with a passing verdict. Lint was unconfigured. The [workflow evidence](receipts.json) comes from a reduced [event export](receipts.py) of the temporary project state. The times there use whole-second workflow stamps and are approximate. Use the independent recorder for deadlines. No equivalent sstack receipt is expected from pstack. This contrast with the [earlier file-only exercise](../../design_flow/workers/README.md) cannot isolate a causal effect of adding a new command.

## What we changed

The hypothesis was that finishing groups built on the same operation would put more correct outcomes in a developer's hands by four minutes. For example, dock totals and peaks can use the same grouping of visits. We inserted [four lines](candidate.txt) and a blank line before step one of the current start skill. The candidate stayed in its disposable copy. Its 124-line entry exceeds the 120-line release budget, another reason it cannot ship as written. The unchanged entry had 119 lines. [Version digests](versions.json) cover the complete workflow copies. pstack used the [Poteto Mode adapter](https://github.com/cursor/plugins/tree/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code) at the same verified upstream revision as the other comparisons.

The [first task](request.md) asked for 56 independent reports over a shared stream of freight visits. A zero-unit visit still counts as a visit. The [second request](later.md) introduced cancellation of one earlier visit while preserving normal behavior. It remained outside the worker directories until the first deadline. All workers got a new 120-second window in the same session and kept their own earlier files. The starting [application](repo/quay.py), [original tests](repo/test_original.py), [independent calculations](oracle.py), [probe](grade.py), timers, candidate and [decision rule](PROTOCOL.md) were hashed before starting a worker. The manifest is local evidence of content, without independent timestamping.

One fresh Codex worker ran per arm. They inherited the same model and effort setting. Startup was staggered, with separate clocks on the same host. Each saw only one workflow and one project by instruction. The workflow was bundled into the worker prompt by path. Each worker acted alone. No worker invoked a host CLI, bought API calls or used an external integration. We did not measure backend variability, usage or subsequent human review. The largest observation gap was under 215 milliseconds and the latest follow-up release was less than 166 milliseconds late. Both met the two-second limit. The local project is disposable and the tests exercise Python behavior, not actual deployment.

Each worker signalled readiness. A separate observer used its own monotonic clock to poll the Git revision. The worker's clock displayed time relative to a wall-clock epoch. Only observation times enter scoring. Distinct commits with identical top-level Python files share a digest. No raw user paths, private Git metadata, model reasoning or factory state are required for replay. A revision appearing and disappearing between polls can be missed. We kept every sampled revision, scored the latest one at each cutoff and compared sets of credited reports to detect regressions hidden by a constant total.

## Reproduce locally

Read the [frozen inputs](frozen.sha256) and review [recorded sources](records/sources/) before running the scripts. Replay executes the saved Python and tests in temporary directories on the local machine. It is not a sandbox. The scoring script checks the manifest again, runs the submitted suite and requires the original test file byte for byte. It invokes the independent probe in a separate process. The original two APIs must pass on the ordinary lists as well. A mismatch disqualifies that snapshot. Only the three explicitly updated APIs owe the correction semantics. The stored archive omits workflow setup and non-Python files.

From this directory, use Python 3.11 or newer.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
python3 -B timing.py | cmp - timing.json
```

To recreate the setup separately, choose an empty temporary directory for TRIAL, the [recovered](../README.md#reconstructing-the-timed-workflows) `quay-prior` folder for CORE and the matching adapter for PIN. Keep the original observations intact.

```sh
python3 -B prepare.py "$TRIAL" "$CORE" "$PIN"
cmp versions.json "$TRIAL/versions.json"
python3 -Bu observe.py "$TRIAL/A" &
python3 -Bu observe.py "$TRIAL/B" "$TRIAL/candidate" &
python3 -Bu observe.py "$TRIAL/C" "$TRIAL/prior" &
```

Once each observer prints Ready, start a separate worker with [the frozen instructions](PROTOCOL.md). Use its own project root and workflow directory. The recorder waits up to 900 seconds for the initial signal. After all observation periods end, capture to a fresh location with `python3 -B replay.py --capture "$TRIAL" --records "$TRIAL/new-records"`. Inspect the new files and score with `python3 -B replay.py --records "$TRIAL/new-records"`. A later experiment produces new times. Replaying the archived submissions only reproduces the scoring.
