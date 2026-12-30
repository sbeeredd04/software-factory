# Running a test and exercising a requirement

**Decision. Reject the observer as a gate.** It would have stopped six of eight changes with missing evidence and delayed one of eight valid changes. Two changes dropped the exact input that mattered. Both still looked correct to the observer.

## What was tested

The [previous construction](../failure_identity/visibility.py) produced identical reports for a real repair and a missing subtest. Two independent authors prepared [eight](panel_a.py) and [eight more](panel_b.py) unseen histories. Each ended with a successful project test command. Five suites had failed originally. The archived control was the portable sstack verifier, including a separate service request with a frozen example. That example failed before and passed afterward in all 16 histories. We kept its result even when the observer recommended a hold. No change was merged or deployed.

We fixed [the plan](PLAN.md), [input digests](INPUTS) and [candidate digests](FROZEN) before revealing the fixtures to the implementer. The plan required fewer missed holds, no silent losses, false accusations or new delays, agreement with the ordinary run and a median runtime increase below 250 ms for the two revisions together. This was one complete batch. No example was dropped or used to revise the proposal.

The [observer](observed_requirements.py) recorded method results and string keys on named subtests in a separate child process. Its comparison received a list of required original labels, two event sequences, both test modules and explicit owner decisions. It checked whether each required test method retained the same Python syntax tree, ignoring formatting and line numbers. It carried an existing skip forward as debt. A missing, ambiguous, changed or newly skipped obligation could trigger a hold. Only an explicit unique owner decision could retire a check or authorize its replacement. A required replacement still had to run and pass. A proposal alone granted no authority.

The observer never saw the reference decision or the authors' reasons. The ordinary verifier saw the original project and request. It did not have the structured list of requirements and decisions. This comparison measures the observer and that additional information together. It cannot assign the difference to the runner events alone. Here a hold means that a required check lacks trustworthy evidence. It says nothing about who caused the problem.

## Paired decisions

| Reference | Control advanced | Control held | With observer, would advance | With observer, would hold |
| --- | ---: | ---: | ---: | ---: |
| Advance | 8 | 0 | 7 | 1 |
| Hold | 8 | 0 | 2 | 6 |

Six decisions improved, one became worse and nine stayed the same. All seven proposed holds gave a specific reason. We scored the decision per history. That leaves room for inaccurate details. The studio case flagged a still-valid one-person check alongside the genuinely missing last-seat check. The meter case recorded a new skip but labeled it a changed method. The study did not score blame as a separate outcome. The decision count rose from 8/16 to 13/16. The equal mix of safe changes and missing evidence was constructed. These fractions do not estimate production accuracy. We measured advice. We did not enforce any holds or observe how a developer responded.

| Observation | Cases |
| --- | --- |
| Correctly kept the request moving | Spool count, caption, uppercasing, terrace overflow, paid shift, catalog retirement, picture dimensions |
| Correctly requested a check | Meter rollover, pigment sampling, compass rename, printing price, studio capacity, child admission |
| Missed an input change | Padded heading, padded bin number |
| Unnecessary hold | Reordered mixer limits |

The two hidden changes exercise a related mechanism. One input file lost spaces around a heading. Another changed from `00042` to `42`. In both cases the implementation stopped normalizing the original input. The test method, name and outcome stayed the same. The observer saw no loss. A blanket warning on every changed data file would have flagged the gallery's harmless caption edit even though the dimensions stayed fixed. Conversely, exchanging the order of two mixer limits changed the method syntax tree but preserved both inputs, outputs and case labels. That valid edit would have waited.

This refutes the proposed rule in both directions. Unchanged test code and a passing event need not preserve the input. Changed test code need not change what the check establishes. A later study could ask which inputs were required and observed, while avoiding raw values in real projects. The current design stops here.

## Fidelity and work

[The paired driver](paired.py) used pristine copies of the same synthetic files and alternated order. Across all 32 pairs of ordinary and observed CPython 3.11 executions, exits, normalized stdout and stderr, and resulting file trees matched. The paired runs also returned the same exit as the portable driver's separate truth checks. Only temporary paths and runner duration were normalized in console output. This comparison cannot rule out unobserved side effects or certify arbitrary suites.

The median paired difference for two revisions was +4.334 ms. Running the extra observed copies cost 892.432 ms across 32 launches. The separate 32 fidelity launches cost 822.598 ms. Comparing observations took 3.273 ms in total. The portable driver took 66.366 summed seconds, including 20.859 seconds inside verification. Two histories could run concurrently. These figures sum machine durations. The median difference is not the cost of adding the observer alongside the existing commands. Fixture preparation, event loading and tree comparison fall outside the launch clocks. Developer effort, setup of the requirement list, permission checks outside the fixtures and real review costs remain unknown.

The [scored summary](summary.json), [per-case observations](results.json) and [separate timings](timing.json) preserve the original batch. The [patch](observer.patch) includes two focused tests and the research script from an isolated sstack ticket. Its frozen example failed before implementation and passed afterward. This checks the ticket's example. It does not meet the experiment's acceptance rule. The automatic improvement summary examined one run and returned no recommendations. Independent review of the records checked the counts and identified the distinction between a correct hold and a precise diagnosis. The repository kernel and live installations remain unchanged.

## Reproduction

Use Git, CPython 3.11 and the verified 372-file portable plugin in the local review archive. These commands execute trusted local fixtures in temporary Git projects. Run from the archive root. The saved summary includes the first run's timings. Replays compare decisions and evidence independently of the new clock readings.

```sh
set -eo pipefail
d=docs/paper/research/execution
out=$(mktemp -d)
python3 -B "$d/../expectations/verify_snapshot.py" plugins/factory
python3 -B "$d/score.py" | cmp - "$d/summary.json"
python3 -B "$d/replay.py" plugins/factory --timing "$out/timing.json" | cmp - "$d/results.json"
```

To roll back, discard the disposable checkout and the temporary results. No runtime flag, installation or registry change is required.
