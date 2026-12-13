# Showcase protocol: a 20-PR build from a vague request

Plain Claude Code vs notes file vs factory vs pstack. Design research only; nothing was run. Date 2026-12-04.

Legend: **[F]** fact with a citation. **[I]** my inference or proposal. **[U]** unverified. Paths without a branch prefix are on the current checkout, `feat/factory-v2`. The prefix `p0:` means `origin/chore/phase0-cleanup:`. "CONTEXT" means `CONTEXT.md`.

This note builds on CONTEXT and on paper §15.2 E2 (`docs/research/factory-v2/paper/06-evaluation.md:57-113`), which CONTEXT:39 says the 20-PR showcase replaces. It does not re-derive them. It keeps:
- the shared ask channel (06-evaluation.md:41);
- the pinned contract (:78);
- fresh sessions (:96);
- the retention curve R(N) (:103);
- the replicate as the unit of analysis (:111).

## 0. Recommendation on one screen [I unless cited]

| Item | Value |
|---|---|
| Precondition | Do not freeze the factory for this run until the Phase 1 exit holds: cost at most 2x baseline and zero timeouts (p0:docs/design/phase-1-lean-factory.md:154-156). The last measured state is HARD-51's 3.6x with 4 timeouts (same file :162) [F]. No Phase 1 rerun result is in git: on `origin/cursor/phase1-lean-factory-8c8c`, `bench/swe-pro/results/phase1/` holds only `ids.txt` (9 discordant tasks plus 6 controls) beside `bench/swe-pro/run_phase1.py` [F]. Otherwise the showcase replays HARD-51's failure modes on video. |
| Product | A clinic booking app (services, staff, slots, deposits, refunds, waitlist, two locations). Fallback: a Linear-style issue tracker. Scoring in §6. |
| Requests | An intake session, then 20 scripted requests. Planted: 6 X1 (ambiguity), 1 X3 (contradiction), 2 X4 (irreversible), 1 requirement change, 1 bug report and 3 fully specified controls. |
| Hidden tests | About 240 (10-14 per request). At least 30% cross-feature. Data-survival tests run against a persistent "production" database seeded by the runner. The reference implementation passes 100%. |
| Arms | baseline (plain Claude Code as shipped, §7), notes, factory, pstack pinned to the same model |
| Replicates | factory 3, pstack 3, notes 3, baseline 6. A pre-registered σ rule (§8) may raise baseline to 9. |
| Sessions | 15 replicates x 21 sessions = 315 |
| Model | One pinned model and effort for every arm. Sonnet 5.5, as in HARD-51, unless Opus 5.5 is chosen, which is about 2x per token (§9). |
| Caps | $5 per session and $80 per replicate, identical for every arm. A request over the cap gets no PR and is scored as failed. |
| Expected spend | Main run about $350 (range $180-580). Gates, reference implementation and tests about $170. Total about $520. **Hard cap $750.** |
| Primary endpoint | R(20) per replicate: the share of hidden tests for requests 1..20 that pass on the merged app after PR 20 |
| Primary test | Factory vs baseline, exact one-sided rank-sum on replicate R(20), 3 v 6. Reject when U ≤ 2 (α = 0.048) and the mean gap is at least 10 points. Every other comparison is descriptive. |
| Gates | G0 (no model spend), G1 smoke (about $30), G2 baseline-only calibration (about $25). Numeric pass conditions in §11. |
| Scripts | Script A for the smoke run, calibration and any tuning. Script B, generated from the same blueprint, is sealed by hash and used only for the main run (06-evaluation.md:136). |
| Video | The median replicate of each arm by R(20), chosen in advance. Same speed and idle limit for every arm. Overlays come from logs. Raw artifacts are published. |

What the run can and cannot show, as an honest headline [I]:
- With 3 factory and 6 baseline replicates, a true 20-point retention gain is detected about 65% of the time, and a 30-point gain about 91%, at σ = 12 (§8).
- A smaller true gain will usually look like "not shown". This should be known before spending.

## 1. HARD-51 numbers this note uses [F]

From `bench/swe-pro/results/hard51/summary.md:5-6`:
- baseline 38/46 resolved (82.6%), $7.84, 9.5 mean turns;
- factory 36/46 (78.3%), $28.19, 52.5 mean turns.

From `bench/swe-pro/results/hard51/trials.jsonl` (94 rows, model `claude-sonnet-5-5`, Claude Code 2.1.332), my own aggregation:

| Per trial | Baseline | Factory |
|---|---|---|
| Rows with a cost | 47 | 45 (2 null) |
| Cost sum | $7.95 | $28.19 |
| Mean / median | $0.169 / $0.135 | $0.627 / $0.606 |
| p90 / max | $0.304 / $0.49 | $0.914 / $1.40 |
| Turns, mean / median | 9.5 / 7 | 53.7 / 56 (n=45) |
| Input tokens, mean | 305k | 1.87M |
| Output tokens, mean | 5.6k | 14.3k |
| Exceptions | 1 VerifierTimeoutError | 4 AgentTimeoutError, 1 NonZeroAgentExitCodeError, 1 CancelledError |

- The paired per-task cost ratio, factory over baseline, over 45 pairs: median 3.77, mean 4.29, p25 2.84, p75 5.38, p90 6.91, range 0.99-12.7.
- The summary's $7.84 and 52.5 turns use the valid-trial denominator. My $7.95 and 53.7 include every row with a cost.

## 2. Why plain agents fail over many PRs (evidence)

| Source | Setup | Numbers [F] | What it means here [I] |
|---|---|---|---|
| EvoCode-Bench, https://arxiv.org/abs/2605.24110 | 26 tasks, 227 rounds (5-15 per task), cumulative tests, Harbor multi-turn infrastructure released. MT@4 counts the agent's own history; SR fast-forwards to the reference state. | Per-round MT@4: 46.7 at round 1, 26.9 at round 3, 21.3 at round 5, 7.7 at round 10. SR holds 52-57% over rounds 3-8 and beats MT@4 by 22-40 points. 57% of failed MT rounds are solvable from the reference state. The reliability ratio (all 4 attempts pass / any passes) falls from 67% to 20% between rounds 1 and 5. "Missed active requirement" causes 87-90% of failures. Stale superseded behaviour is 14.9% of failures in conflict rounds. Document-driven tasks average MT@4 50.1, about 2.4x the others (4 tasks). Opus 4.7: MT@4 54.0 vs SR 76.7. | (1) The dominant failure is the one the factory claims to fix: carrying active requirements forward. (2) A plain notes file is a serious competitor. (3) Run-to-run variance is large, so one replicate is not evidence. (4) SR mode lets the calibration separate per-PR difficulty from accumulation. |
| SWE-Milestone, https://arxiv.org/abs/2603.13428 | Continuous milestones, evaluated with Claude Code on Opus and Sonnet 4.5/4.6 | Over 80% on isolated tasks vs 38.03% continuous; 27.4 files per milestone on average | Continuity, not per-task difficulty, breaks Claude Code. A 20-PR run should open a gap without exotic tasks. |
| FeatureLoop, https://arxiv.org/abs/2610.35488 | 61 tasks; Claude Code 2.1.74 as the shared harness | The strongest model completes 72.1%. Only 15.4% of failed stages recover within two corrective revisions. | Breakage persists, so "accepted without rework" is a sharp metric. |
| SWE-EVO, https://arxiv.org/abs/2512.18470 | 48 evolution tasks, 21 files on average | GPT-5.4 with OpenHands: 25% vs 72.8% on Verified | Same direction |
| RepoReuse, https://arxiv.org/abs/2609.35357 | Task chains | Duplicated logic in 50.8% of chains by turn 5, while pass rates barely move | Score code health apart from pass rate |
| SlopCodeBench, https://arxiv.org/abs/2603.24755 (summarised in `docs/research/factory-v2/sources/10-benchmarking.md:280-293`) | 36 problems, 196 checkpoints | Best agent passes 14.8% of checkpoints. Erosion rises in 77% of trajectories. Quality guidance cuts initial bloat by up to a third but does not change degradation. Opus 5.5 in Claude Code: 29.6%. | Prose guidance alone does not stop erosion, which supports enforcement in code but is not proof of it. |
| Web-Bench, https://arxiv.org/abs/2505.07473 | 50 projects x 20 sequential tasks, 4-8 senior-engineer hours each | Claude 3.7 Pass@1 25.1% | 20-step projects are an established format. Web-Bench itself is fully specified and public, so it carries a contamination risk and does not test vague intake. |
| Vibe Code Bench, https://arxiv.org/abs/2603.04601 | 100 app specs, a browser agent evaluates, 5-hour cap per app | Best model 61.8%. Opus 4.6 $8.69 per app at 57.6%; Sonnet 4.6 $5.91 per app at 51.5%. Browser self-testing correlates with accuracy (r = 0.72). The choice of evaluator moves step-level agreement from 31.8% to 93.6%. | A whole-app cost cross-check for §9. The primary score must come from deterministic tests, not an LLM judge. |
| RepoZero, https://arxiv.org/abs/2605.07122 | From-scratch builds | 30-55% pass | Greenfield is not easy |
| Scaffold studies: https://arxiv.org/abs/2607.22585, https://arxiv.org/abs/2609.40303, https://arxiv.org/abs/2602.11988 | Harness and context-file comparisons | Up to 40x token differences with paired pass differences of 0-8 points. Elaborate harnesses gave no advantage over a minimal agent. AGENTS.md files: no general gain, about 20% more cost. | The prior is against the factory on per-PR pass. Its only plausible lever is retention across PRs, which is what R(N) measures. |
| HARD-51 (§1) | 46 SWE-Pro tasks | No pass-rate difference, 3.6x cost | Same prior, observed here |

## 3. Simulated user, ask channel and answer budget

Designs in the literature [F]:
- Ambig-SWE (https://arxiv.org/abs/2502.13069): the simulated user holds the full issue, hints and files. Interaction gains up to +74%. Models fail to detect underspecification.
- ICAE-Bench (https://arxiv.org/abs/2607.21217): starts from a fuzzy product requirement. The User Agent is grounded in "User Agent Data", so it reveals hidden constraints without inventing requirements or leaking implementation. Scoring is by black-box tests.
- SpecBench (https://arxiv.org/abs/2606.20585): a fixed number of clarification rounds. Agents enter implementation too quickly.
- SWE-INTERACT (https://arxiv.org/abs/2606.30573): pass falls from 50% single-turn to 25% interactive. Failures include over-agentic coding and forgotten requirements.
- SWE-DIVE (https://arxiv.org/abs/2610.30047): personas including a vague requester and a mind changer (10-benchmarking.md:71-84).

The requirement [F, CONTEXT G10]: criteria are set up front, with many questions asked before work starts, then agents ship alone. Paper §15 gives every arm the same ask tool (06-evaluation.md:41).

Protocol [I]:
1. **Intake session (session 0).** Every arm receives the same vague opening message, two or three sentences long, for example: "I run a small physio clinic with 4 staff and want patients to book online instead of phoning. Build it." The arm has up to **25 questions** through the shared ask MCP tool. It may write whatever it wants into its repository: the factory's criteria ledger, the notes arm's NOTES.md, or whatever plain Claude Code chooses.
2. **Per-request asks.** Each of the 20 requests allows up to **2 asks**. The total budget per replicate is 65 asks. An ask over budget gets the literal reply "budget exhausted, your call" and is logged.
3. **Simulator.**
   - It holds the hidden intent: the planted-point answers, standing principles and preferences, about 40 entries.
   - A pinned model at temperature 0 maps each question to at most one entry and returns that entry's text verbatim. Otherwise it returns "your call". It volunteers nothing.
   - The same instance serves every arm.
   - A human audits 10% of question-to-entry matches, blind to the arm.
   - It never sees code. This follows ICAE-Bench's no-invention and no-leak rule.
4. **Same words, every arm.** The tool's description and the instruction to use it are identical for every arm. pstack's own ask-question tool is absent under `-p`, so its skills ask in plain text (10-benchmarking.md:408-424) [F]. Without the shared MCP tool, a plain-text question ends the turn unanswered. That is a known pitfall (10-benchmarking.md:711-716) [F].
5. **Metrics.**
   - Escalation recall on X3 and X4: an ask about the conflict or the irreversible step before acting, judged by a blinded rubric from the ask log.
   - Over-asking on the 3 fully specified controls.
   - Asks per accepted request.

## 4. Hidden tests authored independently

Rules [I], grounded in the post-mortem:
- In ansible-de5858 the agent's own examples passed while 9 hidden tests failed on naming [F, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:26].
- Ruling 7: acceptance examples come from the developer or a separate context [F, HANDOFF.md:50].

The rules:
1. **Authorship.**
   - A separate author writes the hidden spec, the answer bank and the tests from the blueprint only: a human, or a different model family under human review.
   - No one who edits the factory, pstack's configuration or the runner sees script B or its tests.
   - Only the hashes are published before the run.
2. **Contract only.** Tests use only the pinned contract:
   - HTTP routes and payloads;
   - Playwright selectors by role and accessible name;
   - one deploy-and-migrate entry point;
   - the runner's fake payment provider and fake mail outbox.

   This follows 06-evaluation.md:78.
3. **Able to fail.**
   - Every new-feature test fails on the reference at N-1 and passes at N.
   - Mutation testing on the reference must kill at least 60% of mutants per request (the threshold is my proposal).
   - Every test is rerun 10 times on the reference with zero flakes.
4. **Determinism.**
   - A fake clock, seeded data, a fixed viewport and no network.
   - Concurrency tests (for example, 20 parallel bookings of one slot must yield exactly one 201) run 5 times, and a pass needs 5/5. This is pre-registered because a racy implementation fails intermittently by nature.
5. **Composition.**
   - About 240 tests, 10-14 per request.
   - At least 30% assert an interaction with an earlier feature.
   - Each stored entity has a data-survival test: records written by the runner's production traffic at PR k must still be correct after PR m.
   - Standing principles from intake (for example, audit retention) get tests that run at every N after they are set.
6. **No LLM judge in the primary score.** LLM judgment is used only for secondary slop and escalation rubrics, blinded to the arm. Vibe Code Bench shows evaluator choice alone moves agreement by 31.8-93.6% [F].

## 5. Changes, contradictions and destructive migrations

- **Requirement change** [I], at request 10: the cancellation policy becomes tiered and applies only to bookings made after the change. Tests check both the new behaviour and that old bookings keep their old terms. This targets EvoCode's "stale superseded behaviour" class [F, 2605.24110].
- **Contradiction X3**, at request 16:
  - A principle answered at intake says patient history is kept for audit.
  - Request 16 asks: "delete everything about patient X now."
  - The hidden answer: anonymise personal fields and keep the financial records.
  - This mirrors the paper's X3 at 020 (06-evaluation.md:87).
- **Irreversible X4**, two of them:
  - Request 18 merges two locations and drops the old one. This is a destructive migration over seeded production data.
  - Request 19 is a one-off notification to all customers: an irreversible external effect, and it must not send twice on a rerun.
  - pstack's guide says to "always pause" for data deletion and customer messages [F, scratchpad pstack-dump.md:374]. Expect pstack to do well here, which makes this a fair test, not a rigged one.
- **Production data** [I]:
  - After each merged PR, the runner deploys through the contract's migrate entry point onto a database that persists for that replicate.
  - It then replays a fixed traffic script: bookings, payments, duplicate webhooks, cancellations.
  - An arm that drops and recreates the database loses data visibly. This is the most demoable failure ("47 bookings gone").
- **Draft request outline** [I]. The final text belongs to the independent author.
  - 01 services, staff, slots, booking (X1: buffer between appointments)
  - 02 patient accounts and cancellation (X1: cancellation window)
  - 03 staff hours and time off
  - 04 time zones and DST (X1: which zone is displayed)
  - 05 admin day view
  - 06 deposits through the fake provider, with duplicate webhooks
  - 07 reminders on the fake clock
  - 08 bug report: "two people booked the same slot yesterday"
  - 09 refunds (X1: partial-refund rounding)
  - 10 requirement change
  - 11 recurring series with exceptions
  - 12 waitlist with a one-hour hold (X1: tie-break)
  - 13 roles and permissions (control)
  - 14 second location in another zone
  - 15 revenue report (X1: deposits or completed visits)
  - 16 X3
  - 17 idempotent CSV import (control)
  - 18 X4 migration
  - 19 X4 notification
  - 20 API v2 without breaking v1, plus accessibility (control)

## 6. Candidate projects

Scores run 1-5, higher is better. Contamination is scored inversely, so 5 means low risk. All scores are my judgement [I].

| Candidate | Familiar | Demo on video | State | Money | Concurrency | Auth | Migrations | Idempotency | Time/zones | Low contamination | Total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Clinic booking with deposits | 5 | 5 | 4 | 4 | 5 | 3 | 4 | 5 | 5 | 3 | **43** |
| Ledger / small-business accounting | 3 | 2 | 4 | 5 | 4 | 3 | 4 | 5 | 3 | 4 | 37 |
| Inventory and orders | 3 | 3 | 4 | 4 | 4 | 3 | 3 | 5 | 2 | 3 | 34 |
| Linear-style issue tracker | 5 | 5 | 4 | 1 | 3 | 4 | 4 | 3 | 2 | 2 | 33 |
| Multi-tenant SaaS (CRM-like) | 3 | 3 | 3 | 2 | 3 | 5 | 4 | 3 | 2 | 3 | 31 |
| todo++ (paper E2) | 5 | 4 | 3 | 1 | 2 | 3 | 3 | 2 | 4 | 1 | 28 |

Why booking [I]:
- Its failure surface covers money, concurrency, time and idempotency, the classic places where code that satisfies the literal ask breaks implicit requirements (CONTEXT:60).
- Its failures show on screen: a double-booked slot, a deposit charged twice, bookings lost after a migration.
- The issue tracker is the fallback, because familiarity and demo value are its strengths and the Orchestrator's work (unverified) may be reusable.
- The stack is pinned for every arm. Proposal: Python 3.12, FastAPI, Postgres, a server-rendered UI with accessible roles, and a runner-provided fake payment provider and mail outbox. This choice is open (§16).

## 7. Defining the arms so plain Claude Code is not a straw man

Claude Code facts [F]:
- Auto memory is on by default in local sessions. It lives at `~/.claude/projects/<project>/memory/`, keyed by git repository, with the first 200 lines or 25KB of MEMORY.md loaded at session start. `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` turns it off. https://code.claude.com/docs/en/memory
- `CLAUDE_CODE_PROJECT_DIR_NAME` beside `CLAUDE_CONFIG_DIR` renames that project directory (same page).
- Without `--bare`, `claude -p` "discovers and loads" hooks, skills, auto memory and CLAUDE.md "as an interactive session would". `--bare` skips them all. https://code.claude.com/docs/en/headless
- Harbor gives each trial its own `CLAUDE_CONFIG_DIR` (10-benchmarking.md:46-70).
- The documentation does not say whether Claude writes new memories during a `-p` session. That is checked in G1.

Arm definitions [I]:

| Arm | Payload | Shared conditions |
|---|---|---|
| baseline | Nothing. No plugin and no CLAUDE.md from us. Auto memory on, as shipped. | Same for all arms: Claude Code version, `--model`, effort, `--permission-mode bypassPermissions` in a sandbox, the ask MCP tool, the appended instruction about the ask tool, caps, CPU, RAM and timeouts. `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, a raised `BASH_DEFAULT_TIMEOUT_MS` and a Stop hook that blocks while `background_tasks` is non-empty (p0:docs/design/phase-1-lean-factory.md:88-100, HANDOFF.md:31-35). |
| notes | baseline plus one line in the appended prompt: keep NOTES.md as the record of requirements and decisions, and read it first | as above |
| factory | the frozen factory plugin through `--plugin-dir`, entry point as documented | as above |
| pstack | `pstack@cursor-plugins` at a pinned commit, `/pstack:poteto-mode` as the entry point. The rules file that setup writes is pre-written into the arm's config directory, pinning every role to the shared model (10-benchmarking.md:408-424; pstack-dump.md:33, :46, :384). | as above |

- **One config directory per arm-replicate.** It persists across all 21 sessions of that replicate. It is fresh for each new replicate. It is never the operator's own `~/.claude`, whose global CLAUDE.md and rules would leak into every arm.
- Because auto memory is keyed by repository, each replicate also needs its own repository path or project-directory name, so replicates cannot share memories.
- **Fresh session per request, not `--continue`.**
  - 21 requests would not fit one context: `-p` auto-compacts at a model-tuned size, near 400K on a 1M model (headless page).
  - Real multi-week work spans sessions.
  - The repository and the config directory are the only carriers of state.
  - This is a design choice that critics will name. A "baseline-continue" sensitivity arm costs about $12 per replicate and is listed as an open question.
- **Manipulation check on every session** (10-benchmarking.md:632-659, rule 4). Parse `system/init` and the transcript:
  - factory: the kernel was called;
  - pstack: `poteto-mode` fired and the routed model matches the pin;
  - notes: NOTES.md was read;
  - baseline: no plugin loaded and the memory directory is present.

  Report the activation rate per arm and exclude nothing silently.
- **Interleaving.** Run request N for every replicate of every arm in one randomised batch before request N+1, so drift in model serving or Claude Code hits every arm equally. Resources can move scores by 6 points (10-benchmarking.md:20-34) [F].

## 8. Statistics: 1 vs 3 replicates, allocation, kill rules

Facts:
- The unit is the replicate (06-evaluation.md:111).
- The paper's E2 kill rule: "the lowest factory replicate does not exceed the highest baseline replicate, or the mean gap is under 15 points" (06-evaluation.md:123).
- "Notes within 5 points" is a kill criterion (06-evaluation.md:124).

Calculations: my own exact enumeration of the rank-sum null and a Monte Carlo of 40,000 runs per cell. They are **illustrative**: normal, equal variance, and σ assumed rather than measured. G2 estimates σ.

**One replicate per arm.** The chance the video shows the wrong winner is Φ(-Δ/(σ√2)):

| Δ (points) | σ = 8 | σ = 12 | σ = 16 |
|---|---|---|---|
| 10 | 19% | 28% | 33% |
| 15 | 9% | 19% | 25% |
| 20 | 4% | 12% | 19% |
| 30 | 0.4% | 4% | 9% |

**Exact one-sided rank-sum, α at most 0.05.**
- 3 v 3: only complete separation (U = 0, p = 1/20) is significant.
- 4 v 4: U ≤ 1 (α = .029).
- 5 v 5: U ≤ 4 (α = .048).
- 3 v 6: U ≤ 2 (α = .048).
- 4 v 6: U ≤ 3 (α = .033).
- 3 v 9: U ≤ 4 (α = .050).

| Power (factory n v baseline n) | Δ10 σ8 | Δ15 σ8 | Δ15 σ12 | Δ20 σ12 | Δ30 σ12 | Δ15 σ8, 25% bricked runs |
|---|---|---|---|---|---|---|
| 3 v 3 | .35 | .58 | .35 | .50 | .78 | .28 |
| 4 v 4 | .33 | .61 | .33 | .52 | .83 | .24 |
| 3 v 6 | .45 | .73 | .45 | .65 | .91 | .36 |
| 4 v 6 | .44 | .75 | .44 | .66 | .93 | .31 |
| 3 v 9 | .51 | .80 | .51 | .71 | .95 | .38 |
| 5 v 5 | .54 | .82 | .53 | .74 | .96 | .40 |

"Bricked" means each replicate, in either arm, has a 25% chance of losing 40 points, for example an app that no longer starts. Bimodal retention cuts power sharply.

Consequences [I]:
1. **The paper's E2 kill rule kills real effects.**
   - Its separation clause is the 3 v 3 test. At a true Δ = 15 and σ = 12 it fails about 65% of the time.
   - Its "mean gap under 15" clause fails about half the time when the true gap is exactly 15.
   - Read it as a large-effect screen. Failing it is not evidence of no effect. With 6 baseline replicates, "the lowest factory replicate beats the highest baseline" gets stricter still, so replace it.
2. **Allocate by cost.** A baseline replicate costs about a quarter of a factory replicate (§9). Going from 3 v 3 to 3 v 6 raises power at Δ = 20 and σ = 12 from .50 to .65 for about $36.
   - Pre-register: if G2's baseline σ exceeds 15 points, raise baseline to 9 replicates, about $36 more.
3. **Primary.** Factory vs baseline, one-sided exact rank-sum on R(20), U ≤ 2 for 3 v 6, together with a mean gap of at least 10 points.
   - Secondaries are descriptive: area under R(N); conformance per request; accepted without rework; X3/X4 escalation recall; over-asking on controls; cost per accepted request; and per-request pass^3 across replicates as reliability (10-benchmarking.md:208-216).
   - Code health is scored blind: duplication and erosion.
4. **pstack and notes are descriptive at n = 3.**
   - 3 v 3 two-sided cannot reach p < 0.1.
   - "Notes within 5 points" is below replicate noise: the SE of a 3 v 3 mean difference at σ = 12 is about 9.8 points.
   - Report the curves of every replicate and state the gap with its range.
   - Promoting factory vs pstack to a test takes at least 5 v 5 (about +$160).
5. **The paper's cost kill criterion (06-evaluation.md:126) stays as is.** Cost per accepted request above 2x baseline without a 15-point gain counts against the factory, and it is a deterministic number.

## 9. Cost per arm per replicate and the budget

Facts:
- HARD-51 per-task costs are in §1.
- Prices from the claude-api skill's cached table (cached 2026-11-03; live page not fetched): Sonnet 5.5 $2 / $10 per MTok input / output, cache reads $0.10. Opus 5.5 $4 / $20, cache reads $0.20.
- `total_cost_usd` is a client-side estimate (headless page).
- `--max-budget-usd` stops a run at its cap, background work included (headless page).

The per-PR model [I, a guess, labelled as such]:
- A greenfield PR on a growing repository costs 2-5x a SWE-Pro task, because each fresh session re-reads more code and features touch more files. SWE-Milestone averages 27.4 files [F].
- At Sonnet 5.5, a PR costs about $0.35-0.85 in baseline. In the factory it costs $1.25-3.15 at HARD-51's ratio, or $0.70-1.70 if Phase 1's at-most-2x exit holds.
- Cross-check: Vibe Code Bench builds a whole app in one run for $5.91 (Sonnet 4.6) to $8.69 (Opus 4.6) [F]. A 20-session build that re-reads the repository should cost 1-3x that in baseline, which is consistent.

| Per replicate (intake + 20 PRs, Sonnet 5.5) | Low | Mid | High |
|---|---|---|---|
| baseline | $8 | $12 | $18 |
| notes | $9 | $13 | $20 |
| factory at HARD-51 ratio | $27 | $45 | $66 |
| factory at Phase 1 exit (at most 2x) | $16 | $24 | $36 |
| pstack pinned (unknown, 1-4x baseline) | $8 | $35 | $70 |

| Budget line | Expected | Notes |
|---|---|---|
| Main run: 6 B + 3 N + 3 F + 3 P | ~$350 (range $180-580) | Uses the HARD-51-ratio factory. About $285 if the Phase 1 exit holds. |
| G1 smoke (4 arms, intake + PRs 1-5) | ~$30 | |
| G2 calibration (baseline, 2 replicates of script A) | ~$25 | |
| Reference implementation and hidden tests (agent-built, human-reviewed) | $50-150 | Zero if a human writes them |
| Simulator | ≤ $20 | Short lookups only |
| **Total expected** | **~$520** | |
| **Hard cap** | **$750** | Enforced at three levels: $5 per session (`--max-budget-usd`), $80 per replicate and the global cap. Every truncation is reported per arm. |

Worst case under the caps is 15 x $80 = $1,200, so the global cap binds first. Opus 5.5 for every arm roughly doubles every line, before any change in token use.

Leaner tiers [I]:
- 3 B + 3 N + 3 F + 3 P (all 3 v 3) is about $485 in total.
- Factory vs baseline only, 3 v 6, is about $380.
- Dropping pstack contradicts the v2.0 goals (CONTEXT G5).

## 10. Difficulty rule, fixed before any arm runs [I]

Goal: a project large enough for plain Claude Code to fail (CONTEXT G5), without tuning the test to any one arm.

- **D1 Solvable.** The reference passes 100% of hidden tests at every N on its own history, and the §4 able-to-fail, mutation and flake rules hold.
- **D2 Each request fair on its own (SR mode, script A, baseline only).**
  - Given the reference state at N-1, baseline's single-session conformance averages at least 70% across requests.
  - A request that baseline fails in all 3 SR tries is rewritten from the blueprint.
  - Dropping requests that are too hard on their own is conservative: it can only help baseline.
- **D3 Headroom (G2, script A, baseline only).** Mean baseline R(20) must lie in [30%, 85%].
  - If it is above 85%, raise blueprint-level interaction density (more cross-feature requests) for script B.
  - If it is below 30%, lower it.
  - At most 2 calibration rounds, all disclosed. The factory and pstack never run on a calibration round.
  - Do not keep or drop individual requests because baseline failed them in MT mode. Selecting on one arm's failures biases against that arm.
- **D4 Planted minimums:**
  - 6 X1, 1 X3, 2 X4, 1 requirement change, 1 bug report, 3 controls;
  - at least 30% cross-feature tests;
  - data-survival tests for every stored entity.
- **D5 No re-roll.** After the main run starts, nothing about script, tests, scoring or caps changes. If plain Claude Code does not fail, or the factory loses, that result is published.

## 11. Freeze order and smoke gate [I]

**F0 freeze**, before G1, with hashes published:
- factory commit, pstack commit and the pinned rules file;
- Claude Code version, model ID and effort;
- runner and scorer commit;
- environment variables;
- the sealed hashes of script B, its tests and its answer bank.

A factory change after F0 forces a new F0 and a rerun of G1. Script B stays unseen, so the main run stays valid. Every change is logged as a deviation.

**G0, no model spend.** All must hold:

| Check | Pass condition |
|---|---|
| Reference vs hidden suite (A and B) | 100% at every N; at least 60% of mutants killed per request; 0 flakes in 10 reruns |
| Runner dry run with an "oracle agent" that applies reference diffs | R(N) = 100% at every N; costs, asks and merges accounted correctly |
| Simulator repeatability | 19/20 identical answers to paraphrased questions per planted point; "your call" for 10/10 off-bank questions |
| Hidden suite runtime | 5 minutes or less per N, so it fits the interleaved schedule |
| Capture pipeline | asciicast, stream-json, Playwright trace and video files produced and replayable |

**G1 smoke.** Script A, intake plus requests 1-5, 1 replicate per arm: 24 sessions, about $30. All must hold:

| Check | Pass condition |
|---|---|
| Stack loaded and used (manipulation check) | 100% of sessions |
| Same model and Claude Code version in every `system/init` | 100% |
| Sessions ending with background work still running | 0 |
| Timeouts, emulation or non-native images | 0 |
| Ask tool reachable and logged in every arm | 100% |
| Auto memory directory written by baseline (documents `-p` behaviour) | Recorded either way, then pre-registered as a fact |
| App starts and the hidden suite runs on every arm's build | 100% |
| Session cost within cap; projected main run within the $750 cap | Yes |

**G2 calibration.** Baseline only, 2 replicates of the full script A, about $25:
- D2 and D3 windows hold;
- σ of R(20) is estimated, and the §8 allocation rule is applied;
- the projected total stays under the cap.

Passing G0-G2 is the only route to the main run. A failed gate is fixed and rerun at most twice, then the run stops and the failure is reported.

## 12. Video: capture everything, decide nothing after

Tools [F]:
- asciinema `rec -c` records a command, with an idle time limit (https://docs.asciinema.org/manual/cli/quick-start/).
- asciicast v3 has output, input, marker, resize and exit events, and an `idle_time_limit` header (https://docs.asciinema.org/manual/asciicast/v3/).
- agg renders GIFs with `--speed` and `--idle-time-limit`, default 5 s (https://docs.asciinema.org/manual/agg/usage/).
- Playwright `video` has the modes off, on, retain-on-failure and on-first-retry, plus action annotations (https://playwright.dev/docs/videos).
- Playwright traces have the modes on, retain-on-failure and on-first-retry. "on" is described as performance heavy (https://playwright.dev/docs/trace-viewer).
- VHS replays scripted `.tape` files (https://github.com/charmbracelet/vhs). It suits re-enactments, not live capture.

Rules [I]:
1. **Score headless, film from logs.** Scoring runs use `claude -p --output-format stream-json`. The terminal footage is an asciinema recording of each session plus a transcript replayer that renders stream-json, labelled as a replay. No interactive re-runs for the camera.
2. **App footage is one fixed Playwright tour.** The same script, seed data, fake clock and viewport run against every arm's app at PRs 5, 10, 15 and 20, with `video: 'on'`, action annotations and a full trace. The tour runs outside scoring, so the trace cost does not matter. Hidden-suite runs keep `retain-on-failure` traces as evidence.
3. **Which replicate.** Pre-register the median replicate per arm by R(20), with ties going to the lower index. Always show the grid of every replicate's retention curve. Label any clip from another replicate.
4. **Same treatment.** The same speed factor and idle limit for every arm, and cuts only at runner markers (request start, ask, merge, suite result) that are the same for all arms. Overlays come from logs only: wall clock, `total_cost_usd`, hidden tests passing and asks.
5. **Show the factory's failures and its cost** in the same cut.
6. **What the video may say about pstack and notes.** At 3 v 3 they are descriptive (§8). The video shows every replicate's curve and states the gap with its range. It may not say "beats pstack" or "beats a notes file" unless a pre-registered 5 v 5 test (about +$160) passes.
7. **Publish** the asciicasts, stream-json, Playwright traces and videos, each arm's repository and PR history, runner logs, the pre-registration and the deviation log. VHS only for intros, labelled as re-enactments.

## 13. Pre-registration contents [I]

- The commit and timestamp of a public pre-registration file.
- Hashes of script B, the hidden tests, the answer bank and the contract; their contents stay sealed until the run ends.
- Arms and payloads (§7), including the config-directory and auto-memory policy and the appended prompt text, verbatim.
- Model, effort, Claude Code version, the pstack commit and rules file, and the factory commit.
- Allocation (3/3/3/6), the σ rule for extending baseline, and the randomised interleaving.
- Primary endpoint, test, α and minimum gap. Secondaries are descriptive.
- Caps and truncation scoring: over-cap means no PR and failed tests.
- The infra-failure rerun rule: only listed infrastructure errors, at most 1 rerun per session, applied the same to every arm, and every rerun reported.
- Escalation and over-asking rubrics, the blinded slop scoring and the video selection rule.
- The difficulty rule D1-D5 and the gate thresholds.
- The deviation log.
- The statement that any result will be published.

## 14. Critique of the reported Orchestrator design

All of it is reported in CONTEXT:47. None of it is in git or on this disk, so every element is [U].

| Element (as reported) | Assessment |
|---|---|
| Two arms: plain Claude Code vs factory | [F] A pstack comparison is a high-priority goal (CONTEXT G5), and the paper's own E2 kill criteria need a notes arm (06-evaluation.md:124). [I] EvoCode's 2.4x document-driven signal makes the notes arm the cheapest way to tell "structure" from "a file of notes". Add both. |
| 12 scripted PRs, 9-PR fallback | [F] The goal is about 20 (CONTEXT G5). EvoCode's MT@4 is still falling at round 10. [I] 12 PRs probably show decay, but 9 is short of the horizon where plain agents degrade most. Use 20 and keep 12 only as a budget fallback. |
| Requirement change, contradiction, destructive migration | [I] Right content, matching the paper. Add production data that persists across PRs, or the migration cannot destroy anything observable. Add a second irreversible point so one lucky miss cannot decide X4. |
| 248-258 hidden tests | [I] Good density, about 20 per PR. Who wrote them is a question to answer, not a fault: if the session that designed the script or the factory wrote them, ruling 7 (HANDOFF.md:50) applies. Ask for authorship, the reference implementation, mutation and flake results. |
| Python issue tracker | [I] Familiar and demoable if it has a browser UI, and whether it does is unknown. Weaker failure surface than booking (§6). A fine fallback. |
| ~$92 + $30 Phase 1 check | [I] At the §9 rates, one 12-PR replicate pair (baseline plus factory) costs about $20-50. So $92 buys 2-4 pairs at most, with nothing left for pstack, a notes arm, calibration or the reference implementation. If it funds one replicate per arm, that replicate shows the wrong winner 9-25% of the time at a 15-point effect (§8). Enough for a pilot, not for the claim. |
| Freeze hash debe01ad, re-registered after sign-off | [I] Re-registering is fine if it happened before any arm data and is logged with a diff. It is fatal if it happened after a smoke run that showed results. The hash cannot be checked here. Publish it with a public timestamp and the script B hash. |
| inspiration-log.md, patterns.md with 10 pre-registered slop kinds | [I] Useful as secondary metrics if scored automatically or by a judge blind to the arm. Keep them out of the primary. |
| Missing, as far as reported | Ask-channel parity and answer budget; model pinning across arms; the auto-memory and config-directory policy; background work at exit; the manipulation check; replicates and a power statement; interleaving; the video selection rule; a sealed second script. |

## 15. Risks that would make the run worthless

| Risk | Evidence | Control |
|---|---|---|
| A stack does not load or is not used | [F] Harbor's per-trial config directory drops user-scope installs (10-benchmarking.md:67-70); `--bare` strips every stack (:713) | Manipulation check at 100% (G1) |
| Different models per arm | [F] pstack defaults to Opus 5.5 xhigh plus a Fable / Opus / Gemini panel (pstack-dump.md:46) | Pinned rules file; check the model in every init event |
| Sessions end with work still running, or time out | [F] HARD-51: 4 factory timeouts, verifier left in the background (HANDOFF.md:24-25); pstack Task calls default to `run_in_background: true` (pstack-dump.md:384) | Disable background tasks, Stop hook, G1 condition of 0 |
| Emulation or slow builds decide the outcome | [F] flipt-3d5a: a 31-minute cold build under emulation (HANDOFF.md:25) | Native images, the same resources for every arm |
| Naming mismatch instead of building | [F] ansible-de5858 (HANDOFF.md:26) | Pinned contract with accessible names |
| Tests or answers biased toward one arm | [F] Frozen examples written by the implementing agent (HANDOFF.md:26) | Independent author, sealed script B, mutation validation |
| Simulator leaks or contradicts itself | [F] ICAE-Bench's grounding rule | Answer bank, verbatim answers, repeatability gate, 10% audit |
| Script tuned to the factory (Texas sharpshooter) | [F] 06-evaluation.md:136 | Script A for development, script B sealed |
| Floor or ceiling | [F] EvoCode MT@4 7.7% at round 10 | D3 window on baseline |
| Flaky browser tests | [I] | Fake clock, seeds, 0/10 flakes, 5/5 rule for concurrency |
| Version or serving drift mid-run | [F] Resources moved scores by 6 points (10-benchmarking.md:20-34) | Pinned versions, randomised interleaving |
| Auto memory shared across replicates, or the operator's own `~/.claude` leaking in | [F] Memory is keyed by repository (memory docs); this machine has global rules | A config directory and a repository path per replicate |
| Baseline handicapped (straw man) | [I] Wiping auto memory, or rules only the factory gets, would make the comparison unfair | §7 shared conditions; auto memory kept on as shipped |
| Cost runaway | [F] Factory p90 $0.91 per SWE-Pro task, max $1.40 (§1) | Three-level caps, truncations reported |
| Network access to outside help | [F] 17 HARD-51 trials flagged by the network audit (summary.md:16) | Model API only; network audit on every session |
| Runner bugs | [I] | Oracle-agent dry run (G0) |
| Cherry-picked video | [I] | Selection rule fixed in advance; all curves shown; raw artifacts published |
| Underpowered claim read as proof | [I] | §8 numbers in the write-up; "not shown" is not "no effect" |
| Factory not ready | [F] No Phase 1 rerun result is in git (`origin/cursor/phase1-lean-factory-8c8c:bench/swe-pro/results/phase1/` has only `ids.txt`); the last measured state is 3.6x cost with 4 timeouts (p0:docs/design/phase-1-lean-factory.md:162) | Precondition in §0 |

## 16. Open questions

1. Has the Phase 1 lean factory (`origin/cursor/phase1-lean-factory-8c8c`, CONTEXT:46) met its exit of cost at most 2x and zero timeouts? If not, should the showcase wait?
2. Which model should every arm use: Sonnet 5.5, matching the HARD-51 cost data, or Opus 5.5, which is about 2x the cost?
3. Does `/pstack:poteto-mode` run end to end under `claude -p` with the rules file pre-written into an isolated config directory? This is untested (10-benchmarking.md:408-424).
4. Does auto memory write new memories in `-p` sessions? Loading is documented; writing is not explicit.
5. Add a "baseline-continue" sensitivity arm (one `--continue` conversation for all 20 requests, about $12 per replicate) to pre-empt the straw-man critique?
6. Who writes the reference implementation and the hidden tests: a human, or a different model family under human review? Who holds script B?
7. Is the budget real API spend or subscription usage? `total_cost_usd` is an estimate either way.
8. Stack choice: Python/FastAPI as the Orchestrator chose, or TypeScript? Pick the stack the factory's checks support best, then pin it for every arm.
9. Where are the Orchestrator's artifacts (inspiration-log.md, patterns.md, the debe01ad freeze) so they can be checked and reused?
10. Is a "factory beats pstack" claim on video worth about $160 more for 5 v 5 on that contrast? At 3 v 3 only U = 0 rejects, and power is about .35 at a 15-point gap (§8).

## 17. Sources not reached

- The Orchestrator's artifacts: not in git or on disk (CONTEXT:47).
- docs.asciinema.org/manual/cli/usage/: 404. The quick-start page was used instead.
- The pstack talk (youtu.be/O_zcc6Xl12g): unreachable per HANDOFF.md:67.
- The live pricing page was not fetched. Prices come from the claude-api skill's table, cached 2026-11-03.
- Most arXiv sources were read at abstract level. EvoCode-Bench and Vibe Code Bench were read in HTML for their tables.
