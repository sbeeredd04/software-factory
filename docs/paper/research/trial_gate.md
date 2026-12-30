# Can a faster workflow hide a lost outcome?

Suppose a proposed workflow saves one developer second on a new task and one on a handoff. It meets a two-second target. But if the handoff now leaves an outcome unfinished, the proposal should fail. If the savings come entirely from the handoff, the reviewer still lacks evidence that the change helps on a new task. This study checks how the [paired trial evaluator](../../../plugins/factory/factory_cli/improvement_trial.py) handles these boundaries.

## Design

Every input describes a synthetic baseline and proposal on a fresh case and a handoff case. Each case starts with one of three outcomes complete. A neutral control case is either present or absent. One or two distinct source IDs identify the tickets that motivated the proposal. The source IDs differ from the case IDs.

We vary the fresh and handoff gains independently over −1, 0, 1 and 2. Each comparison uses one metric and a fixed minimum total gain of two units.

- For completed outcomes, the proposed count is one plus the gain.
- For developer seconds, elapsed milliseconds, tokens and evidence bytes, the baseline cost is two and the proposed cost is two minus the gain. Independently, the handoff either keeps its completed outcome or loses it.

The baseline and proposed protection checks on the fresh case each take one of three values, pass, fail or unknown. All other protection checks pass. Each case ID appears only once in a trial.

## Prediction and count

A negative gain in either case, any lost completion or a failed proposed protection check vetoes the change. A veto takes precedence over missing evidence. Otherwise, the proposal reaches review exactly when both protection checks pass, both sources and the control are present, the fresh gain is positive and the total gain reaches two. All remaining proposals wait for evidence.

The completed-outcome grid has $4^2 \times 3^2 \times 2 \times 2 = 576$ points. The independent handoff loss doubles each cost grid to 1,152. In every grid, avoiding a veto leaves three nonnegative choices per gain, three baseline protection states, two proposed protection states, two source counts and two control states. Thus $3^2 \times 3 \times 2^3 = 216$ points survive. For costs, these all retain the handoff outcome.

Among those 216 points, a review fixes the protection states, source count and control. The only qualifying (fresh, handoff) pairs are (1, 1), (1, 2), (2, 0), (2, 1) and (2, 2). That leaves 211 holds per metric. For example, (0, 2) meets the aggregate target but has no fresh gain. A proposal with (1, 1) and an unknown protection result also waits.

## Observations

The [driver](trial_gate.py) compared every decision and both reported gains with predictions derived from the input coordinates. It also checked the read-only and authorization flags. The [recorded results](trial_gate.json) matched every prediction, with zero authorizations.

| Metric | Trials | Reject | Hold | Review |
| --- | ---: | ---: | ---: | ---: |
| Completed outcomes | 576 | 360 | 211 | 5 |
| Developer seconds | 1,152 | 936 | 211 | 5 |
| Elapsed milliseconds | 1,152 | 936 | 211 | 5 |
| Tokens | 1,152 | 936 | 211 | 5 |
| Evidence bytes | 1,152 | 936 | 211 | 5 |
| **Total** | **5,184** | **4,104** | **1,055** | **25** |

The chosen inputs determine these counts. They do not estimate how often useful proposals arise. A review leaves adoption to the owner. The evaluator relies on the submitted measurements and cannot establish source independence, authentic held-out cases or correct protection coverage. Demonstrating useful self-improvement still requires repeated workflow changes tested on new work, with actual costs and retained behavior measured after each change.

## Replay

Run from the repository root. The driver imports the evaluator directly. The [tests](../../../tests/test_trial_gate_study.py) check the totals and individual reasons at the boundaries, including a lost outcome despite aggregate savings and a missing control.

```sh
python3 -B docs/paper/research/trial_gate.py | diff -u docs/paper/research/trial_gate.json -
python3 -m pytest -q tests/test_trial_gate_study.py
```
