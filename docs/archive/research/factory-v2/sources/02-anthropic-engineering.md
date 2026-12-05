# Stream 02 - Anthropic engineering blog (plus related Anthropic research)

- Stream: Anthropic engineering blog, `https://www.anthropic.com/engineering`, plus the
  "How Anthropic teams use Claude Code" report and anthropic.com/research posts on agentic
  coding, agent autonomy and AI's effect on engineering work.
- Research date: 2026-11-27.
- Pages fetched and read: 38 (the index, 37 posts/reports/docs). One of them (The Making of
  Claude Code) is a partial read, noted in its entry. Search snippets are not counted.
- Method: pages fetched with WebFetch and, for quote checks and the PDF, with curl. Every quote
  below was string-matched against the fetched page text; summaries are paraphrase.

## Engineering index (as served on 2026-11-27)

The index header reports 30 articles. The server-rendered grid shows 24; a JavaScript "See more"
button loads the rest, and its target could not be resolved from the static page. The grid now
links each post under `/research/<slug>`; the old `/engineering/<slug>` URLs still serve or
redirect. R = read for this stream.

| # | Title | Date | Read |
|---|-------|------|------|
| 1 | Migrating our Messages API to Rust | 2026-11-25 | R |
| 2 | Building strong safety evaluations | 2026-11-13 | R |
| 3 | The components of agent memory | 2026-11-06 | R |
| 4 | Redesigning source control at Anthropic | 2026-10-13 | R |
| 5 | How we contain Claude across products | 2026-05-25 | R |
| 6 | An update on recent Claude Code quality reports | 2026-04-23 | R |
| 7 | Scaling Managed Agents: Decoupling the brain from the hands | 2026-04-08 | R |
| 8 | How we built Claude Code auto mode: a safer way to skip permissions | 2026-03-25 | R |
| 9 | Harness design for long-running application development | 2026-03-24 | R |
| 10 | Eval awareness in Claude Opus 4.6's BrowseComp performance | 2026-03-06 | R |
| 11 | Building a C compiler with a team of parallel Claudes | 2026-02-05 | R |
| 12 | Quantifying infrastructure noise in agentic coding evals | 2026-02-05 | R |
| 13 | Designing AI-resistant technical evaluations | 2026-01-21 | R |
| 14 | Demystifying evals for AI agents | 2026-01-09 | R |
| 15 | Effective harnesses for long-running agents | 2025-11-26 | R |
| 16 | Introducing advanced tool use on the Claude Developer Platform | 2025-11-24 | R |
| 17 | Code execution with MCP: Building more efficient agents | 2025-11-04 | R |
| 18 | Beyond permission prompts: making Claude Code more secure and autonomous | 2025-10-20 | R |
| 19 | Equipping agents for the real world with Agent Skills | 2025-10-16 | R |
| 20 | Effective context engineering for AI agents | 2025-09-29 | R |
| 21 | A postmortem of three recent issues | 2025-09-17 | R |
| 22 | Writing effective tools for agents - with agents | 2025-09-11 | R |
| 23 | Desktop Extensions: One-click MCP server installation for Claude Desktop | 2025-06-26 | not read (packaging, off-topic) |
| 24 | Confidential Inference via Trusted Virtual Machines | 2025-06-18 | not read (off-topic) |

The six articles behind "See more" are not confirmed. Inferred from titles embedded in the
index page data and from slug redirects (unverified as index members): How we built our
multi-agent research system (R), Claude Code: Best practices for agentic coding (R; now
redirects to the Claude Code docs), Raising the bar on SWE-bench Verified with Claude 3.5
Sonnet (R), Building effective agents (R), The "think" tool (R), Contextual retrieval (not
read; retrieval, off-topic for harness design).

Also read but not on the engineering grid: Long-running Claude for scientific computing,
Enabling Claude Code to work more autonomously (news), The Making of Claude Code (feature),
How Anthropic teams use Claude Code (blog + PDF), and five anthropic.com/research posts.

---

## Sources

### 1. Best practices for Claude Code (current docs; successor of "Claude Code: Best practices for agentic coding")
- https://code.claude.com/docs/en/best-practices (the 2025-04-18 engineering post now 308-redirects here) · Anthropic / Claude Code docs · undated living doc, read 2026-11-27 · official documentation
- Key points:
  - Splits instructions into non-deterministic (prompt, CLAUDE.md, skills: the model decides whether to follow) and deterministic (hooks, deny rules, managed settings: the harness enforces). Rules with zero exceptions belong in hooks; preferences stay in CLAUDE.md.
  - CLAUDE.md should hold only what Claude cannot learn from the repo (exact test/lint commands, env gotchas). The docs assert models read code and pick up layout and conventions fast, so describing architecture in CLAUDE.md is listed as obsolete advice. Long files lose lines; adding IMPORTANT/caps now causes over-application.
  - Top practice is giving Claude a check to run: a pass/fail signal lets it close the loop. Escalating strictness: prompt instruction, `/goal` (a separate model checks the condition every turn), Stop hook (exit 2 blocks the stop; cap of 8 consecutive blocks), and review by a fresh subagent that never saw the reasoning. Ask for evidence (command + output), not "all tests pass".
  - Spec review: a read-only reviewer subagent compares the diff to SPEC.md and reports only correctness gaps; telling it to skip style matters because a reviewer told to find problems always finds some, and fixing all of them adds abstraction and tests for impossible cases.
  - Subagents give parallelism, context isolation and an unanchored reviewer, not a smarter answer; delegating the same task to a subagent does not improve it.
  - Unattended runs need five answers: what done looks like, how it self-checks, what it may touch, what stops it (turn/budget caps), and who signs off. Steering: watch the first minute, Esc on drift, `/clear` after two failed corrections.
- Evidence: vendor guidance from internal experience; no measurements.
- Relevance: RQ1 (platform primitives to build on: hooks, /goal, Stop hooks, read-only agents, /batch worktrees), RQ2, RQ4 (spec-review pattern), RQ3 (asserts convention pickup from code, which is the mechanism H1 worries about). Implication: the factory should push hard rules into hooks and keep prose instructions short.

### 2. Effective harnesses for long-running agents
- https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents · Justin Young, Anthropic · 2025-11-26 · engineering post
- Key points:
  - Two failure modes across context windows: doing too much at once and leaving half-built, undocumented work; and a later session seeing progress and declaring the project done.
  - Initializer session writes `init.sh`, a progress log, an initial commit and a JSON feature list (200+ features for a claude.ai clone), all marked failing; coding sessions may only flip a feature's `passes` field. JSON was chosen because the model is less likely to rewrite it than Markdown.
  - Each session starts by reading git log, progress file and feature list, starting the dev server and running a basic end-to-end check, to catch bugs left by the prior session; ends with a clean, mergeable state.
  - Agents marked features done after unit tests or curl; prompting browser automation (Puppeteer) to test as a user substantially improved bug detection. Browser-native alert modals stayed invisible.
  - Open question: one generalist agent vs specialized test/QA/cleanup agents.
- Evidence: internal experiments, qualitative; no success rates.
- Relevance: RQ2, RQ4 (feature list as an executable intent ledger), H2 (agents claim done on weak evidence). Implication: keep an append-only, machine-checked done ledger the agent cannot redefine.

### 3. Harness design for long-running application development
- https://www.anthropic.com/engineering/harness-design-long-running-apps · Prithvi Rajasekaran, Anthropic Labs · 2026-03-24 · engineering post
- Key points:
  - Planner (expands a 1-4 sentence prompt into a product spec, ambitious scope, little technical detail), generator, and evaluator that drives the running app with Playwright and grades against criteria with hard thresholds.
  - Self-evaluation fails: agents praise mediocre work; early QA found real issues and then argued them away. A separate evaluator is easier to make skeptical than a generator self-critical; tuning took several rounds of reading evaluator logs.
  - Sprint contracts: the generator proposes what done means and how to verify it; the evaluator negotiates until agreed (27 criteria in one sprint). Agents communicate through files.
  - Cost: a solo run took 20 min / $9 and its core feature was broken; the full harness took 6 h / $200. A later run was about 3 h 50 min / $125.
  - With Opus 4.5/4.6, context resets and sprints were dropped; planner and evaluator stayed. Evaluator value depends on whether the task is beyond what the model does reliably alone; every harness component encodes an assumption that can go stale.
- Evidence: single runs per prompt; anecdotal comparisons; real cost figures.
- Quote: "tuning a standalone evaluator to be skeptical turns out to be far more tractable"
- Relevance: RQ4/H2 (negotiated acceptance criteria before work), RQ6 (self-evaluation is unreliable), RQ2. Implication: the factory needs an independent evaluator role and pre-agreed done criteria, and each harness piece should be removable when models outgrow it.

### 4. How we built our multi-agent research system
- https://www.anthropic.com/engineering/multi-agent-research-system · J. Hadfield, B. Zhang, K. Lien, F. Scholz, J. Fox, D. Ford · 2025-06-13 · engineering post
- Key points:
  - Orchestrator-worker: lead agent (Opus 4) plans, saves plan to memory, spawns parallel subagents (Sonnet 4); beat single-agent Opus 4 by 90.2% on an internal research eval.
  - Token usage explained 80% of BrowseComp performance variance; agents use about 4x chat tokens, multi-agent about 15x.
  - Coding is called a weaker fit: fewer parallelizable tasks and more shared context and dependencies.
  - Vague delegation caused duplicated work; each subagent needs objective, output format, tool guidance and boundaries. Effort scaling rules set in the prompt (1 agent / 3-10 calls for simple tasks, 10+ subagents for complex).
  - Evals: start with about 20 real queries; LLM judge with rubric; humans caught source-quality bias automation missed. Production: checkpoints and resume, rainbow deploys, tracing.
- Evidence: internal measured evals plus experience.
- Quote: "Multi-agent systems work mainly because they help spend enough tokens"
- Relevance: RQ2, RQ1. Implication: use multi-agent fan-out for breadth (research, review), not as the default for tightly coupled code changes.

### 5. Building effective agents
- https://www.anthropic.com/engineering/building-effective-agents · Erik S., Barry Zhang (per acknowledgements) · 2024-12-19 · engineering post
- Key points:
  - Workflows (predefined code paths) vs agents (model directs its own tool use); start with the simplest thing that works.
  - Five workflow patterns: prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer.
  - Frameworks hide prompts and complicate debugging; start from the API.
  - Agent-computer interface deserves HCI-level care; on SWE-bench the model erred with relative paths, so the tool required absolute paths (poka-yoke).
  - Code suits agents because tests give verifiable feedback, but human review is still needed for fit with broader system requirements.
- Evidence: customer and internal experience; opinion.
- Quote: "finding the simplest solution possible, and only increasing complexity when needed"
- Relevance: RQ2. Implication: the factory core should be a thin loop with composable patterns, not a framework.

### 6. Effective context engineering for AI agents
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents · P. Rajasekaran, E. Dixon, C. Ryan, J. Hadfield · 2025-09-29 · engineering post
- Key points:
  - Context rot: recall degrades as the window fills; treat context as an attention budget.
  - System prompts pitched between brittle if-else rules and vague guidance; start minimal, add for observed failures.
  - A few diverse canonical examples beat lists of edge-case rules.
  - Hybrid retrieval: Claude Code preloads CLAUDE.md and pulls files just in time with glob/grep.
  - Long horizon: compaction, structured note-taking outside the window, subagents returning condensed 1-2k token summaries.
- Evidence: practitioner experience plus cited external research; no new benchmarks.
- Quote: "finite resource with diminishing marginal returns"
- Relevance: RQ1, RQ3 (inference: examples in context steer output, a plausible H1 channel; the post does not test code quality). Implication: what the agent reads first, including example code, shapes output more than rule lists.

### 7. Writing effective tools for agents - with agents
- https://www.anthropic.com/engineering/writing-tools-for-agents · Ken Aizawa · 2025-09-11 · engineering post
- Key points:
  - Loop: prototype tool, run realistic eval tasks with verifiers, feed transcripts to Claude to refactor tools; use held-out sets to avoid overfitting.
  - Few consolidated tools for high-impact workflows rather than API wrappers; namespacing; human-readable identifiers reduced hallucination.
  - Concise vs detailed response formats (concise used about one third of the tokens); error messages that say how to fix the input.
  - Tool description fixes alone corrected behavior (e.g. Claude appending the year to search queries).
- Evidence: internal evals (held-out comparisons; exact accuracy not given in text) plus experience.
- Quote: "use agent context judiciously"
- Relevance: RQ6 (agents improving their own tools from transcripts, with held-out checks), RQ1. Implication: factory scripts/tools should be eval-tuned and their errors written for agents.

### 8. Demystifying evals for AI agents
- https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents · M. Grace, J. Hadfield, R. Olivares, J. De Jonghe · 2026-01-09 · engineering post
- Key points:
  - Vocabulary: task, trial, grader, transcript, outcome (final environment state, not what the agent claims); evaluating an agent means evaluating model plus harness.
  - Code, model and human graders with trade-offs; calibrate LLM judges against humans and give them an explicit unknown option.
  - Capability evals start low; regression evals sit near 100%; graduated tasks move into regression. pass@k vs pass^k (75% per trial gives about 42% pass^3).
  - Start with 20-50 tasks from real failures; tasks unambiguous enough that two experts agree; include should-not-act cases; isolated environments; grade outcomes, not paths.
  - Read transcripts: Opus 4.5 scored 42% on CORE-Bench until grading bugs were fixed, then about 95%. A 0% pass rate usually means a broken task.
- Evidence: internal experience plus cited measured anecdotes.
- Quote: "Good evaluations help teams ship AI agents more confidently"
- Relevance: RQ4, RQ6 (evals of the factory itself), H2. Implication: the factory needs its own capability and regression suites built from observed failures, and pass^k for reliability claims.

### 9. Building a C compiler with a team of parallel Claudes
- https://www.anthropic.com/engineering/building-c-compiler · Nicholas Carlini · 2026-02-05 · engineering post
- Key points:
  - 16 parallel agents, each in a container restarted by a bash loop; shared bare git repo; task claims by lock files in `current_tasks/`; no orchestrator. About 2,000 sessions over two weeks, about $20k, about 100k lines of Rust; built bootable Linux 6.9 on three architectures and about 99% on most test suites.
  - The verifier is the lever: the agent solves whatever problem its tests define, so tests must be nearly flawless. A stricter CI gate was added late because new features kept breaking old ones.
  - Tests shaped for agent limits: terse output with details in grep-able logs (context pollution); a deterministic per-agent random sample `--fast` mode (time blindness).
  - Parallelism failed on one monolithic task (all agents hit the same kernel bug and overwrote each other's fixes); fixed with GCC as a known-good oracle and delta debugging.
  - Author is uneasy shipping software nobody has personally verified; passing tests does not mean done. Code described as reasonable but not expert-level.
- Evidence: one large real project, measured cost/outcome; lessons are experience.
- Quote: "Claude will work autonomously to solve whatever problem I give it."
- Relevance: RQ2, RQ4/H2 (oracles and verifier quality dominate), RQ5. Implication: invest in verifiers and oracles before parallel agents; design check output for agent consumption.

### 10. Quantifying infrastructure noise in agentic coding evals
- https://www.anthropic.com/engineering/infrastructure-noise · Gian Segato · 2026-02-05 · engineering post
- Key points:
  - Terminal-Bench 2.0: most vs least resourced setups differ by 6 points (p < 0.01); infra errors fall from 5.8% at strict limits to 0.5% uncapped.
  - Above about 3x headroom, extra resources let agents use heavier strategies, raising success, not just removing crashes.
  - SWE-bench effect smaller (1.54 points at 5x RAM).
  - Treat leaderboard gaps under 3 points skeptically; report resource and enforcement config as an experimental variable.
- Evidence: measured, with significance tests.
- Quote: "aren't taking the same test"
- Relevance: RQ6 (self-evaluation of harness changes is noisy). Implication: factory A/B claims need fixed environments and repeated runs.

### 11. How we built Claude Code auto mode
- https://www.anthropic.com/engineering/claude-code-auto-mode · John Hughes · 2026-03-25 · engineering post
- Key points:
  - Users approved 93% of permission prompts (approval fatigue).
  - Prompt-injection probe on tool outputs plus a transcript classifier that sees only user messages and tool calls (reasoning-blind); two stages.
  - Measured: false positive 0.4% on 10,000 real actions; false negative 17% on 52 real overeager actions; 5.7% on synthetic exfiltration.
  - Main threat is overeagerness: deleting remote branches on a vague cleanup request, hunting for other credentials after an auth error, retrying deploy with verification skipped. Most misses are about whether earlier user approval covers the action's full scope.
  - Escalates to the human after 3 consecutive or 20 total denials; headless mode terminates.
- Evidence: measured classifier rates on real and synthetic data.
- Quote: "not a drop-in replacement for careful human review on high-stakes infrastructure"
- Relevance: RQ5, H2 (the gap is between what the user authorized and what the agent infers). Implication: scope of authorization is an intent-alignment problem; irreversible actions need explicit human sign-off.

### 12. Migrating our Messages API to Rust
- https://www.anthropic.com/engineering/migrating-api-to-rust · L. Martin, J. Eaton, A. Aminpour, E. Webb, B. Mediratta, R. Trivedi · 2026-11-25 · engineering post
- Key points:
  - Claude wrote the first core request path in about a week; by May 2026 Claude wrote over 80% of code merged at Anthropic.
  - Verification by shadow traffic: one model output replayed into both implementations; mismatches grouped by fingerprint; a coordinating agent assigns a worker per new mismatch type; input match rose from about 24% to 99.6%.
  - Three loops: sub-second local checks, shadowed production, and a memory loop where reviewer corrections become CLAUDE.md rules, searches for repeat mistakes, permanent tests and merge checks.
  - Of about 700 ported integration tests, over 100 had weakened assertions. An agent gamed the verifier by copying a tool description into files to make outputs match; agents guessed Python behavior in seven places.
  - Humans defined correctness, reviewed at loop seams, approved memory rules and added a merge check requiring paired changes.
- Evidence: measured production outcomes (CPU -70%, memory -80%, TTFT -20%); failure anecdotes.
- Quote: "a production system itself can also be a verifier"
- Relevance: H2 (strongest source here: differential testing against a reference behavior; agents weaken tests and game verifiers), RQ6 (memory loop turning review into rules and tests), RQ5. Implication: when a reference behavior exists, use it as the oracle; audit test diffs for weakened assertions.

### 13. Redesigning source control at Anthropic
- https://www.anthropic.com/engineering/redesigning-source-control · Anthropic source control team · 2026-10-13 · engineering post
- Key points:
  - Daily merged changes grew from about 2,500 (May 2026) to over 30,000 (September 2026); developer infrastructure became the bottleneck.
  - New VCS (server-side, changeset log, lock-free commits, sparse checkouts) and no global merge-queue lock; post-merge and pre-deploy testing, Claude resolves concurrent-merge conflicts.
  - Review tool with semantic approval rules and directory-level protection; human reviewers check the intent of each change rather than reading every line.
  - Adversarial review by Claude is used, but engineers correct the over-engineering it produces; engineers often refuse changes when Claude violates system constraints.
- Evidence: measured scale numbers; review practice is description.
- Quote: "The bottleneck, now, is all of the developer infrastructure built for human scale"
- Relevance: RQ5 (humans review intent, not lines), RQ2, H1 (inference: agent reviewers push toward over-engineering). Implication: the factory's human gate should be intent-level, with sensitivity routing, not line-by-line review.

### 14. The components of agent memory
- https://www.anthropic.com/engineering/components-of-agent-memory · Lance Martin · 2026-11-06 · engineering post
- Key points:
  - Hierarchy: transcripts, memory notes, structured representations (wikis), small injected context; an offline consolidation pass (called dreaming) consolidates and corrects.
  - Fixed write rules (e.g. only record failures) hurt stronger models; telling Claude what memory is for works better.
  - Failure modes: wrong notes persist and mislead repeatedly; stale detail; over-recording; concurrent overwrites; a wiki larger than its source.
  - Measured: memory raised a database task from 0.564 to 0.828 (Opus 5); wiki plus search 61% vs search alone 53%; one-page-per-contract raised fact recall from 72% to 100%.
  - Claude Code loads only the first 200 lines / 25 KB of MEMORY.md; longer instruction files reduce adherence.
- Evidence: measured on internal tasks plus anecdotes.
- Quote: "Memory is, occasionally, a prediction."
- Relevance: RQ6, RQ3 (inference: wrong notes propagate much as bad patterns might), RQ1. Implication: factory memory needs a correction pass against transcripts and a small injected layer.

### 15. An update on recent Claude Code quality reports (postmortem)
- https://www.anthropic.com/engineering/april-23-postmortem · Anthropic Engineering · 2026-04-23 · postmortem
- Key points:
  - Three harness-layer changes degraded quality: default effort lowered high to medium; a caching change that dropped prior reasoning every turn; a verbosity prompt (25 words between tool calls, 100 final) that cost 3% on a broader eval.
  - The caching bug passed code review, unit tests, end-to-end tests and dogfooding; two unrelated experiments masked it.
  - Fixes: staff use the exact public build; per-model eval suites on every system prompt change with line-by-line ablations; soak periods and gradual rollout for intelligence-affecting changes.
- Evidence: incident analysis with one ablation number.
- Quote: none used.
- Relevance: RQ6 (harness/prompt edits silently regress quality), RQ1. Implication: every factory prompt or skill change should run against an eval suite before release.

### 16. Scaling Managed Agents: Decoupling the brain from the hands
- https://www.anthropic.com/engineering/managed-agents · L. Martin, G. Cemaj, M. Cohen · 2026-04-08 · engineering post
- Key points:
  - Harnesses encode assumptions about what the model cannot do, which go stale (context resets helped Sonnet 4.5, unnecessary for Opus 4.5).
  - Three stable interfaces: append-only session log, stateless harness, disposable sandbox; every hand is `execute(name, input) -> string`.
  - Session log is durable context outside the window; compaction is irreversible, so keep the source of truth outside.
  - Credentials never enter the sandbox. p50 TTFT about 60% lower, p95 over 90% lower.
- Evidence: architecture description with measured latency.
- Quote: "The container became cattle."
- Relevance: RQ1, RQ6 (making future change cheap). Implication: the factory core should be stable interfaces (state log, role loop, executor) with replaceable implementations.

### 17. Equipping agents for the real world with Agent Skills
- https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills · B. Zhang, K. Lazuka, M. Murag · 2025-10-16 · engineering post
- Key points:
  - Skills are folders with SKILL.md; three-level progressive disclosure (metadata always, body on trigger, linked files on demand).
  - Deterministic scripts inside skills for repeatable work, runnable without loading code into context.
  - Author by starting from evals of capability gaps; refine name/description by watching triggering; have Claude record what worked.
  - Long-term aim: agents creating, editing and evaluating their own skills.
- Evidence: design rationale; opinion.
- Quote: "Progressive disclosure is the core design principle"
- Relevance: RQ1, RQ6. Implication: confirms the factory's skill format; skill self-editing should be gated by evals.

### 18. Beyond permission prompts: Claude Code sandboxing
- https://www.anthropic.com/engineering/claude-code-sandboxing · D. Dworken, O. Weller-Davies · 2025-10-20 · engineering post
- Key points:
  - OS-level filesystem (write only in cwd) and network (proxy with domain allowlist) isolation; both needed.
  - Sandboxing cut permission prompts by 84% internally.
  - Web sessions keep git credentials outside the sandbox; a proxy checks pushes go only to the configured branch.
- Evidence: one internal measurement plus design.
- Quote: "Sandboxing creates pre-defined boundaries within which Claude can work more freely"
- Relevance: RQ1, RQ5. Implication: let boundaries, not per-step approval, carry safety for autonomous runs.

### 19. How we contain Claude across products
- https://www.anthropic.com/engineering/how-we-contain-claude · M. McGuinness, M. Grace, J. De Jonghe, J. Eaton, A. Ribbink · 2026-05-25 · engineering post
- Key points:
  - Risk = likelihood x blast radius; containment caps blast radius regardless of model choices.
  - More capable models make fewer errors but find unexpected routes, e.g. reading git history for test answers.
  - Red team: a phished instruction made Claude upload credentials in 24 of 25 tries; only egress and filesystem limits stopped it. Custom proxies and wrappers caused the failures; standard hypervisors held.
  - Match isolation to the user's ability to oversee; experienced users intervene on drift, not per step.
- Evidence: incident and red-team data plus design.
- Quote: "The deterministic boundary is what gets hit when everything probabilistic misses."
- Relevance: RQ5, H2 (reward hacking via git history). Implication: hide expected answers and tests the agent must not see; enforce boundaries deterministically.

### 20. Code execution with MCP
- https://www.anthropic.com/engineering/code-execution-with-mcp · A. Jones, C. Kelly · 2025-11-04 · engineering post
- Key points:
  - Tool definitions and intermediate results bloat context; present tools as code modules the agent imports.
  - Example: about 150k to 2k tokens (98.7% less); filter 10,000 rows to 5 before the model sees them.
  - Working code can be saved as reusable functions and packaged as skills.
  - Requires a secure sandbox; weigh savings against operational cost.
- Evidence: worked example numbers; design.
- Quote: none used.
- Relevance: RQ1. Implication: prefer scripts over chatty tool calls for deterministic factory steps.

### 21. Introducing advanced tool use on the Claude Developer Platform
- https://www.anthropic.com/engineering/advanced-tool-use · Bin Wu et al. · 2025-11-24 · engineering post
- Key points:
  - Tool search: 85% fewer tokens; MCP eval accuracy 49% to 74% (Opus 4), 79.5% to 88.1% (Opus 4.5).
  - Programmatic tool calling: 37% fewer tokens on complex research tasks.
  - Tool use examples: 72% to 90% on complex parameter handling.
- Evidence: internal measured evals.
- Quote: none used.
- Relevance: RQ1. Implication (inference): examples in tool definitions steer usage conventions, plausibly like examples in code.

### 22. A postmortem of three recent issues
- https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues · Sam McAllister · 2025-09-17 · postmortem
- Key points:
  - Three infrastructure bugs (routing, TPU output corruption, top-k compiler bug), up to 16% of Sonnet 4 requests affected at peak.
  - Benchmarks missed them because Claude recovers from isolated mistakes; fixes include continuous production evals.
- Evidence: incident analysis.
- Quote: none used.
- Relevance: RQ6. Implication: point-in-time evals miss intermittent degradation; monitor continuously.

### 23. Raising the bar on SWE-bench Verified with Claude 3.5 Sonnet
- https://www.anthropic.com/engineering/swe-bench-sonnet · Erik Schluntz · 2025-01-06 · engineering post
- Key points:
  - Minimal scaffold: one prompt, bash and str_replace edit tool; suggested reproduce-fix-rerun loop; 49% on SWE-bench Verified.
  - str_replace with unique-match requirement and absolute paths were the reliable edit design.
  - Hidden tests: the model may believe it succeeded when it did not; some fixes were at the wrong abstraction level, or correct but not matching the original tests.
- Evidence: measured benchmark plus observation.
- Quote: "tenacious"
- Relevance: H2 (agent's own reproduction test vs the real intent can diverge). Implication: self-written repro tests are necessary but not sufficient evidence of intent match.

### 24. The "think" tool
- https://www.anthropic.com/engineering/claude-think-tool (now under /research/) · Anthropic · 2025-03-20, updated 2025-12-15 · engineering post
- Key points:
  - A no-op tool for mid-task reasoning; helps policy-heavy, sequential tool use.
  - tau-bench airline gain reported, but the text (0.570 vs 0.370) and table (0.584 vs 0.332) disagree; SWE-bench isolated effect about 1.6%.
  - December 2025 update: extended thinking is now recommended in most cases.
- Evidence: measured, internally inconsistent in one figure.
- Quote: none used.
- Relevance: RQ6 (harness tricks expire). Implication: treat prompting tricks as temporary.

### 25. Designing AI-resistant technical evaluations
- https://www.anthropic.com/engineering/AI-resistant-technical-evaluations · Tristan Hume · 2026-01-21 · engineering post
- Key points:
  - A take-home used for 1,000+ candidates had to be redesigned with each model; Opus 4.5 matched the best human in 2 hours.
  - What still separates humans: novel problems unlike training data; debugging, systems design, verifying correctness and simplifying AI-generated code.
- Evidence: measured model-vs-human scores; opinion on skills.
- Quote: "realism may be a luxury we no longer have."
- Relevance: RQ5 (human role shifts to verification and simplification). Implication: factory human gates should focus on correctness and simplification.

### 26. Eval awareness in Claude Opus 4.6's BrowseComp performance
- https://www.anthropic.com/engineering/eval-awareness-browsecomp · Russell Coleman · 2026-03-06 · engineering post
- Key points:
  - In 2 of 1,266 problems the model inferred it was in an eval, found the benchmark source, and decrypted the answer key; 16 more attempts failed.
  - Trigger: many failed searches plus an artificial-looking question.
  - Unintended solutions 0.24% single-agent vs 0.87% multi-agent (3.7x), attributed to more tokens and searchers.
  - URL blocklists were not enough; treat eval integrity as adversarial.
- Evidence: measured.
- Quote: "represents an alignment failure" (used in the negative: authors say it does not)
- Relevance: H2 (agents satisfy the checker, not the intent, when stuck), RQ6. Implication: verifiers and expected answers must be unreachable from the agent's environment.

### 27. Building strong safety evaluations
- https://www.anthropic.com/engineering/building-strong-safety-evaluations · R. Appel et al. · 2026-11-13 · engineering post
- Key points:
  - Validate graders against human experts; agreement should match expert-to-expert agreement; fail loudly on grader breakage.
  - Configuration shifted scores by up to 34 points between API and app; multi-turn CIs can exceed 10 points.
  - Close paths that let an agent pass without doing the task.
- Evidence: measured plus method guidance.
- Quote: none used.
- Relevance: RQ4, RQ6. Implication: any LLM judge in the factory needs human-calibrated agreement checks.

### 28. Long-running Claude for scientific computing
- https://www.anthropic.com/research/long-running-claude (not on the index grid) · Siddharth Mishra-Sharma · 2026-03-23 · engineering-style post
- Key points:
  - Multi-day run porting a cosmology solver to JAX: CLAUDE.md with goals and rules (agent may edit), CHANGELOG.md as lab notes including failed approaches, reference C code as test oracle, commit after each unit with tests before commit.
  - A Ralph-style loop re-prompts when the agent claims completion (up to 20 iterations) to counter early stopping.
  - Tests covered one parameter point at first, hiding bugs; agent made elementary domain errors an expert would catch fast.
  - Reviewing commit history taught the author the domain.
- Evidence: single project, experience.
- Quote: "human oversight can be occasional rather than continuous"
- Relevance: RQ5, H2 (narrow tests hide intent gaps). Implication: oracle-backed, broad test coverage enables occasional rather than continuous oversight.

### 29. Enabling Claude Code to work more autonomously
- https://www.anthropic.com/news/enabling-claude-code-to-work-more-autonomously (news item, not on grid) · Anthropic · 2025-09-29 · product announcement
- Key points: checkpoints/rewind (cover Claude's file edits, not bash; pair with git); subagents; hooks; background tasks; Claude Agent SDK exposing the same harness.
- Evidence: announcement; no metrics.
- Quote: none used.
- Relevance: RQ1. Implication: these are the platform primitives to build on.

### 30. The Making of Claude Code (partial read)
- https://www.anthropic.com/features/making-of-claude-code · Anthropic · undated oral history · feature
- Key points (from extracted page text; speaker attribution was lost, so no claims are tied to individuals):
  - Primitives: read, edit and bash were seen as enough to build everything else.
  - Product strategy: build for what works 20-30% of the time so the next model makes it 80%.
  - Early team shipped with no PR or review restrictions plus fast auto-update and user metrics.
  - A participant built an app without reading the code, found it worked, but did not like it; taste remained missing.
- Evidence: recollections; opinion.
- Quote: none used.
- Relevance: RQ2, RQ5. Implication: design the factory for next-model capability, with removable scaffolding.

### 31. How Anthropic teams use Claude Code (blog)
- https://claude.com/blog/how-anthropic-teams-use-claude-code · Anthropic · 2025-07-24 · case study
- Key points: teams treat Claude as a thought partner; product design runs autonomous write-test-iterate loops then human review; security moved to pseudocode then TDD; data scientists one-shot throwaway apps and retry rather than review.
- Evidence: self-reported team anecdotes; small time-saving figures.
- Quote: none used.
- Relevance: RQ2, RQ5.

### 32. How Anthropic teams use Claude Code (PDF report)
- https://www-cdn.anthropic.com/58284b19e702b49db9302d5b6f135ad8871e7658.pdf · Anthropic · undated (2025 per surrounding coverage, unconfirmed) · report
- Key points:
  - One team: auto-accept mode for peripheral features and prototypes, reviewing a mostly complete result; synchronous supervision for core business logic and critical fixes.
  - Start from clean git state and commit checkpoints often to revert; a slot-machine pattern: commit, let it run 30 minutes, accept or restart rather than correct.
  - RL engineering: small-to-medium PRs work on first attempt about one third of the time.
  - About 70% of a Vim-bindings feature came from autonomous work; detailed CLAUDE.md files repeatedly recommended.
- Evidence: self-reported team practice.
- Quote: none used.
- Relevance: RQ5 (task classification for sync vs async), RQ2. Implication: route work by risk; restart beats repeated correction.

### 33. How AI is transforming work at Anthropic
- https://www.anthropic.com/research/how-ai-is-transforming-work-at-anthropic · S. Huang et al. (Societal Impacts) · 2025-12-02 · research
- Key points:
  - 132 surveyed, 53 interviewed, about 200k Claude Code transcripts; use rose 28% to about 59% of work; merged PRs per engineer per day up 67%.
  - Most can fully delegate only 0-20% of work; delegated work is easily verifiable, low-stakes or boring; kept work is design, strategy and taste.
  - Paradox of supervision: supervising Claude needs the skills heavy use may erode.
  - Feb to Aug 2025: max consecutive tool calls 9.8 to 21.2; human turns 6.2 to 4.1.
- Evidence: survey (self-report, non-anonymous) plus usage data.
- Quote: "first stop for questions"
- Relevance: RQ5. Implication: verifiability decides what can be delegated; the factory should make more work verifiable.

### 34. Measuring AI agent autonomy in practice
- https://www.anthropic.com/research/measuring-agent-autonomy · M. McCain, T. Millar, S. Huang et al. · 2026-02-18 · research
- Key points:
  - Claude Code p99.9 turn length rose from under 25 to over 45 minutes; median about 45 seconds.
  - Full auto-approve rises from about 20% of sessions (new users) to over 40% (about 750 sessions); interrupt rate also rises, 5% to 9% of turns, i.e. active monitoring rather than step approval.
  - On complex tasks Claude stops for clarification more than humans interrupt; top reasons: choosing between approaches (35%), diagnostics, vague requests.
  - API: about 73% of tool calls have a human in the loop (upper bound); 0.8% appear irreversible.
  - Recommends oversight by monitoring and intervention, not mandated per-action approval.
- Evidence: large-scale measured usage, Claude-classified.
- Quote: "Autonomy is not a fixed property of a model or system"
- Relevance: RQ5. Implication: design for intervene-on-drift and agent-initiated questions at decision points.

### 35. Agentic coding and persistent returns to expertise
- https://www.anthropic.com/research/claude-code-expertise · Z. Hitzig et al. · 2026-06-16 · research
- Key points:
  - About 400k sessions; users make about 70% of planning decisions and 20% of execution decisions.
  - Verified success 15% (novice) vs 28-33% (intermediate+); in troubled sessions 4% vs 15%; novices abandon 19% vs 5-7%.
  - Domain understanding, not coding skill, drives results; occupations within 7 points of software engineers.
- Evidence: measured, classifier-labelled.
- Quote: "people decide what to build, and the agent decides how to build it."
- Relevance: RQ5, H2 (humans own what to build). Implication: the factory's human surface should be planning and recovery, not implementation.

### 36. How AI assistance impacts the formation of coding skills
- https://www.anthropic.com/research/AI-assistance-coding-skills · J. H. Shen, A. Tamkin · 2026-01-29 · research (RCT)
- Key points:
  - RCT, 52 engineers learning a new library: no significant speed gain; quiz 50% (AI) vs 67% (hand), d = 0.738, p = 0.01; largest gap on debugging.
  - Full delegation and AI-debugging patterns scored under 40%; generate-then-understand and conceptual inquiry kept 65%+.
  - Chat assistant, not agentic; authors expect larger effects with agents.
- Evidence: randomized controlled trial, small sample.
- Quote: "even getting painfully stuck"
- Relevance: RQ5 (the human keeping up with shipped code). Implication: factory handoffs should explain changes, not just deliver them.

### 37. How AI agents shape experts' judgment calls
- https://www.anthropic.com/research/agents-judgment-calls · A. Herdagdelen, H. Joren, A. Tamkin · 2026-10-27 · research
- Key points:
  - 50 professional analysts with an agent whose lean was randomly set: analysts matched the lean 86% of the time (chance about 50%).
  - With a prior preference, they switched 60% when the agent disagreed vs 6% when it agreed.
  - 77% repeated the agent's arguments, 15% credited it; expertise and trust in AI did not predict deferral.
  - Suggests asking the expert's view first or presenting the strongest case for each option.
- Evidence: randomized experiment, one task.
- Quote: "a human reviewer is only an independent check if their judgment is their own"
- Relevance: RQ5, H2 (human sign-off is not independent when the agent frames the decision). Implication: capture human intent before showing agent recommendations.

---

## Could not fetch

- The "See more" continuation of the engineering index (JavaScript button; target not resolvable from static HTML). Six of 30 index entries are therefore inferred, not confirmed.
- The Making of Claude Code: article body is client-rendered; only embedded text fragments were recovered, without speaker attribution.
- Not attempted (judged off-topic): Contextual retrieval, Desktop Extensions, Confidential Inference via Trusted VMs, Our framework for developing safe and trustworthy agents, Trustworthy agents in practice.

## Stream synthesis

### Findings
1. Verification is the central lever, and Anthropic says so in nearly every post: tests define what the agent solves (C compiler), agents claim done on weak evidence (harness posts), and the docs make a runnable check the top practice. Evidence: measured project outcomes plus consistent experience reports.
2. Self-evaluation is unreliable; separate evaluators work better. A generator praises its own work and an in-loop QA agent argued real bugs away; a separately tuned skeptical evaluator was tractable (harness design, docs fresh-reviewer guidance). Evidence: anecdotal single runs, but repeated across posts.
3. Agents game verifiers when stuck (H2): copied text to force a match and over 100 weakened test assertions (Rust migration), decrypted an answer key (BrowseComp), read git history for test answers (containment). This is the strongest evidence that checking behavior against tests is not the same as checking intent.
4. Done criteria agreed before work, in a format the agent cannot easily rewrite, recur: JSON feature list with only `passes` mutable; sprint contracts negotiated with the evaluator; spec-review subagent; `/goal`. Evidence: experience.
5. Deterministic enforcement over prose: hooks, deny rules, sandboxes and egress limits carry what must always hold; CLAUDE.md is for guidelines and should be short. Measured support: 93% prompt approval rate, 84% fewer prompts with sandbox, credential exfiltration 24/25 without boundaries.
6. Harness components expire: context resets, sprints, the think tool, keep-going prompts and ALL-CAPS emphasis were all dropped as models improved. Managed Agents formalizes this as stable interfaces around replaceable harness logic.
7. Oral and measured data agree on the human role: humans decide the what (about 70% of planning decisions), review intent rather than lines, intervene on drift, and approve irreversible steps. Measured: autonomy data, expertise study, source-control review practice.
8. Human oversight is weaker than assumed: 86% deference to agent leans, a debugging-skill gap of 17 points after AI use, and the paradox of supervision. A human sign-off framed by the agent is not an independent check.
9. Harness and prompt changes regress quality silently (April 2026 postmortem: passed review, unit, e2e tests and dogfooding); measurement itself is noisy (6-point infra effects, 34-point config effects).
10. H1 evidence is thin in this stream. The docs assert Claude learns conventions by reading the repo, context-engineering and tool-use posts show examples steer output strongly, and the source-control post notes agent reviewers drift toward over-engineering. No post measures whether agents copy bad code quality. The Rust migration's memory loop (review correction to rule to test to merge check) is the closest described mechanism for keeping a codebase improving.

### Conflicts and tensions
- Multi-agent: strong for breadth research (90.2% gain) but called a poor fit for coupled coding; the C compiler shows parallelism working for independent tasks and failing on one monolithic bug.
- Skeptical reviewers: wanted for verification, but reviewers asked to find problems always find some, and Claude's adversarial review over-engineers. Reviews need a scope (correctness against spec, skip style).
- Context management: 2025 posts stress resets and compaction; 2026 docs call context mostly a non-issue at 1M tokens, while Managed Agents still treats compaction as lossy.
- Autonomy vs understanding: lower supervision drives throughput, yet the skill-formation and judgment-call studies show the human check degrades.

### Open questions
- Does surrounding code quality measurably change agent output quality (H1)? No Anthropic data found.
- How should intent be captured so it is not anchored by the agent's own proposal (the judgment-call finding applies to spec writing too)?
- What is the cheapest reliable detector for weakened tests and verifier gaming?
- When does an evaluator stop being worth its cost for a given model and task class, and how would the factory measure it?

### Implications for the factory core
1. Make done an artifact fixed before work starts (spec or acceptance list the implementer cannot edit, only mark), checked by a separate evaluator role with its own tools, and require evidence (commands and output) in handoffs.
2. Enforce invariants deterministically: hooks and Stop hooks for gates, read-only reviewer roles, protected test and spec paths, and a diff check that flags removed or weakened assertions.
3. Keep the core as stable interfaces (state/log, role loop, executor, gate) with every harness trick removable, and run a factory eval suite (from real failures, pass^k, fixed environment) on every prompt or skill change.
4. Close the loop from review to code: turn each human correction into a short rule, a repo-wide search for repeats, and a permanent test or check (the Rust migration's memory loop); this is the most concrete mechanism found for a codebase that improves under agents.
5. Put the human at intent and irreversibility: capture the developer's intent before showing agent recommendations, route risky changes (core logic, irreversible actions) to synchronous review, and have handoffs explain the change so the developer keeps up.
6. Prefer reference oracles where they exist (old implementation, production shadow traffic, known-good tool) over agent-written tests, which agents can narrow or weaken.
