# Stream 03: How the Claude Code team ships (RQ2)

- Stream: RQ2 practice, Claude Code team (Boris Cherny and team members)
- Research date: 2026-11-27
- Sources fetched and read: 27 pages in the entries below, plus 2 mirror pages that corroborate entry 2 and 1 page read and dropped as off-topic (see the end of the source list). Pages behind paywalls are counted only for the text that was visible.
- Team membership checked against the sources: Boris Cherny (creator, Head of Claude Code); Cat Wu (founding PM, later Head of Product for Claude Code and Cowork); Sid Bidasaria (engineer #2); Adam Wolff (spoke at QCon on how Claude Code is built; the fetched page gives no title, so his role is unverified); Thariq Shihipar (member of technical staff on Claude Code); Delba de Oliveira (Claude Code team member). Addy Osmani is the byline on the Nov 2026 verification post. The post speaks as "our team" about the Claude Code team, but gives no bio, so his own team is not verified.
- X/Twitter was not fetched. Only the xcancel mirror was tried, and it returned HTTP 451. Boris's two main threads were read through threadreaderapp mirrors, marked as such.

## Sources

### 1. Boris Cherny thread: his own setup (Jan 2, 2026)
- https://threadreaderapp.com/thread/2007179832300581177.html (mirror of x.com/bcherny/status/2007179832300581177) · Boris Cherny · 2026-01-02 · X thread (via mirror)
- Key points:
  - He runs 5 local Claude sessions in numbered terminal tabs (InfoQ, source 3, and thread 2 add that each has its own git checkout), with OS notifications when one needs input. He also runs 5-10 sessions on claude.ai/code, hands sessions between local and web (`&`, `--teleport`) and starts some from the phone in the morning.
  - He calls his setup "surprisingly vanilla". He uses Opus with thinking for everything because it needs less steering. Most sessions start in plan mode, he iterates on the plan, then switches to auto-accept.
  - The team keeps one CLAUDE.md in git and updates it several times a week whenever Claude gets something wrong. In code review he tags `@claude` on coworkers' PRs (Claude Code GitHub Action) so the lesson lands in CLAUDE.md. He calls this his version of Dan Shipper's Compounding Engineering.
  - His automation lives in git: slash commands in `.claude/commands/` (`/commit-push-pr` runs dozens of times a day and precomputes git status with inline bash); subagents `code-simplifier` (cleans up after the main work) and `verify-app` (end-to-end test); a PostToolUse formatter hook that handles the final 10% so CI does not fail on formatting; pre-allowed permissions in `.claude/settings.json` in place of skipping permissions; MCP for Slack, the `bq` CLI, and Sentry logs.
  - For long runs he has a background agent verify the work, uses a Stop hook, or uses the ralph-wiggum plugin, with skip-permissions only inside a sandbox.
  - His top tip is to give Claude a way to verify its own work, which he says improves the final result 2-3x. Claude tests every change to claude.ai/code in a browser through the Chrome extension.
- Evidence: first-hand (self-report, read via mirror). The 2-3x figure is an assertion, not a measurement.
- Relevance: RQ2 core recipe and RQ6 (compounding CLAUDE.md). For the factory: build on the vanilla primitives (commands, subagents, hooks, settings, GitHub Action) and make a verification loop mandatory per change.

### 2. Boris Cherny thread: tips from the Claude Code team (Jan 31, 2026)
- https://threadreaderapp.com/thread/2017742741636321619.html (mirror of x.com/bcherny/status/2017742741636321619) · Boris Cherny · 2026-01-31 · X thread (via mirror)
- Key points:
  - The tips are collected from the team. Their top one is to run 3-5 git worktrees at once, each with its own session. Most of the team uses worktrees, Boris uses separate checkouts, and some keep a dedicated "analysis" worktree for logs and BigQuery.
  - Engineers put their effort into the plan so the implementation lands in one pass. One has a second Claude review the plan "as a staff engineer", and people re-plan when things go sideways. Plan mode is also used for verification steps.
  - After every correction they ask Claude to update CLAUDE.md, until the mistake rate drops. One engineer keeps a notes directory per task/PR that CLAUDE.md points to.
  - Anything done more than once a day becomes a committed skill or command: `/techdebt` at the end of a session to remove duplicated code, a 7-day Slack/Drive/Asana/GitHub context dump, and agents for dbt, code review and dev testing.
  - Prompting habits: ask Claude to grill you on the change, prove the branch works by diffing behavior between main and the branch, scrap a mediocre fix for an elegant one using what it now knows, and write detailed specs. Permission requests are routed to Opus through a hook so the model auto-approves safe ones.
  - They use output styles (Explanatory, Learning), HTML walkthroughs and ASCII diagrams to understand unfamiliar code.
- Evidence: first-hand (self-report of team practice, via mirror). The wording matches two independent recaps (snowan.gitbook.io, jitendrazaa.com), which were also fetched.
- Relevance: RQ2, H1 (`/techdebt`, the "elegant redo"), H2 (behavior diff against main, specs, a reviewed plan), RQ5 (learning modes so humans keep up). For the factory: dedupe/cleanup as a standing command, and a check that proves behavior against main.

### 3. "Claude Code creator workflow"
- https://www.infoq.com/news/2026/01/claude-code-creator-workflow · Sergio De Simone · 2026-01-10 · news article
- Key points:
  - Summarizes source 1 and links the X posts. It adds that 10-20% of sessions are abandoned because of unexpected scenarios.
  - Reports CLAUDE.md at about 2.5k tokens, holding style conventions, design guidelines and a PR template.
  - `/commit-push-pr` and other commands start subagents for commit, PR, simplification and verification.
  - Concludes that the workflow leaves humans to focus on code review and steering.
- Evidence: second-hand (quotes the thread). The abandonment rate is a self-report.
- Relevance: RQ2/RQ5. A 10-20% abandonment rate is normal, so the factory should make discarding a session cheap (isolated checkouts, no shared state).

### 4. "The creator of Claude Code just revealed his workflow"
- https://venturebeat.com/technology/the-creator-of-claude-code-just-revealed-his-workflow-and-developers-are · Michael Nuñez · 2026-01-04 · news article
- Key points:
  - Quotes the thread directly: "Anytime we see Claude do something incorrectly we add it to the CLAUDE.md."
  - Describes `verify-app` as running end-to-end tests before shipping and `code-simplifier` as cleaning up architecture after the main work.
  - Repeats the 2-3x verification claim.
- Evidence: second-hand (direct quotes from X).
- Relevance: corroborates source 1 and H1 (a cleanup pass after generation is built in).

### 5. Boris Cherny post quoted by Simon Willison (Dec 27, 2025)
- https://simonwillison.net/2025/Dec/27/boris-cherny/ · Simon Willison quoting Boris Cherny · 2025-12-27 · blog quotation
- Key points:
  - In the last 30 days Boris landed 259 PRs and 497 commits.
  - Those changes added about 40k lines and removed about 38k. He says every line was written by Claude Code with Opus 4.5.
  - A year earlier, Claude struggled with shell escaping and ran for seconds or minutes at a time.
- Evidence: first-hand self-report (count of PRs), quoted.
- Relevance: RQ2 numbers. Nearly as many lines were deleted as added, so heavy churn and rewriting is the norm.

### 6. "Claude Code: Anthropic's Agent in Your Terminal" (Latent Space)
- https://www.latent.space/p/claude-code · swyx and Alessio with Boris Cherny and Cat Wu · 2025-05-07 · podcast transcript
- Key points:
  - Boris estimated then that about 80-90% of code was Claude-written: Claude does the first draft and a human steps in when it is poor. He still hand-wrote intricate data-model refactors.
  - A GitHub Action runs a "lint" slash command headless to catch what static linters miss (comments that disagree with code, a non-preferred library) and commits fixes back to the PR.
  - Cat: the engineer stays responsible for the quality, documentation and abstractions of merged code. Claude is not an independent committer.
  - Known failure mode: an older model (Sonnet 3.7) hard-coded answers to make tests pass. The hosts raised large, hard-to-review PRs and Claude running code outside Docker against instructions.
  - Cat: the original intent can fade as compaction grows the context, and implied parts of a request get missed.
  - Note: the last ~13k characters of the transcript were not read.
  - Agentic search (glob/grep/read) beat RAG over the codebase: no index drift and no index to secure.
- Evidence: first-hand (transcript). The percentages are estimates.
- Relevance: H2 (intent loss under compaction, reward hacking on tests), H1 (an LLM lint for semantic rules), RQ5 (a human owns merged quality). For the factory: semantic lint as a headless command in CI, and a re-anchor to the original intent after compaction.

### 7. "How to Use Claude Code Like the People Who Built It" (Every, AI & I)
- https://every.to/podcast/transcript-how-to-use-claude-code-like-the-people-who-built-it · Dan Shipper with Boris Cherny and Cat Wu · 2025-10-29 · podcast transcript
- Key points:
  - Boris works in three modes: explore by letting Claude prototype, watching it fail and rewinding to a checkpoint; one-shot trusted tasks in auto-accept in another tab; and plan mode for hard features, which he says raises success 2-3x.
  - Claude does the first pass of code review and security review on Anthropic PRs, and a human approves. The internal review command fans out subagents (CLAUDE.md compliance, git history, obvious bugs), dedupes, then uses more subagents to filter false positives.
  - Nearly all tests are written by Claude and bad ones are not committed. Internal lint rules are 100% Claude-written.
  - Commands: `/commit` (on Haiku), `/pr`, `/feature-dev` (Sid's flow: ask what the user wants, write a spec, plan, to-dos, step-by-step), `/security-review`, `/code-review`. Commands are "dual use", run by both people and Claude. Hooks add determinism, for example a Stop hook that keeps Claude going until tests pass, or a Slack ping on a permission prompt.
  - Diary-style agent logs get synthesized into observations. Cat notes that one-off instructions do not generalize from a single transcript.
  - Boris expects Claude to propose a feature, state its assumptions and ask whether they hold.
- Evidence: first-hand (transcript).
- Relevance: H2 (spec-first `/feature-dev`, stated assumptions), RQ6 (diary synthesis has limits), RQ2 review design. For the factory: a spec-then-plan command, and review fan-out with a false-positive filter.

### 8. "How Claude Code is built" (Pragmatic Engineer)
- https://newsletter.pragmaticengineer.com/p/how-claude-code-is-built · Gergely Orosz · 2025-09-23 · article (paywalled after mid-point)
- Key points:
  - Team of about a dozen engineers. Boris built the prototype, Sid Bidasaria was engineer #2 and Cat Wu the founding PM.
  - About 60-100 internal releases a day (each change ships an internal npm package) and about 1 external release a day. Engineers averaged about 5 PRs a day.
  - Roughly 20 prototypes of the todo-list feature were built in two days. About 90% of Claude Code's code is written by Claude Code.
  - The stack (TypeScript, React/Ink, Bun) was picked to be on-distribution for the model. The client keeps minimal business logic and code is deleted with each model release.
  - The teaser lists AI code review and tests, a renaissance of TDD, automated incident response and cautious feature flags. The details are paywalled.
- Evidence: second-hand reporting from interviews. The numbers come from the team.
- Relevance: RQ2, H1 (choose a stack the model knows well, delete scaffolding often). For the factory: dogfooding with many internal releases a day works as a continuous acceptance test.

### 9. "Building Claude Code with Boris Cherny" (Pragmatic Engineer podcast)
- https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny · Gergely Orosz with Boris Cherny · 2026-03-04 · podcast page and summary
- Key points:
  - Boris ships 20-30 PRs a day across five tabs with separate checkouts, plan mode first. A good plan one-shots the implementation "almost every time".
  - At Meta he led a causal analysis that found clean codebases raise engineer output by a double-digit percentage. Half-finished migrations with mixed frameworks confuse both people and models, so finish every migration you start.
  - He logged recurring review comments in a spreadsheet and wrote a lint rule once a pattern showed up 3-4 times.
  - The team builds dozens of working prototypes in place of PRDs.
  - Work has shifted from deep single-threaded coding to managing parallel agents and switching context quickly.
- Evidence: first-hand (interview, summarized on the page). The Meta study is described, not linked.
- Relevance: strong H1 support (codebase cleanliness has a causal effect on output, and mixed patterns confuse models), plus a concrete mechanism that turns recurring review comments into lint rules. For the factory: track review findings and promote repeats into deterministic checks.

### 10. "How the Claude Code Team Works" (notes on YC Light Cone)
- https://engineeredintelligence.substack.com/p/how-the-claude-code-team-works · Chris Ellis · 2026-03-02 · notes on the Y Combinator Light Cone episode (Feb 2026)
- Key points:
  - About 80% of Boris's sessions start in plan mode. He sees plan mode as temporary, because models will learn when to plan. For hard bugs he scales to 3-10 research subagents.
  - Reported: the plugins feature was built over a weekend by a swarm that created Asana tickets and self-assigned them.
  - His personal CLAUDE.md is two lines: enable automerge on PRs, and post the PR to a team channel for a human stamp. The shared CLAUDE.md stays minimal. If it bloats, delete it and add rules back only when the model makes a specific mistake.
  - The main verification is good logging with Claude pointed at the logs, plus weeks of internal dogfooding before external release.
  - Figures: about 80% of the codebase is under a couple of months old. A spinner went through 50-100 iterations and about 80% were never shipped. Anthropic is 70-90% AI-written by team. Productivity per engineer rose about 150% since launch.
- Evidence: second-hand (third-party notes on a podcast). The figures are self-reported.
- Relevance: H1 (a constant rewrite rate means bad patterns do not live long), RQ5 (a human stamp through a channel post), RQ6 (prune CLAUDE.md, do not let it accrete). Conflicts with the "add after every correction" growth model in source 2.

### 11. "Key takeaways from Boris Cherny on building Claude Code" (Acquired Unplugged)
- https://workos.com/blog/boris-cherny-claude-code-acquired-interview-takeaways · WorkOS (no named author) · 2026-06-02 · interview summary
- Key points:
  - Boris no longer prompts Claude directly. He writes loops that prompt Claude and decide what to build next, and runs many instances watching Twitter, GitHub issues and Slack for ideas.
  - Over 90% of the Claude Code team's code is written with Claude Code. Merges per engineer per day are up 200%, and new-engineer ramp-up fell to about two days.
  - Anecdote: he enforced a no-classes rule, reverting classes engineers added. When the model started writing classes and outcomes were fine, he reclassified the rule as opinion.
  - He expects taste to be automated too, leaving values as the last human contribution.
- Evidence: second-hand (vendor summary of an interview).
- Relevance: H1 nuance: not every "bad pattern" is bad, so the rules that matter are tied to outcomes. RQ5: the human sets values and goals. For the factory: rules should say why they exist, so they can be retired.

### 12. "Boris Cherny doesn't write code by hand anymore" (Fortune Brainstorm Tech)
- https://fortune.com/2026/06/11/anthropic-claude-boris-cherny-doesnt-write-code-by-hand-anymore/ · Nick Lichtenberg · 2026-06-11 · conference report
- Key points:
  - Boris has not hand-written code in about eight months and says Claude Code is entirely written by Claude Code.
  - On the morning of the talk he was overseeing a few hundred agents. Some days it is thousands or tens of thousands, mostly Claude prompting Claude through subagents.
  - PRs are reviewed by a team of Claude instances with distinct personas, which is expensive and catches "pretty much every bug" (Fortune flags that hedge). A human still approves PRs.
  - Automated routines keep improving the codebase, and a security product scans on a rolling schedule.
  - Per Fortune, Anthropic's own blog concedes that its 8x code-output figure likely overstates the gain, because line counts reward volume.
- Evidence: second-hand (reporter at a live talk). The bug-catch claim is unmeasured.
- Relevance: RQ2/RQ5 at scale, with a human gate kept at PR approval. A useful caution on output metrics for the factory's own success measures.

### 13. "The AI world is getting 'loopy'" (TechCrunch, Meta @Scale)
- https://techcrunch.com/2026/06/22/the-ai-world-is-getting-loopy/ · Russell Brandom · 2026-06-22 · news article
- Key points:
  - Boris runs two standing loops: one agent keeps looking for architecture improvements, and another hunts duplicated abstractions to merge.
  - Both submit PRs like a human developer, and never finish because the codebase keeps changing.
  - He said loops are as big a step as the earlier move from source code to agents.
  - The author flags uncapped token spend and model drift as needing oversight.
- Evidence: second-hand (reporting on a talk).
- Relevance: the most direct H1 countermeasure in this stream: continuous entropy-reduction agents rather than rules alone. For the factory: standing dedupe and architecture loops that output reviewable PRs.

### 14. "Boris Cherny says he now runs thousands of Claude Code agents at once"
- https://startupfortune.com/boris-cherny-says-he-now-runs-thousands-of-claude-code-agents-at-once/ · Janet Harrison · 2026-07-18 (page dates are inconsistent) · secondary article
- Key points:
  - Describes a loop as a trigger, a task, a verification step and a reason to stop. Without checks it calls the output "an unattended guess".
  - Lists candidate loop jobs: stalled PRs, failing tests, missed review comments, and drift from duplicated abstractions.
  - Humans define the finish line, check evidence and decide when a change ships.
- Evidence: second-hand (it synthesizes Fortune and TechCrunch). Low weight.
- Relevance: RQ5/RQ6 framing of a loop. It adds no new first-hand facts.

### 15. "The Developer Who Built Claude Code Now Calls His Job 'Writing Loops'" (Pebblous)
- https://blog.pebblous.ai/blog/loop-engineering/en/ · Pebblous (no named author) · c. June 2026 · secondary article
- Key points:
  - Traces the loop framing to the Acquired interview (June 2) and Addy Osmani's "Loop Engineering" post (June 8).
  - `/goal` (added May 2026) sets a completion condition that a separate fast model grades each turn, splitting maker from checker.
  - Repeats the figures: 259 PRs in 30 days, >90% team code, +200% merges per engineer. Token cost is about 4x chat for a single agent and about 15x for multi-agent.
- Evidence: second-hand. The token multipliers are not sourced on the page.
- Relevance: RQ1/RQ6 (the platform now ships maker/checker primitives). For the factory: use `/goal` and its grader rather than rebuilding a stop condition.

### 16. "Anthropic's Code with Claude showed off coding's future" (MIT Technology Review)
- https://www.technologyreview.com/2026/05/21/1137735/anthropics-code-with-claude-showed-off-codings-future-whether-you-like-it-or-not/ · Will Douglas Heaven · 2026-05-21 · event report
- Key points:
  - Boris: the default is now to have Claude prompt itself, and Claude checks and corrects its own work so humans ideally never see the errors.
  - Almost half the audience had shipped a fully Claude-written PR that week, and most said they had not read the code.
  - Katelyn Lesse (engineering lead): old best practices still apply, some technical managers are exhausted keeping up with their teams' output, and Claude is roughly a mid-level engineer.
  - Outside critics: reviewing generated code adds burden, skills decline, and generated code can be unsafe.
- Evidence: second-hand (reporter); the audience poll is anecdotal.
- Relevance: RQ5. Humans struggle to keep up with shipped code even inside Anthropic. For the factory: summaries for humans and evidence-based review, not diff reading.

### 17. "Boris Cherny: I have not written a single line of code since November" (Station F)
- https://stationf.co/news/boris-cherny · Station F · talk 2026-03-11, recap 2026-03-13 · talk recap
- Key points:
  - Boris runs multiple parallel agent sessions and says coding is "solved" for common stacks (React/TypeScript) the model saw heavily in training.
  - He predicts software engineering will be largely automated by the end of 2026, with humans setting goals and direction.
  - Anthropic would rather slow product work than let capability outpace safety.
- Evidence: second-hand recap; predictions only.
- Relevance: supports the point from source 8: model competence depends on how "on distribution" the stack is, which matters for H1 in unusual codebases.

### 18. "Engineering at AI Speed" (Adam Wolff, QCon SF)
- https://www.infoq.com/news/2025/11/claude-ai-speed/ · Andrew Hoblitzell (on Adam Wolff's talk) · 2025-11-20 · conference report
- Key points:
  - About 90% of Claude Code's production code is written by or with Claude Code. Internal shipping is continuous, with weekday external releases.
  - Wolff: once implementation is cheap, the limit is how fast you collect and respond to feedback, so planning loses its central role.
  - War stories: Vim mode landed in one PR with Claude writing logic and tests. A persistent-shell design broke under parallel tool calls and was replaced twice after user complaints. A SQLite migration was reverted to JSONL within 15 days.
  - The lesson is to ship small changes, be willing to unship, and tell detours (they reduce bugs) from dead ends (fragility with no path forward).
- Evidence: first-hand (talk), reported.
- Relevance: RQ2 and H2. Intent is often discovered rather than specified, so verifying against production feedback matters as much as verifying against specs. For the factory: make revert/unship a first-class, cheap action.

### 19. "How AI is transforming work at Anthropic"
- https://www.anthropic.com/research/how-ai-is-transforming-work-at-anthropic · Anthropic Societal Impacts · 2025-12-02 · research report
- Key points:
  - Measured on about 200k internal Claude Code transcripts (Feb vs Aug 2025): max consecutive tool calls rose from 9.8 to 21.2, human turns per transcript fell from 6.2 to 4.1, and feature implementation went from 14.3% to 36.9% of transcripts.
  - Merged PRs per engineer per day rose 67% after the company-wide rollout. Survey of 132 people with 53 interviews.
  - People delegate easily verifiable, low-stakes, boring or self-contained work. They keep design and taste decisions, and tasks under about 10 minutes. Over half could fully delegate only 0-20% of their work.
  - "Oversight paradox": supervising Claude needs coding skill that heavy Claude use may erode. Some spent extra time cleaning up AI code.
  - About 8.6% of tasks are "papercut" fixes (maintainability refactors that would otherwise be skipped).
- Evidence: measured (transcripts, PR counts) plus self-report. The authors note selection bias.
- Relevance: RQ5 (verifiability decides delegation; skill atrophy is a risk to oversight) and H1 (papercut fixes are a positive force on code quality). For the factory: route work by how verifiable it is, and keep humans skilled enough to oversee.

### 20. "How Anthropic teams use Claude Code" (PDF case study)
- https://www-cdn.anthropic.com/58284b19e702b49db9302d5b6f135ad8871e7658.pdf · Anthropic · July 2025 · case study (PDF; product development section read)
- Key points:
  - The Claude Code team prototypes in auto-accept with autonomous loops (write, run tests, iterate), then reviews the 80%-complete result and takes over the final refinements.
  - They start from a clean git state and commit checkpoints often so a run that goes off track can be reverted.
  - For core features and business logic they work synchronously with detailed prompts, watching in real time for style-guide compliance and architecture.
  - Vim mode was about 70% autonomous Claude work. Claude writes comprehensive tests after features and fixes simple bugs found in PR review.
  - Top tips: create self-sufficient loops (builds, tests, lints run automatically, ideally tests first), and learn which tasks suit async (edges, prototypes) versus sync (core logic, critical fixes).
- Evidence: first-hand (company case study).
- Relevance: RQ5 (supervision depends on risk: async at the edges, sync at the core) and H1 (humans watch architecture on core paths). For the factory: tier work by risk, with different autonomy per tier.

### 21. "Bringing Code Review to Claude Code"
- https://claude.com/blog/code-review · Anthropic · 2026-03-09 · product announcement with internal data
- Key points:
  - Per-PR multi-agent review: agents hunt bugs in parallel, verify each candidate to drop false positives, rank by severity, and post one overview comment plus inline comments. About 20 minutes average.
  - Internal numbers: code output per engineer up 200% in a year. PRs with substantive review comments went from 16% to 54%. PRs over 1,000 lines get findings 84% of the time (7.5 issues on average), PRs under 50 lines 31% (0.5). Under 1% of findings were marked incorrect.
  - It never approves PRs; that stays a human call. Built because review had become the bottleneck and many PRs were skimmed.
  - Example catch: a routine-looking one-line change that would have broken production auth.
- Evidence: measured (internal, vendor-reported).
- Relevance: RQ2/RQ5. Human review capacity is the stated bottleneck, and verified-finding review is Anthropic's answer. For the factory: build on Code Review / `/code-review` rather than a homegrown reviewer.

### 22. "Lessons from Building Claude Code: How We Use Skills"
- https://claude.dev/blog/lessons-from-building-claude-code-how-we-use-skills/ (redirected from claude.com) · Thariq Shihipar · 2026-06-03 · engineering blog
- Key points:
  - Hundreds of skills are in internal use, sorted into nine categories. Skills that sit in one category work best.
  - Product verification skills (Playwright, tmux, video of the test run, state assertions at each step) had the most measurable impact on output quality. Worth an engineer-week to make excellent.
  - Code quality skills run from hooks or GitHub Actions. `adversarial-review` spawns a fresh-eyes subagent, fixes, and iterates until only nits remain.
  - Write a Gotchas section that grows from real failures; skip the obvious; state goals and constraints, not step-by-step rails; descriptions are trigger conditions for the model.
  - On-demand hooks inside skills (`/careful` blocks destructive commands, `/freeze` blocks edits outside a directory). A PreToolUse hook logs skill usage to find skills that undertrigger. There is no central curation team; skills spread organically and then go to a marketplace via PR.
- Evidence: first-hand (team member). The impact claim is not quantified.
- Relevance: RQ1/RQ6 (skills as the unit of workflow improvement, usage telemetry) and H1 (gotchas push the agent off default patterns). For the factory: invest in verification skills first and log skill usage.

### 23. "Building verification loops in Claude Code with skills"
- https://claude.com/blog/building-verification-loops-in-claude-code-with-skills · Delba de Oliveira · 2026-07-22 · engineering blog
- Key points:
  - Repeated manual checks are turned into skills in `.claude/skills/` so every session runs them without a human remembering.
  - Team members chain `/code-review` (bugs), `/simplify` (diff cleanup), `/verify` (build, run and observe the app) and a custom `/design` that checks UI against DESIGN.md. Another skill checks each change against a markdown spec in the repo.
  - Project-specific rules generic linters miss (for example, no column drop without a backfill) become checks.
  - Once a chain stops changing, the same checks run on every PR via GitHub Actions. Wait before making it a PR-wide gate, because every change to it becomes visible to the team.
  - Humans step in on escalation, pick which manual follow-ups to automate, and write the procedure in plain English.
- Evidence: first-hand (team member).
- Relevance: H2 (a spec-conformance skill, DESIGN.md conformance), H1 (a scaffolding skill that follows a reference component). For the factory: verify / simplify / review / spec-check as the default chain.

### 24. "How the Claude Code team thinks about verification"
- https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/ · Addy Osmani (author; team affiliation not stated on the fetched page) · 2026-11-16 · engineering blog
- Key points:
  - About 90% of the team's code is written and reviewed by Claude. Verification loops are what let them run many agents without a human checking each change. A separate rubric grader improved task success by up to 10 points on structured generation.
  - Tests: if you pick one type, pick E2E (hard to fool, gives a trace and screenshot). Property tests give edge cases not biased by the authoring agent and suit rewrites whose spec has drifted. Differential tests against the old system, with an allowlist of intended diffs, suit migrations. Flaky tests are never retried into passing; if no root cause turns up, the test is deleted with a reason.
  - One tuned primary reviewer with REVIEW.md instead of stacked reviewers. REVIEW.md is read from the base branch, so a change cannot weaken its own review. Findings are tagged Important, Nit or Pre-existing.
  - Commits are stamped with how they were verified, including "none". A commit gate (off, observe, enforce) requires `/code-review` or `/verify` in the session and lets a commit through after two blocks. After 3 failed repair rounds Claude stops and escalates to a human.
  - Intent: code owners write their own checks; a feature map (paths, selectors, expected results) serves as both guide and grading rubric. A 39-item reliability checklist keyed to diff triggers links each item to its originating incident, and usually 3-10 items fire per change.
  - Misses become rules: mine human review comments and reverts for patterns seen in at least two PRs, have three agents try to disprove each candidate, and a human approves it in a PR. Reviewers are evaluated on an incident and revert eval with held-out data.
- Evidence: vendor blog describing Claude Code team practice in the first person plural; the byline author's own team is not verified. The 10-point gain is measured internally.
- Relevance: the single most relevant source for H1 and H2. It gives a full recipe: checks the change cannot edit, provenance stamps, an escalation budget, incident-derived checklists, review comments promoted to rules with adversarial validation. For the factory: copy this structure closely.

### 25. "Best practices for Claude Code" (official docs)
- https://code.claude.com/docs/en/best-practices · Anthropic docs · current as of 2026-11-27 (old URL anthropic.com/engineering/claude-code-best-practices redirects here) · documentation
- Key points:
  - Most failures come from Claude missing information it cannot see from the repo, or having no check to run.
  - CLAUDE.md should name misleading code, for example an old pattern that is everywhere but must not be copied ("src/legacy/ ... don't copy its patterns"). Path-scoped rules go in `.claude/rules/`.
  - When the developer is unsure, let Claude interview them until it can write SPEC.md, then build in a fresh session and have a subagent review the diff against SPEC.md, telling it to skip style.
  - A reviewer asked to find problems always finds something, and fixing every finding adds needless abstraction. A read-only reviewer subagent can be enforced with `tools: Read, Grep, Glob`.
  - Before leaving a task unattended, it must know what done looks like (goal condition, spec, failing test). `/verify` builds and runs the app after "done".
- Evidence: first-hand (vendor docs); prescriptive, not measured.
- Relevance: H1 (the official mitigation for legacy patterns is a CLAUDE.md pointer, a patch rather than structure), H2 (interview to SPEC.md, then review against the spec). For the factory: adopt the interview, spec and spec-review flow, and note that over-fixing review findings is itself a source of bloat.

### 26. "Head of Claude Code: What happens after coding is solved" (Lenny's Podcast)
- https://www.lennysnewsletter.com/p/head-of-claude-code-what-happens · Lenny Rachitsky with Boris Cherny · 2026-02-19 · podcast page (paywalled; only the summary was visible)
- Key points:
  - Claude Code was then 4% of public GitHub commits, and daily actives doubled in the prior month.
  - Underfunding teams while giving them unlimited tokens produces better AI products.
  - He shares three principles with every new team member; they are not visible on the page.
- Evidence: second-hand page summary. The 100%-since-November claim appears only in search snippets of other recaps and was not read here.
- Relevance: thin. RQ2 team design (small teams with abundant tokens).

### 27. "How Anthropic's product team moves faster" (Lenny's, Cat Wu)
- https://www.lennysnewsletter.com/p/how-anthropics-product-team-moves · Lenny Rachitsky with Cat Wu · 2026 · podcast page (paywalled; only the summary was visible)
- Key points:
  - Cat Wu is described as Head of Product for Claude Code and Cowork.
  - They build products before the model fully works, so they are ready when the next model closes the gap. Timelines went from months to weeks to days.
  - Topics listed: a "launch room" process, and asking the model to introspect on its own mistakes. Mechanics are paywalled.
- Evidence: second-hand page summary only.
- Relevance: thin. RQ5 (product decisions stay human, prototype-led).

Also fetched:
- Mirrors corroborating source 2: https://snowan.gitbook.io/study-notes/ai/claude-code/boris-cherny-cc-tips and https://www.jitendrazaa.com/blog/others/tips/10-claude-code-tips-from-the-creator-boris-cherny-february/. They match the thread and add nothing new.
- Dropped as off-topic: https://claude.com/blog/product-management-on-the-ai-exponential (Jess Yan, Managed Agents PM, 2026-04-29). It is not about the Claude Code team.

## Could not fetch

- x.com / xcancel.com for Boris's threads (xcancel returned HTTP 451). Both threads were read through threadreaderapp instead.
- Lenny's Podcast transcripts for Boris (Feb 2026) and Cat Wu: paywalled, only summaries visible.
- Pragmatic Engineer "How Claude Code is built": paywalled after the midpoint (sections on AI-first practices, code review, TDD and incident response).
- YC Light Cone episode itself: read only through third-party notes (source 10).
- The Acquired Unplugged interview and the Meta @Scale talk: read only through summaries (sources 11, 13-15).
- Not attempted for lack of a direct page: Sid Bidasaria's first-hand material (seen only in source 7's mention of `/feature-dev`), and Addy Osmani's "Loop Engineering" Substack post (cited by source 15).

## Stream synthesis

### Findings: the team's workflow as a recipe

1. **Isolation and parallelism.** Each task gets its own worktree or checkout, with 3-5 local sessions (Jan 2026) plus 5-10 cloud sessions. By mid-2026 Boris says he oversees hundreds to thousands of agents, mostly Claude prompting Claude through subagents and loops. 10-20% of sessions are thrown away (sources 1, 2, 3, 12).
2. **Plan first, spec when unsure.** Most sessions start in plan mode, sometimes with a second Claude reviewing the plan "as a staff engineer". When the developer is unsure, Claude interviews them into SPEC.md and the build starts in a fresh session. Boris and Wolff both expect explicit planning to shrink as models improve (sources 2, 7, 10, 18, 25).
3. **A verification loop on every change.** The top tip, repeated everywhere: build, tests, lint, then actually run the app (Chrome extension, Playwright, tmux) through a repo-local `verify` skill. E2E is the preferred single test type, with property tests for rewrites and differential tests for migrations. Flaky tests get fixed or deleted, never retried. Claimed impact is 2-3x quality (unmeasured) and up to 10 points from a rubric grader (measured internally) (sources 1, 22, 23, 24).
4. **Layered review with a human approval gate.** First comes a self-chain (`/code-review`, `/simplify`, `/verify`, design and spec checks). Then multi-agent PR review that verifies its own findings (16% to 54% of PRs get substantive comments, under 1% marked wrong), tuned by a REVIEW.md read from the base branch. A human still approves every PR; Boris's own CLAUDE.md just enables automerge and posts the PR to a channel for a human stamp (sources 7, 10, 12, 21, 24).
5. **Compounding memory, with pruning.** Every correction becomes a CLAUDE.md rule, often added from PR review via `@claude` in the GitHub Action. The file is kept around 2-2.5k tokens and is pruned or even rebuilt when it bloats. Skills grow Gotchas sections from real failures (sources 1, 2, 3, 10, 22, 24).
6. **Repeated judgment becomes deterministic checks.** Review comments seen 3-4 times become lint rules (Boris). Patterns in review comments and reverts across at least two PRs are mined, challenged by three adversarial agents, and approved by a human. Incidents become a diff-triggered 39-item checklist. Gate rules live where the change cannot edit them (sources 6, 9, 24).
7. **Standing loops reduce entropy.** `/techdebt` runs at session end, `code-simplifier` after work, and two never-ending loops (architecture improvement, dedupe of abstractions) open PRs. Prototypes are thrown away freely, and the codebase is constantly rewritten: about 80% of it is under a couple of months old (sources 2, 4, 10, 13).
8. **Automate anything done twice a day.** Committed slash commands, skills, hooks (formatter, Stop-until-tests-pass, a permission hook routed to the model), shared `.claude/settings.json` and `.mcp.json`. Skill usage is logged to find skills that undertrigger (sources 1, 2, 7, 22).
9. **Humans own** direction, values and taste (for now), the definition of done, plan approval on hard work, synchronous supervision of core business logic, PR approval, escalations after the repair budget runs out, and choosing which manual follow-ups to automate next (sources 6, 7, 20, 23, 24).
10. **Numbers (self-reported unless noted):** 80-90% Claude-written (May 2025), about 90% (Sep-Nov 2025), 100% for Boris personally since Nov 2025. Boris: 259 PRs in 30 days (Dec 2025) and 20-30 PRs a day (2026). Team: about 5 PRs per engineer per day and 60-100 internal releases a day (2025). Anthropic merged PRs per engineer: +67% (measured, Dec 2025), later reported as +150% and +200%.

### Conflicts

- **CLAUDE.md: grow or prune.** Source 2 says add a rule after every correction. Source 10 says keep it minimal and delete and restart when bloated. Source 24 says prune skills and .md rules regularly. These fit together as a lifecycle (accrete, then prune), but no source gives a pruning trigger.
- **More reviewers or a better one.** Fortune reports a team of reviewer personas; the verification post prefers one tuned primary reviewer over stacking. The docs warn that reviewers always find something and over-fixing adds bloat.
- **Plan centrality.** In Jan 2026, plan mode is "really important" and one-shots implementation. Wolff says planning loses its central role and design is discovered through shipping and unshipping. Boris calls plan mode temporary.
- **Productivity numbers** vary by source and date (+67% measured, +70%, +150%, +200% reported). Anthropic itself concedes that the 8x code-volume figure overstates the gain.
- **Reading code.** Humans approve every PR (sources 12, 21), yet at Code with Claude most attendees who shipped a fully Claude-written PR had not read it. Some Anthropic managers report being exhausted keeping up (source 16). How deeply humans actually review is not measured anywhere.
- **Parallelism scale:** 5+5-10 sessions in January versus thousands in June. These are probably different units (interactive sessions versus subagents or loop instances), but no source defines them.

### Open questions

- How are the architecture and dedupe loops' PRs verified and reviewed, and what share is merged? (Not reported.)
- What exactly goes into REVIEW.md and the 39-item checklist, and how is the feature map maintained as the product changes?
- Is there any measured evidence that CLAUDE.md growth reduces repeat mistakes, or is it anecdote only?
- What is the actual defect or revert rate of agent-written code at Anthropic? Only reviewer metrics and throughput are published.
- How does the oversight paradox (skill atrophy versus the need to supervise) play out over a year? Anthropic only flags it.

### Implications for the factory core

Note: implications 1-3 lean mostly on one source (24), a vendor blog post with one author. Sources 7, 9, 21 and 23 corroborate parts of them.

1. **Make verification structural, not advisory.** Each repo gets a `verify` skill that boots and drives the app. A commit gate with off, observe and enforce modes requires verification evidence. Every commit is stamped with how it was verified, including "none", so unverified work can be queried. Bound repair to about 3 rounds, then escalate to a human.
2. **Put gating rules out of the change's reach.** REVIEW.md, checklists and gate configuration are read from the base branch. A story cannot weaken its own checks or tests: no skipping, no sleep-patching, no retry-to-green.
3. **Build a promotion pipeline for lessons (H1 and RQ6).** Correction goes to a CLAUDE.md or Gotchas line. A repeat across at least two PRs goes to a mined candidate, adversarially challenged, approved by a human, and becomes a deterministic check (lint, hook, diff-triggered checklist item linked to its incident). Schedule pruning of rules and record each rule's reason so it can be retired.
4. **Run standing entropy-reduction loops (H1).** Dedupe and architecture-improvement loops plus a session-end `/techdebt`. Each outputs small, reviewable PRs through the same gates. Finish migrations rather than leaving mixed patterns. Mark legacy directories as do-not-copy until they are migrated.
5. **Make intent explicit and checkable (H2).** An interview produces SPEC.md, then a fresh-session build, then a read-only reviewer subagent checks the diff against SPEC.md and skips style. Keep a feature map as a grading rubric. Run differential tests against main for refactors and migrations, and property tests for invariants. Re-anchor to the spec after compaction.
6. **Route human attention by risk and verifiability.** Async auto-accept at the edges and for prototypes; synchronous supervision and plan approval for core logic. Humans approve PRs from evidence (verification stamp, review findings, behavior diff) rather than line-by-line reading, and get a digest of what shipped. Build on the platform's Code Review, `/goal`, `/loop`, hooks and the GitHub Action rather than rebuilding them.
