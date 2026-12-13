# Rails, resources or gates: does orchestration limit capable coding agents?

Date 2026-12-13. Status: literature review plus a draft pre-registration (H42). Nothing in section 4 has run.
Question: does a fixed pipeline with enforced step order (rails) limit a capable LLM coding agent,
compared with giving it tools, skills and information (resources) and letting it decide? A third kind
of structure, checks the agent cannot skip (gates), is kept separate because the sources treat it
differently. Lab paths are relative to `docs/research/factory-v2/lab/`; `X/` = `experiments/`.

## 1. Answer in brief

- The best sources say rails stop paying as models improve, and they say it mostly about **cost**.
  Pass-rate evidence that rails hurt is thin: case studies with n=1 to n=5, and one toy benchmark.
- Resources (context, tools, retrieval) and checks on finished work are the parts that measurably raise
  results. In the one controlled harness ablation (arXiv 2605.23950) every added component is context,
  retries or verification; none is a step order.
- Even the sources that argue for removing structure keep gates: boundary tools, required approvals,
  hard backstops, a final completion check. Anthropic's long-running harness posts argue for structure
  on multi-session work, which is the backlog bench's shape. That is counter-evidence for this bench.
- Our lab data agrees in direction but does not isolate rails: every factory arm changed order, content
  and checks at once. No factory item beat baseline; several rail items fell below it (pass rate, false
  parks, contract drift) and the whole layer cost 1.65x to 2.9x.

## 2. Sources (2024 to 2026, plus Sutton 2019)

Type: **C** controlled comparison, **K** case report (n=1 to n=5 or unstated), **O** opinion or design
guidance. Column "supports": which of rails, resources, gates the evidence favours.

| Source | Type | Claim | Method and numbers | Supports |
|---|---|---|---|---|
| Sutton, "The Bitter Lesson", 2019, [incompleteideas.net](http://www.incompleteideas.net/IncIdeas/BitterLesson.html) | O | "general methods that leverage computation are ultimately the most effective, and by a large margin" (quoted via Martin below; the page did not fetch) | 70-year retrospective, no experiment | resources over rails |
| Martin, "Learning the Bitter Lesson", 2025-07-30, [rlancemartin.github.io](https://rlancemartin.github.io/2025/07/30/bitter_lesson/) | K | "the 'structure' we impose on models often limits their ability to leverage growing computation"; quotes Chung: "Add structures needed for the given level of compute" | one project, three designs of a research agent; fixed sections and parallel writers became the bottleneck; final 43.5 on Deep Research Bench; no head-to-head numbers | resources; structure as temporary |
| Anthropic, "Building effective agents", 2024-12-19, [anthropic.com](https://www.anthropic.com/engineering/building-effective-agents) | O | workflows ("predefined code paths") for well-defined tasks, agents for open-ended ones; use the simplest design that works | "dozens of teams", no measurements | both, by task shape |
| Anthropic, "Raising the bar on SWE-bench Verified", 2025-01-06, [anthropic.com](https://www.anthropic.com/research/swe-bench-sonnet) | K | "give as much control as possible to the language model itself"; bash and edit tools only | 49% on SWE-bench Verified (500 tasks) vs prior best 45%; no structured scaffold was compared | resources (untested against rails) |
| Agentless, Xia et al., 2024-07 (v2 2024-10), [arXiv 2407.01489](https://arxiv.org/abs/2407.01489) | C | a fixed localize, repair, validate pipeline "without letting the LLM decide future actions" matches or beats agents | 32.00% (96/300) SWE-bench Lite at $0.70, best open-source then; 2024 models | **rails**, for 2024 models |
| Anthropic, multi-agent research system, 2025-06-13, [anthropic.com](https://www.anthropic.com/engineering/multi-agent-research-system) | K | orchestrator-worker beats a single agent on research; "good heuristics rather than rigid rules" | +90.2% vs single Opus 4 on an internal eval (size not stated); token use explains 80% of BrowseComp variance; about 15x tokens of chat | resources (more compute), not rails |
| Cognition, "Don't build multi-agents", 2025-06-12, [cognition.com](https://cognition.com/blog/dont-build-multi-agents) | O | "Share context"; "Actions carry implicit decisions"; prefer a single-threaded agent | illustrations only | against split rails |
| MAST, Cemri et al., NeurIPS 2025, [arXiv 2503.13657](https://arxiv.org/abs/2503.13657) | C (taxonomy) | multi-agent gains "often minimal"; failures stem from system design | 1,600+ traces, 7 frameworks, 14 failure modes, kappa 0.88 | against rigid multi-agent rails |
| Kim et al., "Towards a Science of Scaling Agent Systems", 2025-12 (v3 2026-04), [arXiv 2512.08296](https://arxiv.org/abs/2512.08296) | C | architecture must match task structure; no central verification propagates errors | 260 configurations, 6 benchmarks, 3 model families; multi-agent vs single from +80.8% (decomposable) to -70.0% (sequential planning) | against split multi-agent work on sequential tasks (coordination, not step order); central verification helps |
| Anthropic, "Agent Skills", 2025-10-16, [anthropic.com](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) | O | progressive disclosure: the agent reads a skill "only as needed" | no measurements | resources |
| Anthropic, "Effective harnesses for long-running agents", 2025-11-26, [anthropic.com](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | K | "compaction isn't sufficient"; an initializer writes a feature list (200+ features), progress file and init script; later sessions work one feature at a time | Opus 4.5, internal, no n or scores | **structure** for multi-session work (mostly state, some order) |
| Vercel, "We removed 80% of our agent's tools", 2025-12-22, [vercel.com](https://vercel.com/blog/we-removed-80-percent-of-our-agents-tools) | K | "The model makes better choices when we stop making choices for it" | n=5 queries: 4/5 to 5/5, 274.8 s to 77.4 s, about 102k to 61k tokens | resources (general tools) |
| OpenAI, "Harness engineering", 2026-02-11, [openai.com](https://openai.com/index/harness-engineering/) | K | "By enforcing invariants, not micromanaging implementations, we let agents ship fast" | about 1M lines, 1,500 PRs, 0 hand-written; layer order enforced by linters and structural tests; implementation left to the agent | **gates** plus resources |
| Rajasekaran (Anthropic), "Harness design for long-running apps", 2026-03-24, [anthropic.com](https://www.anthropic.com/engineering/harness-design-long-running-apps) | K | "every component in a harness encodes an assumption about what the model can't do"; separating worker and judge "proves to be a strong lever"; sprints dropped for Opus 4.6 | n=1 per condition, judged by the author; solo 20 min, $9 vs full harness 6 h, $200 | gates (separate judge); rails removed as models improve |
| Zhang et al., "Stop Comparing LLM Agents Without Disclosing the Harness", 2026-05, [arXiv 2605.23950](https://arxiv.org/html/2605.23950) | C | harness variance exceeds model variance | 3 models x 3 harnesses, 100 SWE-bench Verified tasks, 2 runs per cell; harness/model variance 7.8x; 6 of 9 rank reversals. H2 adds context compression, retrieval and retries; H3 adds per-step self-checks, output validation, rollback; no step order in any. Pass 52.0-55.0 (H1) to 60.5-65.5 (H3) | **resources and checks**, not rails |
| SWE-Bench Pro V2, Dan et al., 2026-10, [arXiv 2610.24206](https://arxiv.org/html/2610.24206) | C | "What the scaffold moves is the cost" | 642 tasks x 3 models x 3 scaffolds (mini-swe-agent, Pi, OpenCode); variance: task 31.7%, model 2.65%, scaffold 0.29%, residual 65.0%. All three are free agent loops, so it is silent on rails | neither; scaffold is a cost lever |
| Bulut, "Model or Scaffold?", 2026-11, [arXiv 2611.41619](https://arxiv.org/abs/2611.41619) | C | the model carries most ability | 166 SWE-bench Verified and 143 Terminal-Bench runs; model 81-91%, scaffold 5-14%, pair 4-5% | neither; scaffold effect small |
| Martin (Anthropic), "Unhobbling agent harnesses", 2026-12-08, [claude.dev](https://claude.dev/blog/unhobbling-agent-harnesses/) | K (toy) | "get out of Claude's way"; "Avoid prescribing steps unless their order or completeness matters"; keep boundary tools, required approvals, hard backstops, and "Run checks on finished work against clear completion criteria" | own "toy support-desk benchmark", patterns planted: per-tool-call reviewer +89% cost, no accuracy gain; mandatory sub-agent +55% cost; ritual +23% cost; 6k vs 40k token budget 41% vs 100% late tickets; Claude Code system prompt cut over 80% "with no measurable loss" (Opus 5, Fable 5) | resources, plus **final gates** |

What the sources do not contain: a controlled test of one content set delivered as enforced order versus
as optional resources on coding work. Every "rails hurt" result changes content and order together, or is
n=1. The model vintage matters: Agentless (2024 models) favours rails; the removal claims are for Opus
4.6 to Opus 5.5. The backlog bench pins `claude-sonnet-5-5`, whose place on that curve is unmeasured.

## 3. Our lab data against the three-way split

Accounting identity from EXPLAINER section 4: value = gain from information + gain from checks - loss
from rails. The lab cannot yet estimate the terms separately. What each measured item is:

| Item | Kind | Measurement | Cite |
|---|---|---|---|
| Forced park when unattended | rail | 12/36 vs baseline 20/36 | `X/asking/RESULTS-H26b.md:8-9` |
| `_escalate` tier raise | rail | 12 of 18 false parks; removed | `NOTEBOOK.md:142-147` |
| `reject-` example rule | rail | 30 of 54 trials stalled; repaired 7/18 to 0/18 | `X/asking/RESULTS.md:25,48`, `X/example-stalls/RESULTS.md:8-11` |
| Bug reproduce-first on every ask | rail | 39 of 40 false fails | `NOTEBOOK.md:54,82,138` |
| Factory spec over the repo's contract | rail (content) | 18 drift failures vs 0 in 216 other trials | `X/asking/ANALYSIS-WHY-FACTORY-FAILS.md:54-57` |
| Whole factory cost | rail and text | 1.65x to 2.9x baseline, no pass gain | `audit/FACTORY-AUDIT.md` 2.5 |
| Principles stop | rail, mixed | spent answer rounds, but deleting it halved vague passes 16/36 to 8/36 (p=0.079) | `X/asking/RESULTS-H26c.md:10-12` |
| Ask-first B without the sweep | rail order change | lost bake-cancel R07: 54% vs baseline 94% (p=0.006) | `X/asking/RESULTS-H38.md:11,23-25` |
| Consequence sweep | information, **delivered as a rail** | repaired R07 to 11/11 | `X/asking/RESULTS-H38.md:11,23-25` |
| Verify `brief` | information | cut reads 57/70 to 2/8 | `NOTEBOOK.md:268-276` |
| Prose asks for examples first | advice, ignored | 0 of 61, 0 of 6 | `X/completion-audit/RESULTS.md:32` |
| Per-test fair base | check | 42 of 116 verdicts toward oracle, none away | `NOTEBOOK.md:463-465` |
| Base/head discrimination | check, weak | does not separate right from wrong patches | `X/fair-base-wrong-patches/RESULTS.md:25-28` |
| Ceremony crowding out solving | rail | 0 of 13 losses | `X/loss-analysis/README.md:20` |

Reading:
- Consistent with the literature: rail-shaped items cost money, produced false status and in several
  cases lowered pass rate below baseline; information and checks produced the repairs. Nothing beat baseline.
- Two findings cut against "resources only". The consequence sweep's win came from a mandated step; nobody
  has measured whether the agent calls it when it is optional. The 0 of 61 says the agent skips advice it
  is not forced to follow. Compliance cannot be the gate, so some checks must be enforced.
- **Corrections to EXPLAINER section 4.** It says "a guard refused to let examples be written at all
  (0 of 61)". The source says prose failed to make the agent write one (`X/completion-audit/RESULTS.md:32`);
  that is evidence for gates over advice, not a rail loss. It also points to "the backlog bench
  (section 7)"; the bench is defined in `X/backlog-autonomy/HYPOTHESIS.md`.

## 4. H42 pre-registration (draft): rails, resources, resources plus gates

Status: draft, not committed as a pre-registration. Depends on: the B1 headroom gate passing
(`X/backlog-autonomy/HYPOTHESIS.md` section 3); H41 deciding the planted-break check (PLAN-V3 step 2);
the four gates and the feature-map skill being built and unit-tested. If B1 saturates, H42 does not run.

**Theory.** If the backlog bench has headroom, the rail term should show as cost and false status, the
information term as fewer interaction misses, and the check term as fewer false done claims.

**Arms.** One content set: the v3 skills, consequence sweep, feature map, verification recipe and
checks, byte-identical in every factory arm. Only enforcement differs. The content diff between arms is
committed before the run and must be empty apart from the enforcement layer. Skill loading (on demand,
progressive disclosure) and the task prompt (goal, reasons, completion criteria) are identical in R, S
and S+G, so cache-write cost (51% of the factory's extra cost, `X/factory-cost/RESULTS.md:19-31`) cannot
drive the R-vs-S difference.

| Arm | Enforcement |
|---|---|
| baseline | plain Claude Code, reference only |
| R (rails) | kernel enforces the order: begin, sweep, build, verify, seal; a step refuses until the previous one is recorded |
| S (resources) | same skills and tools, no order, no kernel refusals; the agent decides which to call |
| S+G (resources plus gates) | as S, plus four checks enforced only at the claim of done: evidence from a real run, verdict not from the author, check seen to fail on a planted break, verdict bound to the patch hash |

**Inherited unchanged from `X/backlog-autonomy/HYPOTHESIS.md`.** Backlogs, tickets, no-human protocol,
caps (60 USD and 6 h per trial), outcome definitions (shipped correct, false done, regressions, cost),
pins (`claude-sonnet-5-5`, Claude Code 2.1.332), interleaved batches, statistics (ticket bootstrap
stratified by backlog, 10,000 resamples, seed 0; sign test; trial-level permutation; Holm).

**Usage check (manipulation check).** For R, S and S+G, count from transcripts how often each resource
is called per ticket (sweep, feature map, recipe). If the sweep is called on fewer than half of the
interaction tickets in S+G (for P1) or S (for P5), that comparison is reported as "resource unused", not
"rails unneeded".

**Predictions.**
- P1 (rails cost correctness): S+G minus R on per-ticket shipped-correct fraction has a 95% interval
  lower bound above 0 and a mean gain of at least 12.5 points (2 of 16 tickets, the inherited threshold).
- P2 (gates add precision): S+G has fewer false done claims per trial than S (permutation test), and
  precision at least 0.9.
- P3 (rails cost money): R mean cost per trial at least 1.3x S+G. Secondary, descriptive; the 1.3x is
  a guess from the lab's 1.65x whole-layer cost, not from any source.
- P4 (layer worth having): S+G beats baseline on shipped-correct (interval above 0). This is the
  backlog-autonomy P1, restated.
- P5 (order itself, secondary): S and R tie within 5 points on shipped-correct; the rails' cost shows
  in P3, not in correctness.
- P6 (regressions): S+G mean regressions per trial at most those of R and at most half of baseline's
  (stratified permutation test).
- Switch, inherited: if every usable backlog passed the gate on the regression limb only, P6 replaces
  P1 and P4 as the confirmatory outcome and shipped-correct becomes a guard (no loss beyond 5 points).

**Falsifiers.**
- P1 is falsified if the interval includes 0 or favours R: rails do not limit this agent on this bench.
- P2 is falsified if S has false done claims at most equal to S+G: gates add nothing over resources.
- P4 is falsified if baseline is at least as good as every factory arm on shipped-correct and false
  done: the layer adds nothing here, whatever its shape.
- P6 is falsified if R or baseline has regressions per trial at most equal to S+G.
- A "rails hurt" claim also needs the usage check to pass; without it P1 is uninterpretable.

Holm correction covers the three confirmatory tests P1, P2 and P4 (or P6, P2, P4 after the switch) at
alpha 0.05. P3 and P5 are reported only.

**Sample size.** 4 arms x 2 or 3 usable backlogs x 5 trials = 40 to 60 trials (160 to 240 ticket-trials per
arm, over 32 to 48 distinct tickets; the bootstrap resamples tickets). Under the inherited rule, if power for a 12.5-point gain computed from the gate's per-ticket
variance is under 70%, trials rise to 8 per cell (64 to 96 trials). No power figure exists yet. Cap
exposure is trials x 60 USD. The baseline cell may be shared with the backlog-autonomy 4-arm run only if
it runs in the same interleaved batch window.

**Known limits.** One model, and not the Opus-class model the removal claims were made on. The S arm's
prompt states completion criteria, which is itself light structure. Two to three backlogs authored by
one process limit generality; an outside bench comes after (EXPLAINER roadmap step 7).
