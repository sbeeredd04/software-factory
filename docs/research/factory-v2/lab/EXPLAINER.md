# What we are building, how the research works, and where it goes

Date 2026-12-13. A plain explanation of the project. Detail lives in the linked files; numbers come
from committed results only.

- Working paper: [../paper/README.md](../paper/README.md) (chapters 01 to 07)
- Lab notebook: [NOTEBOOK.md](NOTEBOOK.md)
- Audit of every factory step: [audit/FACTORY-AUDIT.md](audit/FACTORY-AUDIT.md)
- pstack study: [research/pstack-deep-2026-12.md](research/pstack-deep-2026-12.md)
- v3 plan: [PLAN-V3.md](PLAN-V3.md)

## 1. The goal in one line

A developer states what they want; agents build it, prove it works, keep everything else working,
and ship it, asking the developer only for decisions that are truly theirs. Judged on correctness
and on how well it runs alone. Cost is a limit, not the goal.

## 2. How the research works

Every claim goes through the same loop. Nothing counts until a run that could have proven it
wrong did not.

```mermaid
flowchart LR
  A["Theory: why would this help?"] --> B["Pre-register: prediction and the result that would falsify it, committed before the run"]
  B --> C["Run in Docker containers: baseline, factory, pstack, Pocock; same tasks, same model, pinned Claude Code"]
  C --> D["Score with a fixed script against hidden tests"]
  D --> E{"Prediction held?"}
  E -- yes --> F["Adopt, record evidence"]
  E -- no --> G["Record the falsification; 3 nulls on one lever means escalate to the director"]
  F --> A
  G --> A
```

The four arms ("setups"):

| Arm | What it is |
|---|---|
| Baseline | Plain Claude Code, no plugins |
| Factory | Our plugin: skills, a kernel CLI, guards and verify |
| pstack | pstack installed as its author documents |
| Pocock | Matt Pocock's skills installed as documented |

## 3. What we have learned so far

| Finding | Evidence |
|---|---|
| On single, clear tickets plain Claude Code is already at the ceiling | 100% fully specified; 1,305 of 1,305 hidden tests over 5-session builds (H19b) |
| On vague asks all four setups tie | H39 and H40, every task-level cell identical in H40 |
| The factory's own process caused most of its losses | asking rounds spent on process, frozen wrong examples, API drift (why-fails analysis) |
| Two factory changes measurably fixed real misses | ask-first (H37/H39); side-effect search before coding (H38: 54% to 11/11) |
| Verify's "old code" copy was wrong, so its verdicts could be wrong | 42 of 116 verdicts moved toward the truth with a per-test fair base |
| Feature-map checks catch damage to features nobody touched | 54/54 planted bugs vs 2/54 for change-only tests (H20; margin partly by design) |
| pstack is trusted because of four verification rules, but none is enforced | pstack study; one pstack run claimed done without running tests |
| No current factory step beats baseline at a significant level | audit |

The conclusion: the benches we had measure work where there is no room to win. The factory must be
measured where an orchestrator should matter: many tickets, no human, interacting features, regressions.

## 4. Does orchestration limit capable agents?

The question: if agents can plan, parallelise and check themselves, does a pipeline on top hold
them back? The data says yes, in a specific way, and a simple formal argument shows why.

**Formal argument.** Let the agent choose actions from a space S. An orchestration layer does three
things: it restricts the space to a subset R of S (rails), it adds information I the agent would
not otherwise have (resources), and it adds checks V that catch errors the agent misses. If the
agent's best plan lies inside R, rails cost nothing; if it lies outside R, rails can only lower the
result. Information and checks are the only parts that can raise it. So:

    value of a harness = gain from information + gain from checks - loss from rails

This is not a proof about LLMs in general. It is an accounting identity that turns the question
into three measurable quantities, which is what an experiment can do.

**What our data already shows.** The losses we traced were rail losses: the fixed order of steps
spent the agent's question rounds, unattended runs were forced to park instead of ask (12/36
against 20/36), and a size rule parked correct work. The wins were information (side-effect search tells the agent which
code reads the changed records) and checks (fair base, feature-map tests).

**The catch.** Two results argue against "resources only". Written advice the agent may skip was
ignored: prose asking for an example first was followed in 0 of 61 runs
([completion-audit/RESULTS.md](experiments/completion-audit/RESULTS.md)). And the side-effect search
won as a mandatory step, not an optional one (H38). So the open question is which few steps must be
enforced, not whether to enforce anything. The published evidence agrees: even the sources against
heavy scaffolding keep hard checks on finished work, and most of their evidence is about cost
rather than correctness ([research/rails-vs-resources.md](research/rails-vs-resources.md)).

**Proposed H42, "resources, not rails".** Same backlog, three factory variants:

| Variant | What the agent gets |
|---|---|
| Rails | today's enforced pipeline |
| Resources | the same skills, feature map, verification recipe and checks, offered as tools it can call when it judges they help; no enforced order |
| Resources plus a few gates | as Resources, but the kernel enforces only the checks pstack shows matter: evidence from a real run, verdict not from the author, check seen to fail, verdict bound to the patch |

Prediction: Resources plus gates beats Rails on tickets shipped correct and regressions, and beats
Resources on false "done" claims. Falsified if Rails is at least as good as either. This needs the
backlog bench ([experiments/backlog-autonomy/HYPOTHESIS.md](experiments/backlog-autonomy/HYPOTHESIS.md)) to have room to win; on single tickets it cannot separate them.

## 5. What the factory will look like (v3)

Rules where evidence says the agent fails on its own; resources everywhere else.

```mermaid
flowchart TB
  U["Developer: an idea or a ticket"] --> S["Start: one batch of questions, only product calls no run can settle; every other choice decided and listed as an assumption"]
  S --> FM[("Feature map: features, status, owner lane, tests, files")]
  FM --> L1["Lane 1: branch and worktree"]
  FM --> L2["Lane 2: branch and worktree"]
  FM --> L3["Lane N"]
  L1 --> B["Agent builds freely; can call: side-effect search, recipe, principles, audits"]
  L2 --> B
  L3 --> B
  B --> V{"Enforced checks: run evidence, fresh verifier, check seen to fail, fair base, feature-map regressions"}
  V -- fail --> B
  V -- pass --> PR["PR, stacked if dependent; verdict bound to the patch"]
  PR --> FM
  PR --> D["Merge and deploy when the director allows; status in the feature map"]
```

## 6. The feature map

The factory does not have one today; the plugin has no feature map file. H20 showed its value as a
check, and the backlog harness already uses one (`features.toml`). In v3 it is the factory's
shared state:

```mermaid
stateDiagram-v2
  [*] --> Pending: asked for
  Pending --> InProgress: a lane takes it
  InProgress --> Verified: enforced checks pass
  InProgress --> Blocked: director decision needed
  Blocked --> InProgress: decided
  Verified --> Shipped: merged or deployed
  Shipped --> Regressed: a later change breaks its tests
  Regressed --> InProgress
```

Each feature records its tests, the files that implement it, which features it reads or writes,
and its status. That gives three things at once: what is pending and delivered (tracking), which
lanes can run in parallel without colliding (features that share no files or data), and which old
tests to run when a change touches shared data (the H20 check).

## 7. Principles and CLAUDE.md

The factory has a principles skill and reference, but no bench has measured it (audit). In v3,
principles are a resource with a lifecycle, not a stop in the pipeline:

```mermaid
flowchart LR
  P1["Draft from the repo, CLAUDE.md and the developer's answers"] --> P2["Each principle gets a check where one is possible: a lint, a test, a grep"]
  P2 --> P3["Agents read them when relevant and cite them in decisions"]
  P3 --> P4["A violation found in review or by a check proposes an update"]
  P4 --> P5["The director approves changes to principles"]
  P5 --> P1
```

The test (H23, drafted): tasks where the obvious change breaks a written principle, scored by a
fixed script. Principles without a check stay advice.

## 8. Adapting to each codebase

Not every repo or harness supports the same things. The factory should discover, not assume:

```mermaid
flowchart TB
  A["Audit (read-only, one-off): test commands, build, runners, permissions, CI, branch rules, what tools this harness has"] --> R["Verification recipe: exact commands, each proven once on the untouched repo"]
  R --> H["Tied to hashes of the files it depends on"]
  H --> C{"Files changed?"}
  C -- no --> U["Reuse"]
  C -- yes --> P["Re-prove by a live run, regenerate if broken"]
  A --> G["Gaps reported, not guessed: e.g. no test runner, CI missing, no permission to run X"]
```

This is pstack's create-verification-skill idea plus our rule that a recipe counts only after it
has run. The planned one-off audits (prompts, harness, setup) become read-only skills that report
and propose; changes go through the normal checks.

## 9. GitHub, branches, stacking, parallel work

Planned, not yet measured: one worktree and branch per lane, PRs stacked when a feature depends on
another, the feature map deciding what may run in parallel. The earlier factory's ~2,000 PRs a month came from
lanes, setup and verification; the backlog bench is built to measure exactly that.

## 10. Roadmap

```mermaid
flowchart LR
  K["1. Kernel: fair base, drop size park and default full suite (running)"] --> H41["2. H41: does a check proven on a planted bug separate right from wrong patches? No model"]
  H41 --> S3["3. v3 start skill, under 60 lines"]
  S3 --> FMB["4. Feature map file and lane rules"]
  FMB --> G["5. Backlog bench: baseline-only room check (B1 being written)"]
  G -- room --> H42["6. H42: rails vs resources vs resources plus gates, and the four arms"]
  G -- no room --> RD["Redesign once, then report"]
  H42 --> SW["7. SWE-bench Pro and an outside bench as the last confirmation"]
  SW --> P["8. Paper: every claim linked to its run"]
```

## 11. What is not known yet

- Whether the factory beats anyone on any task. No result shows it yet.
- Whether a backlog without a human leaves room to win at all (the gate in step 5 decides).
- Whether principles and the feature map change outcomes, rather than only tracking them.
