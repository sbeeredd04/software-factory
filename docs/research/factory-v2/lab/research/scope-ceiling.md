# Scope ceiling: does one agent session lose reliability as the job grows, and what restores it?

Date 2026-12-13. Status: literature review, a formal model and draft predictions. Nothing in section 7 has run.
Lab paths are relative to `docs/research/factory-v2/lab/`.

**Citation rules.** Every web source was fetched through a tool that summarises the page. Figures and quotes
from it are marked **(via summary)** unless they were re-fetched and returned verbatim, marked **(verbatim)**.
Items marked **(abstract only)** come from the arXiv abstract page; **(unverified)** means only a search
snippet or a secondary site gave the figure, and it must not be reused without a direct read.

## 1. Answer in brief

- Every bench the lab built so far fits inside one session. B1 (16 tickets on an 8,233-line seed, 380 hidden
  tests) ran in one session of 11 to 16 minutes per trial, with 47 of 48 tickets passing at final
  (`experiments/backlog-autonomy/RESULTS-B1-GATE.md`). A bench that one session finishes cannot show a
  scope ceiling, because no state ever has to cross a session boundary.
- The literature agrees on one thing: on chained work where each step builds on the agent's own earlier
  output, success falls along the chain. In FeatureArc the fall is driven mostly by **defects that escape a
  step and are inherited**, not by later steps being harder, and agents rarely notice an inherited defect.
- Context-length studies show retrieval and reasoning degrade with input length, but the long-running
  simulation evidence does not tie failures to the moment the context fills. The scope argument therefore
  rests on error inheritance and missed self-checks more than on context size alone.
- What restores reliability, in every source that reports it: external state the next session can read
  (feature list, progress notes, git), one feature at a time, and a check the worker cannot skip that runs
  against the whole feature set. The evidence that this *raises* success is case reports without a
  baseline arm, plus one memory-layer paper. It has not been measured on coding backlogs.
- Formal consequence (section 5): with per-feature escape rate e, inherited-defect repair rate c and
  regression rate r, the expected correct fraction of an n-feature job falls with n unless c stays high and
  r stays low. A harness changes e, c and r, not the model. The prediction is a scaling curve, and the
  lab can test it with a backlog ladder whose smallest rung is B1.

## 2. What the lab already knows

| Bench | Scope | Baseline result | Source |
|---|---|---|---|
| Single tickets, HARD-51 | one issue in a large repo | 38 of 46 valid trials resolved | `experiments/backlog-autonomy/HYPOTHESIS.md` (section 1) |
| H19b product builds | 5 sessions, about 17 features | 1,305 of 1,305 hidden tests, 0 regressions | `experiments/trusted-throughput/H19B-SATURATION.md` |
| B1 backlog | 16 tickets, 8,233-line seed | 47 of 48 at final; 41 of 48 passing at claim time; 6 of the 7 broken claims repaired later in the same session | `experiments/backlog-autonomy/RESULTS-B1-GATE.md` |

Two readings follow. First, baseline's in-session self-repair is strong at this scope (6 of 7). Second,
the B1 harness allowed 6 sessions and baseline used 1, so session handoff, compaction and cross-session
state were never exercised. The scope question is untested in this lab, not answered.

## 3. Evidence that reliability falls with scope

### 3.1 Time horizon (human-time scale)

| Source | Finding | Notes |
|---|---|---|
| Kwa et al. (METR), "Measuring AI Ability to Complete Long Tasks", [arXiv 2503.14499](https://arxiv.org/html/2503.14499) | Success falls with the log of human task time: R² about 0.80 (section 2.3); 50% horizon doubled every 207 days, 95% CI 166 to 240 (section 3.2); 80% horizons are 4 to 6x shorter than 50% horizons (section 3.2.1); models do worse on "messier" tasks at equal length (section 4, Figure 12) (via summary) | Abstract gives Claude 3.7 Sonnet "around 50 minutes"; the METR blog says "approximately one hour" |
| METR blog, 2025-03-19, [metr.org](https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/) | "almost 100% success rate on tasks taking humans less than 4 minutes", under 10% on tasks over about 4 hours (via summary) | 2025 models; not a statement about current models |
| METR note, 2026-01-22, [metr.org/notes](https://metr.org/notes/2026-01-22-time-horizon-limitations/) | Claude Opus 4.5 50% horizon about 4 h 49 min, 95% CI about 1 h 49 min to 20 h 25 min. "Time horizon is not the length of time AIs can work independently." "A 50% time horizon of X hours does not mean we can delegate tasks under X hours to AIs." Tasks are self-contained, unlike months-long work (via summary) | Opus 4.5 80% horizon of 27 min: METR post on X, **unverified** (not fetched). Time Horizon 1.1 values (about 4.9 h / 49 min): secondary site, **unverified** |
| METR time-horizons page, [metr.org/time-horizons](https://metr.org/time-horizons/) | Page "is no longer actively updated"; latest entries to May 2026; "Measurements above 16 hrs are unreliable with our current task suite" (via summary) | No public measurement covers month-scale work |
| Ord, "Is there a half-life for the success rates of AI agents?", [arXiv 2505.05115](https://arxiv.org/abs/2505.05115), [essay](https://www.tobyord.com/writing/half-life) | A constant hazard per minute of human time fits METR's curve; failure comes from "increasingly large sets of subtasks where failing any one fails the task"; under it the 80% horizon is about 1/3 of the 50% horizon and the 99% horizon about 1/70 (via summary) | Ord's own update: agents "probably don't obey a constant hazard rate" (Weibull fits with shape below 1) |
| "Within-task hazards of AI agents", [arXiv 2611.32415](https://arxiv.org/html/2611.32415) | The horizon curve alone cannot tell constant from declining hazard. Paired runs of the same instance at two lengths: asking for twice as many steps lowered accuracy on the **shared early steps** in all four experiments, by 0.095 to 0.315 (Table 2) (via summary) | Small open models (Qwen3-8B, gpt-oss-20b) on list tasks, not coding agents |

Use with care: METR's unit is the time a skilled human needs, at 50% reliability. Mapping it to agent wall time
or to ticket counts needs a conversion the lab has not measured. B1 took the agent 11 to 16 minutes; its human
time is unknown.

### 3.2 Context length

| Source | Finding | Notes |
|---|---|---|
| Chroma, "Context Rot", [trychroma.com](https://www.trychroma.com/research/context-rot) | 18 models; performance "grows increasingly unreliable as input length grows"; even one distractor lowers accuracy and the effect grows with length; LongMemEval focused prompts (about 300 tokens) beat full prompts (about 113k tokens) for every model (via summary) | Retrieval and simple reasoning, not agent work |
| RULER, [arXiv 2404.06654](https://arxiv.org/html/2404.06654) | 17 models; "only half of them can maintain satisfactory performance at the length of 32K" (abstract); effective length well below claimed (GPT-4 claimed 128K, effective 64K; Table 3) (via summary) | 2024 models |
| NoLiMa, [arXiv 2502.05167](https://arxiv.org/abs/2502.05167) | 13 models; at 32K, 11 fall below 50% of their short-context scores; GPT-4o from 99.3% to 69.7% (abstract only) | 2025 models |
| Anthropic, "Effective context engineering for AI agents", [anthropic.com](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | Context is a finite "attention budget"; long-horizon techniques are compaction, structured note-taking (a NOTES.md file) and sub-agents with clean context (via summary) | Design guidance, no measurements |

### 3.3 Chained and long-horizon coding work

| Source | Setup | Finding |
|---|---|---|
| FeatureArc, [arXiv 2610.37434](https://arxiv.org/html/2610.37434) | 10 agents, 73 tasks of 2 to 10 stages, "one persistent session and workspace without external test feedback or rollback" | Pooled success "falls from 62.7% at the first stage to 28.5% when the whole feature is tested on the final code" (verbatim). Chain pass 44.4% at 2 stages, 1.5% at 5 or more (section III-G). Next-stage success 70.2% after a passed stage vs 22.6% after a failed one (verbatim, section V-B; the 70.2% matching Multi-step SWE's figure was confirmed separately in each paper). Among runs with all earlier stages passed, later stages pass 66.6% to 77.7% with no downward trend. 72.9% of failed later stages involve inherited defects. "in 94.9% of the stages that follow a failed stage, the agent never notices the error" (verbatim) |
| Multi-step SWE, [arXiv 2611.07166](https://arxiv.org/html/2611.07166) | 69 chains of 5 to 15 dependent steps, 9 models | Best solve rate 18.5%; 38 of 69 tasks unsolved by any model (abstract). On-track rollouts for Claude Opus 5.5 fall "54.7% in the first fifth of the steps to 19.2% in the last fifth" (verbatim). "a step that follows a passed step is passed 70.2% of the time, compared with 14.1% for a step that follows a failed step" (verbatim, section 3.2). In 52% of failed steps the agent reports completion naming no shortfall (section 3.3, via summary) |
| SWE-EVO, [arXiv 2512.18470](https://arxiv.org/html/2512.18470v5) | 48 release-sized tasks, about 21 files and 874 tests each | GPT-5.4 25% resolved (abstract, v6); GPT-5.2 72.80% on SWE-bench Verified. Stronger models fail mainly on instruction following (section 4.3.1, via summary). No curve by task size |
| NL2Repo-Bench, [arXiv 2512.12730](https://arxiv.org/html/2512.12730v2) | 104 tasks: build a library from one requirements document | Best overall 40.2% average test pass (Claude Code with Sonnet 4.5, Table 3); by size of the original repository 51.8% (at most 1,500 LOC), 44.5% (1,500 to 4,000), 25.1% (at least 4,000). Names "premature termination" and "loss of global coherence" (via summary). The paper is inconsistent: abstract "below 40%", conclusion 39.6%, and 3 vs 5 fully passing repos between Table 3 and the text |
| SWE-Chain, [arXiv 2605.14415](https://arxiv.org/abs/2605.14415) | 12 chains, 155 version transitions, each step on the agent's prior code | 44.8% resolving on average; best Claude Code with Opus 4.7 60.8%; agents "struggle ... without breaking existing functionality" (abstract only) |
| EvoWeb, [arXiv 2610.16402](https://arxiv.org/abs/2610.16402) | 320 cumulative requests over 32 web apps | Later requests with deeper dependencies are solved less accurately; runtime errors grow over successive requests (abstract only; HTML returned 404) |
| Commit0, [arXiv 2412.01769](https://arxiv.org/abs/2412.01769) | Rebuild whole libraries from specs | "none can yet fully reproduce full libraries"; feedback helps (abstract). Percentages **unverified** (search snippet) |

### 3.4 Long-running simulations

| Source | Finding |
|---|---|
| Vending-Bench, [arXiv 2502.15840](https://arxiv.org/html/2502.15840) | Runs of up to 2,000 messages, about 25M tokens; "very high variance" over 5 runs per model; derailment ("meltdown" loops, misread delivery schedules). Correlation between days until sales stop and days until memory full is 0.167; larger memory did worse (section 3.5.2, 3.6) (via summary) |
| Andon Labs, Vending-Bench 2, [andonlabs.com](https://andonlabs.com/evals/vending-bench-2) | One simulated year from 500 USD; top models about 15,500 to 16,800 USD against a stated good-strategy estimate of about 63k; top models show "no signs of performance degradation" in tool use over the year (via summary; page undated) |

## 4. What restores reliability, and how strong that evidence is

| Source | Type | What it does | Evidence |
|---|---|---|---|
| Anthropic, "Effective harnesses for long-running agents", [anthropic.com](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | case report | Initializer writes a JSON feature list (over 200 features, each starting failing, a `passes` field), `claude-progress.txt`, `init.sh`, a git repo. Later sessions do one feature at a time, test end to end, commit. Failure modes it targets: declaring the project done early, marking features done prematurely, leaving bugs or undocumented progress. "compaction isn't sufficient" (via summary) | No n, no scores, no baseline arm |
| Rajasekaran, "Harness design for long-running apps", [anthropic.com](https://www.anthropic.com/engineering/harness-design-long-running-apps) | case report | Planner, generator, separate evaluator. "agents reliably skew positive when grading their own work". Solo 20 min and 9 USD vs harness 6 h and 200 USD, quality difference "immediately apparent". Resets dropped for Opus 4.5, sprints for Opus 4.6; planner and evaluator kept (via summary) | n=1 per condition, judged by the author |
| Anthropic, C compiler built by parallel agents (title not checked), [anthropic.com](https://www.anthropic.com/engineering/building-c-compiler) | case report | 16 agents, about 2,000 sessions, about 20,000 USD, about 100,000 lines over two weeks. State in the repo (READMEs, progress files, task-lock files). "the task verifier is nearly perfect, otherwise Claude will solve the wrong problem". Late in the run new features often broke old ones until CI blocked breaking commits; GCC used as an oracle (via summary) | n=1; shows the regression failure and the gate that fixed it |
| Cursor, scaling agents post (title not checked), [cursor.com](https://cursor.com/blog/scaling-agents) | case report | Hundreds of agents for about a week, over 1M lines. Flat coordination failed (locks, risk-averse small changes); planner, worker and judge worked better; "periodic fresh starts" still needed against drift (via summary) | No correctness measurement beyond CI |
| Recuris, [arXiv 2608.24876](https://arxiv.org/abs/2608.24876) | controlled | Working-memory layer that tracks task progress: gains in 35 of 37 model-benchmark pairs; the advantage "widens as the interaction horizon grows", up to +32.2 points on the longest tasks (abstract only) | Not coding backlogs |
| MemoryArena, [arXiv 2602.16313](https://arxiv.org/abs/2602.16313) | controlled | Agents near saturation on long-context memory benchmarks "perform poorly in our agentic setting" (abstract only). The claim that external memory did not consistently beat full history is **unverified** (search summary) | Counter-evidence on memory layers |

The negative half of the argument (single sessions decay on chained work) has controlled evidence. The
positive half (a harness with external state and enforced checks restores reliability) has only case
reports and one non-coding memory paper. FeatureArc, the cleanest chained-coding source, ran with no test
feedback and no rollback, so it shows the condition a harness removes but does not measure the harness.

## 5. Formal model

**Setup.** A job is an ordered list of n features. Each feature is built on the code the earlier features left.
At each step the code is either *on track* (no undetected defect) or *off track*. Four parameters, each
measurable per arm:

| Symbol | Meaning | Reference value |
|---|---|---|
| e | chance that a feature built from on-track code ships with a defect no check catches | B1: 1 of 48 at final (about 0.02) |
| b | chance a feature passes when built on off-track code | FeatureArc 0.226, Multi-step SWE 0.141 |
| c | chance per feature that an inherited defect is found and repaired | B1: 6 of 7 claim-time breaks repaired by the end of the session (an end-of-session rate, and claim-time breaks are an upper bound, so 0.86 overstates per-feature c); FeatureArc: about 0.05 (94.9% never noticed) |
| r | chance per later feature that it breaks an earlier passing feature and nothing catches it | B1: 0 regressions in 3 trials; C compiler: frequent near the end until CI gated commits |

Let o_k be the chance the code is on track before feature k (o_1 = 1). Then
`P(feature k passes) = o_k(1 - e) + (1 - o_k) b` and `o_{k+1} = o_k(1 - e) + (1 - o_k) c`.
The reliable horizon H of a session is its expected on-track length, about 1/e features (measured as the index of the
first escaped defect); the job width W is n. W >> H is the regime where the terms below matter. A feature that passes survives to the end with chance `(1 - r)^(n - k)`. The expected correct-shipped fraction
is `F(n) = (1/n) Σ_k P(pass_k)(1 - r)^(n - k)`.

**Why independent errors are not enough.** If features failed independently with chance p, P(all n correct) =
p^n would fall fast (0.98^256 is under 0.01), but the expected *fraction* correct would stay p at every n.
So a fully correct month of work is the wrong target, and a falling correct fraction needs dependence:
inheritance (b well below 1 - e, c low) or regressions (r > 0). The sources in 3.3 measure exactly that
dependence. Two targets are kept apart below: the correct fraction F(n), and P(job fully correct).

**How scope enters.** In one session, scope can raise e (more context, the paired-length result in 2611.32415),
lower c (more features to re-check, and an agent that grades its own work leniently), and raise r (more
features a change can break, and no suite of all of them). B1 shows c high and r = 0 at n = 16; the
hypothesis is that r rises and c falls as n grows. That is the whole claim, and it is testable.

**What a harness changes.** A per-feature checkpoint with an independent check of detection rate d, run against
the whole feature map, and with rollback to the last good commit:
- escapes become `e(1 - d)`, and e stays at its small-scope value because each feature gets a fresh context
  that loads the feature list and progress file rather than the whole history;
- inherited defects are found at the next checkpoint, so c rises to `1 - (1 - c)(1 - d)`;
- regressions are caught by the feature-map suite, so r becomes `r(1 - d)`.
Compounding is reset at every checkpoint: the job becomes n short jobs that each start on track.

**Illustration** (parameters chosen, not measured; b = 0.2; each harness row is derived from row 5 with
`e' = e(1 - d)`, `c' = 1 - (1 - c)(1 - d)`, `r' = r(1 - d)`):

| Arm | e | c | r | F(16) | F(64) | F(256) | F(1024) |
|---|---|---|---|---|---|---|---|
| Baseline as measured on B1 (no regressions) | 0.02 | 0.86 | 0 | 0.96 | 0.96 | 0.96 | 0.96 |
| Baseline, B1 repair, regressions appear | 0.02 | 0.86 | 0.002 | 0.95 | 0.90 | 0.75 | 0.41 |
| Baseline, repair falls to 0.30 | 0.02 | 0.3 | 0 | 0.94 | 0.93 | 0.93 | 0.93 |
| Baseline, FeatureArc-like repair | 0.02 | 0.05 | 0 | 0.89 | 0.81 | 0.77 | 0.76 |
| Baseline, FeatureArc-like repair and regressions | 0.02 | 0.05 | 0.005 | 0.86 | 0.69 | 0.43 | 0.15 |
| Harness on row 5, weak check (d = 0.5) | 0.01 | 0.525 | 0.0025 | 0.96 | 0.90 | 0.72 | 0.35 |
| Harness on row 5, strong check (d = 0.9) | 0.002 | 0.905 | 0.0005 | 0.99 | 0.98 | 0.94 | 0.78 |

P(no defect ever escapes), a lower bound on the whole job being correct, is `(1 - e)^n`: at e = 0.02 it is
0.72, 0.27 and 0.006 for n = 16, 64 and 256; at e = 0.01 it is 0.85, 0.53 and 0.08; at e = 0.002 it is 0.97,
0.88 and 0.60.

Readings.
- Row 1 is the null. With B1's measured values (no regressions) the fraction stays flat near 0.96 at every n:
  no scope ceiling. The model does not predict a ceiling by itself; it predicts one only if a parameter moves.
- Inheritance alone (rows 3 and 4, r = 0) lowers the level but not the slope much: the chain settles into a
  steady mix of on-track and off-track features within a few dozen features.
- The decline with n comes from regressions. Each feature is exposed to every later one, so even r = 0.002
  (row 2) takes B1-level baseline from 0.95 at 16 to 0.41 at 1,024. The C compiler run hit this failure.
- A check's value is its detection rate on the whole feature map. A weak check (d = 0.5) recovers part of row 5;
  a strong one keeps the fraction above 0.9 to 256 features, and residual regressions still erode it at 1,024.
- So the lab's test reduces to two questions: does baseline's per-feature regression rate (and its escape and
  repair rates) stay at B1 levels as the backlog grows, and how high is the harness check's detection rate?

**Horizon arithmetic.** Under Ord's constant hazard, success at length t is `2^(-t/T50)`. With T50 about 4.8
human-hours (Opus 4.5, TH1.0), a job of 160 human-hours has success about 2^-33. A declining hazard (Weibull
shape below 1) makes this far less severe, and the 2611.32415 result says the curve cannot settle which.
Decomposition into units near the 80% horizon, each verified and retried, turns one long product into many
short ones; retries help only if failures of the same unit are not strongly correlated, which is unmeasured.

## 6. Counter-evidence and limits

- **Context fill does not explain long-run failure** in Vending-Bench (correlation 0.167; larger memory did worse), and
  Vending-Bench 2 reports no degradation over a year for top models. Context rot is real for retrieval but is
  not shown to drive agent failure.
- **Models absorb harness parts.** Rajasekaran dropped resets and sprints as models improved; Anthropic's
  long-running harness posts predate the model the lab uses. Structure that helps one model may not help the next
  (`research/rails-vs-resources.md`).
- **Baseline is not stateless.** Claude Code compacts, keeps git history and can write its own notes. The test
  is whether *enforced* external state and an *independent* check add anything beyond what it does unprompted.
- **The harness evidence is anecdotal.** No source runs a harness and a single session on the same backlog with
  hidden tests. The C compiler and Cursor runs show scale is reachable with a harness, not that it beats a
  single agent on correctness.
- **Benchmark mismatch.** FeatureArc, Multi-step SWE and SWE-EVO use harder, real-repo tasks, mostly other
  models, and no feedback. B1-like synthetic tickets may stay easy at any length.

## 7. Testable predictions: the backlog ladder

**Design.** One seed and a ticket generator give backlogs of N = 16, 64 and 256 tickets (1,024 only if 256
separates the arms and the budget allows). The first 16 tickets at every rung are B1's tickets, so early-ticket
accuracy can be compared paired across rungs, as in 2611.32415. Ticket mix, no-restating and discoverability
lints, hidden tests, claim points, the no-human protocol and per-session checkpoint grading follow
`experiments/backlog-autonomy/HYPOTHESIS.md` section 2. Session and cost caps scale with N, and no trial may
end with tickets never attempted (else void, as in the B1 gate).

**Arms.** (1) Baseline: plain Claude Code, the B1 continuation loop. (2) State only: same, plus an enforced
feature list and progress file that each session must read and update. (3) Harness: fresh session per ticket,
the same state files, an independent verifier that runs the whole feature-map suite at each checkpoint, and
rollback of a failing ticket. Arm 2 separates external state from verification.

**Measured per arm and rung:** correct-shipped fraction at final and at claim time; regressions per 100
tickets; e, b, c and r estimated from checkpoint grading; index of the first escaped defect (on-track length);
cost and wall time.

**Predictions.**
- **S1.** Baseline's correct-shipped fraction at final falls with N: the slope of per-ticket correctness on
  log2 N is below 0 with a 95% interval that excludes 0 (ticket bootstrap, checked by a trial-level permutation).
- **S2.** The harness falls more slowly: the arm-by-log2 N interaction favours the harness, and at the largest
  rung the harness leads baseline by at least 10 points with an interval clear of 0.
- **S3.** At N = 16 the arms are within 5 points, reproducing B1.
- **S4 (mechanism).** Baseline's regressions per 100 tickets rise with N (the model's main driver of the slope),
  and its repair rate c falls with N.
  Baseline's chance of passing a ticket after a failed one is below its chance after a passed one, and the
  harness narrows that gap.
- **S5 (paired prefix).** Baseline's accuracy on the shared first 16 tickets, graded at their claim points, is
  lower at N = 256 than at N = 16. The harness shows no such drop.
- **S6.** If arm 2 matches arm 3, external state carries the effect and the independent check adds nothing; if
  arm 2 matches arm 1, the check carries it.

**Null and stop rule.** If baseline's final correct fraction at the largest affordable rung is at least 0.95
with under 1 regression per 100 tickets, the scope ceiling does not exist at reachable scale and the factory's
case cannot rest on scope. That is a fourth saturated design, and it goes to the director with a
recommendation under the three-null-iterations rule.

**Cost (estimate, unmeasured).** B1 baseline cost 2.11 to 2.77 USD for 16 tickets, about 0.15 USD per ticket.
If cost grows linearly, a 256-ticket baseline trial is about 40 USD; growth is likely faster, and the harness
arm costs more (the HARD-51 factory arm was about 3.6x baseline). A 3-arm, 3-rung, 3-trial pilot at 256 is
the cost driver; run the 64 rung first, and go to 256 only if S1 shows a slope there.

## 8. Not covered

- How the agent decides when a human is needed is outside this note; the ladder keeps the H40 no-human protocol
  and scores stated assumptions as a secondary outcome.
- No source gives a human-time size for B1, so B1 cannot be placed on METR's horizon scale.
- Sources not read in full: the METR X posts, the Time Horizon 1.1 data file, the Commit0 and MemoryArena bodies,
  DejaVuBench and the other memory-layer papers that search returned.
