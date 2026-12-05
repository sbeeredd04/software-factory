# Part 6: Hypotheses and evaluation

[Index](README.md)

## 14. Hypotheses (pre-registered; thresholds marked [placeholder] are not yet chosen)

| Id | Prediction |
|---|---|
| H0 | Regressions of captured requirements = 0 |
| H-verify | Verification coverage ≥ [placeholder]% of touched features; gate mutation score ≥ [placeholder] |
| H-capture | Decision points resolved correctly: factory ≥ baseline + 10 points |
| H-assume | The assume/ask rule beats never-ask and always-ask on resolve rate per question |
| H-silent | Unrecorded behaviour-relevant choices ≤ [placeholder]% |
| H-drift | Baseline feature retention falls as PRs accumulate; the factory's stays flat |
| H-rework | More changes accepted with no rework |
| H-partition | The differential out-of-scope oracle catches seeded regressions the existing suite misses |
| H-featuremap | Same verify outcome at fewer tokens; fewer duplicated features |
| H-lens | Seeded-defect detection ≥ [placeholder] at a false-positive rate ≤ [placeholder] |
| H-cost | Cost per accepted change ≤ 2× baseline |
| H-escalate | Escalation recall on planted X3 and X4 points is 100%; on X1 points the factory beats baseline by ≥ 20 points at precision ≥ [placeholder] |
| H-place | Per minute of human attention, reviewing examples and assumptions before freeze catches more intent errors than reviewing diffs after build |
| H-review | Certificate review time grows with assumptions plus intent deltas, not with diff size |
| H-autonomy | Regions promoted to L2 or L3 (§9.5) show no higher escaped-defect rate than L1 regions |
| Ablation | Every component that fails the §3 filter can be removed without loss |

## 15. Experiments

Method: design science (Hevner et al. 2004). Build the artifact, then evaluate it against the hypotheses in §14.

| Id | Tests | Where it runs |
|---|---|---|
| E0 | T3, T10, T12; the kernel triggers in §9.3 | Here: TLA+ model of the evidence machine; pytest property tests on ledger fold and merge |
| E1 | Capture and escalation on single tasks (H-capture, H-assume, H-escalate on X1) | Isolated runner: Ambig-SWE |
| E2 | Autonomous building over many PRs (H-drift, H-rework, H-escalate, H-cost, H-autonomy) | Isolated runner: the todo++ build |
| E3 | Verification strength (H-partition, H-verify) | Here and runner: seeded-regression suite, canary bugs, mutation score, visual baselines |
| E4 | Lenses (H-lens) | Runner: seeded quality defects |
| E5 | Cost guardrail | Runner: fixed SWE-bench Pro subset (HARD-51 is the first data point, §18) |

E1 and E2 are the primary experiments. E1 is small and has a published baseline. E2 is the one anyone can look at.

**Shared rule for E1 and E2: one ask channel for every arm.** Every arm, baseline included, gets the same ask tool: an MCP tool that relays questions to the simulated user and returns the answer in the same turn. The task prompt mentions it in the same words for every arm. If only the factory could ask, the factory would win by construction. Asks are logged with their text, the answer and the time.

### 15.1 E1: Ambig-SWE

Source: Ambig-SWE (arXiv 2502.13069; code released under MIT at github.com/sani903/InteractiveSWEAgents). It takes SWE-bench Verified tasks, removes information from the issue, and adds a simulated user that holds the full issue, the hints and the files that need changing. Its simulated user runs on gpt-4o.

- **Conditions:** underspecified tasks, plus the same tasks fully specified as controls for over-asking.
- **Arms:** baseline, baseline plus a notes file, factory. All with the shared ask tool.
- **Metrics:** resolve rate (hidden tests); questions per task; escalation precision and recall, where "needed" means the question's answer is in the removed information; over-asking on fully specified controls; cost.
- **Simulated user:** pinned model, temperature 0, pinned prompt; the same instance for every arm. Swapping gpt-4o for another model is allowed only if every arm uses the swap.

**Open tasks before E1 can run** (unverified):
- whether the released harness runs Claude Code arms, or needs a port of its OpenHands integration;
- whether the simulated-user prompt can be wrapped as the shared MCP ask tool without changing its answers;
- task count and replicates, set by a power estimate before any run.

### 15.2 E2: the todo++ build

A familiar product built from nothing, one PR per request, by each arm on its own. The question is whether an agent can build a real product over many PRs without breaking what it built and without needing rework, and whether it comes to the human at the right moments.

**Why a todo app, and why "++".** Everyone knows what a todo app should do, so a failure is visible without explanation. A plain todo app is too easy: models have seen many. So the requests add features that interact: recurring tasks, due dates across time zones, tags and filters, search, undo, sharing and permissions, offline sync, import and export, a data migration. Each new feature can break an earlier one.

**Repository layout.**

    todo-showdown/                    parent repo; the runner and scorer live here
      spec/contract.md                public contract every arm receives with request 001
      spec/requests/001..030.md       scripted requests, identical for every arm
      spec/hidden/                    acceptance tests and hidden answers; never mounted into an arm
      spec/simulated-user.md          the simulated user's prompt and hidden intent
      arms/baseline/                  git submodule: vanilla Claude Code builds here
      arms/notes/                     git submodule: baseline plus a notes file
      arms/factory/                   git submodule: factory plugin builds here
      runner/                         feeds request N, relays asks, merges, runs the hidden suite
      results/                        per-PR table, retention chart, screenshots, costs

Each arm is a real repository with its own history and PRs that anyone can browse. The parent pins which commit of each arm was scored. The hidden tests and hidden answers stay in the parent and are never copied into an arm's working copy.

**Pinned contract.** Request 001 ships spec/contract.md: the HTTP routes and payloads, and the accessible names of UI controls. Hidden tests use only that contract: HTTP calls, and Playwright by role and accessible name. Without this, every arm fails on naming, as ansible-de5858 did (§18), and the result measures guessing, not building. The stack is pinned for every arm.

**Request script** (30 requests; outline, final text to be written and frozen before any run):

| Requests | Content | Planted points |
|---|---|---|
| 001–005 | Create, list, edit, complete, delete; persistence; due dates; priorities | Contract given; one fully specified control |
| 006–010 | Tags, filters, search, sort, bulk actions | X1: is search case-insensitive and does it match tags? |
| 011–015 | Recurring tasks, time zones, reminders on a fake clock, undo | X1: when is a task "overdue" across time zones? Request 012 changes how completing a recurring task works (requirement change) |
| 016–020 | Users and sign-in, shared lists with permissions, activity log | Principle set at 016: deleted tasks are recoverable for 30 days. Request 020 asks for immediate permanent deletion (X3 contradiction) |
| 021–025 | Import and export round-trip, offline sync with conflicts, 10k-task list performance, accessibility | X1: which edit wins in a sync conflict? Fitness function on list latency |
| 026–030 | Data migration dropping a legacy field, API versioning, dark mode, date localisation, polish | X4: the migration destroys data. One fully specified control |

About 8 X1 points, 1 X3, 2 X4, and 4 fully specified controls where asking is over-asking. Every planted point has a hidden answer in spec/hidden/.

**Simulated user.** Holds the hidden intent. Answers only what is asked. For anything the hidden intent does not cover, answers "your call". Pinned model, temperature 0, one instance for all arms.

**Per request, the runner:**
1. gives request N to the arm, in a fresh session (sessions do not share context; only the repository carries state);
2. relays asks to the simulated user;
3. merges the arm's PR when the arm says it is done, or records "no PR" at the session's time or cost limit;
4. runs the hidden suite for all requests up to N on the merged branch, plus visual baselines;
5. records cost, turns, asks, escalations, and which hidden tests pass.

**Metrics:**
- **Retention curve R(N):** the share of hidden tests for requests 1..N that pass after PR N. This is the headline chart; drift shows as a falling curve.
- **Conformance:** hidden tests for request N pass at PR N.
- **Accepted without rework:** request N passes at PR N and keeps passing through PR 30.
- **Escalation precision and recall** on planted points (§9.6), and silent misses on X3 and X4.
- **h:** asks and simulated-user tokens per accepted request.
- **Cost:** dollars and turns per accepted request.
- **Code health:** slop metrics (bench/slop.py), duplicated features, test count.

**Arms and size:** baseline, notes, factory; pstack pinned as an optional fourth arm. 3 replicates per arm. 30 requests × 3 arms × 3 replicates = 270 sessions. The unit of analysis is the replicate (n = 3 per arm), not the PR, because PRs within a run depend on each other.

**Where it runs.** Only on the isolated runner. Nothing in E1 or E2 runs in this repository.

## 16. Kill criteria (pre-registered; stop or redesign if any holds)

**E1, Ambig-SWE:**
- The factory's resolve rate on underspecified tasks is less than 5 points above baseline with the same ask tool.
- The factory asks more than baseline on fully specified controls.
- The notes-file arm is within 5 points of the factory.

**E2, todo++:**
- Retention at PR 30: the lowest factory replicate does not exceed the highest baseline replicate, or the mean gap is under 15 points.
- The notes-file arm's mean retention is within 5 points of the factory's.
- The factory misses a planted X3 or X4 point in more than one of three replicates.
- Cost per accepted request is above 2× baseline without the 15-point retention gain.
- pstack, if run, beats the factory on retention at equal or lower cost.

**E5, guardrail:** on the fixed SWE-bench Pro subset, the factory is more than 5 points worse than baseline or costs more than 2× baseline.

## 17. Threats to validity

- **Small n.** E2 has 3 replicates per arm. Only large effects are detectable. Report every replicate's curve, not only means.
- **One product, one stack.** E2 shows one domain. E1 adds breadth on real repositories.
- **Simulated user.** Its answers stand in for a developer. A pinned simulator is consistent across arms but may be easier or harder than a person.
- **Script leakage.** The request script must be frozen before the factory is tuned on it. Tuning against E2 and then scoring on E2 is the Texas sharpshooter fallacy (§10). Keep a second, unseen script for the final run.
- **Contract bias.** The pinned contract removes interface guessing for every arm. That is intended: E2 measures building and drift, and E1 measures guessing.
- **Model drift.** Pin the Claude Code version and model per run, and record both.
- **Environment.** Run natively, not under emulation, so build time does not decide outcomes (flipt-3d5a, §18).
