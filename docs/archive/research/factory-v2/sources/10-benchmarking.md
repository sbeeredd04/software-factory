# Stream 10 - Benchmarking the factory against vanilla Claude Code and other stacks

- Stream: how to show with a public benchmark, in an isolated environment, that Claude Code plus
  the factory plugin ships more reliably than vanilla Claude Code and than other popular Claude
  Code stacks (superpowers, pstack, BMad Method, spec-kit and others). Covers candidate
  benchmarks, headless harnesses, experimental design and statistics, fit with the factory thesis,
  stack installability, and a first-experiment recipe.
- Research date: 2026-11-27
- Pages fetched and read: about 58, written up as 43 entries. Several entries group pages about one
  work (for example a repo README plus its source files or docs pages).
- Method: WebFetch for web pages and arXiv abstracts; `curl` plus a stdlib HTML strip for pages
  whose data sits in embedded JSON (tbench.ai, swebench.com, swe-rebench.com); `gh api` for repo
  READMEs, docs and source files. Search snippets are not counted, and a number appears here only
  if it came from a fetched page, unless it is marked "own calculation" or "second-hand". arXiv
  entries marked "abstract level" were read for the abstract and front matter only. No benchmark,
  container or agent CLI was run.

## Sources

### 1. Quantifying infrastructure noise in agentic coding evals (Anthropic)
- https://www.anthropic.com/engineering/infrastructure-noise · Gian Segato (Anthropic) · 2026-02-05 · vendor engineering blog
- Key points:
  - On Terminal-Bench 2.0, running uncapped versus at 1x the specified resources moved the score
    by 6 points (p<0.01). Infra error rates fell from 5.8% at 1x to 2.1% at 3x and 0.5% uncapped.
  - From 1x to 3x the score stayed within noise (p=0.40); above 3x it rose about 4 points, because
    extra headroom lets agents use strategies a tight box forbids.
  - A SWE-bench crossover (227 problems x 10 samples, RAM up to 5x) gave +1.54 points, a smaller
    but same-direction effect.
  - Advice: state floor and ceiling resources separately, treat gaps under about 3 points with
    scepticism, spread runs over different times and days, and note that time limits matter.
  - Quote: "Two agents with different resource budgets and time limits aren't taking the same test."
- Evidence: measured (controlled resource sweeps, significance tests).
- Relevance: every arm in a stack comparison must get identical CPU, RAM, time and concurrency, and
  differences under 3 points should not be claimed.

### 2. Why SWE-bench Verified no longer measures frontier coding capabilities (OpenAI)
- https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/ · OpenAI · 2026-02-23 · vendor blog
- Key points:
  - Audited 138 problems (27.6%) that o3 failed in all of 64 runs, each reviewed by 6 or more
    engineers. 59.4% had material issues: 35.5% tests too narrow, 18.8% tests too wide, 5.1% other.
  - Reports contamination signs, including a Claude Opus 4.5 example on an astropy task.
  - State of the art rose only from 74.9% to 80.9% in six months; OpenAI recommends SWE-bench Pro.
- Evidence: measured (expert audit).
- Relevance: Verified is saturated and contaminated; a factory gain there would not be credible.

### 3. Harbor framework (repo, Claude Code agent, base agent, dataset registry)
- https://github.com/harbor-framework/harbor (README, `agents/installed/claude_code.py`, `base.py`, `registry.json`) · harbor-framework org · Apache-2.0, PyPI 0.27.0 dated 2026-11-21 · repo
- Key points:
  - Official harness for Terminal-Bench, and runs many other datasets as Harbor tasks: SWE-bench
    Verified 500, SWE-bench Pro 731, SWE-bench Multilingual 300, SWE-Lancer Diamond 463,
    Terminal-Bench 2.0 89, Terminal-Bench Pro 200, FeatureBench 200 (lite 30), SWE Atlas QnA 124
    and Test Writing 90, CooperBench 652. Adapters exist for tau3-bench and Multi-SWE-bench.
  - The `claude-code` agent installs Claude Code through the official bootstrap script and runs it
    as `claude --verbose --output-format=stream-json ... --print`, by default with
    `--permission-mode=bypassPermissions`, `IS_SANDBOX=1`,
    `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` and a per-trial `CLAUDE_CONFIG_DIR`.
  - Agent options include max turns, reasoning effort, max budget in USD, appended system prompt,
    allowed and disallowed tools, web search off, a memory dir and a settings JSON.
  - Skills can be injected per run (`--skill`) or per task (`environment.skills_dir`) and are copied
    into the session config dir; MCP servers are written to user config.
  - No plugin option and no free-form flag passthrough were found, so loading a plugin needs a small
    subclass that uploads the plugin dir and adds `--plugin-dir` (own reading of the source).
  - Cost is parsed from the stream's `total_cost_usd`, with a LiteLLM estimate as fallback; tokens
    are recorded per trial.
- Evidence: source code and docs.
- Relevance: the most practical harness for every arm; per-arm differences reduce to one subclass.
  Because each trial gets its own `CLAUDE_CONFIG_DIR`, anything installed at user scope in the
  image (marketplace plugins, `~/.claude/rules`, user commands) would not load unless the subclass
  copies it into the trial config dir (own reading of the source, untested).

### 4. SWE-DIVE: dynamic user simulation for interactive SWE evaluation (paper and repo)
- https://arxiv.org/abs/2610.30047 and https://github.com/lorenzbrehme/swe-dive_usersim · Brehme, Steenhoek, Breu · 2026-10-21, NeurIPS workshop; repo Apache-2.0 · paper (abstract level) and repo
- Key points:
  - Adds an LLM user simulator and a conversation validator on top of SWE-bench Verified tasks,
    running in Harbor.
  - The repo defines personas (expert nitpicker, vague requester, mind changer, base) and two modes
    (collaborative, vibe coding), with up to 10 turns.
  - Agents are driven over ACP (opencode, OpenHands, Copilot, pi are listed). Claude Code support is
    not shown, so it is unverified.
  - Small project (3 stars at read time).
- Evidence: paper abstract and code.
- Relevance: the closest public tool for testing intent elicitation over turns, but it needs work
  to drive Claude Code, and it inherits Verified's contamination.

### 5. SWE-INTERACT (abstract level)
- https://arxiv.org/abs/2606.30573 · Raghavendra, Gunjal, Sabharwal, He · 2026-06-29 · paper
- Key points:
  - A simulated user reveals requirements progressively instead of up front.
  - Best models solve about 50% of the single-turn versions but about 25% of the interactive ones.
  - Strong models over-engineer and forget earlier requirements. A data or code release is not
    stated in the abstract.
- Evidence: measured (paper).
- Relevance: interactive intent capture halves success, which is the gap the factory claims to
  close. Not usable until a release is confirmed.

### 6. Ambig-SWE: interactive agents on underspecified SWE-bench (abstract level)
- https://arxiv.org/abs/2502.13069 · Vijayvargiya et al. · ICLR 2026 · paper
- Key points:
  - Builds underspecified variants of SWE-bench Verified issues, with a simulated user holding the
    hidden details.
  - Interaction improves results by up to 74% over non-interactive runs on underspecified inputs.
  - Models struggle to tell well-specified tasks from underspecified ones and to decide when to ask.
- Evidence: measured (paper).
- Relevance: a clean template for an "ask or assume" test of intent fidelity.

### 7. SWE-bench Pro public leaderboard (Scale)
- https://labs.scale.com/leaderboard/swe_bench_pro_public · Scale AI · read 2026-11-27 · leaderboard
- Key points:
  - Public set of 731 tasks. Top rows: Muse Spark 1.1 at 61.50 ±3.10, gpt-5.4 xHigh at 59.10,
    claude-opus-4-6 at 51.90 ±3.61.
  - Starred rows use mini-swe-agent with a 250-turn cap and no cost cap.
  - There is also a private commercial set (276) and a held-out set (858, copyleft repos).
- Evidence: measured (leaderboard).
- Relevance: the CI width at n=731 (about ±3.6) sets expectations for what a subset can resolve.

### 8. Terminal-Bench leaderboard (tbench.ai, page and embedded data)
- https://www.tbench.ai/ and https://www.tbench.ai/leaderboard/terminal-bench/2.0 · Terminal-Bench team · read 2026-11-27 · leaderboard
- Key points:
  - The home page shows Terminal-Bench 4.1. Top entry Copilot Fusion at 71.2 ±2.9; Claude Code
    with Opus 5.5 (max) and with Fable 5.2 (max) both at 65.8.
  - Embedded JSON for the Opus 5.5 / Claude Code row: 330 trials, total cost $4,718.65 (about
    $14.30 per trial, own calculation), average trial about 4,790 s (about 80 min), about 8.0B
    tokens, pass@5 0.803.
  - Which benchmark version the "2.0" URL row maps to was not verified.
- Evidence: measured (leaderboard data).
- Relevance: credible and Claude Code native, but about four times the per-task cost of SWE-style
  benchmarks.

### 9. SWE-rebench leaderboard (Nebius)
- https://swe-rebench.com/ · Nebius · window 2026-05-15 to 2026-07-01 · leaderboard
- Key points:
  - 111 fresh problems from 65 repos in the window. Claude Code as an agent: 60.4% ±1.03, Pass@5
    75.7%, $3.39 and 3.34M tokens per problem, 93.4% of tokens cached.
  - Other rows: Fable 5 high 64.5% at $4.40; Opus 5 high 63.4% at $3.47; Codex 58.0% at $1.59;
    Junie 61.8%.
  - Claude Code ran with `--model`, `--effort=high`, a restricted `--tools` list, `--allowedTools`
    and an appended developer instruction. An earlier setup used `--bare`.
  - The page notes that CLI agents may ask clarifying questions or wait for confirmation and stop
    without a patch. Web search was off; agents were told not to ask, not to edit tests and not to
    run state-changing git.
  - That Pass@5 implies five runs per problem is my inference.
- Evidence: measured (leaderboard).
- Relevance: the best fetched figure for Claude Code cost per SWE-style task ($3.39, with Fable 5
  rather than Opus 5.5), and direct evidence that headless runs punish asking.

### 10. Claude Code CLI reference
- https://code.claude.com/docs/en/cli-reference · Anthropic · read 2026-11-27 · official docs
- Key points:
  - `--bare` skips hooks, skills, commands, subagents, installed plugins, MCP, auto memory and
    CLAUDE.md. Plugin hooks do not run under `--bare` even when the plugin is passed by flag.
  - `--plugin-dir` loads a plugin for one session; `--tools` restricts built-in tools;
    `--max-budget-usd` and `--max-turns` work in print mode.
  - The `system/init` stream event lists loaded plugins, skills and tools.
- Evidence: official docs.
- Relevance: `--plugin-dir` is the clean headless injection path; `system/init` is the manipulation
  check.

### 11. Claude Code plugin evals (`claude plugin eval`)
- https://code.claude.com/docs/en/plugin-evals.md · Anthropic · read 2026-11-27 · official docs
- Key points:
  - Requires v2.1.269 or later. Runs each case 3 times by default, with a built-in no-plugin
    baseline that reports with, without and the delta.
  - Supports `--max-cost-usd`, model pinning, concurrency 1 to 8 and ablation of plugin parts.
  - Graders: regex, tool used, tool order, file exists, LLM and baseline. No custom code graders.
  - Isolation uses a temporary home and config; no project CLAUDE.md or `.claude/` loads.
- Evidence: official docs.
- Relevance: a cheap first-party with-versus-without check for one plugin, useful for the
  manipulation check and for behavioural cases, but it is not a public benchmark and compares only
  one plugin against none.

### 12. Terminal-Bench 2 repo
- https://github.com/harbor-framework/terminal-bench-2 · harbor-framework org · Apache-2.0 · repo
- Key points:
  - 89 tasks in Harbor format, run with `harbor run ... --agent claude-code`.
- Evidence: repo.
- Relevance: confirms Claude Code runs on Terminal-Bench with no custom agent code.

### 13. Terminal-Bench paper (abstract level)
- https://arxiv.org/abs/2601.11868 · Merrill, Shaw, Carlini et al. · 2026-01-17 · paper
- Key points:
  - 89 hard terminal tasks with human-written solutions and tests; frontier agents resolve under
    65%.
- Evidence: measured (paper).
- Relevance: background for item 8.

### 14. Benchmarks as Software (abstract level)
- https://arxiv.org/abs/2611.08417 · Buchanan, Zhou, Linderman, Re · 2026-11-05 · paper
- Key points:
  - About 30% of Terminal-Bench 2.0 tasks had defects that were fixed in 2.1. Accuracy rose by more
    than 10 points and ranks moved by up to 3 (Spearman 0.958).
  - Extending the time limit closed a 20-point harness gap for one model.
- Evidence: measured (paper).
- Relevance: pin the benchmark version, and treat timeout as part of the treatment, since heavy
  stacks run longer.

### 15. A statistical approach to model evaluations (Anthropic)
- https://www.anthropic.com/research/statistical-approach-to-model-evals · Anthropic · 2024-11-19 · research post
- Key points:
  - Report the standard error of the mean; use clustered standard errors when questions share
    context; resample per question to cut within-question noise.
  - Compare two systems with paired differences on the same questions, because their scores are
    correlated (0.3 to 0.7 in Anthropic's data), which shrinks the variance of the difference.
  - Do a power analysis before running.
  - Quote: "Statistics is the science of measurement in the presence of noise."
- Evidence: method guidance with examples.
- Relevance: the analysis plan below follows this post.

### 16. Demystifying evals for AI agents (Anthropic)
- https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents · Grace, Hadfield, Olivares, De Jonghe · 2026-01-09 · vendor engineering blog
- Key points:
  - pass@k (any of k succeeds) and pass^k (all k succeed) answer different questions; pass^k
    measures reliability.
  - Start with 20 to 50 real tasks, isolate trials (in one case Claude read git history left by
    earlier trials) and read transcripts, not only scores.
- Evidence: experience report.
- Relevance: "ships reliably" maps to pass^k, and per-trial isolation is required.

### 17. SWE-bench Pro paper (abstract level)
- https://arxiv.org/abs/2509.16941 · Deng, Da et al. (Scale AI) · 2025-09 · paper
- Key points:
  - 1,865 problems from 41 repos: public (11 repos), held-out (12) and commercial (18). Tasks are
    long-horizon, multi-file and human-verified, with copyleft or private repos chosen to resist
    contamination.
- Evidence: measured (paper).
- Relevance: the contamination-resistance argument for the primary benchmark.

### 18. SWE-bench leaderboards (swebench.com embedded data)
- https://www.swebench.com/ · SWE-bench team · read 2026-11-27 · leaderboard
- Key points:
  - Verified board is stale (latest entries Feb 2026). Top: 79.2 (Claude 4.5 Opus with an agent
    scaffold).
  - mini-SWE-agent bash-only costs: Claude 4.5 Opus high 76.8% for $376.95 total (about $0.75 per
    instance); Claude 4.6 Opus 75.6% for $275.76 (about $0.55 per instance).
  - Multilingual (300 tasks): Gemini 3 Flash 72.7, Claude 4.6 Opus 72.0.
- Evidence: measured (leaderboard).
- Relevance: a minimal scaffold costs about a fifth of Claude Code per task, a useful bound on
  scaffold overhead.

### 19. SWE-bench-Live
- https://swe-bench-live.github.io/ · Microsoft and partners · read 2026-11-27 · benchmark site
- Key points:
  - Monthly fresh tasks; Lite and Verified splits frozen; multi-language and Windows added in Feb
    2026. Claude Code could not run in the Windows containers.
  - Submissions must include trajectories since Aug 2026.
- Evidence: site.
- Relevance: a contamination-free alternative, but the leaderboard did not load (see Could not
  fetch).

### 20. SWE-bench Pro repo and V2 locked protocol
- https://github.com/scaleapi/SWE-bench_Pro-os (README, `v2/README`, `v2/tooling/locked_claude_code.py`) · Scale AI · MIT · repo
- Key points:
  - V2 has 642 validated tasks in Harbor format (89 v1 tasks dropped, 529 statements rewritten so
    each test assertion traces to the text), plus a HARD-51 subset made of tasks that at least two
    of five model families failed, including Claude Opus 5.
  - Images are public on GHCR, linux/amd64 only.
  - Locked protocol: agent phase offline except the model API host, WebFetch and WebSearch
    disabled, 50-minute budget per task, grading by replaying the captured patch on a pristine
    image. Oracle 642/642, no-op 0.
  - The example command runs on Modal at concurrency 50 with a `LockedClaudeCode` subclass of
    Harbor's agent. Local Docker for V2 is not documented, so it is unverified.
  - After the agent stops, the subclass captures the diff with `git add -A` and `git diff --cached`
    against the current HEAD; no base commit is recorded. Any file the agent leaves in the repo
    enters the patch, and any change the agent commits is missing from it (own reading of the
    source).
- Evidence: repo, code.
- Relevance: the strongest fit for a primary benchmark; the patch capture rule matters for stacks
  that write specs, plans or worktrees.

### 21. Inspect SWE `claude_code()` agent
- https://meridianlabs-ai.github.io/inspect_swe/claude_code.html · Meridian Labs · MIT · docs
- Key points:
  - Runs Claude Code inside Inspect sandboxes, proxying model calls back to Inspect.
  - Options include skills, MCP servers, system prompt, disallowed tools, attempts and version
    pinning. Plugins and CLAUDE.md are not mentioned.
  - Epoch uses it for its Claude Code runs.
- Evidence: docs.
- Relevance: an alternative to Harbor with stronger logging, but plugin loading would need custom
  work.

### 22. SlopCodeBench (paper abstract, site and repo)
- https://arxiv.org/abs/2603.24755, https://www.scbench.ai/, https://github.com/SprocketLab/slop-code-bench · Orlanski et al. · MIT · paper (abstract level), leaderboard, repo
- Key points:
  - 36 problems with 196 checkpoints: the spec evolves and the agent extends its own earlier code.
  - Best agent passes 14.8% of checkpoints. Erosion rises in 77% of trajectories and verbosity in
    75.5%. Quality guidance cuts initial bloat by up to a third but does not change degradation.
  - Leaderboard: Opus 5.5 (Claude Code) 29.6% isolated solve, erosion 0.700, verbosity 0.347;
    Fable 5.1 (Claude Code) 27.6%, erosion 0.467, verbosity 0.240.
  - Supports `--agent claude_code`; needs Docker and 10GB+ disk.
  - Quote: "agents pass checkpoints while producing code that erodes and bloats with each turn."
- Evidence: measured.
- Relevance: the best public measure of quality over long multi-turn work, the factory's claimed
  strength.

### 23. SWE-CI (abstract level)
- https://arxiv.org/abs/2603.03823 · 2026-03 · paper
- Key points:
  - 100 tasks built from repo histories averaging 233 days and 71 commits; tests maintenance over
    an evolving codebase.
- Evidence: paper abstract.
- Relevance: a candidate for long-horizon maintainability; harness fit with Claude Code unknown.

### 24. SWE Atlas (abstract level)
- https://arxiv.org/abs/2605.08366 · Scale AI · 2026-05 · paper
- Key points:
  - QnA 124, Test Writing 90 and Refactoring 70 tasks, scored by rubrics plus programmatic checks.
    QnA and Test Writing are in the Harbor registry.
- Evidence: paper abstract.
- Relevance: refactoring and test-writing tracks are quality-relevant complements.

### 25. Ask or Assume? (abstract level)
- https://arxiv.org/abs/2603.26233 · Edwards, Schuster · EMNLP 2026 · paper
- Key points:
  - An uncertainty-aware multi-agent scaffold reaches 69.40% on underspecified SWE-bench Verified
    and closes most of the gap to the fully specified setting.
- Evidence: measured (paper).
- Relevance: evidence that scaffolding, not only the model, can recover intent under ambiguity.

### 26. tau-bench (abstract level)
- https://arxiv.org/abs/2406.12045 · Yao et al. (Sierra) · 2024 · paper
- Key points:
  - Introduced pass^k. In retail, pass^8 falls below 25%; gpt-4o succeeds on fewer than half the
    tasks.
- Evidence: measured (paper).
- Relevance: the reliability metric to report alongside pass@1.

### 27. SWE-Lancer (abstract level and repo metadata)
- https://arxiv.org/abs/2502.12115 · OpenAI · 2025-02 · paper
- Key points:
  - 1,400+ Upwork tasks worth about $1M; Diamond is the public split.
  - GitHub metadata shows no license, last push 2025-07.
- Evidence: paper abstract, repo metadata.
- Relevance: interesting dollar framing, but stale and unlicensed.

### 28. Multi-SWE-bench
- https://github.com/multi-swe-bench/multi-swe-bench · ByteDance · Apache-2.0 · repo
- Key points:
  - 1,632 instances in 7 languages; mini (400) and flash (300) subsets; last push 2025-12.
- Evidence: repo.
- Relevance: a language-breadth option if the factory claims language-agnostic benefit.

### 29. Epoch AI SWE-bench Verified page
- https://epoch.ai/benchmarks/swe-bench-verified · Epoch AI · read 2026-11-27 · benchmark page
- Key points:
  - Runs 484 samples; caps of 2M uncached and 20M cached tokens; no network; git history after the
    issue removed. Claude Code and Codex run through Inspect SWE. Epoch rates the benchmark as
    flawed.
- Evidence: methodology page.
- Relevance: a model for token caps and history scrubbing.

### 30. Claude Opus 5.5 announcement (Anthropic)
- https://www.anthropic.com/news/claude-opus-5-5 · Anthropic · 2026-09-22 · vendor announcement
- Key points:
  - Terminal-Bench footnote: the public leaderboard uses 5 trials per task with the Claude Code
    harness; standard error ±2.6 points for Opus 5.5; Anthropic's reproduction of Opus 5 gave 52.3
    versus 51.8.
  - Pricing per million tokens: $4 input, $20 output, $0.20 cache read, $5 cache write.
- Evidence: vendor numbers.
- Relevance: five trials per task still leaves about ±2.6 points of noise; prices for budgeting.

### 31. Terminal-Bench 4.0 release notes
- https://www.tbench.ai/news/terminal-bench-4-0 · Ryan Marten (Terminal-Bench) · 2026 · project news
- Key points:
  - Removed 8 tasks and fixed 19; resources calibrated after Anthropic's noise work; flat 8-hour
    timeout; semantic versioning where a major bump means rerun.
  - Run with `harbor run -d terminal-bench/terminal-bench@4.0.0`.
- Evidence: project docs.
- Relevance: version pinning and long timeouts change costs.

### 32. Claude Code headless mode
- https://code.claude.com/docs/en/headless.md · Anthropic · read 2026-11-27 · official docs
- Key points:
  - Without `--bare`, `-p` loads project hooks, skills, CLAUDE.md and `.mcp.json`.
  - The page says `--bare` will become the default for `-p` in a future release.
- Evidence: official docs.
- Relevance: if that default lands, every harness that calls `claude -p` silently drops every
  stack. No opt-out flag was found in the pages read, so pin the Claude Code version and verify
  through `system/init` on every trial.

### 33. Superpowers (README and hooks)
- https://github.com/obra/superpowers (README, `hooks/hooks.json`) · Jesse Vincent, Prime Radiant · MIT, about 328k stars, pushed 2026-11-26 · repo
- Key points:
  - Claude Code plugin from the official marketplace (`superpowers@claude-plugins-official`) or its
    own marketplace; also ships for many other harnesses.
  - A `SessionStart` hook (matcher startup, clear, compact) runs a bash script, so the workflow
    loads automatically; it does not load under `--bare`.
  - The basic workflow is brainstorming (asks questions and plays understanding back), git
    worktrees on a new branch, written plans, subagent-driven or inline execution, TDD,
    code review, and a finish step that offers merge, PR, keep or discard.
  - Quote: "Mandatory workflows, not suggestions."
- Evidence: repo docs and config.
- Relevance: headless install is easy (plugin dir plus `--plugin-dir`, my inference from entry 10),
  but two steps conflict with a single-shot benchmark: brainstorming wants a human, and worktrees
  move edits off the repo checkout that the patch capture reads (entry 20).

### 34. superpowers-evals (Quorum)
- https://github.com/prime-radiant-inc/superpowers-evals · Prime Radiant · pushed 2026-10-21 · repo
- Key points:
  - Drives real agent CLIs (Claude Code with `--dangerously-skip-permissions`) through a QA agent
    acting as a user, then grades workflow compliance against private criteria and deterministic
    post-checks.
  - Each run pins `HOME` and the config dir to a throwaway per-run home, so the host's plugins and
    sessions never leak in.
  - States it is not a generic benchmark suite but a workflow-compliance lab.
- Evidence: repo docs.
- Relevance: a good isolation pattern and a user-simulator design, but it measures whether the
  stack followed its own process, not whether the shipped code was right.

### 35. pstack (README and Claude Code adapter)
- https://github.com/cursor/plugins/tree/main/pstack (README, `docs/harness/claude-code.md`) · poteto (Cursor) · repo has no top-level license in GitHub metadata; pstack folder has a LICENSE file · repo
- Key points:
  - Installs in Claude Code from the `cursor/plugins` marketplace as `pstack@cursor-plugins`;
    commands are prefixed (`/pstack:poteto-mode`). Claude Code gets a generated copy of the plugin.
  - Setup (`/pstack:setup-pstack`) writes model choices to a rules file under the user's Claude
    config, which Claude Code loads into every session. Defaults route code work to Opus 5.5 at
    xhigh, use Fable 5.2 only on request or after two failed Opus runs, and use a multi-model
    review panel (Fable 5.2, Opus 5.5, Gemini 4 Neon; the Gemini role maps to the parent model in
    Claude Code).
  - The adapter says the ask-question tool is absent under `-p`, so skills ask in plain text, and
    Cursor-only features are skipped with a one-line note.
  - Usage starts with `/poteto-mode`, which picks one of 22 playbooks.
- Evidence: repo docs.
- Relevance: headless-capable after writing the rules file ahead of time, but it changes the model
  mix and reasoning effort, so cost and model must be recorded per arm.

### 36. BMad Method (README, install guide, headless reference, build-auto skill)
- https://github.com/bmad-code-org/BMAD-METHOD (README, `docs/start/install-bmad.md`, `skills/method/bmad-architecture/references/headless.md`) · BMad Code · license NOASSERTION in GitHub metadata, pushed 2026-11-27 · repo
- Key points:
  - Two lines: stable v6.12 via `npx bmad-method install` (frozen except bug fixes), and v7 preview
    alpha via `npx skills add .../skills/core-tools` and `.../skills/method`. The Skills CLI asks
    which coding tools to install to.
  - Project setup is done by asking the `bmad` skill to run `bmad setup` inside the coding tool,
    which installs a runtime and scripts under `_bmad/`; outputs go to `_bmad-output`.
  - Skills run Python scripts with `uv run`, so the container needs uv and Python.
  - Several skills have a documented headless mode: detect no TTY, ask nothing, record
    assumptions and open questions, and halt as blocked if intent stays ambiguous.
  - The v7 page warns that skills, install path and docs change often.
  - A `bmad-build-auto` skill (`skills/method/bmad-build-auto/SKILL.md`) implements one story or
    bug fix end to end without human interaction, with `oneshot` or `full` routes and a review
    level. It runs `uv run` on a script under `_bmad/scripts/` and stops if `_bmad/` is not set up.
- Evidence: repo docs.
- Relevance: installable headless, but setup should be done once at image build time, and the
  version must be pinned (v6.12 or a v7 commit) because v7 is alpha.

### 37. GitHub Spec Kit (README, installation, Claude integration)
- https://github.com/github/spec-kit (README, `docs/installation.md`, `docs/integrations/claude.md`) · GitHub · MIT, about 152k stars, pushed 2026-11-26 · repo
- Key points:
  - `specify init --here --force --non-interactive --integration claude` initializes an existing
    repo with no prompts; without `--integration` non-interactive runs default to Copilot.
  - Installs skills as `.claude/skills/speckit-<command>/SKILL.md` and registers event handlers in
    `.claude/settings.json` (can be turned off with `--events false`).
  - Workflow steps invoke `claude -p`; the adapter adds no permission-bypass flag itself.
  - The README's minimal flow is a chain of skills run one at a time with a review of each result:
    `/speckit-constitution`, `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`,
    `/speckit-implement`, then `/speckit-converge` repeated until it reports converged. A separate
    bug-fixing extension skips the feature workflow.
  - Needs Python 3.11+ and uv.
- Evidence: repo docs.
- Relevance: the most clearly headless-ready install. But a single-shot run that invokes only
  `/speckit-specify` yields a spec and no code; a fair arm must run the whole chain (or the bug-fix
  extension) in one session. Its spec files would enter the Pro V2 patch.

### 38. SuperClaude Framework
- https://github.com/SuperClaude-Org/SuperClaude_Framework · SuperClaude Org · MIT, about 24k stars · repo
- Key points:
  - Install with `pipx install superclaude` then `superclaude install` (30 slash commands). MCP
    setup is interactive by default but accepts `--servers` flags.
  - The plugin route is planned for v5 and not yet available.
  - Claims 2-3x speed and 30-50% fewer tokens with optional MCP servers (vendor claim, untested).
- Evidence: repo docs.
- Relevance: installable headless; its MCP servers need network and keys, which conflicts with an
  offline agent phase.

### 39. Ruflo (formerly claude-flow)
- https://github.com/ruvnet/claude-flow (redirects to ruvnet/ruflo) · ruvnet · MIT, about 83k stars · repo
- Key points:
  - `npx ruflo@latest init` is described as a quick non-interactive init that adds agents, hooks,
    memory and an MCP server; a wizard mode is interactive. A plugin route (Claude Code 2.1.287+)
    installs fewer parts and no hooks.
  - Its benchmark link compares it with agent frameworks (LangGraph, AutoGen, CrewAI) on runtime
    metrics, not on coding outcomes.
- Evidence: repo docs.
- Relevance: very large surface (swarms, vector memory, federation); hard to run offline and to
  hold cost equal. A lower-priority arm.

### 40. wshobson/agents
- https://github.com/wshobson/agents · Seth Hobson · MIT, about 43k stars · repo
- Key points:
  - A marketplace of 93 plugins of agents, skills and commands; install one with
    `/plugin install python-development@claude-code-workflows`.
  - Has a `plugin-eval` tool with static checks; its LLM-judge layers are stated to be
    unvalidated against human labels.
- Evidence: repo docs.
- Relevance: a component library, not a workflow; a fair arm needs one fixed plugin set.

### 41. Skills CLI (vercel-labs/skills)
- https://github.com/vercel-labs/skills · Vercel Labs · repo
- Key points:
  - The README shows `-a claude-code` selecting the target agent on `npx skills add`. Whether this
    removes every prompt (BMad's guide mentions a risk-assessment table during install) was not
    verified.
- Evidence: repo docs.
- Relevance: makes the BMad v7 install scriptable at image build time.

### 42. Spec-Driven Development Benchmark 2026 (Uvik)
- https://uvik.net/blog/spec-driven-development-benchmark/ · Paul Francis, Uvik Software · updated 2026-11-02 · vendor study
- Key points:
  - Head-to-head of Spec Kit 1.0, Kiro, BMAD 6.x, OpenSpec and a no-spec Claude Code control on 50
    private Python tickets from five client repos, using claude-sonnet-5 in every arm. Kiro ran in
    its own IDE; the others in Claude Code.
  - Merge rates: OpenSpec 84%, Kiro 82%, BMAD 82%, Spec Kit 80%, control 72%. Cost per merged
    ticket: Kiro $2.35, control $2.43, OpenSpec $2.71, Spec Kit $3.33, BMAD $4.23.
  - Defects per merged ticket were lower in all spec arms (0.39-0.57) than control (0.86). Median
    time: control 29 min, BMAD 55 min.
  - Spec work took 28% to 44% of tokens (BMAD highest).
  - One run per arm, interactive (engineers could correct agents), blind senior review. A rerun of
    10 tickets set a noise band of about ±10 points on merge rate, so the spec arms are not
    separable from each other and only marginally from control.
  - Uvik sells AI engineering services and is a Claude partner; tasks and code are private; results
    CSV is released under CC BY 4.0.
- Evidence: measured, single vendor study, human-graded.
- Relevance: the only published multi-stack head-to-head found. It suggests spec stacks cut defects
  more than they raise merge rate. Cost per merged ticket ranged from 3% below control (Kiro) to
  74% above (BMAD).

### 43. claude-tool-benchmark: superpowers profile
- https://claude-tool-benchmark.pages.dev/preview/tool-superpower · repo infina-pfa/claude-tool-benchmark, author not named · last correction 2026-05-18 · independent benchmark page
- Key points:
  - Compares 8 Claude Code setups (including `pure`, `ecc`, `claudekit`, `omc`, `superpower`) on
    three tasks (feature, bugfix, refactor), 5 trials each, judged scores out of 200, Opus 4.7.
  - Superpowers ranked 4 of 8 on each task; `pure` ranked first on refactor. The page does not
    define `pure`; reading it as plain Claude Code is my assumption.
  - No CIs; skill activation on bugfix was not controlled (a correction admits this); feature
    trials averaged about 230 minutes.
- Evidence: measured, small n, judge-scored.
- Relevance: shows that a stack can rank below other setups (possibly plain Claude Code) and that
  activation must be verified per trial.

## Could not fetch

- Terminal-Bench 2.0 leaderboard via WebFetch returned empty rows; the embedded JSON was parsed
  instead (entry 8), but the version mapping of that URL is unconfirmed.
- SWE-bench-Live leaderboard: "Error loading data" at read time.
- nebius/SWE-rebench GitHub repo: 404 through `gh api`.
- The full text of the arXiv papers marked abstract level.
- Not attempted, seen only in search snippets and not used for numbers: Terminal-Bench 4.0 task
  counts (66 or 74), Opus 5.5 TB 4.0 scores (66.4% or 59.6%), an Opus 4.7 82% claim, "same 66
  tasks" for TB 4.1, a Vals.ai Claude Code SWE-bench Verified row at 85.80%, a Towards AI post
  claiming Sonnet 4.6 with superpowers beat Opus 4.7 on 13 of 18 self-made tasks, small
  with/without superpowers experiments (6 sessions per arm), SWE-Compass, RealSWE, Dialogue
  SWE-Bench and Needle in the Repo.

## Stream synthesis

### Benchmark comparison

| Benchmark | Tasks | Measures | Claude Code runs | Infra | Rough cost per Claude Code task | Fit to factory thesis |
|---|---|---|---|---|---|---|
| SWE-bench Pro V2 (20, 7, 17) | 642 (+ HARD-51) | Multi-file fixes and features, statements traced to tests | Yes, locked subclass of Harbor's agent | Harbor; Modal documented; amd64 images | about $3.4 on SWE-rebench with Fable 5 (9); Pro V2 with Opus 5.5 unmeasured | Good on correctness and spec fidelity; single-shot |
| SWE-bench Verified (2, 18, 29) | 500 | Single-issue fixes | Yes | Docker | $0.55-0.75 (mini agent, 18); Claude Code not found | Poor: saturated, contaminated, flawed tests |
| SWE-rebench (9) | 111 per window | Fresh issues | Yes (leaderboard row) | Their infra | $3.39 | Good for contamination; harness not public as found |
| SWE-bench-Live (19) | monthly | Fresh issues, multi-language | Linux only | Docker | unknown | Good for contamination; leaderboard down |
| Terminal-Bench 4.x (8, 12, 31) | 89 in 2.0; 4.x count not fetched | Long terminal tasks | Yes, native | Harbor | about $14, 80 min | Weak: not about intent or code quality |
| SlopCodeBench (22) | 36 problems, 196 checkpoints | Quality over evolving specs | Yes | Docker, 10GB+ | not published as found | Strong for long-horizon quality |
| SWE-DIVE / SWE-INTERACT / Ambig-SWE (4, 5, 6) | Verified-derived | Intent elicitation with simulated users | Unverified | Harbor (SWE-DIVE) | unknown | Strongest on intent; least ready |
| SWE Atlas Refactoring/TW (24) | 70 / 90 | Rubric plus checks | Via Harbor | Harbor | unknown | Medium (quality tracks) |
| `claude plugin eval` (11) | your own | With versus without one plugin | Native | Local | your own | Manipulation check and behaviours, not public |

### Findings

1. SWE-bench Verified should not be used as the headline: it is saturated, contaminated and has
   flawed tests in most of its hard tail (2, 29).
2. SWE-bench Pro V2 under its locked protocol is the best primary benchmark: contamination-resistant
   repos, statements rewritten so every tested behaviour is in the text, offline agent phase,
   re-grading on a pristine image, Harbor-native, with a ready Claude Code subclass (17, 20).
3. Harbor is the practical harness for every arm. Skills inject natively; plugins need a small
   subclass adding `--plugin-dir`, which also works for the vanilla arm with no plugin (3, 10).
4. Noise is large. Pro at full size has CIs of about ±3.6 points (7); five trials on Terminal-Bench
   still leave ±2.6 (30); resources and time limits alone move scores by up to 6 points (1, 14).
5. Claude Code in a single-shot run can stop to ask questions and produce no patch (9). Stacks
   built around brainstorming or spec interviews (33, 36) are hit hardest. This is a fairness
   problem, not a capability signal.
6. The factory's claimed edge (intent alignment over long work, quality) is not what SWE-bench-style
   tasks measure. SlopCodeBench (22) measures erosion over evolving specs, and interactive
   benchmarks (4, 5, 6) measure intent elicitation, but the latter are not ready for Claude Code.
7. No published head-to-head of Claude Code stacks on a public benchmark was found. The two
   comparisons found used private or tiny task sets: one vendor study with human-graded merge rates
   (42) and one 3-task judged benchmark (43).

### Stack comparison

#### Can each stack be installed headless into a benchmark container?

| Stack | Install path | Headless install | Interactive steps that break a headless run | Writes into the repo | Notes for fairness |
|---|---|---|---|---|---|
| Vanilla Claude Code | none | yes | may ask questions and stop (9) | no | must run without `--bare` like every arm (32) |
| Factory | plugin | yes, `--plugin-dir` (10) | depends on its own intake step | depends | same subclass and prompt as others |
| Superpowers (33) | plugin plus SessionStart hook | yes, `--plugin-dir` on a pinned checkout | brainstorming asks questions; finish step offers merge/PR/keep/discard | git worktrees on a new branch; plans and design docs | worktrees can leave the captured diff empty; hooks need non-bare mode |
| pstack (35) | plugin (`cursor/plugins` marketplace) | yes via `--plugin-dir`, with the models rules file copied into the trial config dir | setup picks models; asks in plain text under `-p` | depends on playbook | raises reasoning effort and model mix; record cost per model |
| BMad Method (36, 41) | v6.12 npm installer or v7 skills via Skills CLI | v7 probably, with `-a claude-code` (remaining prompts unverified); v6.12 installer interactivity unverified | `bmad setup` runs inside the agent; may halt as blocked when intent is unclear | `_bmad/`, `_bmad-output/` | install skills at project scope and pre-run setup into the repo image; `bmad-build-auto` is the natural entry; pin version (v7 is alpha) |
| Spec Kit (37) | `specify` CLI (uv) | yes, `--non-interactive --integration claude` | none at install; the feature workflow is a six-skill chain with a review after each step | `.claude/`, spec files | spec files enter the patch |
| SuperClaude (38) | pipx CLI | yes with explicit flags | MCP picker unless `--servers` given | commands (install scope not checked) | user-scope commands would need copying into the trial config dir; MCP servers need network and keys |
| Ruflo / claude-flow (39) | `npx ruflo init` or plugins | yes (non-interactive init documented) | wizard mode only | hooks, memory, MCP config | runtime npx and MCP need network; very large surface |
| wshobson/agents (40) | plugin marketplace | yes, one plugin via `--plugin-dir` | none found | no | a component library; pick one fixed plugin set |

Status of each cell: install commands and flags come from the fetched docs; "yes via
`--plugin-dir`" for plugins is my inference from the CLI reference (10) and has not been tested.
Because Harbor gives each trial its own `CLAUDE_CONFIG_DIR` (3), only project-scope files in the
repo image, `--plugin-dir` payloads and files the subclass copies into the trial config dir can be
relied on to load (own reading, untested).

#### Published head-to-heads

- Uvik (42): spec stacks 80-84% merge versus 72% control, inside or at the edge of a ±10-point
  noise band, at higher cost per merged ticket for Spec Kit and BMAD; clearer gains in review
  defects. Private tasks, single vendor, interactive, one model.
- claude-tool-benchmark (43): superpowers 4th of 8 on all three tasks; `pure` (probably plain
  Claude Code, undefined on the page) first on refactor. Three tasks, no CIs, activation not controlled.
- superpowers-evals (34) and BMad's own evals measure process compliance, not outcomes.
- Nothing comparable on SWE-bench Pro, Terminal-Bench, SWE-rebench or SlopCodeBench was found.

#### Which benchmark shows "ships reliably" fairly across stacks

- Primary: SWE-bench Pro V2 (locked protocol), reporting pass@1, pass^k over k trials, cost and
  tokens. Every stack is scored by the same hidden tests on a pristine image, the statements carry
  the full intent, and the offline agent phase stops stacks from fetching help that others lack.
- Secondary, for the thesis: SlopCodeBench (22) for correctness plus erosion and verbosity over
  evolving specs. Its multi-checkpoint format is where planning and spec stacks should help if they
  help anywhere.
- Intent fidelity: no ready public benchmark runs Claude Code with a simulated user. A small custom
  suite is needed (see below).

#### Fairness rules for a stack comparison

1. One harness subclass for all arms. The only per-arm difference is the stack payload: project
   files baked into the repo image at build time (with network), a plugin dir passed with
   `--plugin-dir`, and any user-scope files the subclass copies into the trial's config dir. Then
   the agent phase runs offline except the model API. User-scope installs in the image will not
   load by themselves (3; own reading, untested).
2. Same pinned Claude Code version, model, effort, `--max-budget-usd`, timeout, CPU and RAM, and
   the same appended system prompt for every arm: do not ask questions, do not create worktrees or
   branches, do not commit, leave all changes in the working tree. Report this adaptation as part
   of the protocol.
3. Each stack gets its documented entry point, run to completion in one session: Spec Kit the
   full chain from `/speckit-specify` to `/speckit-implement` and `/speckit-converge` (or its
   bug-fix extension), pstack `/pstack:poteto-mode`, BMad `bmad-build-auto`, superpowers its
   SessionStart activation. All entry points are untested in a headless run. Record the exact
   prompt per arm.
4. Manipulation check on every trial: parse `system/init` and the transcript to confirm the stack's
   plugin, skills and hooks loaded and its entry skill fired. Report activation rate per arm;
   exclude nothing silently.
5. Patch hygiene: record the task's base commit before the agent starts and diff the working tree
   against it, so commits made by a stack (superpowers' TDD step commits) are kept. Exclude stack
   artifact paths (`specs/`, `_bmad*`, `.claude/`, `docs/plans`, worktree dirs).
   Also run the as-is capture once to measure how often stacks would break their own patch.
6. Model routing: pstack and Ruflo may route subagents to other models or effort levels. Either pin
   one model for all arms or allow routing and report cost and tokens per model. Do not hide it.
7. Multiple comparisons: with five or more arms, compare each stack to the factory and to vanilla
   with a Holm correction, and pre-register the primary comparison (factory versus vanilla).

### Power (own calculation, not a source)

- Method: paired binary outcomes per task-trial, McNemar-style normal approximation, 80% power.
- Pairs needed for a two-sided test at alpha .05:

  | Discordant share | Delta 5 pts | Delta 10 pts | Delta 15 pts |
  |---|---|---|---|
  | 0.15 | 471 | 118 | 52 |
  | 0.25 | 785 | 196 | 87 |

- Non-inferiority, one-sided alpha .05: 371 pairs for a 5-point margin and 93 for 10 points at
  discordance 0.15; 618 and 155 at 0.25.
- Binomial 95% half-width at p=0.5: 13.9 points at n=50, 9.8 at n=100, 6.9 at n=200.
- These counts assume independent pairs. Trials of the same task are correlated, so with 2 trials
  per task the effective number of pairs is closer to the number of tasks than to tasks x trials
  (cluster by task, per entry 15). A 50-task pilot can only show large effects or rule out large
  harms.


### Recommended first experiment

- Step 0, manipulation check (about $20-50, own estimate): one Pro V2 task per arm, confirm from
  `system/init` and transcripts that each stack loaded and fired, and that the patch is captured.
- Step 1, factory versus vanilla pilot: 50 random Pro V2 tasks (seeded, stratified by repo) x 2
  trials x 2 arms = 200 runs. At about $3.4 per run (SWE-rebench with Fable 5, entry 9; the real
  Pro V2 cost with Opus 5.5 should be measured in Step 0) plus factory overhead of 30-50% (assumed
  from the spec share in 42), about $700-1,000 (own estimate). Treat it as a harm screen: with
  about 50 effective pairs it is underpowered for a 10-point non-inferiority margin (93-155
  independent pairs needed).
- Step 2, stack comparison: the same 50 tasks x 2 trials for superpowers, pstack, Spec Kit and BMad
  = 400 more runs, about $1.5-2.5k with stack overhead (own estimate). This can only detect
  differences of about 15 points (power section); treat it as screening.
- Step 3, confirmation: grow the factory-versus-vanilla comparison to 150-200 tasks x 3 trials.
  Since effective pairs track tasks more than trials, this is roughly what a 10-point effect or a
  10-point non-inferiority margin needs. About $3-6k (own estimate).
- Time: on Modal at concurrency 50, each step takes a few hours. Locally at concurrency 4 (house
  limit), 600 runs of 20-50 minutes is about 50-125 hours, and local amd64 runs of V2 are
  unverified.
- Report per arm: pass@1 with SE, pass^2, paired difference with CI, cost and tokens per task, cost
  per solved task, timeouts, budget-cap hits, empty patches, activation rate.

### Sketch: a small custom intent-fidelity suite

- 20-30 Harbor tasks built from real repos, each with a deliberately underspecified statement, a
  hidden full spec held by an LLM user simulator, and hidden tests that check the hidden
  requirements (pattern from 6 and 4).
- The harness runs `claude -p`, and when the agent ends with a question instead of a patch, the
  simulator answers and the harness resumes the session, up to N turns (design sketch, untested).
- Score: hidden-test pass rate, number of questions asked, requirements forgotten, and SlopCodeBench
  style erosion on multi-step variants.

### Pitfalls

1. Bare mode. Any harness or future default that uses `--bare` strips every stack silently (10,
   32). Without a manipulation check a zero delta means nothing.
2. Headless asking. Stacks that start with questions stop without a patch (9, 33, 36). Neutralize
   with one shared instruction for all arms and report empty-patch rates.
3. Patch capture. `git add -A` with `git diff --cached` against HEAD captures spec files and plans,
   drops any change the agent committed, and misses work done in a worktree (20, 33). Diff against
   the recorded base commit instead.
4. Infra and time limits change scores by several points (1, 14); heavy stacks hit timeouts more.
5. Underpowered claims: 50 tasks x 2 trials cannot resolve 5-point gaps (power section).
6. HARD-51 was chosen from tasks frontier models failed, including Opus 5, so its base rate is low
   and its CI wide (20).
7. Version drift: BMad v7 is alpha (36), Claude Code and stacks update often; pin commits and
   versions.
8. `claude plugin eval` must not be run inside this repo (house rule) and has no code graders (11).

### Conflicts

- Uvik (42) reports spec stacks ahead of control on merge rate; claude-tool-benchmark (43) reports
  `pure` (probably plain Claude Code) ahead of superpowers on one task. Both are small and differ in task type,
  grading and interactivity, so neither settles the question.
- SuperClaude claims faster and cheaper runs with MCP (38); Uvik measured higher cost per merged
  ticket for spec-heavy stacks (42). The SuperClaude claim is unmeasured here.

### Open questions

1. Can Claude Code be driven through SWE-DIVE's ACP adapter, or must a resume loop be written?
2. Does Pro V2 run locally on Apple silicon under emulation at acceptable speed, or is Modal
   required?
3. Which subagent model settings does Claude Code honour for stacks that route models, and can they
   be pinned per arm?
4. What is the actual per-task overhead of each stack on Pro V2? Uvik's 28-44% spec-token share is
   from a different task set.
5. Will `--bare` become the `-p` default, and when?

### Implications for the factory core

1. The factory must run headless without asking and without leaving artifacts in the repo, or
   offer a benchmark mode that does both, otherwise it cannot be compared fairly (9, 20).
2. The factory should expose a reliable activation signal (a skill or hook name visible in
   `system/init` and the transcript) so every trial can prove it was active (10).
3. Claim "no worse at bounded cost" first, on SWE-bench Pro V2, before claiming wins (power section).
4. The thesis claims (intent fidelity, quality over long work) need SlopCodeBench and a custom
   simulated-user suite; a SWE-bench-only win would not support them (6, 22).
5. Report cost per solved task alongside resolve rate for every arm, since stack overhead ranged
   from neutral to about 75% more per merged ticket in the only head-to-head found (42).
