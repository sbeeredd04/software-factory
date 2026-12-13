# Stream 07 - Human role, comprehension and oversight (RQ5)

- Stream: RQ5, the human's role when agents write most of the code
- Research date: 2026-11-27
- Sources fetched and read beyond the abstract: 26 (entries 1-2, 4-22, 24-28)
- Abstract-only sources, listed and marked, not in the count: 4 (entries 3, 23, 29, 30)
- Method: WebSearch to locate, WebFetch or a local PDF read (pdftotext / page render) to read.
  Raw PDF copies kept under the session scratchpad `raw/` directory only. Figures that a source
  reports from other studies are marked "as reported by", not counted as separate sources.

Evidence labels: **measured** (controlled or observational data), **theory** (a model or
argument from prior research), **experience** (a practitioner's report of what happened to
them), **opinion** (a recommendation without data behind it).

---

## Part A - Human factors foundations

### 1. Ironies of Automation
- https://gwern.net/doc/sociology/technology/1983-bainbridge.pdf · Lisanne Bainbridge (UCL) ·
  Automatica 19(6), 1983 · peer-reviewed paper (read in full, 5 pages)
- Key points:
  - Designers who automate what they can leave the operator with whatever they cannot automate.
    That leftover set is arbitrary and often the hardest work.
  - Manual and cognitive skills decay when they go unused. A former expert who only monitors
    becomes an inexperienced operator at the moment a takeover is needed.
  - Vigilance research shows people cannot sustain attention on a rarely-failing source for more
    than about half an hour: it is "humanly impossible to carry out the basic function of monitoring
    for unlikely abnormalities". Alarms and alarms-on-alarms are needed.
  - If the computer decides faster and on more criteria than a human could, the human can only
    check its decisions at some higher, meta level of acceptability, which is itself hard.
  - Take-over needs working knowledge of the current state, which takes time to build. Fast
    failures need automatic recovery; slower ones allow a human to diagnose.
  - Final irony: the most reliable automation, with the rarest manual interventions, needs the
    largest investment in operator training. Proposed mitigations: periodic hands-on practice,
    simulators, displays matched to the operator's level of thinking, and attention to how the
    computer's reasoning is shown.
- Evidence: theory, grounded in process-control and flight-deck studies of its era.
- Relevance: all seven human-role questions. It predicts the review-and-takeover problem in agentic
  coding: the human is asked to monitor rare failures and to take over the hardest cases, while
  losing the practice that makes takeover possible. Mapping to coding is analogy, not measurement.

### 2. Programming as Theory Building
- https://pages.cs.wisc.edu/~remzi/Naur.pdf · Peter Naur (1985), book reprint with an editor's
  introduction · essay (read pp. 227-229 of the scan only: introduction, two cases, start of
  Ryle's notion of theory)
- Key points:
  - Programming is the programmers building a theory of how the program maps to the world; the
    program text and documents are secondary. Naur calls documentation "an auxiliary, secondary
    product".
  - Case 1: a team given a compiler plus full documentation and design notes still proposed
    extensions as patches that ignored the design. The original team spotted this at once. Ten
    years later, without the original team, the structure was still visible but made ineffective.
  - Case 2: fault-finding programmers on a large real-time system relied on their own knowledge
    and the annotated text, and could not imagine documentation that would help them more.
  - Naur concludes that continued adaptation and correction of large programs depends on
    knowledge held by programmers closely and continuously connected with them.
  - The editor's introduction: the designer's job is to pass on the theories behind the design,
    which includes tacit knowledge, not only the design itself.
- Evidence: experience (two cases) and theory.
- Relevance: "What happens when the developer doesn't know what is being developed?" In Naur's
  cases, text and documentation without the original team failed to carry the design, and later
  changes eroded it. Implies that
  generated documentation alone cannot keep a codebase changeable; some holder of the theory is
  needed, or the theory must be rebuilt.

### 3. Complacency and Bias in Human Use of Automation: An Attentional Integration (abstract only)
- Europe PMC record for PubMed 21077562 · Raja Parasuraman, Dietrich Manzey · Human Factors
  52(3), 2010 · review paper (full text blocked, 403)
- Key points:
  - Complacency appears under multi-task load, when manual tasks compete with monitoring.
  - Complacency appears in both novices and experts and is not removed by simple practice.
  - Automation bias produces omission and commission errors when aids are imperfect; it is not
    prevented by training or instructions and affects teams as well as individuals.
  - Both are attention effects arising from person, situation and automation characteristics.
- Evidence: theory built on a review of measured studies (abstract only read).
- Relevance: rubber-stamp review. If instruction and training do not fix bias, a factory cannot
  rely on telling reviewers to "be careful"; it needs structural mitigations (what is shown, when,
  and what must be proven before approval).

### 4. Human-Centered Artificial Intelligence: Reliable, Safe & Trustworthy
- https://arxiv.org/abs/2002.04087 · Ben Shneiderman (UMD HCIL tech report 2020-01) · Feb 2020 ·
  technical report (read intro, framework, design principles)
- Key points:
  - Critiques the one-dimensional Sheridan-Verplank ten levels (and SAE driving levels) for
    implying that more automation must mean less human control.
  - Proposes two independent axes, human control and automation, with the goal of high on both
    for complex, poorly understood tasks; low control with high automation only where there is
    no time for human action and designs are proven.
  - Cites the Parasuraman, Sheridan and Wickens (2000) four stages (acquire information, analyze,
    decide, act) as a refinement, not a fix.
  - "Prometheus Principles" for keeping control while automating: continuous display of objects
    and actions, rapid incremental reversible actions, informative feedback, progress indicators,
    and completion reports.
- Evidence: theory and opinion.
- Relevance: "How can the human stay informed?" The principles read as a checklist for an agent
  run's interface: visible state, reversible steps, progress, and a completion report.

### 5. Out-of-the-loop performance problem
- https://en.wikipedia.org/wiki/Out-of-the-loop_performance_problem · Wikipedia · retrieved
  2026-11-27 · encyclopedia entry
- Key points:
  - Defines the out-of-the-loop problem as performance loss from automation: lost skills and
    situation awareness through complacency and reduced vigilance, leaving operators unable to
    take manual control after failure.
  - Attributes several incidents to it, including Three Mile Island, Air France 447 and the 2012
    Knight Capital trading loss.
  - Points to Endsley and Kiris (1995) and Kaber and Endsley (1997) on level of control; the page
    itself gives no findings from them.
- Evidence: theory (secondary summary).
- Relevance: the page lists a trading-software incident (Knight Capital) alongside aviation and
  nuclear cases, so the problem is not confined to physical control rooms. Thin source; used only
  for the definition.

## Part B - Comprehension, cognitive debt and skill

### 6. How AI Assistance Impacts the Formation of Coding Skills
- https://www.anthropic.com/research/AI-assistance-coding-skills · Judy Hanwen Shen, Alex Tamkin
  (Anthropic) · 2026-01-29 · RCT write-up (arXiv 2601.20245)
- Key points:
  - 52 mostly junior engineers learned an unfamiliar async library (Trio); half had a chat
    assistant during the task.
  - AI group was not significantly faster (about 23 vs 25 minutes, p = 0.391) but scored lower on
    the follow-up quiz: 50% vs 67% (Cohen's d = 0.738, p = 0.01). The largest gap was debugging.
  - Patterns with high scores: generate then ask follow-up questions, ask for code plus
    explanation, or ask only conceptual questions. Low scores: full delegation, progressive
    reliance, letting the AI debug.
  - Limits: small sample, immediate quiz, chat assistant rather than an agent; the authors expect
    agentic tools could have a larger effect.
- Evidence: measured (RCT), with the pattern analysis observational.
- Relevance: "Is there a line beyond which not knowing is fine?" Delegation costs the very skill
  (debugging) that oversight needs. How the human engages matters more than whether AI is used.

### 7. How AI Is Transforming Work at Anthropic
- https://www.anthropic.com/research/how-ai-is-transforming-work-at-anthropic · Anthropic Societal
  Impacts · data collected August 2025 (publication date not shown on the fetched page) · survey
  (132), interviews (53), and 200k Claude Code transcripts
- Key points:
  - Self-reported Claude use rose from 28% to 59% of daily work; consecutive tool calls per
    transcript rose from 9.8 to 21.2 while human turns fell from 6.2 to 4.1.
  - More than half said they can fully delegate only 0-20% of their work; most still supervise.
  - Engineers delegate what is easy to verify, low-stakes, repetitive or well-scoped, and keep
    high-level design and "taste".
  - Names a "paradox of supervision": supervising Claude needs the skills that overuse erodes.
  - Mitigations used: deliberately coding without AI, staged trust, staying in domains they can
    verify.
- Evidence: measured (usage logs) plus self-report (survey, interviews); authors flag selection
  and recall bias.
- Relevance: "What needs a human?" Practitioners already draw the line at verifiability and
  stakes, and keep design. The paradox is Bainbridge restated by the people living it.

### 8. The Impact of Generative AI on Critical Thinking
- https://advait.org/files/lee_2025_ai_critical_thinking_survey.pdf · Hao-Ping Lee (CMU), Advait
  Sarkar et al. (Microsoft Research) · CHI 2025 · survey paper (read intro, results 4.2-4.3,
  discussion 6.1)
- Key points:
  - 319 knowledge workers, 936 examples; critical thinking was reported in about 60% (555).
  - Confidence in the AI doing the task predicted less critical thinking (beta = -0.69,
    p < 0.001); confidence in doing it oneself (beta = 0.26) and in evaluating AI output
    (beta = 0.31) predicted more.
  - Barriers: awareness (task seen as trivial, trust in AI), motivation (lack of time; checking
    seen as outside one's job when another team verifies), ability (lacking domain knowledge to
    check the output).
  - Work shifts from production to verification, integration and "task stewardship".
  - Notes that practicing critical thinking only on high-stakes tasks is risky, citing Bainbridge.
- Evidence: measured (self-report survey, regression; correlational, not causal).
- Relevance: rubber-stamp review. When verification belongs to someone else, people stop
  thinking. A factory that splits authoring from review across agents and humans should
  expect this diffusion of responsibility.

### 9. Cognitive Debt (blog)
- https://margaretstorey.com/blog/2026/02/09/cognitive-debt/ · Margaret-Anne Storey (University
  of Victoria) · 2026-02-09 · essay
- Key points:
  - Cognitive debt is lost shared understanding that lives in developers' heads, not in code;
    builds on Naur's theory view.
  - Classroom case: a student team stalled around week 7-8 because no one could explain the
    design decisions or how parts fit.
  - Suggests at least one person fully understands each AI-generated change before it ships, and
    that teams record why, not just what.
  - Warning signs: reluctance to change code, reliance on one or two people, the system feeling
    like a black box.
- Evidence: experience (one case) and theory.
- Relevance: "What happens when the developer doesn't know?" Gives a concrete symptom list a
  factory could watch for.

### 10. From Technical Debt to Cognitive and Intent Debt
- https://arxiv.org/abs/2603.22106 · Margaret-Anne Storey · v4 April 2026 · position paper (read
  full body via PDF)
- Key points:
  - No single person needs to understand the whole system; what matters is sufficient shared
    understanding across the team to support safe change. Cognitive debt is old; its rate of
    accumulation and invisibility under AI are new.
  - Triple Debt Model: technical debt in code, cognitive debt in people, intent debt in artifacts
    (missing rationale, goals and constraints). Each can cause the others.
  - Distinguishes cognitive offloading (handing a discrete task to a tool) from cognitive
    surrender (adopting output with little scrutiny), citing Shaw and Nave on surrender inflating
    confidence.
  - Diagnostics: unexpected results from changes, slow onboarding, lost knowledge of who knows
    what, low bus factor; for intent debt, behavior drift and agents needing heavy clarification.
  - Mitigations: system walkthroughs where developers explain code they did not write,
    retrospectives, and reimplementation by an agent to rebuild understanding; executable intent
    (BDD), ADRs, and context artifacts.
  - "Treat understanding as a deliverable." Warns against AI-generated explanations that give the
    appearance of understanding without the work of building it.
  - Points for debate: whether intent should be documented at all or reconstructed on demand, and
    whether some cognitive debt is an acceptable strategy, as managers have always trusted teams.
- Evidence: theory and opinion; no new data.
- Relevance: "How can design keep up?" Intent debt is the design-keeping problem; intent is best
  captured when the decision is made, not recovered later.

### 11. Comprehension Debt in GenAI-Assisted Software Engineering Projects
- https://arxiv.org/html/2604.13277 · Muhammad Ovais Ahmad (Karlstad University) · April 2026,
  EASE 2026 · qualitative study
- Key points:
  - 621 reflective diaries from 207 students in Scrum teams over eight weeks, thematic analysis.
  - Four accumulation patterns: black-box acceptance, context mismatch, dependency-induced
    atrophy, and verification bypass (students lacking domain knowledge cannot detect AI errors).
  - One protective pattern: using GenAI as a scaffold (ask for explanations, rewrite before
    commit).
  - GenAI amplifies the user's existing orientation; atrophy feeds the inability to verify.
  - No prevalence counts; self-reported data from one course.
- Evidence: measured (qualitative, self-report).
- Relevance: supports oral walkthroughs and comprehension-focused retrospectives as checks.

### 12. Comprehension Debt: the hidden cost of AI generated code
- https://addyosmani.com/blog/comprehension-debt/ · Addy Osmani · 2026-03-14 · essay
- Key points:
  - Comprehension debt is the gap between how much code exists and how much anyone understands;
    unlike technical debt it gives false confidence rather than friction.
  - Human review used to spread understanding; AI volume and plausible-looking output break that
    loop. Juniors can now generate faster than seniors can audit.
  - Neither tests nor detailed specs replace understanding: nobody tests behavior they never
    thought to specify, and a spec complete enough to replace review approaches the program.
  - Velocity, DORA and coverage metrics can stay healthy while comprehension erodes.
  - Mitigations: state what a change should do before writing it; keep a system-level mental
    model; separate "tests passed" from "I understand why".
- Evidence: opinion, citing the Anthropic RCT (source 6).
- Relevance: "How can a human keep up with shipped code?" Argues they cannot by reading all of
  it, and need an explicit model at the system level.

## Part C - Review as the bottleneck

### 13. Modern Code Review: A Case Study at Google
- https://storage.googleapis.com/gweb-research2023-media/pubtools/4476.pdf · Caitlin Sadowski,
  Emma Söderberg, Luke Church, Michal Sipko, Alberto Bacchelli · ICSE-SEIP 2018 · empirical
  study (read pp. 1-6)
- Key points:
  - 12 interviews, 44 survey responses, logs of about 9 million reviewed changes.
  - Review was introduced "to force developers to write code that other developers could
    understand", not mainly to find bugs.
  - Developers expect education, maintaining norms, gatekeeping and accident prevention; review
    also serves as a history for later auditing.
  - Ownership and readability certification decide who must approve; usually one reviewer.
  - Median full-review latency under 4 hours; over 80% of changes need at most one round of
    comments; over 35% of changes touch one file.
- Evidence: measured.
- Relevance: review has always been a comprehension and knowledge-spreading mechanism. Replacing
  it with automated checks keeps the gate but drops the education function.

### 14. Agentic Code Review
- https://addyosmani.com/blog/agentic-code-review/ · Addy Osmani · 2026-06-15 · essay with
  compiled data
- Key points:
  - Argues verification is the new bottleneck. As reported by Osmani (not read here): Faros AI
    data shows review time up 441.5% and PRs merged with zero review up 31.3% with AI adoption;
    CodeRabbit found about 1.7x more issues in AI-coauthored PRs (vendor data).
  - Recommends tiering review by risk (blast radius, lifetime, how many must understand it), not
    by author.
  - Require evidence before review: purpose, size, test output, proof tests ran. Scrutinize test
    changes more than code changes; treat CI changes as suspicious.
  - Capture agent reasoning as a decision log on the PR; use two differently built AI reviewers
    for high-stakes code; a human owns the merge.
  - Humans keep: accountability, whether to build it at all, high-blast-radius paths, unspecified
    behavior, and auditing the automated reviewers (on the loop).
- Evidence: opinion supported by secondhand measured data, much of it from tool vendors.
- Relevance: "When does a human come in?" Gives a three-tier risk scheme the factory could adopt
  as a starting point.

### 15. Your job is to deliver code you have proven to work
- https://simonwillison.net/2025/Dec/18/code-proven-to-work/ · Simon Willison · 2025-12-18 ·
  essay
- Key points:
  - The author, not the reviewer, must prove the change works: manual run plus an automated test
    that fails if the implementation is reverted.
  - For changes hard to show in text, attach a screen recording to the PR.
  - Agents can do this proving: teach them to run the code, take screenshots, write tests.
  - Submitting large unproven patches shifts the real work onto reviewers.
- Evidence: opinion, experience.
- Relevance: "How can the human stay informed?" Evidence bundles (test output, recordings) are a
  cheaper way to inform a human than reading diffs.

### 16. Same Scrutiny, More Time: Eye Tracking Insights into Reviewing LLM-Labelled Code
- https://arxiv.org/html/2606.26505 · Ranim Khojah, Francisco Gomes de Oliveira Neto, Mazen
  Mohamad, Julian Frattini, Philipp Leitner · v2 Aug 2026, ASE 2026 · controlled experiment
- Key points:
  - 32 practitioners from 20 organisations reviewed four PRs under eye tracking; some (human-
    written) segments were labelled as LLM-generated.
  - Labelled code drew longer fixation (up to about 60% more for a 25-line segment) but no
    difference in thoroughness (saccade length).
  - 62.5% said their criteria did not change; reviewers' stated care did not match gaze data.
  - Some reviewers used the original prompt as a requirement to check against.
  - Recommends a concrete verification process rather than "extra care", clarity on who verifies,
    and prompts kept as on-demand metadata.
- Evidence: measured (defect detection not measured).
- Relevance: rubber-stamp review. Telling reviewers code is AI-written buys time, not scrutiny.

### 17. These Aren't the Reviews You're Looking For: How Humans Review AI-Generated Pull Requests
- https://arxiv.org/html/2605.02273 · Kacper Duma et al. (Nicolaus Copernicus University) · May
  2026, EASE 2026 · repository mining study (AIDev dataset)
- Key points:
  - Broad set (repos with at least one agent PR): 61.38% of 33,596 agent PRs had no review;
    observable human involvement 15.9%.
  - Matched set (repos with both agent and human PRs): agent PRs went unreviewed less often than
    human PRs (28.92% vs 34.52%), and human involvement was about equal (30.1% vs 30.8%).
  - The kind of review differs: of reviewed PRs in the matched set, human-only review was 8.08%
    for agent PRs vs 25.21% for human PRs; agents wrote about 72% of comments on agent PRs.
  - Human comments on agent PRs steer the agent rather than evaluate code about a quarter of the
    time (25.92% matched set), versus 1.63% on human PRs.
  - Concludes review counts are unreliable as a proxy for human oversight.
- Evidence: measured (open-source GitHub data).
- Relevance: "How can a human keep up?" Where agent PRs cluster, most get no review; where humans
  and agents mix, coverage is similar but human review turns into steering plus agent review. A
  factory cannot treat "PR was reviewed" as proof of oversight.

### 18. Trust-Calibrated Code Review (participatory design study)
- https://arxiv.org/html/2606.01969v1 · Lo Gullstrand Heander, Emma Söderberg (Lund), Agnia
  Sergeyuk, Ilya Zakharov, Nikita Mukhortov (JetBrains) · 2026-06-01 · design study
- Key points:
  - 17 experienced developers; frames multi-file LLM change review as trust calibration rather
    than diffing.
  - Proposed three levels: overview (architecture and data-flow diagrams, an LLM walk-through of
    rationale), file analysis (risk per file and per line, a traffic-light judge), and chunks
    linked to the prompt and reasoning that produced them.
  - A core complaint was that AI output shows uniform confidence across code.
  - Validation survey (n = 43 after removing 54 likely LLM-generated responses): 63% expected less
    review effort, 67% said it would help judge trustworthiness. Expectations, not outcomes.
- Evidence: measured (design study and survey of expectations).
- Relevance: "How can the human stay informed?" A concrete layout: diagram and narrative first,
  risk heat map second, line-level provenance last.

## Part D - Levels of autonomy and oversight in practice

### 19. Levels of Autonomy for AI Agents
- https://arxiv.org/html/2506.12469v2 · K. J. Kevin Feng, David W. McDonald, Amy X. Zhang
  (University of Washington) · v2 July 2025 · conceptual paper
- Key points:
  - Five levels defined by the user's role: operator, collaborator, consultant, approver,
    observer.
  - Autonomy is a design choice separate from capability.
  - Approver level (L4) suits lower-stakes decisions but risks rubber-stamping; observer level
    (L5) only for closed or sandboxed environments.
  - Proposes autonomy certificates that set a maximum level and must be renewed when tools, model
    or environment change.
- Evidence: theory.
- Relevance: "When does a human come in?" Suggests setting the level per task by stakes, and
  re-certifying when the harness changes.

### 20. The Five Levels: from Spicy Autocomplete to the Software Factory
- https://www.danshapiro.com/blog/2026/01/the-five-levels-from-spicy-autocomplete-to-the-software-factory/
  · Dan Shapiro · 2026-01-23 · essay
- Key points:
  - Levels 0-5 from manual to "dark factory". Level 3: the human manages several agents and
    reviews diffs; he says almost everyone tops out here.
  - Level 4: the human writes specs, crafts skills, leaves agents running and checks whether
    tests pass; Shapiro places himself here.
  - Level 5: a black box that turns specs into software; he says small teams already do it.
  - Does not explain how review or understanding work at level 5.
- Evidence: opinion, experience.
- Relevance: frames the factory's target; the missing piece at levels 4-5 is exactly how
  understanding is maintained.

### 21. Agentic Autonomy Levels
- https://addyosmani.com/blog/agentic-autonomy-levels/ · Addy Osmani · 2026-07-02 · essay
- Key points:
  - Six levels from assist to "managed-by-exception orchestration", where the human designs
    operating policies and steps in on failures or escalations.
  - Approval at every step (level 1) suffers approval fatigue.
  - The autonomy level should follow the verification available, capped by risk and
    reversibility; move up only once evidence accumulates.
  - Every run should have a contract naming who is involved and when, a budget and a stop
    condition.
- Evidence: opinion.
- Relevance: management by exception needs pre-agreed escalation conditions, not ad hoc review.

### 22. Measuring AI Agent Autonomy in Practice
- https://www.anthropic.com/research/measuring-agent-autonomy · Anthropic Societal Impacts ·
  2026-02-18 · observational study
- Key points:
  - Full auto-approve rises from about 20% of sessions (under 50 sessions of experience) to over
    40% by 750 sessions; interruptions also rise, from about 5% to 9% of turns.
  - On the most complex tasks Claude stops to ask for clarification more than twice as often as
    humans interrupt it. Top reasons it stops: presenting a choice of approaches (35%), gathering
    diagnostics (21%).
  - Top reasons humans interrupt: missing context or corrections (32%).
  - Public API: 73% of tool calls have some human involvement (upper bound); 0.8% irreversible.
  - Recommends designing for visibility and easy redirection rather than approve-every-action;
    advises policymakers not to mandate per-action approval.
- Evidence: measured (about 500k sessions), with interpretations.
- Relevance: "When does a human come in?" Experienced users move from approving to monitoring and
  interrupting. Agent-initiated questions are already a larger channel than human interrupts.

### 23. Plausible Is Not Enough: Trust and Evidence in AI-Authored Pull Request Review (abstract only)
- https://arxiv.org/abs/2610.21144 · Md Shamimur Rahman, Khairul Alam, Banani Roy, Chanchal K. Roy
  · 2026-10-15 · survey (HTML returned 404; abstract only)
- Key points:
  - 239 practitioners in 31 countries, matched questions on AI vs human PRs.
  - 64.9% report lower initial trust in AI PRs; 61.1% demand more evidence; willingness to block
    under residual uncertainty rises from 19.4% to 43.9%.
  - Frames AI PR review as a problem of evidence ownership; tools should show provenance and
    separate generated claims from human-validated evidence.
- Evidence: measured (self-report).
- Relevance: stated stricter review; contrast with source 16, where behavior did not match.

### 24. METR early-2025 study of AI and experienced open-source developers (descriptive title)
- https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/ · METR · 2025-07-10 ·
  RCT write-up (page marked out of date)
- Key points:
  - 16 experienced developers, 246 issues in their own large repositories, randomized AI
    allowed/disallowed.
  - Measured 19% slower with AI; developers had forecast 24% faster and afterward believed 20%
    faster.
  - Early-2025 tools; small sample; time self-reported.
- Evidence: measured.
- Relevance: humans' self-assessment of agent help is unreliable, so a factory should measure
  outcomes rather than rely on how fast it feels.

### 25. METR uplift update on the late-2025 study (descriptive title)
- https://metr.org/blog/2026-02-24-uplift-update/ · METR · 2026-02-24 · RCT update
- Key points:
  - 57 developers, 143 repos, 800+ tasks. Estimates: -18% time for returning developers, -4% for
    new ones; all intervals include zero.
  - Many heavy AI users refused AI-disallowed work and 30-50% skipped tasks they did not want to do
    without AI, so the estimate is likely a lower bound.
  - Developers running several agents at once found time tracking unreliable.
- Evidence: measured, by the authors' account weak.
- Relevance: the 19% slowdown is not current. The unchanged lesson is that perceived and measured
  benefit diverge, and that working without AI is already unwelcome to developers.

## Part E - Keeping design and decisions current

### 26. Coding Agents Love Decision Records
- https://oreilly.com/radar/coding-agents-love-decision-records/ · Duncan Davidson · 2026-10-02 ·
  essay
- Key points:
  - ADRs give agents durable intent; store in a fixed folder and reference from AGENTS.md.
  - Status rules: accepted is binding, proposed is context, superseded is history.
  - Failure: an agent kept an obsolete storage abstraction alive by building around it.
  - Failure: agents editing ADRs bloat them with justifications and promote details to rules.
  - Human role: grant permission to question decisions, review agent-proposed ADR edits, decide
    conflicts between a task and an ADR. Prefers editing in place with git as history.
- Evidence: experience, opinion.
- Relevance: "How can design keep up?" ADRs help agents but need a human curator.

### 27. Stale docs are prompt injection you wrote yourself
- https://blog.codeminer42.com/stale-docs-are-prompt-injection-you-wrote-yourself/ · Edy Silva
  (Codeminer42) · 2026-10-16 · experience report
- Key points:
  - Agents treat written records as instructions, so stale records steer them wrongly.
  - Project audit: reused ADR numbers, five accepted records silently edited, a record mandating
    Conventional Commits while 178 of the last 200 commits did not follow it.
  - Practices: one decision per file, merged records immutable (supersede instead), CI-generated
    index of standing decisions only, an 800-word warning, a drift check on every PR.
  - Division of labor: "AI checks; humans attest".
- Evidence: experience.
- Relevance: design keeps up only if drift between records and code is checked mechanically.

## Part F - Human-on-the-loop and escalation

### 28. Human-in-the-loop shouldn't rubber-stamp decisions
- https://www.techtarget.com/searchcio/feature/Human-in-the-loop-shouldnt-rubber-stamp-decisions ·
  Jim O'Donnell (TechTarget) · 2026-06-04 · trade press
- Key points:
  - Practitioners call "human in the loop" often a label, not a control; reviewers click approve.
  - Juniors' work is delegated to AI, so the humans handling escalations do not build the
    expertise to resolve them.
  - Suggested: a named accountable person able to halt without penalty; sort decisions into
    rule-based (AI), judgment calls on AI-flagged exceptions, and human-only (legal, ethical).
  - Cites Deloitte 2026: 74% plan to deploy agents within two years, 21% have mature governance.
- Evidence: opinion (interviews).
- Relevance: management by exception needs a decision taxonomy and real halt authority.

### 29. A Decoupled Human-in-the-Loop System for Controlled Autonomy in Agentic Workflows (abstract only)
- https://arxiv.org/abs/2604.23049 · Edward Cheng, Jeshua Cheng · 2026-04-24 · design paper
- Key points:
  - Treat human oversight as a separate component, not code inside each workflow.
  - Four design dimensions: intervention conditions, role resolution, interaction semantics,
    communication channel. No evaluation.
- Evidence: theory (abstract only).
- Relevance: escalation rules belong in the harness layer, not in each skill.

### 30. Lore: Repurposing Git Commit Messages as a Structured Knowledge Protocol (abstract only)
- https://arxiv.org/abs/2603.15566 · Ivan Stetsenko · 2026-03-16 · protocol proposal
- Key points:
  - Names the "Decision Shadow": diffs keep code, lose reasoning.
  - Git trailers for constraints, rejected alternatives, agent directives and verification
    metadata. No empirical results.
- Evidence: opinion (abstract only).
- Relevance: a low-cost place to put per-change rationale that both humans and agents can query.

---

## Could not fetch

- Parasuraman, Sheridan and Wickens (2000), "A model for types and levels of human interaction
  with automation" - no accessible full text; the ten Sheridan-Verplank levels were not read
  directly, only Shneiderman's account of them (source 4).
- Endsley and Kiris (1995), "The out-of-the-loop performance problem and level of control" - full
  text not reached; only Wikipedia and search snippets. Its findings are not cited here.
- Parasuraman and Manzey (2010) full text - ResearchGate returned 403; abstract only.
- Rahman et al. (2026) HTML - 404; abstract only.
- Bainbridge HTML copy (bainbrdg.demon.co.uk) - DNS failure; the gwern PDF was read instead.
- JetBrains Research blog on reviewing AI-generated code - 403 (the underlying paper, source 18,
  was read).
- Microsoft ISE "Documentation is the new source code" - 404.
- Not attempted, cited only secondhand: Faros AI, CodeRabbit and GitClear reports (via Osmani);
  Shaw and Nave on "cognitive surrender" (via Storey); Simkute et al. "Ironies of Generative AI"
  (via Lee et al.); METR's list of five slowdown factors (figure not readable).

---

## Stream synthesis

### Human-role questions

**1. What needs a human?** Accountability for what ships, the decision of whether to build
something, high-blast-radius or irreversible changes, unspecified behavior, and design and taste
(sources 7, 14, 15, 28). Practitioners at Anthropic delegate what is verifiable and low-stakes and
keep design (7, measured self-report). Strength: consistent practitioner agreement plus one
observational study; no controlled evidence on where the line should sit.

**2. When does a human come in?** At the start (intent, plan, acceptance criteria) and at
exceptions: in-the-loop means approving before each action, on-the-loop means monitoring and
intervening, and experienced Claude Code users drift from the first to the second, while agent
questions outnumber human interrupts on hard tasks (22, 28; measured). Frameworks set the level
by stakes, reversibility and available verification (14, 19, 21; opinion and theory). Bainbridge
warns the on-exception human is least practiced at the moment of need (1, theory). Strength:
medium.

**3. How can the human stay informed?** Through evidence and narrative rather than diffs: proof
artifacts such as test output and screen recordings (15), layered review views of diagram, walk-
through, risk map and provenance (18), decision logs on the PR (14, 30), and Shneiderman's
progress and completion reports (4). Strength: design studies and opinion only; no study shows any
of these improves defect detection or comprehension. Storey warns that AI-generated explanations
can give the appearance of understanding without the substance (10).

**4. How can design keep up?** By capturing intent when decisions are made (ADRs, specs, plans,
executable acceptance tests) and checking records against code for drift on every change (10, 26,
27). Stale records actively mislead agents (26, 27, experience). Strength: experience reports and
theory; no measured comparison of approaches.

**5. How can a human keep up with the code being shipped?** Often they do not: in open-source
repos dominated by agent PRs, 61% got no review, and where humans review, their role shifts from
evaluating code to steering agents (17, measured); labelled AI code draws more time but not more
thoroughness (16, measured). Google-style review worked with small changes and one owner who
understood them (13, measured). The proposed answer is to keep up at the system level
(architecture, intent, risk hot spots) and sample code by risk (12, 14); that fix is opinion.

**6. What happens when the developer doesn't know what is being developed?** Changes stop
fitting the design and erode it (2, experience); teams stall and fear touching code (9, 11,
experience and qualitative). In an RCT, AI access cut quiz scores by 17 points, most in debugging,
with full delegation the lowest-scoring pattern within the AI group (6; measured, pattern
observational). Confidence in the AI predicts less critical thinking (8, measured correlation).
Strength: medium for short-term skill loss; long-term team outcomes are unmeasured.

**7. Is there a line beyond which not knowing everything is fine?** Yes: no one ever understood
whole systems, and what matters is enough shared understanding across team and artifacts for safe
change (10). Sources put the line at what is mechanically verifiable, cheaply reversible and well
understood (4, 7, 14, 21); beyond it someone must hold the theory of each change (2, 9). Strength:
theory and opinion only; no study locates the line, and thinking exercised only on high-stakes
work decays (8).

### Failure modes and mitigations

| Failure mode | Evidence | Mitigations proposed | Mitigation evidence |
|---|---|---|---|
| Rubber-stamp review / automation bias | 3 (review of studies, abstract only), 16, 17 (measured), 19, 28 | Require proof before review (15); risk-tiered review (14); a named human with halt authority (28); show per-region risk instead of uniform confidence (18) | Opinion and design study; Parasuraman and Manzey say training and instructions alone do not fix bias |
| Loss of mental model / cognitive debt | 2, 9, 10, 11, 12 | Walkthroughs of code the developer did not write, retrospectives, agent reimplementation (10); one person understands each change (9) | Opinion; no evaluation |
| Skill atrophy (supervision paradox) | 1 (theory), 6 (measured), 7 (self-report) | Deliberate practice without AI (7); conceptual-question use instead of delegation (6); learning or explanatory modes (6) | Pattern correlation in 6; anecdote in 7 |
| Approval fatigue / decision fatigue | 21, 22, 28 | Move from per-action approval to on-the-loop monitoring with easy interrupt (22); pre-agreed escalation contracts (21) | 22 shows the behavior shift, not its safety outcome |
| Vigilance failure while monitoring | 1, 3, 5 | Alarms and anomaly signals rather than human watching (1); escalation conditions defined in the harness (29) | Theory |
| Stale design records misleading agents | 26, 27 | Status rules, superseding records, drift checks in CI, human attestation (27) | Experience |
| Diffused responsibility ("someone else verifies") | 8, 16 | Clear ownership of verification (16); a human owns the merge (14) | Measured barrier (8); remedy is opinion |
| Misjudged productivity | 24, 25 | Measure outcomes rather than perceived speed | Measured gap |

### Conflicts

- **Understanding required vs. dark factory.** Osmani and Storey treat understanding as
  non-negotiable (9, 10, 12); Shapiro's level 5 turns specs into software as a black box and
  does not say how review or understanding works (20), and the solo developer Osmani describes has
  largely stopped reviewing (as reported, 14). The conditions differ (solo, few users), which may
  be where the real line sits.
- **Capture intent vs. reconstruct on demand.** Storey argues intent must be captured when
  decided, but records the counter-view that what is needed can be reconstructed later, and that
  some cognitive debt is an acceptable strategy (10).
- **Edit ADRs in place vs. immutable records.** Davidson edits in place with git as history (26);
  Silva makes merged records immutable and supersedes them (27).
- **Stated vs. observed scrutiny.** Reviewers say they demand more of AI PRs (23, abstract only,
  self-report); eye-tracking shows more time but no more thoroughness (16), and mining shows human
  review of agent PRs shifting to steering (17).
- **Monitor and intervene vs. vigilance limits.** Anthropic finds experienced users oversee by
  monitoring and interrupting (22); Bainbridge and Parasuraman say sustained monitoring of rarely
  failing automation is exactly what humans do badly (1, 3). Interrupt rates rising with
  experience is mild evidence against complacency, but no outcome data settles it.
- **AI-generated explanations.** Walkthroughs generated by the LLM are a core feature in the
  JetBrains design (18); Storey warns they can replace real understanding with its appearance (10).

### Open questions

- Does any informing artifact (walkthrough, diagram, recording, decision log) measurably raise a
  reviewer's defect detection or later ability to change the code? No study found.
- Where, empirically, is the line of safe not-knowing for a given risk tier?
- Does on-the-loop monitoring in coding hold up for rare, severe failures, or does it show the
  aviation pattern of late detection?
- What is a usable metric for cognitive or intent debt (onboarding time, knowledge concentration,
  "unexpected result" rate)? Storey proposes candidates; none validated.
- How should the human practice the skills oversight needs when the factory removes routine work?

### Implications for the factory core

1. **Risk tiers decide when the human comes in.** Classify each change by blast radius,
   reversibility and available mechanical verification, and route review depth accordingly
   (14, 19, 21, 22). Escalation conditions live in the harness, not in each skill (29).
2. **Proof before review, produced by the agent.** Every change ships an evidence bundle: intent
   statement, test that fails on revert, run output, screenshots or recording for UI work (15).
   Test and CI changes are flagged for human attention by default (14).
3. **Inform with layered narrative, not diffs.** A per-change or per-batch report with a diagram,
   rationale walk-through, risk map and links back to the plan that produced each chunk (4, 18).
   Treat it as a pointer to the work, not proof of understanding (10).
4. **Make intent a first-class, drift-checked artifact.** Decisions and acceptance criteria are
   captured when made, carry status, and are checked against code on every PR; humans attest to
   the meaning, agents check consistency (10, 26, 27).
5. **Design against rubber-stamping structurally.** Do not rely on telling reviewers to be careful
   (3 abstract only, 16). Require one named human owner per change in the higher tiers, show where the agent was
   uncertain, and measure observable human involvement rather than counting approvals (17).
6. **Protect the supervisor's skill and the team's theory.** Offer explanatory or learning modes
   and periodic walkthroughs where the human explains agent-written code, and track symptoms of
   cognitive debt such as unexpected results and fear of change (6, 7, 9, 10).
