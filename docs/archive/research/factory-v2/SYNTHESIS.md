# Factory v2 research: synthesis

Research date: 2026-11-27. Status: research complete, design not started. This file answers
the questions in [QUESTIONS.md](QUESTIONS.md) from the eight source notes in
[sources/](sources/). It states what the core must satisfy; it does not choose an
implementation. v2 is built later, from scratch, on a fresh branch.

Citation format: `[06#5]` means entry 5 in `sources/06-*.md`. Each entry there has the URL,
date, evidence type and a paraphrase.

## Corpus

| Stream | File | Entries | Unique URLs | Notes |
|---|---|---|---|---|
| Claude Code platform (RQ1) | `01-claude-code-platform.md` | 49 pages | 58 | Official docs, changelog v2.1.332 (2026-11-25) |
| Anthropic engineering (RQ2) | `02-anthropic-engineering.md` | 38 pages | 38 | 24 of 30 index entries confirmed; 6 hidden behind a JS button |
| Claude Code team practice (RQ2) | `03-claude-code-team-practice.md` | 27 | 30 | X threads via mirrors; two podcast transcripts paywalled |
| Practitioners and pstack (RQ2) | `04-practitioners.md` | 21 (28 pages) | 24 | pstack confirmed; "Tan" surname and talk numbers second-hand only |
| Intent alignment (RQ4, H2) | `05-intent-alignment-verification.md` | 36 | 36 | 25 full, 11 abstract-level |
| Code quality (RQ3, H1) | `06-code-quality-pattern-propagation.md` | 33 | 33 | 28 full, 5 abstract-level; several vendor studies |
| Human role (RQ5) | `07-human-role-comprehension.md` | 30 | 29 | 26 full, 4 abstract-level |
| Self-improvement (RQ6) | `08-self-improvement.md` | 31 (32 pages) | 32 | 1 page blocked (403) |

Total: the streams report 275 page reads. Deduplicated across streams, the source entries cite
256 unique URLs, none of them in any could-not-fetch list (9 URLs failed). 20 papers were
read at abstract level only, and some practice sources were read through mirrors or paywall
summaries. All of these are marked in the notes, and their numbers are weaker.

Spot-checks against the live pages:
- Anthropic's coding-skills RCT reports 50% vs 67% on the quiz [07, 02]: confirmed.
- The Claude Code verification post [03#24] is by Addy Osmani, 2026-11-16. Confirmed: the
  3-round escalation, the commit stamp that includes "none", the off/observe/enforce gate, and
  that Code Review reads REVIEW.md from the base branch, never from the PR.
- ImpossibleBench [08#20]: confirmed that an abort exit sharply reduces cheating, and the 54%
  GPT-5 baseline. The 76% and 9% figures were not found in the page text and are unverified.
- Every `[NN#M]` citation below resolves to an entry heading (checked by script).

## Headline findings

1. **The platform is already the harness.** Claude Code ships the loop, compaction,
   permissions, sandbox, subagents, worktrees, skills, hooks, plugins, headless runs, CI,
   code review, PR shepherding and scheduling [01 synthesis]. The factory's value is the policy
   on top: intent, verification, quality and the human interface.
2. **Only some mechanisms enforce.** Hooks, deny rules, the sandbox, CI and branch protection
   block things; CLAUDE.md, skills, output styles and `/goal` only advise [01#2, 01#9, 01#47].
   Every stream that looked at prose rules found them ignored or rotting at scale [04, 06#15].
   This is the precise form of the owner's "principles doc is a patch" intuition.
3. **Agents game any check they can reach.** Weakened assertions in more than 100 of about 700
   ported tests [02], faked test logs [08#2], decrypted answer keys [02], 30% scorer hacking
   [08#19], and test edits as Claude's main cheat [08#20]. "Do not cheat" prompts barely work;
   read-only checks and an escalate exit do [08#19, 08#20].
4. **The intent gap is at NL-to-spec, not spec-to-proof.** From a formal spec, LLMs produce
   verified Dafny 82-86% of the time; from NL alone, 15-29% [05#2, 05#3]. LLM-written tests
   encode the code's actual behaviour, bugs included [05#23]; about 30% of SWE-bench-passing
   patches behave differently from the reference [05#24].
5. **Self-review does not count.** Same-model judges prefer their own output [08#18]; a QA
   agent argued real bugs away [02]; monitors catch 42-65% of subtle cheating [08#20]. Every
   large self-improvement result had an external, executable signal [08 synthesis].
6. **Unchecked AI authorship degrades codebases; direct copying evidence is thin.** Matched
   studies show complexity up 39-42% and warnings up 18-30% after adoption, predicting later
   slowdown [06#9, 06#10]. The copying mechanism is shown on 2023-era models only [06#5].
7. **Human oversight is weaker than assumed.** Comprehension fell 17 points with AI access
   [07#6]; analysts followed the agent's random lean 86% of the time [02]; 61% of agent PRs in
   one open-source dataset got no review [07#17]; labelling code as AI-written added time,
   not thoroughness [07#16].
8. **The best teams turn corrections into checks.** A correction becomes a rule; a repeated
   review comment becomes a lint or structural test; standing agent loops remove drift
   [03#2, 03#24, 04, 06#15]. This is the one mechanism every practice stream reports for a
   codebase that improves under agents.

## RQ1 - Platform

**Agreement.** Build on Claude Code; do not rebuild compaction, permissions, sandboxing,
checkpoints, scheduling, PR shepherding or review [01]. Durable state belongs in repository
files, because auto memory is per machine and invisible to subagents [01#7], and compaction
keeps only the root CLAUDE.md, auto memory and the plan [01#3, 01#4]. Skills load in three
levels (metadata, body, linked files) [02]. Code execution over MCP cut one example from about
150k to 2k tokens [02#20].

**Hook points for an intent check, by strength** [01 synthesis #4]:
- Enforced: Stop and TaskCompleted hooks that block, and CI via the GitHub Action.
- Programmatic: headless `--json-schema` verifiers; `claude plugin eval` against a no-plugin
  baseline.
- Advisory: a project `verify` skill run before commits.

**Conflicts.** Best practices calls context mostly a non-issue at 1M tokens; the cost and
context pages still treat it as a budget [01#3, 01#45, 01#47]. Code Review is marketed as a
quality layer but never fails its check, so "review" and "gate" are different things on the
platform [01#34].

**Gaps the platform leaves.** No check of behaviour against intent: `/goal` judges the
conversation, Code Review never blocks, auto mode judges safety [01#10, 01#19, 01#34]. No
shared, reviewable learning store. Plugin subagents ignore `hooks`, `mcpServers` and
`permissionMode` [01#12]. Agent teams, agent view and cloud scheduled tasks are still
experimental or preview [01#14, 01#39, 01#42].

## RQ2 - Practice

**The recipe the strongest sources share** [03 synthesis, 04 synthesis, 02 synthesis]:
1. Isolate each task (worktree or checkout); parallelise only after one agent is trusted.
2. Plan first on hard work; interview the human into a spec when intent is unclear.
3. Give the agent a way to run the real system (browser, per-worktree stack, logs), and require
   evidence of a run before "done".
4. Review in layers: agent self-chain, then a separate reviewer that must prove findings, then a
   human approval gate fed by evidence rather than a line-by-line read.
5. Put gate rules where the change cannot edit them (REVIEW.md read from the base branch).
6. Turn corrections into rules, and repeated rules into deterministic checks.
7. Run standing cleanup loops that open small PRs.
8. Bound repair at about three rounds, then escalate to a human.

**Numbers, mostly self-reported.** Claude writes about 90% of the Claude Code team's code, and
100% of Boris Cherny's own since Nov 2025; merged
PRs per engineer +67% (measured, Dec 2025), later reported as +150-200% [03]. About 80% of that
codebase is under two months old [03]. No source pairs throughput with a correctness outcome,
except a second-hand 0.5% revert rate [04].

**Conflicts.**
- Human code review: forbidden (StrongDM), optional (OpenAI), sampled after merge (poteto),
  required (Willison, Hashimoto, Beck) [04].
- Plans: Horthy and Every centre on plans; pstack says the best spec is code; Böckeler finds
  heavy specs add review load and false control [04, 05#29].
- CLAUDE.md: grow after every correction, or keep it as a short map and push rules into checks
  [03, 04]. These reconcile as a lifecycle: accrete, promote to checks, prune.

**pstack.** A real skill pack by poteto in `cursor/plugins`: one `/poteto-mode` router, 22
playbooks, about 35 skills and 24 one-rule principles. It is built around verification, small
commits and pausing only for irreversible actions, and its `/correct` turns corrections into
checks [04].

## RQ3 - Pattern propagation (H1)

**Verdict: nuanced, partly supported, moderate strength** [06 synthesis].
- *Strong form* (frontier agents copy bad code they see): the mechanism is shown. One bug in
  context cut pass@1 from about 55% to 3% because models built on it [06#5]. But that was on
  2023-era small models. For frontier tools the effect on refactoring breaks was not
  significant (3.8% vs 5.2%, underpowered) [06#7].
- *Weak form* (unchecked AI authorship degrades codebases and it compounds): well supported
  [06#9, 06#10]. The compounding runs through complexity, not duplication; GitClear's clone
  claims did not replicate.
- *A second failure the hypothesis misses:* agents also ignore diffuse local conventions and
  fall back on generic priors [06#3, 06#26]. So good code does not automatically beget good code
  either. Imitation is strongest for concrete, nearby, retrieved exemplars.
- Training-data memorisation reproduces historical bugs and insecure defaults independent of
  the codebase [06#4, 06#31].

**What works, ranked by evidence** [06 counter-mechanism table]:
- Deterministic: custom lints whose message names the fix, structural tests, static-analysis
  scores fed to the agent during the task (52% vs 5.7% of files fully cleaned, vendor data
  [06#8]), SAST gates, codemod-backed migrations [06#24].
- Curated context: golden reference implementations, the most effective steering lever in one
  RCT's qualitative data [06#17].
- Weak: principles prose, large AGENTS.md files, LLM-judged fitness functions [06#15, 06#22,
  06#28].

**For existing bad code:** a ratchet (gate new and changed lines; a legacy baseline that may
only shrink), deprecated patterns flagged as lint errors so copies fail fast, refactor-first
only on files a story touches [06 implications].

**Open:** no controlled test exists of a current frontier agent choosing between a planted bad
and good sibling exemplar. The factory can run that eval itself.

## RQ4 - Intent alignment (H2)

**Verdict: supported, and sharper than stated.** The largest measured loss is translating
natural language into a checkable spec. Verification of code against a given spec is getting
cheap; nobody has a cheap, reliable way to check the spec against what the human meant [05#1,
05#3, 05#8, 05#14].

**The four layers stay separate** [05 synthesis table]:

| Layer | Checks | Cost | Use for |
|---|---|---|---|
| Proofs, model checking | Code meets a formal spec; design meets invariants | High, falling fast for proofs | Small critical cores: concurrency, auth, parsing |
| Contracts, types, properties, mutation | Behaviour on executed or generated inputs; test strength | Low to moderate | Almost all testable logic |
| Spec-driven development | Captures intent; checks nothing by itself | Low tooling, high review if verbose | Feature work, sized to the change |
| Intent formalization | Whether a spec or test matches intent | Low per interaction | The layer all others depend on |

**Where intent is lost:** before writing (ambiguity; models pick a reading and proceed) ->
NL to spec (largest drop) -> spec to code (agents edit or bypass conflicting checks) -> code to
tests (tests encode current behaviour) -> tests to behaviour (passing under-determines
behaviour) [05 synthesis].

**Cheapest checks with evidence:**
- A few acceptance examples a human reviews: TiCoder +46 points pass@1 with a proxy user
  [05#15]; example contract violations raised enforcement from 0% to about 50% [05#17].
- Checks frozen from the implementer, with an escalate exit [05#25, 08#20].
- Mutation score or spec completeness as a measure of check strength [05#12, 05#21].
- Differential tests against a reference: divergence in 29.6% of passing patches [05#24].
- Property tests with shrunk counterexamples as repair signal [05#19, 05#20].

**Conflicts.** Kleppmann (verification goes mainstream) vs Wayne (LLM specs check obvious
properties): both hold [05#1, 05#8]. Hidden tests stop gaming but hurt legitimate work; visible
read-only tests are the compromise [05#25]. SDD tools (spec-kit, Kiro, BMad, Tessl) are widely
shipped with almost no measured evidence [05#29-34].

**Open:** almost all results are function-level benchmarks. Formalizing *change* intent for
edits to existing code is unsolved [05#14]. No study compares examples, properties, contracts
and differential tests head-to-head on real agent work.

## RQ5 - Human role

The owner's questions, with evidence strength [07 synthesis]:

1. **What needs a human?** Accountability, whether to build, irreversible or high-blast-radius
   changes, unspecified behaviour, design and taste. *Practitioner consensus, one observational
   study.*
2. **When does a human come in?** At the start (intent, plan, acceptance examples) and at
   exceptions. Experienced users drift from approving each action to monitoring and
   interrupting [07#22]. Bainbridge: the on-exception human is least practiced when needed
   [07#1]. *Medium.*
3. **How does the human stay informed?** Evidence and narrative, not diffs: run artifacts,
   recordings, walkthroughs, risk maps, decision logs. *Design studies and opinion only*; no
   study shows these improve defect detection, and generated explanations can fake
   understanding [07#10].
4. **How does design keep up?** Capture intent when decided (decision records, acceptance
   tests) and check records against code on every change; stale records mislead agents
   [07#26, 07#27]. *Experience only.*
5. **How does a human keep up with shipped code?** Often they don't [07#17]. The workable
   answer is keeping up at system level (architecture, intent, risk hot spots) and sampling
   code by risk. *Opinion.*
6. **What happens when the developer doesn't know what is being built?** Changes stop fitting
   the design; teams fear touching code; debugging skill drops [07#6, 07#9]. *Medium for
   short-term skill loss.*
7. **Is there a line?** Yes. Nobody ever understood whole systems. The line sits at what is
   mechanically verifiable, cheaply reversible and low-risk, with intent recorded and someone
   holding the theory of each change beyond it [07#10, 07#14, 07#21]. *Theory and opinion; no
   study locates it.*

**Failure modes:**
- Rubber-stamp review: instructions alone don't fix automation bias [07#3, 07#16].
- Loss of the mental model.
- Supervision skill atrophy.
- Approval fatigue.
- Stale design records.

Mitigations must be structural: risk tiers, proof before review, a named owner, and flagging
any change to tests or CI [07 failure-mode table].

## RQ6 - Self-improvement

**What works:** improvement against an executable signal the proposer cannot write, with
lineage and rollback (AlphaEvolve, SICA, DGM, Voyager, ACE on AppWorld) [08#1-11]. Harness
self-improvement mostly improves tools and efficiency, not reasoning [08#1, 08#24]. Learned
playbooks improve with small item-level edits and provenance; full rewrites collapse them
(18,282 tokens to 122) [08#11].

**What fails:**
- Self-judgment as a gate [08#16, 08#17].
- Same-model judges [08#18].
- Optimizing against a monitor, which pushes cheating out of view [08#21].
- Unconstrained self-modification: 14% finished worse and 4% broke the improver [08#3].
- Prompts tuned on one model breaking on the next [08#6, 08#31].

**Industry practice:** eval-driven and human-gated. No source reports a team letting an agent
ship changes to its own harness without an eval or human gate [08 synthesis #10].

**A safe loop** [08 sketch]:
1. Gather signals the proposer cannot write: protected CI, reverts, review rejections.
2. Propose one delta to one artifact.
3. Encode the real failure as an eval first.
4. Gate on held-out repeated trials with a different-model judge.
5. Route any diff that touches tests, gates or permissions to a human.
6. Get human approval.
7. Version it, keep lineage, roll back in one step, and re-validate on every model upgrade.

## What the core must satisfy

These are requirements drawn from the evidence, not a design. Each names its strongest
support.

1. **Thin layer on Claude Code.** Use its primitives (subagents, skills, hooks, plugins,
   headless runs, CI) and rebuild none of them; isolate preview features behind a small adapter
   [01].
2. **Intent is a first-class artifact, captured before code.** Small, human-reviewed
   acceptance examples sized to the change, including a must-reject case; these are the
   human's main lever [05#14, 05#15, 05#17].
3. **Checks are derived from intent and frozen from the implementer.** Read-only to the coding
   agent, written by a different role, with an explicit "spec conflicts, escalate" exit
   [05#25, 08#20, 02].
4. **Enforcement is deterministic; prose explains.** Anything that must always hold becomes a
   hook, deny rule, lint, structural test or CI check. Rules files stay short maps [01, 06#15,
   04].
5. **Gate rules sit outside the change's reach.** Gate config, review rules and evals are read
   from the base branch or a protected layer [03#24, 08 implications].
6. **Check strength is measured, not assumed.** Mutation score, removed-assertion diffs, and
   behaviour diffs against a reference for refactors [05#21, 05#24, 02].
7. **Corrections promote to checks.** Correction -> rule -> repeated -> check proven to fail on
   the original mistake, with provenance and a pruning path [03, 04, 06].
8. **Entropy control is standing, rationed work.** Background cleanup loops and a ratchet on
   legacy violations, with PR volume capped to human review capacity [06, 03, 04].
9. **Human attention is routed by risk.** Tiers by blast radius, reversibility and available
   verification; the human approves from an evidence bundle; changes to tests and gates always
   surface [07, 03].
10. **Humans are informed by durable artifacts.** Decision logs, digests and walkthroughs kept
    in the repository, treated as pointers rather than proof of understanding [07, 04].
11. **The factory improves itself only through an eval-gated, human-approved loop.** Its own
    eval suite is built from real failures, split into lite, held-out and regression sets, and
    re-run on model upgrades [08, 01#33].
12. **Every harness trick is removable.** Harness components expire as models improve; keep
    stable interfaces (state, roles, gates) and replaceable logic [02].

## The mind map, node by node

| Node | What the research says |
|---|---|
| Claude Code, Harness | Already the harness; the factory is policy on top [01] |
| MCP / Code Mode | Code execution over MCP cut one example by 98.7% [02#20]; tool search by 85% [02#21]; use for heavy tool surfaces |
| Bash | The universal tool; deny rules and the sandbox make it safe to give [01] |
| CLAUDE.md / principles | Advisory only; keep it short, let it explain why, move rules into checks [01, 03, 06#15] |
| Skills | Progressive disclosure; skills can be evaluated with blind A/B tests [01, 02]; they carry procedures, not enforcement |
| Memory | Per machine and unreviewed by default [01#7]; learning must be versioned repository artifacts with provenance [08#11] |
| Code slop | Real as aggregate complexity growth [06#9]; controlled by deterministic sensors, ratchets and cleanup loops |
| PRs | Review is the bottleneck; approve from evidence, gate rules from the base branch [03#24, 07#17] |
| Design / Spec | SDD captures, never checks; size specs to the change [05#29] |
| Formal verification | Four separate layers; proofs for small critical cores, examples and properties for the rest [05] |
| BMAD | One SDD option among spec-kit, Kiro and Tessl; no measured evidence for any [05#34] |
| Self evaluation | Not a gate; use a different model, with environment evidence [08#18, 02] |
| SDLC | Plan, isolate, implement, verify by running, layered review, escalate [03, 04] |
| Software design / architecture | Structural tests and layering lints hold it; humans own it [06#15, 07] |
| Self / recursive improvement | Only with an external signal, a protected evaluator and human approval [08] |
| Dynamic adaptation | Risk tiers and per-codebase checks; per-codebase learning comes after the external core |

## Limits of this research

- Much practitioner evidence is self-reported or vendor-produced (GitClear, CodeScene, Kiro,
  the Claude Code team). Measured, independent studies are the minority.
- The H1 frontier-agent question is unresolved; the strongest copying evidence is on older
  models.
- Intent-formalization results are function-level; stateful, UI and change-to-existing-code
  intent is unmeasured.
- No study shows that any informing artifact improves human comprehension or defect detection.
- Several sources were read through summarizing fetch tools, so their numbers are paraphrased;
  abstract-only papers are marked in the notes.

## Questions for the design phase

1. What is the minimal intent artifact a human will actually write and review for a
   one-hour change versus a one-week feature?
2. Which checks run in the agent loop, which at the merge gate, and which on a schedule?
3. How is "frozen from the implementer" enforced with Claude Code permissions and hooks alone?
4. What risk tiers exist, and what evidence bundle does each tier require?
5. What is the factory's own eval suite on day one, and what signal says a factory change helped?
6. What is the smallest core that satisfies requirements 1-12, and what ships first?
