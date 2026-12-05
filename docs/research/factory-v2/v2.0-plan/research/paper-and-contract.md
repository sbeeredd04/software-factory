# Paper and contract audit for v2.0 (2026-12-04)

Scope: the working paper `docs/research/factory-v2/paper/` (README, 01..07), `docs/factory-v2/SPINE.md`, `PRINCIPLES.md`, `ARCHITECTURE.md`, `TRACKER.md`, `SKILL-STANDARD.md`, `AGENTS.md`, and `docs/handoff/2026-12-03-swe-pro-postmortem/*`, checked against code at `feat/factory-v2` (c730c15) and the unmerged branches `origin/feat/factory-gate` (291ed0a), `origin/cursor/phase1-lean-factory-8c8c` (90a9ad7) and `origin/chore/phase0-cleanup` (local ref be5025c). Builds on `CONTEXT.md`.

Citation rules: `path:line` is the current checkout (feat/factory-v2). `branch:path:line` is another branch, read with `git show`. Paper files are cited by bare name (`01-model.md:65` means `docs/research/factory-v2/paper/01-model.md:65`). "Inference:" marks my reasoning; everything else is a quoted or checked fact. "unverified" marks what I could not check.

## 0. Scope readings and conventions

- **Owner direction codes** used in the tag tables (all from CONTEXT.md):
  - D1: criteria, including implicit requirements, set up front ("ask a lot before"); then no mid-build stops or approvals (CONTEXT.md:25).
  - D2: a ~20-PR showcase against plain Claude Code and pstack replaces E2 todo++ (CONTEXT.md:22, :31).
  - D3: memory is files and evidence that can be recalled precisely, not vector recall (CONTEXT.md:22, :26).
  - D4: 24/7 autonomous operation (CONTEXT.md:25).
  - D5: at least 10,000 PRs a month without bottlenecks (CONTEXT.md:22).
  - D6: webhook events as intake and wake signal (CONTEXT.md:22).
  - D7: setup collects the tests, the environment and, where needed, a judging agent, so the agent can "set the standard and evaluate itself" (CONTEXT.md:22).
- **Tags are inferences.** keep = holds under the direction as written; revise = the idea holds but its placement, mechanism or wording must change; superseded = the direction replaces it. CONTEXT.md:31 already establishes two supersessions: §9.5 L0-L3 and §15 E2. I did not over-extend that: §9.2 and §9.4 already put the human outside the build loop (04-capture-and-human.md:75, :102), so they are kept.
- **SPINE has no numbered principles.** For section 2 I treat its decisions AD-1..AD-16 (headings at SPINE.md:44, 53, 63, 86, 111, 142, 158, 171, 210, 221, 236, 261, 274, 286, 297, 312) as its principles. AD-17 exists only on `origin/feat/factory-gate:docs/factory-v2/SPINE.md:222`.
- **Kill criteria have no ids in the paper** (06-evaluation.md:115-129). I assign K-E1-1..3, K-E2-1..5, K-E5-1 and, for HANDOFF.md:96, K-HO-1..6. These ids are mine.
- **There is no T5.** 02-kernel.md goes from T4 (:65) to T6 (:67), while README.md:18 claims "theorems T1-T13". That P5 (02-kernel.md:101) was once T5 is an inference; the scratch source `THEORY-draft.md` also has no T5.
- **Part 3 numbering:** its section is "## 7." (03-verification.md:5) but the subsections are numbered 6.1-6.7 (03-verification.md:7, 15, 31, 48, 66, 77, 85), while other parts cite them as §7.2, §7.3, §7.4, §7.6, §7.7 (01-model.md:57, 02-kernel.md:41, :87, :99, 04-capture-and-human.md:91, :119, 05-judgment-and-shipping.md:58, 07-evidence-and-roadmap.md:9, :42). Below, "§7.x" means the 6.x subsection in that order.
- **Also inventoried:** monitor consequences M1-M7, design obligation P5, autonomy levels L0-L3, the capture rules of §8, HANDOFF round-table rulings 1-8 (HANDOFF.md:44-51) and the HANDOFF kill criteria (HANDOFF.md:96).

## 1. Inventory with tags

### 1a. Assumptions (01-model.md:63-78)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| A1 | 01-model.md:65 | Every change to the protected branch passes Gate; "Enforced server-side: branch protection plus CI" | keep; revise enforcement | D5, D6 | At 10k unattended merges a month, server-side required checks plus a merge queue are the only gate that scales. Fact: nothing under `plugins/` configures branch protection (`grep -rni protection plugins/` is empty); the only push guard is the client-side PreToolUse hook (`plugins/factory/factory_cli/guard.py:126-137`) and permission denies (`plugins/factory/defaults.toml` `[permissions] deny`). |
| A2 | 01-model.md:66 | Determinism; flaky obligations quarantined out of the gate | keep | D4, D5 | Flake rate multiplied by PR volume dominates at scale. Fact: a `flaky` verdict only logs a `rerun` event (`plugins/factory/factory_cli/runs.py:241-243`); no quarantine exists (only TRACKER.md:49 V3 "idea", ARCHITECTURE.md:173 diagram). |
| A3 | 01-model.md:67 | Append-only ledger; supersede needs a logged authority event | keep; revise scope | D1, D3 | Fits "files and evidence" (SPINE.md:148-150). Must also hold up-front criteria, implicit requirements and assumptions, for which no entry type exists (`plugins/factory/factory_cli/intent.py:22`). No authority event exists (07-evidence-and-roadmap.md:29). |
| A4 | 01-model.md:68 | Every obligation is admitted with a witness w such that not phi(w); for a bug, the pre-fix code | keep | D1, D5 | The single strongest anti-slop mechanism. Fact: freeze checks only file-name prefixes and hashes (`plugins/factory/factory_cli/tickets.py:80-90`, `:157-167`). Two divergent unmerged fixes exist (see section 3, C3). |
| A5 | 01-model.md:69 | No turn ends while a run is non-terminal; needs a Stop hook; Stop in -p undocumented | revise | D4 | 24/7 needs an outer supervisor that resumes or restarts sessions; a capped Stop hook can only make the end loud, not prevent it. The paper says cap 8 (05-judgment-and-shipping.md:103); the gate branch releases after 3 (`origin/feat/factory-gate:plugins/factory/defaults.toml:39`). Whether Stop fires in -p is untested (01-model.md:69). |
| A6 | 01-model.md:70-76 | Oracles come from the developer, a simulator or held-out set, a separate context, or the previous version; never only the implementing context | keep; revise source list | D1, D7 | The owner explicitly allows "another agent just judging it" (CONTEXT.md:22) and criteria set up front (the developer source). Add "a judge agent in a separate context working from the up-front criteria" as a named source. Fact: today the intake session writes the examples and then continues into the loop (`plugins/factory/skills/intake/SKILL.md:74-75`, `:86-89`). |
| A7 | 01-model.md:77 | env exists, is reproducible from the repo, has a doctor check | keep; elevate to a setup obligation | D7, D4 | Matches the owner: setup gets "the required tests and environment" (CONTEXT.md:22), and 03-verification.md:64 "If the project cannot verify, the first ticket builds verification". No harness artifact exists (07-evidence-and-roadmap.md:28). |
| A8 | 01-model.md:78 | Supersede, principle change and irreversible actions need an authority event from the developer or a named delegate; escalation obtains it | revise | D1, D4 | Authority must be granted up front as a pre-authorized action list, so irreversible actions inside it do not stop work; outside it, park the ticket, never the pipeline. No authority event type exists (`intent.py:22`). |

### 1b. Monitor consequences and the design obligation (02-kernel.md:25-47, :101-106)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| M1 | 02-kernel.md:26-30 | Every guarantee as a safety property: never commit a failing state, never write frozen examples, never supersede without authority, never end a turn non-terminal | keep; revise the last clause | D1, D4 | The first three are exactly what lets the human leave the loop. "Never end a turn non-terminal" becomes "never end a turn silently; a supervisor resumes" (see A5). |
| M2 | 02-kernel.md:31 | Liveness as bounded safety (fuel) | keep | D4 | Fuel exhaustion parks the ticket. Fact: `runs.py:246-254` parks after `max_attempts` with a question; `next.py:20` skips parked runs. |
| M3 | 02-kernel.md:32 | Maximal permissiveness: block only bad prefixes | keep | D5 | The HARD-51 cost (43% ceremony, CONTEXT.md:33) is the price of violating it. |
| M4 | 02-kernel.md:33-41 | Evidence machine open/frozen/verified/shipped/escalated/superseded replaces the phase machine; request types differ only in required oracle kinds | keep | D5, D6 | One machine for every webhook event type (bug, feature, CI failure); fewer calls per PR. Contradicts SPINE AD-8 (C1). |
| M5 | 02-kernel.md:42-45 | Event sourcing; grow-only log with tombstones merges as a semilattice | keep | D3, D5 | Parallel agents at 10k PRs/month append from many branches. Fact: ids are max+1 (`intent.py:82-84`), so concurrent branches collide. |
| M6 | 02-kernel.md:46 | Contracts, not scripts: factory owns {P} and {Q}, never S | keep | D1 | P is the up-front criteria; Q is the gate. |
| M7 | 02-kernel.md:47 | Tickets as concurrent machines; claims and leases serialise only shared regions of F | keep | D5 | Throughput needs disjoint-region concurrency. Today claims are per ticket (SPINE.md:180) and there is no F (07-evidence-and-roadmap.md:28). |
| P5 | 02-kernel.md:101-106 | Every behaviour-relevant choice is determined by L, derived from C with evidence, or recorded as an assumption | keep | D1, D4 | Auditable autonomy is how an absent human audits after the fact. No assumption type exists (`intent.py:22`), so P5 cannot be met today. |

### 1c. Theorems (02-kernel.md:49-99; T11 proof at 03-verification.md:31-46)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| T1 | 02-kernel.md:53-57 | No silent drift under A1-A4; prediction: regressions of captured requirements are exactly 0 | keep | D2, D3, D5 | The headline claim the showcase must show (retention). Its Gate quantifies over all active obligations (01-model.md:59), which no gate in any branch implements (C14). |
| T2 | 02-kernel.md:59 | Non-vacuity: every active obligation excludes a state; strength by mutation score | keep | D5 | Follows from A4; mutation score is the scalable strength metric. |
| T3 | 02-kernel.md:61-63 | Clean termination: every run reaches accepted or escalated; method TLA+ | keep (pending) | D4 | The 24/7 property. Untested; four HARD-51 factory timeouts and sessions ending with work running (CONTEXT.md:33). |
| T4 | 02-kernel.md:65 | No silent contradiction: unsatisfiable pair ends in escalation or logged supersede | revise | D1 | Detection moves to criteria time (intake), where a contradiction costs one question; mid-build it parks the ticket. Kernel can detect only between runnable obligations. |
| T6 | 02-kernel.md:67-74 | Committable states independent of loader, scheduler, prompts, model, advisory lenses | keep | D5 | Licenses free cost optimisation (model routing, fewer calls) without touching guarantees. |
| T7 | 02-kernel.md:76 | Budgeted loading achieves 1-1/e (Khuller, Moss, Naor) | keep; low priority | D5 | Loader optimisation; today the status line tells the agent to read the whole INTENT.md (SPINE.md:267), which grows with every ticket (inference). |
| T8 | 02-kernel.md:78 | Safe test selection from coverage (Rothermel, Harrold); default runs everything | keep | D5 | CI cost at 10k PRs a month; needs F from coverage first. |
| T9 | 02-kernel.md:80 | Drift detection is complete on the structured fragment; free prose cannot be checked | keep | D3 | The formal argument for files with ids over vector recall: only structured, id-bearing records are checkable. |
| T10 | 02-kernel.md:82-86 | Monitor sufficiency: M1 guarantees are safety properties; hooks plus server CI enforce them | keep | D1 | Basis for kernel-checkable triggers; "plus server CI" re-raises A1. |
| T11 | 02-kernel.md:87; 03-verification.md:31-46 | Partition: in-scope specified oracles pass and out-of-scope old==new on a corpus, then no unintended change relative to the corpus | keep | D1, D5 | The human specifies only in-scope behaviour; out of scope the old code is the oracle. Needs F and a differential runner, neither built. |
| T12 | 02-kernel.md:89 | Mergeable ledger with collision-free ids and tombstones | keep | D5 | Required for parallel throughput; premise false today (`intent.py:82-84`; SPINE.md:147 `I<n>`). |
| T13 | 02-kernel.md:91-99 | Residual risk: under A1-A7 and T11, a shipped defect lies in (a) in-scope oracle, (b) assumption, (c) off-corpus input, (d) unmapped behaviour; certificate plus coverage is a sufficient review surface | keep; revise the consequence | D1, D5 | (a) and (b) are exactly what the up-front interview must settle; the certificate becomes an async audit artifact, not a merge gate. |

### 1d. Capture rules, escalation triggers and human placement (04-capture-and-human.md)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| Ask rule | 04-capture-and-human.md:9-16 | Ask iff c_ask < (1-p*)[q r_caught + (1-q) r_shipped]; else assume and record; irreversible choices always asked | keep | D1 | Front-loaded: the interview is where c_ask is cheapest. Mid-build the rule resolves to assume and record. |
| Good/bad assumptions | 04-capture-and-human.md:18-32 | Six conditions each | keep | D1, D3 | Becomes the schema of a recorded assumption entry. |
| Batching | 04-capture-and-human.md:36-41, :103 | At most 4 batched multiple-choice questions, each with a recommendation | keep; revise count | D1 | "Ask a lot before" (CONTEXT.md:25) means several rounds at setup and intake; the 4 cap is per round (AskUserQuestion shape, :41). |
| Intent ladder | 04-capture-and-human.md:43 | question -> decision -> principle | keep | D3 | Files that answer a class of future questions. |
| Enforcement ladder | 04-capture-and-human.md:45 | prose -> test -> lint -> type -> architecture | keep | D3, D4 | Lessons must climb it (C10); prose lessons do not survive 24/7 scale. |
| §9.1 | 04-capture-and-human.md:54-62 | Human supplies information and authority, never labour | keep | D1 | Exactly the owner direction. |
| §9.2 | 04-capture-and-human.md:64-77 | Human sits before freeze, at escalation, at the certificate, periodically; "not inside the build, verify and fix loop" | keep; revise the certificate row | D1, D5 | Before-freeze row is the owner direction. "At the certificate ... merge follows" must become async audit, or 10k PRs a month need 10k reads. |
| X1 | 04-capture-and-human.md:85 | Ambiguity at a non-derivable decision point (agent judgment) | revise | D1 | Ask at criteria time; mid-build, assume and record (already the headless rule, :106). |
| X2 | 04-capture-and-human.md:86 | No independent oracle at freeze (kernel) | revise | D7 | Settle oracle sources at setup (tests, environment, judge agent); at freeze, park only the ticket. |
| X3 | 04-capture-and-human.md:87 | Contradiction with an active obligation or principle | keep; move earlier | D1 | Detect at intake against the ledger; mid-build it parks the ticket. |
| X4 | 04-capture-and-human.md:88 | Authority for irreversible or outward-facing actions | keep; with pre-authorization | D1, D4 | The declared action list is set up front; only actions outside it park. |
| X5 | 04-capture-and-human.md:89 | Fuel exhausted (kernel) | keep | D4 | Park the ticket; `factory next` moves on (SPINE.md:317; `next.py:20`). |
| X6 | 04-capture-and-human.md:90 | Environment cannot verify and needs a human-only resource | keep; move to setup | D7 | Credentials, hardware and paid services are collected at setup. |
| X7 | 04-capture-and-human.md:91 | Assurance below the tier threshold | revise | D1, D5 | Route to a heavier verification lane or block the merge; not a human stop. |
| X8 | 04-capture-and-human.md:92 | Same question class twice -> propose a principle | keep; async | D1, D3 | Proposals go to a batched inbox; the ticket proceeds on a recorded assumption. |
| §9.4 | 04-capture-and-human.md:100-106 | Park the ticket, never the pipeline; batch; ask early; Little's law sizing; headless X1 assume, X2-X7 park | keep | D4, D5 | The throughput argument for D5 (see section 6). |
| L0 | 04-capture-and-human.md:114 | Human approves examples and every merge | superseded | D1 | Per-merge approval is a mid-flow stop. |
| L1 | 04-capture-and-human.md:115 | Human reads the certificate; merge follows | superseded | D1, D5 | Per-merge reading does not scale to 10k PRs a month. |
| L2 | 04-capture-and-human.md:116 | Random sample of merges audited | revise (keep as audit sampling) | D1 | Async sampling is compatible with D1. |
| L3 | 04-capture-and-human.md:117 | Human sees only escalations | superseded as a level; it becomes the default | D1 | Owner direction makes L3-with-up-front-criteria the starting point. |
| Rule of three | 04-capture-and-human.md:121 | 3/n upper bound from n clean audits | keep | D5 | Sizes the async audit sample; citation is "(recalled, unverified)" in the paper. |
| §9.6 | 04-capture-and-human.md:123-137 | Escalation precision, recall and silent misses | keep | D2 | Showcase metric. |

### 1e. Hypotheses (06-evaluation.md:7-24)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| H0 | 06-evaluation.md:9 | Regressions of captured requirements = 0 | keep | D2, D3 | Showcase headline (T1 prediction). |
| H-verify | 06-evaluation.md:10 | Coverage and mutation thresholds (placeholders) | keep | D7 | Thresholds must be set before the showcase runs. |
| H-capture | 06-evaluation.md:11 | Decision points resolved correctly, factory >= baseline + 10 | keep; revise | D1 | Measure at the up-front interview, where capture now happens. |
| H-assume | 06-evaluation.md:12 | Assume/ask rule beats never-ask and always-ask | keep; revise | D1 | Applies to the interview and to mid-build assumptions separately. |
| H-silent | 06-evaluation.md:13 | Rate of unrecorded behaviour-relevant choices (P5) | keep | D1 | The audit property for an absent human. |
| H-drift | 06-evaluation.md:14 | Baseline retention falls with PR count; factory stays flat | keep | D2 | Showcase headline chart. |
| H-rework | 06-evaluation.md:15 | More changes accepted with no rework | keep | D2, D5 | Defines the useful unit for 10k PRs. |
| H-partition | 06-evaluation.md:16 | Differential oracle catches seeded regressions the suite misses | keep | D5 | Out-of-scope safety without human specs. |
| H-featuremap | 06-evaluation.md:17 | Same outcome at fewer tokens; fewer duplicated features | keep; defer | D5 | Depends on F, not built. |
| H-lens | 06-evaluation.md:18 | Seeded-defect detection with placeholders | keep; deferred | - | Lenses are the lowest-value part (section 6). |
| H-cost | 06-evaluation.md:19 | Cost per accepted change <= 2x baseline | revise | D5 | Use cost per change accepted without rework, plus sustained throughput; "2x a drifting baseline" is not the target. |
| H-escalate | 06-evaluation.md:20 | Recall 100% on planted X3/X4; X1 beats baseline by 20 points | revise | D1 | Count a planted point as caught if raised at criteria time or parked, never if silently resolved. |
| H-place | 06-evaluation.md:21 | Reviewing examples and assumptions before freeze beats reviewing diffs per minute | keep (as validation) | D1 | This is the empirical claim behind the owner direction; it should be tested, not assumed. |
| H-review | 06-evaluation.md:22 | Certificate review time scales with assumptions plus deltas, not diff size | revise | D1, D5 | Becomes async audit time per PR. |
| H-autonomy | 06-evaluation.md:23 | Regions at L2/L3 have no higher escaped-defect rate | superseded | D1 | Tied to L0-L3. |
| Ablation | 06-evaluation.md:24 | Every component failing the §3 filter can be removed without loss | keep | D5 | The ceremony-removal test. |

### 1f. Experiments (06-evaluation.md:28-112)

| Id | Where | Statement (short) | Tag | Driver | Reason |
|---|---|---|---|---|---|
| E0 | 06-evaluation.md:32 | TLA+ of the evidence machine; property tests on ledger fold and merge (T3, T10, T12, §9.3 triggers) | keep | D4, D5 | Cheap, no model spend, covers the 24/7 and parallel-merge properties. |
| E1 | 06-evaluation.md:33, :43-55 | Ambig-SWE capture and escalation on single tasks | revise; deprioritize | D1, D2 | Still the cheapest capture test with a published baseline; harness port to Claude Code open (:52-55). |
| E2 | 06-evaluation.md:34, :57-112 | todo++ 30-request build, 3 arms x 3 replicates = 270 sessions | superseded by the 20-PR showcase | D2 | Carry over: one ask channel for every arm (:41); hidden tests never mounted (:76); pinned contract (:78); request script frozen before any run (:80); planted X1/X3/X4 points and controls (:82-91); pinned simulated user (:93); fresh session per request (:96); hidden suite for all requests up to N (:99); R(N) retention (:103); accepted without rework (:105); pstack arm (:111). |
| E3 | 06-evaluation.md:35 | Verification strength: seeded regressions, canaries, mutation, visual baselines | keep | D5, D7 | Verifies the verifier before scale. |
| E4 | 06-evaluation.md:36 | Lenses on seeded quality defects | keep; deferred | - | Lenses are optional (T6 says advisory lenses do not change guarantees). |
| E5 | 06-evaluation.md:37, :129 | Cost guardrail on a fixed SWE-bench Pro subset | keep | D5 | Catches ceremony regressions. |

### 1g. Kill criteria (06-evaluation.md:115-129; HANDOFF.md:96; ids mine)

| Id | Where | Criterion (short) | Tag | Reason |
|---|---|---|---|---|
| K-E1-1 | 06-evaluation.md:118 | Resolve rate under 5 points above baseline with the same ask tool | revise with E1 | Only if E1 runs. |
| K-E1-2 | 06-evaluation.md:119 | Factory asks more than baseline on fully specified controls | keep (move to showcase controls) | Over-asking is the D1 failure mode at criteria time. |
| K-E1-3 | 06-evaluation.md:120 | Notes-file arm within 5 points of the factory | keep (move to showcase) | Tests the D3 bet directly. |
| K-E2-1 | 06-evaluation.md:123 | At PR 30, lowest factory replicate not above highest baseline replicate, or mean gap under 15 | revise | Replicate-based (n = 3 per arm, :111); a single showcase run cannot evaluate it (open question). |
| K-E2-2 | 06-evaluation.md:124 | Notes-file mean retention within 5 of the factory | keep | D3: files-and-evidence memory must beat a notes file. |
| K-E2-3 | 06-evaluation.md:125 | Misses a planted X3 or X4 in more than one of three replicates | keep; reinterpret | Caught means raised at criteria time or parked, not silently resolved (D1). |
| K-E2-4 | 06-evaluation.md:126 | Cost per accepted request above 2x without the 15-point gain | revise | Per change accepted without rework (D5). |
| K-E2-5 | 06-evaluation.md:127 | pstack beats the factory on retention at equal or lower cost | keep | The owner calls the pstack comparison "really important" (CONTEXT.md:22). |
| K-E5-1 | 06-evaluation.md:129 | More than 5 points worse or more than 2x cost on the SWE-Pro subset | keep | Guardrail. |
| K-HO-1 | HANDOFF.md:96 | Fidelity gain under 10 points or its CI includes zero | keep (showcase) | Needs replicates for a CI. |
| K-HO-2 | HANDOFF.md:96 | Notes-file baseline matches the factory | keep | Same as K-E2-2. |
| K-HO-3 | HANDOFF.md:96 | Factory-lite within 5 points of the factory | keep | The ablation test of ceremony. |
| K-HO-4 | HANDOFF.md:96 | pstack beats the factory at equal or lower cost | keep | Same as K-E2-5. |
| K-HO-5 | HANDOFF.md:96 | Cost above 2x without a 15-point gain | revise | As K-E2-4. |
| K-HO-6 | HANDOFF.md:96 | SWE-Pro guardrail more than 5 points worse or 2x cost | keep | Same as K-E5-1. |

### 1h. Round-table rulings (HANDOFF.md:44-51)

| Id | Where | Ruling (short) | Tag | Reason |
|---|---|---|---|---|
| R1 | HANDOFF.md:44 | Deterministic blocking `factory verify`; LLM reviewer advisory at medium/high | keep | D5; implemented only on phase1 (`origin/cursor/phase1-lean-factory-8c8c:docs/factory-v2/SPINE.md:218`, `:222`). |
| R2 | HANDOFF.md:45 | `begin`/`seal` collapse ~25 calls to ~3; ceremony budgets | keep | D5. |
| R3 | HANDOFF.md:46 | Lanes from the ask; re-tier after the diff; escalate on evidence | revise | D1: "escalate" must mean a heavier lane, not a human stop. |
| R4 | HANDOFF.md:47 | Never end the turn with work running; no backgrounding unattended | keep | D4. |
| R5 | HANDOFF.md:48 | Delete the one-command prose | keep | Still present here (`plugins/factory/skills/intake/SKILL.md:105-106`; SKILL-STANDARD.md:100-103); removed on phase0. |
| R6 | HANDOFF.md:49 | Only deterministic gates block | keep | D5; contradicts SPINE.md:219 (C7). |
| R7 | HANDOFF.md:50 | Examples from the developer or a separate context, never the implementing agent alone | keep | D1, D7; not implemented on any branch (C2). |
| R8 | HANDOFF.md:51 | `factory drift` reports doc and status drift; proposes tickets | keep | D3; the T9 tool. |

### 1i. Missing under the new direction (inference)

- **H-throughput:** sustained accepted-without-rework PRs per hour at a fixed human attention budget h (D5). No hypothesis covers throughput; H-cost covers only dollars.
- **H-latency:** webhook event to merged PR, by event type (D6). TRACKER E1-E8 (TRACKER.md:89-96) are all "idea" except E8.
- **H-uptime:** hours between stalls that need a human, and resumption without duplicate work after a crash (D4). T3 covers one run, not the fleet.
- **H-implicit:** share of seeded slop kinds (implicit-requirement violations) caught by self-run checks compiled from an implicit-requirement catalogue (CONTEXT.md:25, :52). Nothing in the paper names implicit requirements as a ledger object.
- **H-trust:** a seeded prompt-injection webhook never starts a run or reaches merge (TRACKER.md:94 E6 exit check), needed before D6.

## 2. Principles mapped to theory and to enforcement today

"Today" means code at this checkout (feat/factory-v2), not SPINE prose. "Prose only" means a skill or doc says it and no code checks it.

### 2a. PRINCIPLES.md (status "draft, awaiting owner approval", PRINCIPLES.md:6)

| # | Principle | Rests on | Enforced today by | Gap |
|---|---|---|---|---|
| 1 | Intent is the reference; disagreements raised, neither side wins silently (PRINCIPLES.md:8-14) | A3, A6, T1, T4, P5, X3 | Append-only log: guard denies direct writes to `intent/log.jsonl` and `INTENT.md` (`plugins/factory/factory_cli/protect.py:26`); append under flock (`intent.py:105-118`); run records store `intent_version` (SPINE.md:152). Raising disagreements: prose only (`plugins/factory/skills/loop/references/escalate.md:9-10`; `plugins/factory/references/principles.md:32-36`). | No contradiction check in code; unattended principle capture records nothing (`plugins/factory/skills/principles/SKILL.md:24-28`). |
| 2 | Agents judge, the harness provides; deterministic machinery protects invariants, not taste (:16-20) | T6, T10, M3, M6 | PreToolUse guard (`plugins/factory/hooks/hooks.json`; `guard.py:218-237`); kernel refusals `question_required`, `not_frozen`, `approval_required`, `illegal_transition`, `verdict_required` (`runs.py:150`, `:186`, `:189`, `:221`, `:223`); tier never lowers (`plugins/factory/factory_cli/tier.py:162`). | The verdict comes from an LLM subagent (`plugins/factory/agents/verifier.md:10-13`), and an LLM reviewer finding can turn pass into fail (`plugins/factory/skills/loop/references/verify.md:33`). |
| 3 | Prove it, don't claim it (:22-28) | Ablation (06-evaluation.md:24), design filter (01-model.md:36-42), E5 | Prose only. The bench harness exists (`bench/swe-pro/`, evidence.md:8) but gates nothing. | TRACKER.md:30-31: no C row has passed its exit check; plugin evals never run (evidence.md:39). |
| 4 | Small core, stackable modules (:30-36) | No paper result (inference: closest is T6) | `factory module check` in `scripts/check.sh:95`, run in CI (`.github/workflows/ci.yml:26`). Override layer never rewritten: per SPINE.md:119, not verified in code. | - |
| 5 | Pull, don't push, context (:38-43) | T7 | Skill lint: 120-line cap and 1,536-char descriptions (`scripts/skill_lint.py:19-20`, `:138`, `:254`); one SessionStart status line (`plugins/factory/factory_cli/project.py:21-23`). | The status line says "Read .factory/intent/INTENT.md before changing behaviour" (`project.py:21`): the whole record, unbounded (C18). |
| 6 | Built for Claude Code (:45-51) | None (harness table 05-judgment-and-shipping.md:96-107) | Prose only. | - |
| 7 | Autonomy with a clear way back: back only for new scope, principle conflict, intent mismatch, real risk; one question (:53-57) | X1-X8, M2, T3, §9.4 | Parking needs a question (`runs.py:150`); budget exhaustion parks (`runs.py:246-254`); `factory next` skips parked runs (`plugins/factory/factory_cli/next.py:20`). The four reasons: prose only (`escalate.md:3-11`). | `approval_required` (`runs.py:189`) is a mid-flow human stop at tier high; only 4 of 8 paper triggers (C9). |
| 8 | The codebase stays legible (:59-63) | T9, P5, certificate (05-judgment-and-shipping.md:41-51) | INTENT.md is rendered from the log and doctor flags a hand-edited render (SPINE.md:156). Rest prose. | No certificate, no assumption record, no `factory drift` (07-evidence-and-roadmap.md:28-29). |
| 9 | Skills and prompts are the product (:65-69) | Design filter (01-model.md:36-42) | Skill lint in `scripts/check.sh:94` (`asks_to_run` at `skill_lint.py:191-197`, `too_long` at `:254`); human reviewer checklist (SKILL-STANDARD.md:151-169). | Evals written, never run (evidence.md:39). |

### 2b. SPINE.md decisions (status "final", SPINE.md:8; updated 2026-11-27, SPINE.md:10)

| AD | Decision | Rests on | Enforced today by |
|---|---|---|---|
| AD-1 | Where v2 lives (SPINE.md:44-51) | - | Repo layout; prose. |
| AD-2 | Name and addressing, marked [ASSUMPTION] (SPINE.md:53-61) | - | Prose. |
| AD-3 | Every module is a Claude Code plugin (SPINE.md:63-84) | P4 | `factory module check` (`scripts/check.sh:95`). |
| AD-4 | One writer of project state (SPINE.md:86-109; exception for BMad tickets SPINE.md:40) | A3, M1 | Guard: kernel files and dirs (`protect.py:26-27`), frozen examples (`protect.py:69` `protected_block`). Client-side only. |
| AD-5 | Tracked project state layout (SPINE.md:111-140) | M5 | CLI writers; quoted in section 5. |
| AD-6 | Intent record (SPINE.md:142-156) | A3, T9; violates T12 | Append plus flock (`intent.py:105-118`); six types (`intent.py:22`); ids max+1 (`intent.py:82-84`); version = entry count (`intent.py:169`, `:175`). |
| AD-7 | Frozen acceptance examples (SPINE.md:158-169) | A4 (partly), A6 (not met) | Freeze checks name prefixes and hashes (`tickets.py:80-90`, `:157-167`); guard denies writes once the run has left intake (`protect.py:38-47` `_ticket_frozen`, `:69` `protected_block`); `verify-lock` rehashes (SPINE.md:168). |
| AD-8 | Run record, claims, phases (SPINE.md:171-208) | M2; contradicts M4 | 10 phases (`runs.py:23-38`); refusals (`runs.py:150-223`); budget to parked (`runs.py:240-258`). |
| AD-9 | Independent verify (SPINE.md:210-219) | A6 for verification, T6 | Verifier subagent with Read, Grep, Glob, Bash (`verifier.md:7`), no Write tool; "never edits" is prose since Bash can write (inference). Blocking reviewer (`verify.md:33`). |
| AD-10 | Risk tier outside the change's reach (SPINE.md:221-234) | X7 (loosely) | `tier.py:124-162` (size and protected paths, never lowers); computed at plan on an empty diff, so the agent raises it by hand (`plugins/factory/skills/loop/references/plan.md:14-22`). |
| AD-11 | Permission profile (SPINE.md:236-259) | A1 (locally), X4 (declared list) | `defaults.toml` `[permissions]`; guard: force push (`guard.py:76-87`), default branch (`:126-137`, `:225-228`), rm outside repo (`:188`). |
| AD-12 | Context pulled per step (SPINE.md:261-272) | T7 | Skill lint; one status line (`project.py:21-23`); unattended flag (SPINE.md:272; `project.py:23`). |
| AD-13 | Skill craft and evals (SPINE.md:274-284) | P3, P9 | Lint in CI; evals never run. |
| AD-14 | Single entry `factory:start`; events enter through it (SPINE.md:286-295) | - | Prose; event triggers deferred (SPINE.md:448). |
| AD-15 | First modules (SPINE.md:297-310) | P4 | Module check. |
| AD-16 | Long-horizon work and memory (SPINE.md:312-322) | M5, §9.4; T1 as aspiration | `factory next` order and skip rules (`next.py:20`, `:47-94`); memory = intent log plus run records, "no other memory store" (SPINE.md:320); improve needs developer approval (SPINE.md:321; `plugins/factory/skills/improve/SKILL.md:19`). |
| AD-17 | Completion gate, gate branch only (`origin/feat/factory-gate:docs/factory-v2/SPINE.md:222-230`) | A5, T3, M2 | `gate --hook` on Stop (`origin/feat/factory-gate:plugins/factory/hooks/hooks.json:24-29`); runs the current ticket's cases (`origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:58`); releases after `max_blocks` (`gate.py:120-129`; default 3 at `defaults.toml:39`). |

## 3. Contradictions

Each item: the two sides with citations, then (where marked) my reading.

- **C1 Path vs state.** Paper: a five-state evidence machine replaces the phase machine (02-kernel.md:33-41) and the 10-phase path "is what HARD-51 punished" (02-kernel.md:16). SPINE AD-8 prescribes the 10-phase machine (SPINE.md:171-208; `runs.py:23-38`). The phase1 branch keeps phases and adds lanes (`origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:19-47`).
- **C2 A6 vs who writes examples.** A6: never only the implementing context (01-model.md:70-76); ruling 7 (HANDOFF.md:50). Code: intake writes the examples, keeps the claim and invokes the loop in the same session (`plugins/factory/skills/intake/SKILL.md:74-75`, `:86-89`). Neither unmerged branch changes this: gate adds red-first only (`origin/feat/factory-gate:plugins/factory/skills/intake/references/examples.md:47-51`); phase1 intake is unchanged (`origin/cursor/phase1-lean-factory-8c8c:plugins/factory/skills/intake/SKILL.md:74-75`). Red-first addresses A4, not A6. The paper itself says ansible-de5858 was an A6/capture failure the proofs do not prevent (07-evidence-and-roadmap.md:13, :16).
- **C3 A4 vs freeze, and two rival fixes.** A4 (01-model.md:68) vs freeze by names and hashes (`tickets.py:80-90`, `:157-167`; 07-evidence-and-roadmap.md:23). Fix 1, gate branch: red-first at freeze, pytest cases must fail before the build (`not_red`, `case_error`), non-pytest cases "unchecked", refactor exempt (`origin/feat/factory-gate:docs/factory-v2/SPINE.md:165`; `origin/feat/factory-gate:plugins/factory/factory_cli/tickets.py:157-180`). Fix 2, phase1 branch: at verify, every example runs on base and change and a pass on base makes the verdict fail (`origin/cursor/phase1-lean-factory-8c8c:docs/factory-v2/SPINE.md:218`; `verify_run.py:178-199`, `:301-308`). Inference: these overlap and both edit AD-7/AD-9; merging both needs a decision.
- **C4 A5/T3 vs Stop hooks.** A5: no turn ends non-terminal (01-model.md:69); paper cap 8 (05-judgment-and-shipping.md:103). This checkout has no Stop hook (`plugins/factory/hooks/hooks.json`). Gate branch: Stop blocks while a claimed run fails, then after 3 blocks "lets the session end ... the phase does not change" (`origin/feat/factory-gate:docs/factory-v2/SPINE.md:230`; `defaults.toml:39`), so a session can end in build or verify by design. Phase1: Stop blocks only while `background_tasks` is non-empty (`origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/stop_hook.py:16-34`). Both branches define the Stop entry at `hooks.json:24-29` (inference: merge conflict).
- **C5 T12/M5 vs ids and versions.** T12 needs collision-free ids (02-kernel.md:89). SPINE fixes `"id": "I<n>"` (SPINE.md:147) and "the version is the line count" (SPINE.md:152); code `_next_id` is max+1 (`intent.py:82-84`). Inference: two branches each appending one line both claim id I(n+1) and version n+1 with different content.
- **C6 Assume-and-record vs nothing to record into.** Paper: recorded assumptions replace blocking questions (04-capture-and-human.md:13-15); headless X1 "falls back to assume and record" (:106); P5 (02-kernel.md:101-106). Code: no assumption, authority or escalation type (`intent.py:22`; 07-evidence-and-roadmap.md:22, :29); unattended mode parks on a question (SPINE.md:272; `project.py:23`) and principle capture "records nothing" (`principles/SKILL.md:24-28`); intake parks on an intent gap (`intake/SKILL.md:60-67`).
- **C7 Who may block.** Ruling 6 "Only deterministic gates block" (HANDOFF.md:49) and PRINCIPLES 2 "not taste" (PRINCIPLES.md:18-20) vs SPINE AD-9: a reviewer `blocking` finding turns pass into fail (SPINE.md:219; `verify.md:33`). Gate branch keeps it (`origin/feat/factory-gate:docs/factory-v2/SPINE.md:220`); phase1 makes it advisory (`origin/cursor/phase1-lean-factory-8c8c:docs/factory-v2/SPINE.md:222`).
- **C8 Mid-flow human stops vs the owner and the paper.** Owner: "NOT in the loop through stops and approvals" (CONTEXT.md:25); paper agrees (04-capture-and-human.md:75, :102). SPINE and code: plan->build at tier high needs an answered park (SPINE.md:206; `runs.py:189`); "A tier that rises to high during build parks from build" (SPINE.md:234); ARCHITECTURE "plan -- new scope or high risk --> human" (ARCHITECTURE.md:187) and in-flight work "pauses until the developer answers" (ARCHITECTURE.md:297); phase1 parks build for plan approval after the diff (`origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-349`, `:372`). Inference: parking one ticket does not stop the pipeline (`next.py:20`), but a high-risk ticket can never finish without a mid-flow human answer; pre-authorization belongs at criteria time.
- **C9 Escalation vocabulary.** PRINCIPLES 7: four reasons and "one focused question" (PRINCIPLES.md:55-57; `escalate.md:3-11`; `references/principles.md:24-25`) vs paper X1-X8 (04-capture-and-human.md:85-92) and up to 4 batched questions (:37, :103). PRINCIPLES 7 has no X2 (no independent oracle), X6 (environment), X7 (assurance) or X8 (repeat to principle).
- **C10 Lessons as prose vs lessons as checks.** SPINE: one-line `type: lesson` entries (SPINE.md:151; `plugins/factory/skills/loop/references/report.md:28-39`), promoted only with developer approval (SPINE.md:321; `improve/SKILL.md:19`). Paper: enforcement ladder prose -> test -> lint (04-capture-and-human.md:45); HANDOFF: "The factory's lesson step should emit a check, not prose" (HANDOFF.md:70).
- **C11 Design filter vs prescribed process.** "Process prescription fails the filter" (01-model.md:42) vs 10 phases plus the one-command rule still in skills here (`intake/SKILL.md:105-106`; SKILL-STANDARD.md:100-103), which ruling 5 deletes (HANDOFF.md:48).
- **C12 Three meanings of tier.** SPINE AD-10: size and protected paths from `git diff --numstat` (SPINE.md:226-231), computed at plan on an empty diff (07-evidence-and-roadmap.md:27; `plan.md:14-22`). Phase1: lanes chosen from the ask, "Never from the diff" (`begin.py:33`), plus re-tier after the diff (`origin/cursor/phase1-lean-factory-8c8c:docs/factory-v2/SPINE.md:229`). Paper X7: a risk tier with an assurance threshold (04-capture-and-human.md:91; 03-verification.md:87-91).
- **C13 A1 server-side vs reality.** "Enforced server-side: branch protection plus CI" (01-model.md:65) vs no protection setup in `plugins/` (empty grep) and a client-side guard (`guard.py:126-137`). The paper concedes A1 cannot hold on the bench (07-evidence-and-roadmap.md:12). Secondary fact: in the factory's own GitHub repo, `branches/dev/protection` returns 404 "Branch not protected", `branches/main` has `protected: false`, and `rulesets` is `[]` (gh api, 2026-12-04).
- **C14 T1 quantifies over all obligations; every gate runs one ticket.** Gate(C) iff for all o in A_t (01-model.md:59); session answers: "Earlier examples re-run on every verify" (session-answers.md:124) and "Every later change is checked against all of them" (session-answers.md:189). Code: the verifier reads only `.factory/tickets/<id>/examples/` (`verifier.md:30-31`); gate branch runs `case_files(ticket_dir(ctx, ticket) / EXAMPLES)` (`origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:58`); phase1 `_frozen_examples` reads only the current ticket (`origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:178-199`). Earlier examples count only if the project's own `checks.test` collects them. Inference (unverified): default pytest collection would not, because the files live under a dot-directory and are named `accept-*`; the pytest docs pages I fetched did not state the defaults. Checked fact: no gate or verifier on any branch re-runs earlier tickets' frozen cases itself, so T1's prediction (02-kernel.md:57) holds only if the project's own test command happens to collect them.
- **C15 Paper internal.** No T5 though README.md:18 says T1-T13. Part 3 subsections numbered 6.x under §7 (section 0). README.md:30 lists T4 and T6 as "argument sketch only", but 02-kernel.md:65 and :67-74 give statements with no sketch. README.md:29 lists T9 and T12 as "Proved", but 02-kernel.md:80 and :89 are statements (T12 rests on a cited CRDT result, :43). §20 says it "replaces Phase 1 and Phase 2 of the handoff plan" (07-evidence-and-roadmap.md:33) and HANDOFF.md:5 agrees, yet `origin/cursor/phase1-lean-factory-8c8c` implements HANDOFF Phase 1 (HANDOFF.md:87-88).
- **C16 Status of the contract.** PRINCIPLES is "draft, awaiting owner approval" (PRINCIPLES.md:6) while SPINE is `status: final` (SPINE.md:8), lists PRINCIPLES as a source (SPINE.md:12), and "wins on conflict" (AGENTS.md:3-5). SPINE was last updated 2026-11-27 (SPINE.md:10), before the paper (README.md:3), so none of the paper's changes are in the binding contract.
- **C17 Prove it vs the default stack.** PRINCIPLES 3: a capability joins the default stack when a measurement shows it helps (PRINCIPLES.md:24-26) vs TRACKER.md:30-31 (no C row passed its exit check) and HARD-51: no gain at 3.6x cost (README.md:14).
- **C18 Pull context vs read-everything.** PRINCIPLES 5 (PRINCIPLES.md:40-41) and T7 (02-kernel.md:76) vs the status line that sends every session to the whole INTENT.md (SPINE.md:267; `project.py:21`). Intake appends one spec entry per ticket (`intake/SKILL.md:77-79`). Inference: at D5 volume INTENT.md grows by thousands of entries a month.
- **C19 Experiment size.** E2: 30 requests x 3 arms x 3 replicates = 270 sessions (06-evaluation.md:111); HANDOFF B4: 360 runs (HANDOFF.md:93); the orchestrator reported 12 PRs (CONTEXT.md:39, unverified, not on disk); the owner says about 20 (CONTEXT.md:22).
- **C20 Tracker drift.** I1 (intent record) and I3 (frozen examples) are "idea" (TRACKER.md:38, :40) although AD-6 and AD-7 are built (`intent.py`, `tickets.py`).
- **C21 Broken link after phase0.** PRINCIPLES.md:6 and paper README.md:49 link `research/factory-v2/POSITIONS.md`; phase0 moves it to `docs/archive/research/factory-v2/POSITIONS.md` (`git ls-tree origin/chore/phase0-cleanup`, at local ref be5025c; the three later remote commits were not read) and its tree has no `paper/` (it branched before c730c15). Inference: merging both breaks README.md:49 unless updated.

## 4. Claim status

Categories: **proved-given-assumptions** (a proof or a cited theorem exists, conditional on assumptions); **empirical** (measured data); **untested**. The fourth column checks whether the assumptions hold in code today; the paper's own table is README.md:27-35.

| Claim | Paper status | Proof on the page? | Assumptions hold today? | My status |
|---|---|---|---|---|
| T1 | Proved (README.md:29) | One line: "Induction on commits" (02-kernel.md:55) | No: A1 client-side only (C13); A2 no quarantine; A3 holds for the log, no authority events; A4 not enforced (C3); Gate covers one ticket (C14) | proved-given-assumptions; near-tautological; not realized |
| T2 | Proved | No separate proof; follows from A4 (inference) | No (A4) | proved-given-assumptions; not realized |
| T3 | Pending E0 (README.md:32) | Method only (02-kernel.md:63) | No Stop hook here; gate-branch hook releases after 3 (C4) | untested |
| T4 | Argument sketch (README.md:30) | Statement only (02-kernel.md:65) | No contradiction detection in code | untested |
| T6 | Argument sketch | Statement only (02-kernel.md:67-74) | Structural | untested (statement only; plausible by construction, inference) |
| T7 | Cited (Khuller, Moss, Naor) | Citation (02-kernel.md:76) | No F, no loader | proved-given-assumptions (cited); applicability untested |
| T8 | Cited (Rothermel, Harrold) | Citation (02-kernel.md:78) | No F; default runs everything | proved-given-assumptions (cited); unused |
| T9 | Proved | Statement only (02-kernel.md:80) | No drift tool here (R8 unbuilt) | proved-given-assumptions (near-tautological, no proof on the page); untested in practice |
| T10 | Cited (Schneider 2000) | Citation (02-kernel.md:23, :82-86) | PreToolUse guard exists; no Stop hook here; no server CI on target projects | proved-given-assumptions (cited); partly realized |
| T11 | Proved | "Direct, by cases on f" (03-verification.md:39) | No F, no differential runner | proved-given-assumptions; tautological relative to the corpus; not realized |
| T12 | Proved | Statement citing CRDTs (02-kernel.md:43, :89) | No: ids collide (`intent.py:82-84`) | proved-given-assumptions (cited); premise false today |
| T13 | Proved | Contrapositive of T11 (02-kernel.md:97) | No (A1, A4, A6, A7 fail) | proved-given-assumptions; its value is the taxonomy (a)-(d) |
| P5 | Design obligation, measured via H-silent (README.md:33) | n/a | No assumption type | untested |
| §9.3 kernel triggers never skipped | Pending E0 (README.md:32) | n/a | No trigger is built (07-evidence-and-roadmap.md:29) | untested |
| All hypotheses H0..Ablation | Hypotheses (README.md:34) | n/a | n/a | untested ("Nothing here has been run as an experiment yet except HARD-51", README.md:3) |
| HARD-51 | Measured (README.md:35) | n/a | n/a | empirical: 46 graded per arm, one pass, baseline 38/46 $7.84 vs factory 36/46 $28.19, McNemar p = 1.0 (HANDOFF.md:11); 17 of 94 trials flagged possibly contaminated (`origin/chore/phase0-cleanup:docs/factory-v2/SPINE.md:471`); mean turns 9.5 vs 53.7 (05-judgment-and-shipping.md:113) |
| External literature | Cited | n/a | n/a | empirical but second-hand; most are "(abstract)" level (01-model.md:44-49; 04-capture-and-human.md:47-50; HANDOFF.md:98-100); not re-verified here |
| Stop fires in -p | Undocumented (01-model.md:69) | n/a | n/a | untested |

Inference: every "proved" theorem is conditional, and most are near-tautological once the assumptions are granted. The engineering content is in making A1-A7 true in code; today A1, A4, A5 and A6 do not hold on this checkout, and A2, A7 and A8 have no mechanism.

## 5. How the current design stores intent, criteria, examples, lessons and principles

### 5a. Layout, quoted from SPINE.md:117-127 (AD-5)

```text
.factory/
  overrides.toml          # project-owned; setup creates it once and never rewrites it; config set-checks rewrites only [checks]
  installed.json          # schema, core_version, settings_added (what setup merged into .claude/settings.json)
  intent/log.jsonl        # append-only intent entries
  intent/INTENT.md        # rendered from log.jsonl; never edited by hand
  tickets/<id>/           # BMad output_folder: ticket.md, examples/, examples.lock
  runs/<id>.json          # run records, tracked
  runs/<id>.lock          # claim locks, ignored
  cache/                  # ignored
```

### 5b. Record shapes, quoted from SPINE

- Intent entry (SPINE.md:147): each line of `intent/log.jsonl` is `{"id": "I<n>", "at", "type": "spec|principle|decision|preference|note|lesson", "text", "source": "prompt|intake|developer|event", "supersedes": [], "status": "active|pending"}`.
- No edits (SPINE.md:148-150): "lines are never edited. A change appends a line that supersedes an earlier one. A pending entry is resolved by appending an active entry that supersedes it."
- Lessons (SPINE.md:151): `type: lesson` entries record what a run taught (`--source event` when the loop learns it, `--source developer` when the developer says it). The loop's report step writes one after a hard run (retries, a park, a rerun or a mismatch); `factory:improve` promotes repeats into principles, checks or factory issues. INTENT.md shows them under Lessons.
- Versions (SPINE.md:152): the version is the line count, and every run record stores the `intent_version` it read.
- Principles (SPINE.md:153-155): "Project principles are `type: principle` entries. The factory's own principles ship in the plugin (`references/principles.md`) and are cited, not copied."
- Examples (SPINE.md:163): intake writes `tickets/<id>/examples/` with at least one `accept-*` and one `reject-*` case, or a `NO_REJECT.md` stating why there is none.
- Freeze (SPINE.md:164): `factory freeze <id>` writes `examples.lock`, shaped `{"schema": 1, "files": {"<relpath>": "<sha256>"}}`.
- Changing an example (SPINE.md:169): "takes a new intent entry and a new intake."
- Run record (SPINE.md:180): `runs/<id>.json` is `{"schema": 1, "ticket", "phase", "branch", "base_sha", "intent_version", "tier": "low|medium|high", "attempts", "budget": {"max_attempts"}, "question", "claim": {"session", "lease_until"}, "history": [{"at", "phase", "event", "detail"}]}`.
- Memory (SPINE.md:320): the intent log (specs, principles, decisions, lessons) and the run records. Both are tracked in the repo, so any session, on any machine, picks up where the last one stopped. There is no other memory store.

### 5c. Where each kind of durable knowledge lives today

| Kind | Where | Form | How it is recalled | Gap against D1/D3 (inference unless cited) |
|---|---|---|---|---|
| Intent (specs, decisions, preferences, notes) | `.factory/intent/log.jsonl`, rendered to `INTENT.md` | JSONL entries `I<n>`, six types (`intent.py:22`) | Whole INTENT.md via the status line (SPINE.md:267); `factory intent show` | Ids collide across branches (C5); no link to features or code; unbounded read (C18). |
| Acceptance criteria | `tickets/<id>/ticket.md` acceptance section plus `examples/` | Free-form ticket plus runnable cases | Per ticket only | No project-wide criteria record for what the owner sets up front; earlier tickets' cases are not re-run (C14). |
| Frozen examples | `tickets/<id>/examples/` plus `examples.lock` (sha256 per file) | Files plus hash lock | `factory verify-lock` | The lock proves the files did not change, not that they test anything (no witness; C3). |
| Lessons | Intent log, `type: lesson` | One prose line per hard run (`report.md:28-39`) | INTENT.md "Lessons" section | Prose, not checks (C10); promotion needs developer approval (`improve/SKILL.md:19`). |
| Principles | Project: intent `type: principle`; factory: `plugins/factory/references/principles.md` | Prose | INTENT.md; skills cite by number | Free prose is not checkable (T9, 02-kernel.md:80); unattended capture records nothing (`principles/SKILL.md:24-28`). |
| Implicit requirements | Nowhere | - | - | Owner calls implicit work and slop "central" (CONTEXT.md:25); no type, file or check catalogue. |
| Assumptions | Nowhere (no type, `intent.py:22`) | - | - | P5 unmeetable; "assume and record" has no target (C6). |
| Authority and escalations | Only `question` and `history` in the run record (SPINE.md:180) | JSON | `factory run show` | No authority event (A8) and no inbox (07-evidence-and-roadmap.md:29). |
| Evidence of verification | Run record `history[]` detail (SPINE.md:180) | JSON | `factory run show` | No certificate (07-evidence-and-roadmap.md:28). |
| Feature map F | Nowhere (07-evidence-and-roadmap.md:28) | - | - | Needed by T8, T11, M7. |

Fit with D3 (fact plus inference): SPINE already rules out any other memory store (SPINE.md:320) and keeps everything in tracked files, which is the owner's "files and evidence, not vector recall". What is missing is structure: typed, id-bearing, executable records (criteria, implicit requirements, assumptions, checks) rather than prose lines, so that T9 applies and recall is exact.

Branch note: the gate branch adds `[freeze] red_first`, `[gate] timeout_seconds`, `unchecked_cases` and `max_blocks` to plugin defaults (`origin/feat/factory-gate:plugins/factory/defaults.toml:28-39`), overridable in `.factory/overrides.toml`; the layout itself is unchanged on both branches (not exhaustively diffed; inference from the SPINE diffs read).

## 6. What to keep as the theory of v2.0

Ranked by how much each part carries the owner direction, with the reason. All rankings are inference.

### 6a. Keep, as the core

1. **Constrain states, not paths; the evidence machine** (02-kernel.md:14-41; thesis part 1, README.md:10). It explains the HARD-51 loss (43% ceremony, first edit at call 33 vs 4; CONTEXT.md:33), it is the cheapest shape per PR at D5 volume, and it handles every webhook event type with one machine (D6) because request types differ only in required oracle kinds (02-kernel.md:41).
2. **Witnessed, independent oracles: A4 plus A6** (01-model.md:68-76). The direct answer to slop: a check that was never seen failing, or that the implementer wrote for itself, proves nothing. Under D1/D7 the independent source is the up-front criteria plus a judge agent in a separate context.
3. **Gate over all active obligations: T1** (02-kernel.md:53-57; 01-model.md:59). The multi-week drift claim that distinguishes the factory from pstack (CONTEXT.md:58). It needs one change no branch has made: every frozen case joins a project-wide regression set the gate runs on every change (C14).
4. **The partition theorem plus the differential oracle: T11** (03-verification.md:31-46). Humans specify only in-scope behaviour; the old code is the oracle elsewhere. This is what keeps up-front criteria finite.
5. **Residual risk: T13** (02-kernel.md:91-99). It turns "where does the human belong" into a derivation: (a) in-scope oracles and (b) assumptions are settled before code; (c) corpus and (d) unmapped behaviour are coverage metrics. It is the theoretical backing for D1, with H-place as its test.
6. **Park the ticket, never the pipeline, with Little's law** (04-capture-and-human.md:100-106). The D5 throughput argument. Illustrative arithmetic (inference): 10,000 PRs in 30 days is about 333 a day, about 14 an hour; at a 5% escalation rate and an 8-hour human response, Little's law gives about 0.69 escalations an hour x 8 h, about 5.6 parked tickets on average, so the ready queue of tickets with settled criteria, not the human, is the limit.
7. **Environment as an artifact and "first ticket builds verification"** (03-verification.md:48-64; A7). The D7 setup obligation in theory form.
8. **Verifying the verifier** (03-verification.md:77-83): witnesses, mutation score, flake quarantine, canaries, honest scope. At D4/D5 the gate is the product; its health must be a tracked metric.
9. **Mergeable ledger: T12 and M5** (02-kernel.md:42-45, :89). Parallel agents on many branches need collision-free ids; cheap to implement and to property-test (E0).
10. **Separation of guarantee and performance: T6** (02-kernel.md:67-74). Licenses aggressive cost work (model routing, fewer calls) without re-proving guarantees.
11. **Structured-fragment drift: T9** (02-kernel.md:80). The formal reason D3 must be typed files with ids, not prose and not vector recall.
12. **The design filter** (01-model.md:36-42): a component stays only if it supplies information or a guarantee. The ablation rule for every skill line.
13. **Capture theory**: the ask rule, good and bad assumptions, the intent ladder and the enforcement ladder (04-capture-and-human.md:9-45). Front-loaded asking (D1), recorded assumptions mid-build, lessons that climb to checks.
14. **Fallacy-to-guard table and the proof-carrying certificate** (05-judgment-and-shipping.md:22-51), kept as an async audit artifact, not a merge gate.
15. **E2 design elements for the showcase** (06-evaluation.md:41, :76-111): one ask channel for all arms, pinned contract, frozen request script, planted points with hidden answers, hidden suite across all prior requests, R(N), accepted without rework, pstack arm.

### 6b. Weak, defer or drop

- **L0-L3 graduated autonomy** (04-capture-and-human.md:108-121): superseded by D1; keep only the rule-of-three audit sizing (:121).
- **T7 budgeted loading** (02-kernel.md:76): sound but needs F; low leverage until the read-everything status line is fixed.
- **Lenses and E4** (05-judgment-and-shipping.md:11-20; 06-evaluation.md:36): advisory by T6; defer.
- **Visual verification as a blocker** (03-verification.md:66-75): the paper already says a vision verdict never blocks alone.
- **Concept and TPS mapping** (07-evidence-and-roadmap.md:49-63): framing, no guarantee.
- **The Turing-machine framing** (02-kernel.md:7-12): useful intuition ("durability lives on the tape"), not a result the design depends on.

### 6c. What the theory lacks for the new direction (inference)

- An **implicit-requirement catalogue** as ledger objects: each named property (idempotent, invariant, blast radius, golden test, and so on; CONTEXT.md:52) compiles to a self-run check admitted with a witness. This is where A4 and T1 meet "AI slop".
- **Fleet-level liveness** for D4: T3 is per run; 24/7 needs a supervisor property (every claimed ticket is either progressing, parked with a reason, or released within its lease).
- **Event admission** for D6: a trust rule (who may start a run; event text is data) stated as a safety property, matching TRACKER E6 (TRACKER.md:94).
- **Throughput and cost per accepted-without-rework PR** as first-class hypotheses (section 1i).

## Appendix: cost arithmetic (inference from cited figures)

- HARD-51 per trial: factory $28.19 / 46 = about $0.61; baseline $7.84 / 46 = about $0.17. Per resolved task: $28.19 / 36 = about $0.78; $7.84 / 38 = about $0.21 (matches round-table.md:4). Figures from HANDOFF.md:11.
- At the HARD-51 cost per resolved task, 10,000 PRs a month would cost about $7.8k (factory) vs $2.1k (baseline) a month. Illustrative only: showcase tasks and real repos differ.

## Sources not read or not verifiable

- The orchestrator's reported showcase design (12 PRs, Linear-style tracker, freeze hash debe01ad, inspiration-log.md, patterns.md): not in git or on disk (CONTEXT.md:39).
- `origin/chore/phase0-cleanup` commits past the local ref be5025c (f045d14, a2b5fd4, 27c10c8): titles only, seen via `gh api compare`; not fetched to stay read-only.
- `bench/swe-pro/jobs/` trial transcripts (git-ignored): not inspected; HARD-51 figures taken from HANDOFF.md, evidence.md and 05-judgment-and-shipping.md:109-117.
- `docs/handoff/2026-12-03-swe-pro-postmortem/analysis/*.py`: skimmed. `classify.py` defines "ceremony" as a Skill call, a Bash command starting with `factory`, or a read/write under the plugin source or `/.factory/`; I did not confirm which script produced the 43% figure (evidence.md:19), so whether it uses this definition is unverified.
- pstack sources: not re-read; used CONTEXT.md:42-49 and HANDOFF.md:65-76.
- arXiv results cited by the paper: not re-verified; most are abstract-level in the paper itself.
- pytest default collection rules: the docs pages fetched (docs.pytest.org reference and pythoncollection pages) did not state the defaults; C14's pytest remark is unverified.
