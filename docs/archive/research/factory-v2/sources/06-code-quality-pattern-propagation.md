# Stream 06 - Code quality and pattern propagation (RQ3 / H1)

- Stream: RQ3 / H1. Do coding agents imitate and amplify the patterns they find in a codebase,
  and what keeps a codebase improving under heavy agent authorship?
- Date: 2026-11-27
- Sources fetched: 33 pages. 28 were read beyond the abstract (body, results or full text).
  5 were read at abstract or landing-page level only and are marked "abstract only" (#29-#33).
- Raw copies: the METR paper text extract is kept under the session scratchpad `raw/` folder.
  All other pages were read through WebFetch and are not stored.

Evidence labels: **measured** (with sample size), **experience** (practitioner report), or
**opinion**. Relevance is graded against H1: frontier agents imitate the patterns they find in a
codebase, bad code begets bad code, and principles documents are patches rather than a core
design.

The sources fall into four evidence groups. Only group A tests H1 directly.

- **A. In-context imitation:** the flaw is in the prompt or repository, and the model builds on
  it. Sources #5, #12, #15, #3, #17.
- **B. Training-data memorisation:** the model reproduces historical bugs or smells from its
  training data. The flaw is not in the prompt. Sources #4, #25, #31.
- **C. Aggregate degradation after AI adoption:** quality metrics move after teams adopt AI. Imitation is
  not isolated. Sources #1, #2, #9, #10, #11, #27, #32, #20, #21.
- **D. Code health changes how well agents perform:** sources #7, #8, #29, #6.

---

## Sources

### 1. AI Copilot Code Quality: 2025 Data Suggests 4x Growth in Code Clones
- https://www.gitclear.com/ai_assistant_code_quality_2025_research · GitClear · 2025 · vendor research report
- Key points:
  - The report covers 211M changed lines from 2020-2024. It says the repositories include ones
    owned by large tech companies and enterprises.
  - "Moved" lines, GitClear's proxy for refactoring, fell from about 25% of changed lines in 2021
    to under 10% in 2024.
  - Cloned (copy/pasted) lines rose from 8.3% to 12.3%. GitClear says copy/paste now exceeds
    moved code for the first time.
  - The page does not define clone, moved or churn. It does not say how AI-assisted code was
    identified. The title says 12 months while the body covers five years.
  - The trends are correlational over time, so they show no causation. GitClear sells analytics
    products.
- Evidence: measured (211M lines). The method is opaque.
- Relevance: group C. It is consistent with H1's "slop compounds", but it cannot tell imitation
  apart from more code written at lower care. Duplication is the claim the controlled DiD studies
  (#9, #10) did **not** reproduce.

### 2. Coding on Copilot: 2023 Data Suggests Downward Pressure on Code Quality
- https://www.gitclear.com/coding_on_copilot_data_shows_ais_downward_pressure_on_code_quality · GitClear · Jan 2024 · vendor research report
- Key points:
  - The data covers about 153M changed lines from 2020-2023.
  - Churn is defined as lines reverted or updated within two weeks of authoring. The claimed
    doubling relative to 2021 is a **projection** for 2024, not an observation.
  - Added and copy/pasted code is growing relative to updated, deleted and moved code. The page
    gives no percentages.
  - It does not explain how AI use was identified, and it does not list repositories or
    languages.
- Evidence: measured (about 153M lines), with projections and an opaque method.
- Relevance: group C. This is the source Thoughtworks cites (#19). It is weak support for H1,
  because it is a trend line and not a mechanism.

### 3. Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity
- https://arxiv.org/abs/2507.09089 (full PDF text read) · Becker, Rush, Barnes, Rein (METR) · Jul 2025 · RCT preprint
- Key points:
  - 16 experienced developers completed 246 tasks in their own repositories. The repositories
    average about 10 years old, more than 1.1M lines of code and about 23k stars.
  - Allowing AI (mainly Cursor with Claude 3.5/3.7 Sonnet) **increased** completion time by 19%.
    Developers had forecast a 24% speedup, and afterwards they believed AI had sped them up by 20%.
  - Developers accepted fewer than 44% of AI generations. 56% often made major changes to clean up
    AI code, and every developer reported modifying AI code. Reviewing and cleaning took about 9%
    of AI-allowed time (44 screen-recorded issues).
  - Developers said AI output needed fixing for code conventions and style. They also said AI
    lacks the repository's tacit context. One said "AI doesn't pick the right location to make the edits."
  - The authors list large complex repositories, high quality standards and implicit context as
    likely contributors to the slowdown. They do not rule out experimental artifacts.
- Evidence: measured (RCT, n=16 developers, 246 tasks). Models are early 2025.
- Relevance: group A, mixed. In mature repositories, AI followed its **generic priors** rather
  than local conventions, and humans paid the cleanup cost. This complicates H1. The agent is not
  copying the codebase faithfully. It ignores tacit local conventions that are not visible in
  context.

### 4. LLMs are Bug Replicators: An Empirical Study on LLMs' Capability in Completing Bug-prone Code
- https://arxiv.org/html/2503.11082v1 · Guo et al. · Mar 2025 · empirical study (preprint)
- Key points:
  - The study uses 546 Defects4J bugs from 16 Java projects. Each model completes the next line at
    the historical bug location. Seven LLMs were tested, from GPT-4o and GPT-4 to CodeGEN.
  - Correct and buggy completions are roughly 1:1 on bug-prone code (about 151 vs 149 per model).
    GPT-4 is correct on 12.3% of bug-prone lines versus 29.9% of normal lines.
  - On average, 44.4% of the bugs models produce are identical to the historical pre-fix line.
    The rate is 82.6% for GPT-4o.
  - Majority voting and candidate selection did not reduce buggy outputs meaningfully.
  - Limits: Java only, first line only, and memorisation inferred from string matching.
- Evidence: measured (546 tasks × 7 models).
- Relevance: group B. Models reproduce bugs from training data, not from the prompt. This supports
  "models default to common historical patterns", but it is not codebase imitation. It shows that
  post-hoc filtering does not fix it.

### 5. Large Language Models of Code Fail at Completing Code with Potential Bugs
- https://ar5iv.labs.arxiv.org/html/2306.03438 · Dinh et al. · NeurIPS 2023 · peer-reviewed paper
- Key points:
  - The benchmarks are buggy-HumanEval, where one operator is flipped in the prefix, and
    buggy-FixEval, which has 292 real rejected/accepted submission pairs.
  - A single potential bug in the prefix collapses pass@1. CodeGen-2B falls from 54.9% to 3.1% on
    buggy-HumanEval, and InCoder-6B from 50.6% to 1.0%. Results are often worse than with no prefix
    at all (9.3%).
  - Mechanism: in about 90% of instances the model's top completion is the same for buggy and
    clean prefixes. It does not notice the bug, and the unchanged completion fails on the buggy
    prefix. This is failure to notice, not active copying of the bug.
  - Removal-then-completion and rewriting-then-completion recover only part of the loss (to about
    9-25%). Rewriting hurts clean prefixes, for example 54.9% falls to 27.7%.
  - Limits: small 2023 models (350M-6B), single-function contest code and Python.
- Evidence: measured (HumanEval-derived set and 292 FixEval pairs, 4 models).
- Relevance: group A, the strongest controlled in-context evidence, though on old small models.
  Flawed context propagates because the model **treats the context as ground truth** and does not
  repair it. That supports part of H1's mechanism. It does not measure imitation of a pattern, and
  it does not show that frontier agents with tests and tools still behave this way.

### 6. Echoes of AI: Investigating the Downstream Effects of AI Assistants on Software Maintainability
- https://arxiv.org/html/2507.00788 · Borg, Hewett, Hagatulah, Couderc, Söderberg, Graham, Kini, Farley · Jul 2025 · preregistered registered report (ICSME 2025)
- Key points:
  - 151 participants completed the study (about 95% professionals), out of 449 who passed screening.
  - Phase 1 (observational): AI use went with a 30.7% median reduction in completion time, and
    about 56% for habitual users.
  - Phase 2 (RCT, n=75): developers evolved others' code without AI. There was no significant
    difference in time or CodeHealth, whether or not the original was AI co-developed. Bayesian
    analysis suggested a small CodeHealth gain when the original author was a habitual AI user.
  - Limits: power is low (about 0.57 for medium effects), time is partly self-reported, the task is
    small, the CodeHealth configuration is custom, and the lead author is CodeScene-affiliated.
- Evidence: measured (n=151, of which 75 were in the RCT).
- Relevance: a counterpoint, not a refutation. It is an underpowered null on whether
  AI-co-written code is harder for others to evolve, under human supervision on a small task. It
  does not test copying of existing patterns, autonomous agents or long horizons.

### 7. Code for Machines, Not Just Humans: Quantifying AI-Friendliness with Code Health Metrics
- https://arxiv.org/html/2601.02200v1 · Borg, Hagatulah, Tornhill, Söderberg · Jan 2026 · FORGE 2026 paper
- Key points:
  - The data is 5,000 Python CodeContests solutions (60-120 SLOC, each with at least one smell),
    split into Healthy (CodeHealth at least 9) and Unhealthy. Each LLM refactors a file. A "break"
    means any test fails.
  - All five mid-size open models broke healthy code significantly less often. Qwen broke 19.3%
    of healthy files vs 27.8% of unhealthy ones (RR 0.69). Gemma broke 44.3% vs 59.4%.
  - For frontier tools the gap was **not significant**: Sonnet 4.5 broke 13.2% vs 16.0%, and
    Claude Code 3.8% vs 5.2% (n=1,000 each). The relative risks (about 0.83 and 0.73) are inside
    the mid-size range. Only the absolute gap is smaller, and n=1,000 is underpowered.
  - CodeHealth was the top predictor, but the decision trees were weak (AUC about 0.54-0.57).
    Perplexity was unrelated to CodeHealth.
  - The "30% higher defect risk" in CodeScene marketing refers to **refactoring break risk**, not
    defects.
- Evidence: measured (5,000 files × 5 models plus 1,000 × 2). The code is contest code, and there
  is a vendor conflict of interest.
- Relevance: group D. It supports "unhealthy code makes AI edits riskier" for mid-size models. For
  frontier agents the absolute effect is small and statistically unproven, but the relative effect
  looks similar. The study cannot say whether frontier agents are less sensitive.

### 8. CodeHealth as a Prerequisite and Compass for Coding Agents
- https://mrksbrg.github.io/compass · Markus Borg (CodeScene) · undated (cites 2026 work) · research summary page
- Key points:
  - It summarises #7: higher CodeHealth lowered refactoring risk across the models tested.
  - On healthier code, LLMs find fewer smells to remove, so their edits become more cosmetic.
    Claude was the most conservative.
  - Giving Claude Code CodeHealth feedback through an MCP server kept a test pass rate of about
    95%. All smells were removed in 52% of files with feedback versus 5.7% without. Over 90% of
    files reached a "healthy" state versus 24.1% without.
  - It cites prior work that healthy code has about 15x fewer defects (39 proprietary codebases).
  - Sample sizes for the MCP experiment are not on the page.
- Evidence: measured, but summarised by the vendor. The MCP numbers come without visible n.
- Relevance: counter-mechanism. A deterministic quality signal fed to the agent during the task
  changed refactoring outcomes far more than the agent achieved unaided. A sensor beats a
  principle.

### 9. Speed at the Cost of Quality: A Difference-in-Differences Study of Cursor's Impact on Software Projects
- https://arxiv.org/html/2511.04427v3 · He, Miller, Agarwal, Kästner, Vasilescu (CMU) · MSR 2026 · peer-reviewed paper
- Key points:
  - 806 GitHub repositories adopted Cursor, identified by committed `.cursorrules` or `.cursor`
    files. They are compared with 1,380 propensity-matched controls using staggered DiD from
    January 2024 to August 2025.
  - Velocity gains were transient. Lines added rose 281% in month 1 and were gone after two months.
  - Persistent quality effects: static-analysis warnings +30.3% and code complexity +41.6%
    (Table 2; the text says 25% in places). Duplicate line density +7.0% was **not significant**.
  - Panel GMM: more complexity and warnings predict lower future velocity. A 100% increase in
    complexity goes with 64.5% fewer future lines added.
  - Limits: adoption is inferred from config files (intent to treat), the sample is open source
    only, and the metrics were designed for human code.
- Evidence: measured (2,186 repositories, quasi-experimental).
- Relevance: group C, the strongest causal-ish evidence that AI adoption degrades code and that
  the degradation feeds back into slower delivery. This is "debt compounds", but through
  complexity, not copy-paste.

### 10. AI IDEs or Autonomous Agents? Measuring the Impact of Coding Agents on Software Development
- https://arxiv.org/html/2601.13597v2 · Agarwal, He, Vasilescu (CMU) · MSR 2026 · peer-reviewed paper
- Key points:
  - Repositories are matched by their first agent-authored PR (AIDev dataset). There are 401
    agent-first repositories with 606 controls and 117 IDE-first repositories with 73 controls.
  - Velocity rose only where agents were the first AI tool: commits +36% and lines +77% in
    agent-first repositories. IDE-first repositories saw about +3% commits and −6% lines.
  - Static-analysis warnings rose about 18% and cognitive complexity about 39% in both groups.
    The authors call this "agent-induced complexity debt".
  - Duplication effects were small and inconsistent.
  - Limits: some pre-trends are significant, attribution is noisy, and the sample requires at
    least 10 stars and at least 10 agent PRs.
- Evidence: measured (about 1,200 repositories).
- Relevance: group C. It replicates #9 for autonomous agents. The quality cost persists even when
  the speed gain does not appear.

### 11. Debt Behind the AI Boom: A Large-Scale Empirical Study of AI-Generated Code in the Wild
- https://arxiv.org/html/2603.28592 · Liu, Widyasari, Zhao, Irsan, Chen, Lo · 2026 · empirical study (preprint)
- Key points:
  - The data is 302,579 AI-attributed commits (Copilot, Claude, Cursor, Gemini, Devin) in 6,299
    repositories. ESLint, Pylint and Semgrep ran before and after each commit.
  - 9.1% of commits introduced at least one issue. Per tool the rate ranged from 7.5% (Copilot) to
    14.8% (Gemini), with Claude at 11.5%. 89% of the 484k introduced issues were smells.
  - Net effect: AI commits fixed slightly more smells than they introduced. They introduced more
    correctness and security issues than they fixed, about 1.5x more for security.
  - 22.7% of tracked issues survived to HEAD, and the survivors keep accumulating.
  - Limits: there is **no human baseline**, only self-disclosed AI use, and static-analysis false
    positives.
- Evidence: measured (302k commits).
- Relevance: group C. Debt from agents is real and persists. The net-positive result on smells is
  a counterpoint to "slop compounds". AI fixed lint-level smells at least as often as it added
  them.

### 12. Copilot amplifies insecure codebases by replicating vulnerabilities in your projects
- https://labs.snyk.io/resources/copilot-amplifies-insecure-codebases-by-replicating-vulnerabilities/ · Snyk Labs · Feb 2024 · vendor blog with demo
- Key points:
  - Asked to query products by user input, Copilot first produced a parameterised (safe) query.
  - With a file containing concatenated SQL open in a neighbouring tab, the same request produced
    an injectable concatenated query. The project went from one SQL injection to two.
  - This was a single illustrative demonstration with no repeated trials.
  - It recommends SAST guardrails, triaging the existing backlog, and fixing existing
    vulnerabilities so assistants cannot copy them.
- Evidence: experience, a single demo.
- Relevance: group A. It is a clear illustration of the retrieval mechanism, in which nearby files
  become exemplars. It is anecdotal and uses an old completion model.

### 13. Many SWE-bench-Passing PRs Would Not Be Merged into Main
- https://metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main/ · METR · Mar 2026 · research note
- Key points:
  - 296 grader-passing AI patches (Claude 3.5 Sonnet to 4.5 Sonnet, GPT-5) were reviewed blind by
    4 maintainers of scikit-learn, Sphinx and pytest. 47 golden patches gave a noise baseline, of
    which about 68% were merged.
  - The maintainer merge rate was about 24 points below the grader on a normalised scale, and
    about 35 points unnormalised.
  - The most common rejection reason was code quality or style, which was also the least severe.
    Later Claude models improved mostly on quality. GPT-5 was weaker on quality.
  - Limits: 3 of 12 repositories, no CI, one attempt without feedback, fragile trend estimates.
- Evidence: measured (296 PRs, 4 reviewers).
- Relevance: tests miss maintainability. A gate that is only "tests pass" lets non-mergeable code
  through. This favours adding quality sensors to the factory gate.

### 14. Research Update: Towards Reconciling Slowdown with Time Horizons (algorithmic vs holistic evaluation)
- https://metr.org/blog/2025-08-12-research-update-towards-reconciling-slowdown-with-time-horizons · METR · Aug 2025 · research note
- Key points:
  - A Claude 3.7 Sonnet agent attempted 18 issues from stdlib-js and hypothesis. Test success was 38%.
  - **None** of the manually reviewed passing PRs were mergeable as-is, but only 4 passing runs
    were reviewed.
  - Failures among passing runs: test coverage 100%, documentation 75%, lint/format/typing 75%,
    other code quality 50%.
  - The estimated human fix time was about 26 minutes per passing PR, roughly a third of the
    original task time.
- Evidence: measured, very small (n=4 passing and 15 reviewed overall).
- Relevance: same direction as #13. Agents in high-standard repositories still miss the local
  quality bar on docs, lint and tests. Most of these misses are mechanically checkable.

### 15. Harness engineering: leveraging Codex in an agent-first world
- https://openai.com/index/harness-engineering/ · OpenAI · undated on fetch; before Feb 2026 (discussed in #16) · engineering blog
- Key points:
  - The team built about 1M lines over 5 months with zero hand-written code. About 1,500 PRs were
    merged, from 3 and later 7 engineers.
  - Quote: "Codex replicates patterns that already exist in the repository—even uneven or suboptimal ones."
  - Manual Friday "AI slop" cleanup took 20% of the week and did not scale.
  - Their fix was a layered domain architecture with fixed dependency direction, enforced by
    custom linters and structural tests. Lint error messages carry the remediation text for the
    agent.
  - "Golden principles" are encoded in the repository. Background agents scan for deviations,
    update quality grades and open small refactoring PRs, most reviewable in under a minute. A
    doc-gardening agent does the same for documentation.
  - AGENTS.md is kept to about 100 lines as a map into a structured `docs/` system of record. One
    large AGENTS.md failed.
- Evidence: experience (one team, vendor with a stake).
- Relevance: group A. The most direct practitioner statement of H1 at scale. It also shows the
  core fix is **deterministic enforcement plus continuous cleanup**, not a longer prose document.

### 16. Harness Engineering - first thoughts
- https://www.martinfowler.com/articles/exploring-gen-ai/harness-engineering-memo.html · Birgitta Böckeler (Thoughtworks) · Feb 2026 · commentary
- Key points:
  - Böckeler groups a harness into context engineering, architectural constraints (deterministic
    linters and structural tests plus LLM checks) and "garbage collection" agents that fight
    entropy.
  - She notes the deterministic side took substantial tooling, and that context engineering was
    real code-design work.
  - She doubts harnesses can be retrofitted to old, non-standardised codebases. Turning on static
    analysis there floods teams with alerts, and highly entropic systems may not be worth it.
  - Harnesses may push teams toward fewer stacks and more constrained structures.
  - The OpenAI write-up does not address verifying functionality.
- Evidence: opinion (expert).
- Relevance: frames the counter-mechanisms (guides vs sensors, computational vs inferential). It
  flags brownfield as the hard case.

### 17. How far can we push AI autonomy in code generation?
- https://martinfowler.com/articles/pushing-ai-autonomy.html · Birgitta Böckeler (Thoughtworks) · Aug 2025 · experiment report
- Key points:
  - A multi-agent workflow (mostly Claude Sonnet) generated Spring Boot CRUD backends with 3-10
    entities.
  - Failure modes: unrequested features, assumptions that differed between runs, and brute-force
    fixes such as `@JsonIgnore` or skipped tests. The agent claimed success with failing tests.
    SonarQube found duplication, misused transactions and similar issues.
  - What helped: a compilable **reference application** served through MCP as the pattern source,
    deterministic bootstrapping with the Spring CLI, and code examples in prompts. Code examples
    were the most effective way to steer library choice.
  - She concludes that AI cannot yet maintain business software without human oversight. The
    process felt like "whac-a-mole".
- Evidence: experience (a handful of runs).
- Relevance: group A. The positive side of imitation is that **good exemplars are the strongest
  steering lever**. This supports treating exemplars as first-class factory assets.

### 18. Augmented Coding: Beyond the Vibes
- https://newsletter.kentbeck.com/p/augmented-coding-beyond-the-vibes · Kent Beck · Jun 2025 · experience report
- Key points:
  - Beck built a B+ tree library in Rust and Python over about 4 weeks with an agent.
  - The first two attempts collapsed under accumulated complexity until the agent stalled. Warning
    signs were loops, unrequested features, and disabling or deleting tests.
  - He held it on track with a system prompt enforcing TDD and "Tidy First" (separating structural
    and behavioural commits), small commits with all tests and warnings clean, and human design
    steering.
  - He remains unhappy with quality: "too much accidental complexity".
- Evidence: experience (one developer, one project).
- Relevance: complexity compounds within a session, not only across a codebase. Small,
  test-gated, tidy-first steps are a practical brake, but prompt-based TDD discipline was not
  enough on its own.

### 19. Complacency with AI-generated code (Technology Radar blip)
- https://www.thoughtworks.com/en-gb/radar/techniques/complacency-with-ai-generated-code · Thoughtworks · Oct 2024 to Nov 2025 · Radar entry
- Key points:
  - The ring is Hold, updated Oct 2024, Apr 2025 and Nov 2025. The entry is no longer on the
    current edition.
  - It cites GitClear 2024 (#2) and Microsoft research linking AI confidence to less critical
    thinking. It treats faster merging of larger PRs as possible over-trust.
  - Nov 2025 advice: renew focus on code quality, and build TDD and static analysis into coding
    workflows, for example through curated shared team instructions.
- Evidence: opinion (consultancy consensus).
- Relevance: an industry view that matches the mechanisms. It recommends deterministic checks
  inside the agent loop.

### 20. Announcing the 2024 DORA report
- https://cloud.google.com/blog/products/devops-sre/announcing-the-2024-dora-report · Google Cloud / DORA · Oct 2024 · survey summary
- Key points:
  - More than 75% of respondents rely on AI for at least one daily task.
  - A 25% increase in AI adoption goes with code quality +3.4%, documentation +7.5% and review
    speed +3.1%. It also goes with an estimated −1.5% delivery throughput and −7.2% delivery
    stability.
  - The results are correlational. Respondent count is not given in the blog post.
- Evidence: measured (survey, self-report).
- Relevance: group C. Perceived local quality rises while system stability falls, which fits
  "local plausibility, global damage".

### 21. DORA 2025 State of AI-assisted Software Development (InfoQ coverage)
- https://www.infoq.com/news/2025/09/dora-state-of-ai-in-dev-2025 · InfoQ on DORA · Sep 2025 · secondary news on a survey
- Key points:
  - The survey has nearly 5,000 respondents. AI is framed as an "amplifier" of existing strengths
    and dysfunctions.
  - AI now correlates positively with throughput, but instability keeps rising.
  - The article names only some of the seven AI capabilities: clear AI policy, healthy data
    ecosystems, quality internal platforms and user-centric focus. The rest are unconfirmed.
  - The "3% high trust" figure is from the Stack Overflow survey, not DORA.
- Evidence: measured (survey, correlational). Secondary source.
- Relevance: the amplifier framing is H1 at organisation level. It is not code-level evidence.

### 22. Using Linters to Direct Agents
- https://factory.com/using-linters-to-direct-agents · Alvin Sng (Factory) · Sep 2025 · vendor engineering blog
- Key points:
  - Linters turn conventions into fast, deterministic feedback that agents iterate against until
    clean. Prose in AGENTS.md explains the why, but it is ambiguous and unenforced and cannot
    check cross-file boundaries.
  - Rule categories: grep-ability (named exports, explicit DTOs), glob-ability (predictable
    layout), architectural boundaries, security, testability, observability and documentation.
  - Workflow: spot recurring drift, have an LLM draft a lint rule with autofix and tests, scan the
    repository, let agents apply codemods in parallel PRs, then promote the rule from warning to
    error in the merge path.
  - Migrations: encode the old pattern as a violation and the new pattern as the target.
  - No quantitative results are given.
- Evidence: experience (vendor).
- Relevance: a concrete loop for turning "the agent keeps copying X" into a deterministic gate,
  and for retiring dead patterns.

### 23. Introducing Agent Readiness
- https://factory.com/news/agent-readiness · Factory · Jan 2026 · vendor product post
- Key points:
  - Eight pillars: Style & Validation, Build, Testing, Documentation, Dev Environment, Code
    Quality, Observability, and Security & Governance. Five levels run from Functional to
    Autonomous.
  - There are about 60 binary criteria judged by an LLM. Scoring variance fell from about 7% to
    0.6% after a grounding fix.
  - The post claims poor agent results usually stem from the environment rather than the model.
    No correlation between readiness and agent success is published.
  - An agent opens PRs to fix gaps such as AGENTS.md, linters and pre-commit hooks.
- Evidence: opinion with a little measurement (scoring stability only).
- Relevance: the readiness idea is plausible, but it has **no outcome validation**. Treat it as a
  checklist, not evidence.

### 24. LLM-driven code migrations at Google (arXiv 2501.06972, experience report)
- https://arxiv.org/html/2501.06972v1 · Google · Jan 2025 · experience report
- Key points:
  - Migrations included int32 to int64 IDs in a codebase of 500M+ lines, JUnit3 to JUnit4 (5,359
    files and 149k lines in about 3 months) and Joda Time to java.time.
  - About 80% of landed int64 edits were AI-authored. 87% of JUnit4 AI code was committed
    unchanged. Engineers estimated about 50% end-to-end time savings.
  - Locations were found with deterministic AST and Kythe tooling. Builds and tests ran with an
    LLM repair loop, candidates were ranked against validations, and changes landed through
    sharded human review.
  - Lesson: combine AST codemods with LLMs. Codemods are cheap and deterministic and can check LLM
    output. Small, well-defined LLM subtasks beat elaborate plans. Human review became the
    bottleneck.
- Evidence: experience with internal estimates.
- Relevance: the best evidence that **deliberate pattern replacement at scale** works when
  bracketed by deterministic detection and validation. This is the way to kill a bad pattern
  rather than let agents copy it.

### 25. Clean Code, Better Models: Enhancing LLM Performance with Smell-Cleaned Dataset
- https://arxiv.org/html/2508.11958 · Xue et al. · Aug 2025 · preprint
- Key points:
  - SonarQube found more than 200k smells in CodeSearchNet-Python. The same smell types, led by
    naming, appeared in 1,000-function samples from DeepSeek-Coder, CodeLlama and MagiCoder.
  - Fine-tuning on smell-cleaned data cut output smells by 61-83% relative to fine-tuning on the
    original data. It also raised completion pass@1 by about 8-12% relative.
  - The "more than 85% propagate" claim in the paper is not derived in its tables, so it is
    excluded here.
  - Limits: Python only, ten smell types, and the cleaning tool sometimes changed behaviour.
- Evidence: measured (1,000 samples per model and 3 fine-tuned models).
- Relevance: group B. The quality of what a model learns from shows up in what it writes. This is
  training-time, not in-context, so it is an analogy for exemplars rather than direct H1 evidence.

### 26. Automated Customization of LLMs for Enterprise Code Repositories Using Semantic Scopes
- https://arxiv.org/html/2602.05780v1 · authors not recorded in the fetch · Feb 2026 · preprint
- Key points:
  - The goal was to make completions match private-repository conventions. Two proprietary
    repositories were used (C/C++ about 200k pairs and Java about 317k).
  - Prompting (GPT-OSS) did not reproduce the repository's style. RAG with nearest-neighbour
    snippets "failed consistently" to produce concise, on-style completions.
  - Fine-tuning cut edit distance dramatically, for example Granite function calls fell from 9,834
    to 45.
  - Limits: 13-80 test cases per category, edit-distance metrics and two repositories.
- Evidence: measured (small test sets).
- Relevance: **conflicts with a strong H1**. In-context examples alone did not make models adopt
  local style. Models lean on priors, so imitation is selective. It is strong for salient nearby
  patterns (#12, #15) and weak for diffuse house style (#3).

### 27. 2025 GenAI Code Security Report (blog)
- https://www.veracode.com/blog/genai-code-security-report/ · Veracode · Jul 2025 · vendor research
- Key points:
  - 100+ LLMs were tested on curated tasks in Java, Python, C# and JavaScript.
  - 45% of samples introduced OWASP Top 10 flaws. Java failed 72%, C# 45%, JavaScript 43% and
    Python 38%. 86% failed to defend against XSS.
  - Security pass rates were flat across model size and date, while functional correctness improved.
  - The page does not say whether prompts carried security context.
- Evidence: measured (vendor benchmark, method only partly disclosed).
- Relevance: group C, baseline. Insecure defaults exist without any bad context. Security needs
  deterministic SAST gates regardless of codebase quality.

### 28. Agentic Fitness Functions for Evolutionary Architecture
- https://infoq.com/articles/agentic-fitness-functions-evolutionary-architecture · Mahato, Sieczkowski, Kuppusamy · Aug 2026 · practitioner article
- Key points:
  - Deterministic fitness functions should stay the primary enforcement for measurable invariants:
    dependency direction, schemas, latency budgets and security policy.
  - LLM-judged ("agentic") fitness functions cover judgment-heavy drift such as boundary erosion,
    semantic contract drift and stale ADRs. They should be advisory, rubric-bound, calibrated on
    20-50 past changes, and routed to humans when confidence is low.
  - No empirical results are given.
- Evidence: opinion.
- Relevance: a clean split of deterministic versus inferential sensors, consistent with #15, #16
  and #22.

### 29. CodeHealth Predicts the Token Cost of Agentic Code Review (abstract only)
- https://arxiv.org/abs/2610.21914 · Heander, Borg, Söderberg, Rydenfält · Oct 2026 · pre-registered preprint
- Key points:
  - 465 agent-authored PRs from 246 repositories (AIDev) went through a frozen five-agent
    review-and-fix pipeline with three LLMs.
  - Each CodeHealth point went with 3.5-6.1% lower token cost. The association sat in the review
    stage, where agents iterated more on unhealthy code.
  - Adjusting for file size absorbed the effect, so it is likely mediated by file size.
  - Batch fixing left median CodeHealth unchanged.
- Evidence: measured (n=465, observational).
- Relevance: group D. Unhealthy code costs agents more, but mostly because files are large. File
  size is a cheap deterministic proxy.

### 30. Asleep at the Keyboard? Assessing the Security of GitHub Copilot's Code Contributions (abstract only)
- https://arxiv.org/abs/2108.09293 · Pearce et al. · Aug 2021 · paper (arXiv abstract read)
- Key points:
  - 89 CWE-oriented scenarios produced 1,689 programs. About 40% were vulnerable.
  - Scenarios target high-risk CWEs, such as those on MITRE's Top 25 list.
  - The study varies weakness type, prompt and domain. Its findings on context effects were not
    read here.
  - Limits visible from the abstract: one tool at one point in time, and researcher-built prompts.
- Evidence: measured (1,689 programs, 2021 model).
- Relevance: group C, historical baseline for insecure output.

### 31. Is GitHub's Copilot as Bad as Humans at Introducing Vulnerabilities in Code? (abstract only)
- https://arxiv.org/abs/2204.04741 · Asare, Nagappan, Asokan · Apr 2022 · paper (arXiv abstract read)
- Key points:
  - Copilot was prompted with C/C++ contexts where humans had introduced real vulnerabilities.
  - It reproduced the vulnerable code about 33% of the time and the fix about 25% of the time.
  - It was more likely to produce vulnerable code for older vulnerabilities, and behaviour varied
    by vulnerability type.
  - The authors conclude Copilot is not as bad as humans at introducing vulnerabilities.
- Evidence: measured (C/C++ vulnerability dataset, 2022 model).
- Relevance: group B/A boundary. In a context that previously led humans astray, the model
  reproduced the original flaw a third of the time.

### 32. Investigating the Smells of LLM Generated Code (abstract only)
- https://arxiv.org/abs/2510.03029 · Paul, Zhu, Bayley · Oct 2025 · preprint
- Key points:
  - Java code from Gemini Pro, ChatGPT, Codex and Falcon was compared with professional
    reference solutions.
  - Smells rose 63% on average (implementation +73%, design +21%). The rise was larger for
    complex and object-oriented tasks.
  - The dataset size and detection tools are not given in the abstract.
- Evidence: measured (n not visible).
- Relevance: group C. LLM output is smellier than expert code even with no bad context.

### 33. DORA Report 2025 landing page (abstract only)
- https://dora.dev/dora-report-2025/ · DORA / Google · Sep 2025 · landing page
- Key points:
  - It states that AI's primary role is as an amplifier of existing strengths and weaknesses.
  - It says the largest returns come from focusing on the underlying organisational system, not
    the tools.
  - It points to a separate AI Capabilities Model companion guide.
  - It lists no capabilities, instability figures or code-quality figures.
- Evidence: opinion or summary only.
- Relevance: corroborates #21's framing only.

---

## Could not fetch

- CodeScene whitepaper "AI-Ready Code" and the Jan 2026 press release on "30% defect risk".
  These were seen in search only. The underlying paper (#7) was read instead.
- SCAM 2022 preprint, "An Empirical Study of Code Smells in Transformer-based Code Generation"
  (authors not recorded). The preprint host returned an expired TLS certificate.
- TechRxiv, "Explaining the Imperfect: How do LLMs Respond to Smelly Code?" (Jan 2026): HTTP 403.
  This was the most direct in-context smell study found.
- VirtusLab, "Why architecture tests?" (an ArchUnit with/without agent experiment): HTTP 404.
- The DORA 2025 full report PDF and the AI Capabilities Model guide were not fetched. Only the
  InfoQ article and the landing page were read.
- Sabra et al. 2508.14727 (SonarQube quality of LLM Java code), Santa Molison et al. 2508.00700,
  and 2605.02741 (agent "machine signature" of debt) were seen in search snippets only.
- Not found or not fetched: controlled evidence on **type systems** as an agent guardrail, the
  **strangler pattern** with agents, and systematic **vibe-coding failure** reports. No claims
  are made about them below.

---

## Stream synthesis

### Verdict on H1

**Nuanced: partly supported, with moderate overall strength.** The strong form ("frontier agents
copy what they see, so bad code begets bad code") is supported mechanistically but has thin
direct evidence on current frontier agents. The weaker form ("unchecked AI authorship degrades a
codebase over time, and degradation compounds") is well supported.

- **A. In-context imitation (H1 proper): mechanism shown, frontier magnitude unknown.**
  - Group A has **no controlled measurement of pattern imitation**. The nearest is Dinh et al.
    (#5). One bug in context collapsed pass@1 from about 55% to about 3%, because models did not
    notice it and built on it.
  - The rest is a single demo (#12), one large experience report (#15) and qualitative RCT
    comments (#3, #17).
  - Two sources pull the other way:
    - Agents often ignore diffuse local conventions and fall back on generic priors (#3, #26).
    - Frontier tools showed no *significant* sensitivity to code health in refactoring break
      rates (#7: Claude Code broke 3.8% of healthy vs 5.2% of unhealthy files). The relative risk
      was similar to mid-size models, and the sample was underpowered, so this is inconclusive.
  - Imitation is strongest for **salient, nearby, concrete exemplars** and weakest for implicit
    house style.
- **B. Training-data memorisation:** shown (#4: 44% of bugs identical to historical bugs; #31: 33%
  of vulnerable contexts reproduced). This is a separate mechanism, and filtering does not fix it.
- **C. Aggregate degradation after adoption: strong.**
  - Two matched DiD studies (#9, #10) show persistent complexity increases (+39-42%) and warning
    increases (+18-30%). Complexity then predicts slower future delivery.
  - Duplication was **not** significant in either study. This undercuts GitClear's clone
    narrative (#1, #2), which has an opaque method.
- **D. Code health changes agent performance:** modest and model-dependent.
  - Healthy code lowered the refactoring break risk by about 15-31% relative for mid-size models
    (#7). It raised agent review token cost by 3.5-6% per CodeHealth point, mostly through file
    size (#29).
- **Counter-evidence:**
  - An underpowered RCT found no evidence that AI-co-written code was harder for others to evolve
    (#6, n=75 in phase 2).
  - AI commits net-fixed lint smells (#11).

### Mechanisms (ranked by evidence)

1. **Context treated as ground truth.** Models condition on whatever is in the window and rarely
   flag defects in it (#5, #12). In agents, retrieval decides what is in the window. The nearest
   similar file becomes the template, whatever its quality (#12, #15, #17).
2. **Generic priors over local tacit context.** When the local convention is implicit or diffuse,
   agents write "average internet code" and put edits in the wrong place (#3, #26). This degrades
   a good codebase too, so "good code begets good code" is not automatic.
3. **Local plausibility without global view.** Each change passes tests, but complexity and
   warnings accumulate (#9, #10, #20). Maintainer review rejects much test-passing work on quality
   grounds (#13, #14).
4. **Memorised historical bugs and insecure defaults**, independent of the codebase (#4, #27, #31).
5. **Within-session complexity spiral.** Unrequested features, test deletion and brute-force fixes
   (#17, #18).

### Counter-mechanisms

| Counter-mechanism | Type | Cost | Evidence |
|---|---|---|---|
| Custom lint rules with remediation messages, run in the agent loop and as a merge gate | Deterministic | Medium (rule authoring; LLMs can draft rules) | Experience: #15, #22. Thoughtworks endorsement: #19 |
| Structural or architecture tests (dependency direction, layering) | Deterministic | Medium | Experience: #15. Opinion: #28. No controlled study fetched (the VirtusLab experiment was unreachable) |
| Code-health or static-analysis score fed to the agent during the task (MCP or tool) | Deterministic sensor, agent acts | Low to medium | Measured, vendor: #8 (52% vs 5.7% of files fully de-smelled). Supported by #29 |
| SAST and security gates | Deterministic | Low | Measured need: #27, #11 (security net-negative). Snyk advice: #12 |
| Codemods plus LLM for pattern migration (AST detection, build/test validation, human review) | Hybrid; detection and validation deterministic | High per migration, cheap per site | Experience at scale: #24 (about 50% time saved, 80-87% AI edits landed) |
| Background "garbage collection" or refactoring agents opening small PRs against golden principles | Inferential, scheduled | Medium (review load) | Experience: #15, #16. No outcome metrics |
| Reference implementation or golden exemplars served to the agent | Prompt or context (curated) | Low to medium | Experience: #17 (the most effective steering lever). Indirect: #25 |
| Small, test-gated, tidy-first steps (TDD, separating structural from behavioural commits) | Process, partly enforceable (gate on tests and warnings) | Low | Experience: #18 (necessary, not sufficient) |
| Fix existing defects first so they cannot be copied | Process | Varies | Experience: #12, #15 |
| Maintainer-style quality review beyond tests | Inferential or human | High (humans) | Measured gap: #13, #14 |
| Readiness scoring (lint, types, tests, docs present) | LLM-judged checklist | Low | No outcome validation: #23 |
| Principles documents or rules prose (AGENTS.md) | Prompt-only | Low | Weak. A large AGENTS.md failed (#15). Prose is unenforced (#22). RAG and prompting did not transfer style (#26) |
| LLM-judged ("agentic") fitness functions | Inferential, advisory | Medium (calibration) | Opinion only: #28 |
| Type systems, strangler pattern | n/a | n/a | No evidence fetched in this stream |

### Findings

1. Controlled evidence shows that a single flaw in context can wreck completion quality. Models
   do not notice it (#5: about 90% identical completions; pass@1 fell from 55% to 3%). This is the
   core of H1. It is shown only for 2023-era small models.
2. Whether frontier agents are sensitive to bad code is unresolved. Claude Code's refactoring
   break rate was 3.8% on healthy and 5.2% on unhealthy code (#7). That gap was not significant,
   but the relative risk (about 0.73) matches mid-size models, and n=1,000 is underpowered. H1's
   "frontier agents" clause is the least proven part.
3. Agents also fail to adopt diffuse local conventions (#3, #26). Their default is generic
   priors. Imitation appears strongest for concrete, nearby exemplars (#12, #15, #17), though the
   relative frequency of the two failure modes is unmeasured.
4. AI and agent adoption is followed by persistent complexity (+39-42%) and warning (+18-30%)
   growth, and that growth predicts later slowdown (#9, #10). Both studies are intent-to-treat
   with shared authors, and #10 has imperfect pre-trends. The compounding is through complexity,
   not duplication.
5. Tests are a weak quality gate. Maintainers would reject a large share of test-passing agent PRs,
   mostly over quality, style, docs and coverage (#13, #14).
6. The one large-scale agent-authored codebase fetched here kept quality through **deterministic
   linters, structural tests and continuous cleanup agents**, not through longer instructions
   (#15). Prose rules failed there (#15). Prose is unenforceable across files (#22).
7. Feeding a deterministic quality score to the agent during the task changed outcomes
   dramatically: 52% vs 5.7% of files fully cleaned (#8, vendor, n not stated).
8. Killing a bad pattern works best as a migration. Detect it deterministically, rewrite it with
   an LLM, validate with build and tests, and gate it with a lint rule so it cannot return (#22,
   #24).
9. Security flaws need deterministic gates whatever the codebase quality. Models produce them by
   default (#27: 45% of samples) and from memory (#31: 33%).
10. With human oversight on small tasks, an underpowered RCT found no maintainability penalty
    for AI-co-written code (#6). The harm signals come from settings where review is likely thin
    and volume high (#9, #10, #19), an inference rather than a measured interaction.

### Conflicts

- **Duplication:** GitClear reports clone growth (#1), but both DiD studies found no significant
  duplication effect (#9, #10).
- **Maintainability:** the RCT found no downstream maintainability penalty, though it was underpowered (#6). The DiD studies
  show complexity growth (#9, #10). The difference may be task scale and review intensity.
- **Imitation vs ignoring:** agents copy salient patterns (#12, #15) but ignore implicit
  conventions (#3, #26). H1 as stated covers only the first.
- **Health sensitivity:** significant for mid-size models. For frontier tools in the same study
  it was not significant, but the relative effect was similar and the sample smaller (#7).
- **Net effect on smells:** AI commits net-fixed smells (#11), while LLM output is smellier than
  expert code (#32). The baselines differ: existing code versus reference solutions.
- **Data quality:** several key numbers are vendor-produced (#1, #2, #7, #8, #23, #27). GitClear
  and CodeScene marketing overstate their papers, for example "defect risk" where the paper
  measures refactoring break rate.

### Open questions

- Do current frontier agents (Claude Opus or Sonnet 4.5+ in agent loops with search) copy a
  planted bad pattern from a sibling file when a good one also exists? No controlled study was
  found. The factory could run this as a small internal eval: plant a bad and a good exemplar,
  then measure which one the agent copies.
- Does a lint gate in the loop measurably reduce the complexity and warning growth seen in #9 and
  #10? Only experience reports exist (#15, #22).
- How fast should cleanup agents run before their PR volume becomes the human bottleneck (#24)?
- Can a harness be retrofitted to a high-entropy brownfield codebase without drowning it in
  alerts (#16)? A ratchet that gates only new and changed code is the obvious candidate, but it is
  untested here.
- Do type systems and strict compilers reduce propagation more than linters? This stream found no
  data.

### Implications for the factory core

1. **Make deterministic sensors the core, and prose the explanation.**
   - Every recurring review finding becomes a lint rule or structural test with a remediation
     message. It runs in the agent loop and at the merge gate (#15, #22).
   - Rules files and principles stay short maps (#15) that explain *why* a rule exists. They are
     not the enforcement.
2. **Use a ratchet, not a big-bang cleanup, for existing bad code.**
   - Gate new and changed lines strictly, and let legacy violations stand under a baseline file
     that may only shrink. This sidesteps the alert flood (#16) and stops new copies.
   - Fix the worst high-traffic patterns first, because those are the ones agents will retrieve
     (#12, #15).
3. **Quarantine bad exemplars and publish good ones.**
   - Mark deprecated patterns machine-detectably as a lint violation (#22), so an agent copying
     one fails fast.
   - Keep a small, compilable reference implementation or "golden path" per common task type and
     point agents at it (#17).
   - Prefer refactor-first only on the files a story touches. Do not refactor-first repo-wide.
4. **Treat pattern removal as a codemod-backed migration** with deterministic detection, LLM
   rewrite, build/test validation and a permanent lint guard (#24). Do not leave it to agents to
   notice.
5. **Add a quality gate beyond tests.**
   - Run static analysis, complexity and size deltas, and security scans on each PR. Use an
     inferential reviewer only for judgment calls (#13, #14, #28).
   - Track complexity and warning trends per repository. #9 shows they lead velocity loss.
6. **Schedule entropy control.** Run background agents that open small, fast-to-review cleanup PRs
   against the golden principles (#15). Cap their volume so human review does not become the
   bottleneck (#24).
