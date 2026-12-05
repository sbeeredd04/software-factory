# Phase 2 design: B4 intent and drift suite

Docs only. This file does not build the suite, does not choose the 24 tasks, and does not
start a run. No model spend.

The post-mortem's primary measure for the factory is intent fidelity and drift across
sessions. SWE-Pro stays a guardrail. HARD-51 did not measure fidelity: one shot, a full
spec, no developer, `FACTORY_UNATTENDED=1`. The positions note already said a benchmark of
that shape could show "no worse at bounded cost". See
[FOUNDATIONS.md](../FOUNDATIONS.md) and [RESULTS.md](../RESULTS.md).

Source of the shape and of the kill criteria:
[the post-mortem](../handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md).

## Suite

- 24 tasks.
- 4 sessions each.
- A scripted simulator holds a hidden spec. During the sessions it injects one requirement
  change and one contradiction of an earlier requirement.
- The simulator owns the held-out examples. The agent that implements the change does not
  write them, and does not see them. That is the difference from HARD-51, where the same
  agent wrote the examples it was graded on.
- Harbor's multi-turn support, as used by EvoCode-Bench (2605.24110), may be a way to run
  the sessions. That paper was read at abstract level only. Whether its harness can host
  this suite is unverified.

The 24 tasks are not chosen in this draft. Choosing them is a step that happens before the
first run, and the list is registered then. Inventing them here would pretend they were
pre-registered.

## Arms

Five arms. The same model in every arm. pstack's own routing sends some work to a
different model and a higher effort. That routing is a different comparison, reported
separately, and it is not one of the five.

| Arm | What it is |
| --- | --- |
| baseline | Claude Code alone. |
| baseline + notes file | Claude Code with one notes file and no factory. This is the arm that asks whether a document is enough. |
| factory | The factory, including whatever Phase 1 has landed. |
| factory-lite | Kernel and hooks, without the prose skills. |
| pstack pinned | pstack with the model pinned to the same model as the other arms. |

The post-mortem's run count is `24 x 3 x 5 = 360` runs, and it says that detects about
15-point effects. This draft does not re-derive the power. Three is the replicate count in
that product. If the replicate count changes, the 360 changes with it, and the sensitivity
claim has to be recomputed before anyone quotes it.

## Metrics

- **Intent fidelity.** The share of the simulator's final acceptance examples the result
  passes. The tracker defines B4 this way.
- **Drift.** Earlier requirements still pass after the injected change and the
  contradiction. A result that satisfies only the latest prompt fails this metric.
- **Cost per accepted change.** Spend divided by changes the simulator accepts. A cheap
  run that the simulator rejects does not get a low cost-per-accept by being dropped.
- **Rework.** Sessions or turns spent after a check failed or the simulator contradicted
  an earlier requirement.
- **Maintainability.** The definition is not in the post-mortem. This draft does not invent
  a formula. Register the definition, with the task list, before the first run. Until
  then the metric is unnamed in the results.

## Kill criteria

Copied verbatim from the post-mortem, so a later edit cannot soften them without a visible
diff against this line:

**Kill criteria (pre-registered; stop if any holds):** fidelity gain under 10 points or its CI includes zero; notes-file baseline matches the factory; factory-lite within 5 points of the factory; pstack beats the factory at equal or lower cost; cost above 2x without a gain of at least 15 points; fixed SWE-Pro guardrail more than 5 points worse or more than 2x cost.

"Stop" means stop building the factory in this shape. The post-mortem's session note says
the fallback is a thin skill pack: intent notes, verify, a reviewer. That fallback is not
itself a registered arm. It is what remains if a criterion holds.

The last criterion is the SWE-Pro guardrail. Phase 1's exit (cost at most 2x baseline, and
zero timeouts, on the 15-task rerun) is the check that sits in front of it. HARD-51's 3.6x
ratio already sits on the wrong side of "more than 2x cost". Phase 1 exists so the
guardrail is measured again on the lean factory, not so the current ratio is ignored.

## What this draft does not do

- It does not run the text-audit ablation. The audit's report is
  [TEXT-AUDIT.md](../factory-v2/TEXT-AUDIT.md). An ablation of those deletions waits until
  B4-style tasks exist, and it needs its own prune rule registered before the first trial.
  That rule is not written here.
- It does not pin a pstack commit. Pinning the commit is part of building the arm.
- It does not claim the 15-point figure is a computed power analysis. It is the
  post-mortem's figure.
