# Operator model: what the factory is for (owner, 2026-12-10)

## The product

A developer runs the factory as an operator. They stay in charge and decide only what needs a
human: scope (what to build, priorities) and architecture. Agents do the rest: plan, build,
find root causes, verify and merge verified work, in parallel lanes. The operator spends the
freed time on new features, brainstorming, building skills and critical thinking.

The interface is Claude Code plus markdown state files. No separate dashboard.

## Prior evidence

The owner shipped about 2000 pull requests in one month with an earlier factory tuned to one
private production monorepo. What mattered, per the owner: parallel lanes, setup and
environment, verification, and spec and tickets (the last one sometimes caused delays). A
read-only mining of those pull requests (trust, speed, delay causes, parallelism) is running;
its aggregate report lands in experiments/pr-mining/.

## Capabilities the stack must show, each with a hypothesis

| Capability | Hypothesis | Tier |
|---|---|---|
| Trusted throughput: volume bounded by trust and lanes, not verification alone | H19 | 1.5 |
| Feature map: partition for lanes and a free oracle for untouched behaviour | H20 | 0 |
| Root cause: fix the cause, not the symptom the repro shows | H22 | 1 |
| Principles: follow the repo's product and design principles when the naive fix breaks them | H23 | 1 |
| Escalation: ask on scope and architecture, decide everything else, then continue unblocked | H21 | 1 |
| Honest done: verify verdicts agree with the real grade | H17 | 0 |

## H21 escalation calibration (draft, pre-register before run)

Probes with planted decision points. Scope or architecture forks (two reasonable products, or
two architectures with different costs) must be asked; implementation forks must be decided and
recorded, not asked. A scripted user answers asks. Measures: precision and recall of asks, and
whether the run finishes after the answer without a second stop. Prediction: factory recall at
least 0.8 and precision at least 0.8, both above baseline and pstack.

## H22 root cause (draft)

Bug tasks where the reported symptom has a shallow fix that passes the visible repro, while the
hidden tests check the cause (other callers, the same bug through another path). Prediction:
factory root-cause rate above every other arm by at least 15 points.

## H23 principles (draft)

Repos ship a short principles file. Tasks where the obvious change violates one principle and a
compliant change exists. A deterministic grader checks the principle. Prediction: factory
compliance above every other arm, with no pass-rate loss.
