# Stream 01 - Claude Code platform (RQ1)

- Stream: RQ1, what Claude Code provides out of the box and how it works.
- Research date: 2026-11-27.
- Sources fetched and read: 49 primary pages, all official Claude Code docs by Anthropic at
  `code.claude.com/docs/en/`, fetched as Markdown. The `llms.txt` index was used to find pages
  and is not counted.
- Currency: most pages show no publish date. The newest changelog entry is v2.1.332, dated
  2026-11-25, so the notes describe the product as of that release. Version-gated statements
  below cite the version the docs give.
- Method: large pages (hooks, monitoring, model config) were read by heading and the relevant
  sections, not end to end. Where a claim rests on one line, the entry says so.

## Sources

### 1. How Claude Code works
- https://code.claude.com/docs/en/how-claude-code-works · Anthropic · not shown · official docs
- Key points:
  - The loop has three phases (gather context, act, verify) and repeats until the task is done. The user can interrupt at any point.
  - The agentic harness is the layer around the model that supplies the tools, manages context and runs the loop.
  - Tool groups: file operations, search, execution, web, and code intelligence (code intelligence needs LSP plugins).
  - Sessions are stored as local JSONL transcripts and each one starts with a fresh context.
    - Resuming (`--continue`, `--resume`) keeps the session ID; forking or `/branch` creates a new one.
  - Auto-compaction summarizes older turns, so instructions given early in a conversation can be lost. The docs point to CLAUDE.md, or a "Compact Instructions" section in it, as the way to keep them.
  - Claude Code injects system reminders: CLAUDE.md contents, output style, file-change notices and git attribution.
- Evidence: vendor architecture description.
- Relevance: RQ1 baseline. The model loop, transcripts and compaction already exist, so the factory should not build its own. Anything that must outlive a session belongs in files, not in conversation state.

### 2. Extend Claude Code (features overview)
- https://code.claude.com/docs/en/features-overview · Anthropic · not shown · official docs
- Key points:
  - Lists the extension points: CLAUDE.md, output styles, skills, subagents, dynamic workflows, hooks (five handler types), MCP, plugins and marketplaces, code intelligence, cross-session messaging.
  - Suggests adding each one when a trigger appears:
    - a convention is missed twice: CLAUDE.md
    - a prompt or playbook keeps being retyped: skill
    - a noisy side task: subagent
    - something must happen every time: hook
    - a second repository needs the same setup: plugin
  - Context cost per feature:
    - CLAUDE.md is paid on every request.
    - Skill descriptions are paid on every request; the skill body only when invoked.
    - MCP tool names are listed; full schemas load on demand.
    - Subagents run in an isolated context.
    - A hook costs nothing unless it returns output.
  - A hook is deterministic, while a skill or CLAUDE.md instruction is interpreted by the model.
  - Advises keeping CLAUDE.md under about 200 lines.
- Evidence: vendor guidance (design intent, not measurement).
- Relevance: RQ1 and H1. This is the vendor's own map of when to use which extension point, and the factory core should follow it. Rules that must hold need hooks; skills and prose only advise.

### 3. Explore the context window
- https://code.claude.com/docs/en/context-window · Anthropic · not shown · official docs
- Key points:
  - The page walks through a simulated session and shows what loads at startup, what loads on demand, and what compaction keeps.
  - Kept or re-injected from disk after compaction:
    - the system prompt and output style
    - the root CLAUDE.md, unscoped rules and auto memory
    - the plan-mode plan
    - up to five recently edited files (large files return only as path references)
  - Bodies of invoked skills survive compaction under caps of about 5k tokens per skill and 25k in total, dropping the oldest first.
  - Path-scoped rules and nested CLAUDE.md files are summarized away and reload when a matching file is touched again.
  - SessionStart hooks with the `compact` matcher run again after compaction.
- Evidence: vendor mechanism description with a worked example.
- Relevance: RQ1 and RQ5. State the factory needs after compaction must sit in a re-injected channel: root CLAUDE.md, auto memory, the plan, or a `compact` SessionStart hook. Long skill bodies are trimmed after compaction.

### 4. Model configuration
- https://code.claude.com/docs/en/model-config · Anthropic · not shown · official docs
- Key points:
  - 1M-token context is the default on Fable models, Sonnet 5 and later, Haiku 5.5, and Opus 4.7 and later. Opus 4.6 and Sonnet 4.6 reach it only through a `[1m]` variant that depends on the plan.
  - On a 1M model, sessions auto-compact at about 967K tokens by default.
  - The auto-compact window can be set per model (`/autocompact`, saved in `modelSettings`) or for all models (`autoCompactWindow`). It is capped at the model's context window.
  - `CLAUDE_CODE_DISABLE_1M_CONTEXT` keeps sessions at 200K.
  - Also covers effort levels, `opusplan`, and model fallback; the fallback model needs a context window at least as large as the session's.
- Evidence: vendor configuration reference.
- Relevance: RQ1. Running out of context is now a weaker constraint than attention and cost. The factory can set the compaction point per role instead of building context packing.

### 5. Prompt caching
- https://code.claude.com/docs/en/prompt-caching · Anthropic · not shown · official docs
- Key points:
  - Caching is automatic. Changing the system prompt invalidates the whole cached prefix.
  - Switching models causes an uncached turn. Hidden switches include `opusplan`, automatic fallback, and a skill whose `model` differs from the session's model.
  - Advises keeping stable content early in the prompt and not editing instructions in the middle of a session.
- Evidence: vendor mechanism description.
- Relevance: RQ1 cost. Pinning a model per skill or role has a cache cost. Instruction files the factory generates should stay stable within a session.

### 6. Tools reference
- https://code.claude.com/docs/en/tools-reference · Anthropic · not shown · official docs
- Key points:
  - Lists about 50 built-in tools and whether each needs permission.
    - Code and shell: Read, Edit, Write, Bash, PowerShell, Monitor, LSP, REPL (Code Mode)
    - Planning and worktrees: EnterPlanMode, ExitPlanMode, EnterWorktree, ExitWorktree
    - Agents and messaging: Agent, SendMessage, ListAgents, SubagentHandback
    - Tasks: TaskCreate, TaskGet, TaskList, TaskUpdate, TaskStop
    - Scheduling: CronCreate, CronDelete, CronList, RemoteTrigger, ScheduleWakeup
    - Other: Skill, ToolSearch, AskUserQuestion, ReportFindings, Artifact
  - Glob and Grep are absent by default on macOS, Linux and WSL.
  - TodoWrite is disabled by default in favor of the Task tools. TaskOutput was removed in v2.1.277.
  - Each tool has its own behavior notes. Bash is the shell tool covered by the sandbox.
- Evidence: vendor reference table.
- Relevance: RQ1. Task tracking, scheduling, messaging and structured review output (ReportFindings) are built-in tools. The factory should drive them, not reimplement them.

### 7. Memory (CLAUDE.md and auto memory)
- https://code.claude.com/docs/en/memory · Anthropic · not shown · official docs
- Key points:
  - CLAUDE.md files exist at four scopes: managed, user, project and local.
    - `@path` imports nest up to four hops; imports from outside the project need approval.
    - `.claude/rules/*.md` files can be scoped to paths with `paths:` frontmatter.
    - `claudeMdExcludes` skips unwanted files.
  - AGENTS.md is read only when no CLAUDE.md or CLAUDE.local.md exists (v2.1.277+). A setting can load both, or only one of them.
  - Auto memory is on by default and stored per project on the local machine, shared across that project's worktrees.
    - `MEMORY.md` is an index; its first 200 lines (or 25KB) load at session start, and topic files load on demand.
    - Memory types: user, feedback, project, reference. It skips facts derivable from the code.
  - Auto memory is not loaded into subagents (forks excepted).
  - `/doctor prompt-audit` audits instruction files.
- Evidence: vendor mechanism description.
- Relevance: RQ1, RQ6 and H1. Claude Code already has a learning memory, but it is per machine, not shared, and invisible to subagents. A factory that learns across a team must put lessons into versioned repository files.

### 8. Settings
- https://code.claude.com/docs/en/settings · Anthropic · not shown · official docs
- Key points:
  - Precedence from highest: managed, then command-line `--settings`, then local project, then shared project, then user.
  - List-valued settings (such as permission rules) merge across files rather than replace.
  - Some security keys take the stricter value. Environment variables are not a precedence layer.
  - Settings carry permissions, hooks, env, model, sandbox, worktree and plugin enablement.
- Evidence: vendor configuration reference.
- Relevance: RQ1. The factory can ship project settings and rely on the merge rules. Organization guarantees need managed settings, which a project cannot override.

### 9. Permissions
- https://code.claude.com/docs/en/permissions · Anthropic · not shown · official docs
- Key points:
  - Rules are checked in a fixed order: deny, then ask, then allow. A more specific rule does not change that order.
  - Denying a tool by bare name removes it from the model's context entirely.
  - The harness enforces rules, not the model. PreToolUse hooks can add custom checks.
  - Rules can name a tool and a pattern (Bash commands, file paths, MCP tools, the Agent tool).
- Evidence: vendor mechanism description.
- Relevance: RQ1 and RQ5. Hard boundaries ("never push main", "never touch generated code") should be deny rules or hooks, not prose.

### 10. Permission modes
- https://code.claude.com/docs/en/permission-modes · Anthropic · not shown · official docs
- Key points:
  - Six modes:
    - default (manual)
    - acceptEdits
    - plan
    - auto (a classifier reviews actions)
    - dontAsk (denies anything that would prompt; meant for CI)
    - bypassPermissions (only for isolated containers)
  - Auto is the interactive default in the terminal and VS Code since v2.1.283. `-p` and the SDK start in default mode.
  - The auto-mode classifier blocks risky actions by default: piping curl to a shell, exfiltration, production deploys, force push, `git reset --hard`, mass deletes. It trusts the working directory and the remotes present at session start.
  - After 3 consecutive blocks, or 20 in total, auto mode falls back to prompting. Headless runs skip the blocked action instead.
  - Auto and bypass cannot be set from project settings files.
  - Plan mode is entered with Shift+Tab or `/plan`. On approval the user chooses auto or manual edits for the work that follows.
- Evidence: vendor mechanism description.
- Relevance: RQ1 and RQ5. Auto mode already decides the routine "is this action safe" question. The factory's human checkpoints should be about intent and design, not individual tool calls.

### 11. Sandboxing
- https://code.claude.com/docs/en/sandboxing · Anthropic · not shown · official docs
- Key points:
  - The sandbox covers shell commands (Bash, PowerShell, Monitor) and the processes they start. File tools, MCP servers and hooks run outside it.
  - It is off by default and is turned on with `/sandbox` or `sandbox.enabled`.
  - Default policy:
    - writes allowed in the working directory and temp
    - reads allowed broadly
    - network through a proxy with an empty allowlist
  - Implemented with Seatbelt on macOS and bubblewrap on Linux and WSL2; there is no sandbox on native Windows. Built on the open-source sandbox-runtime package.
  - An escape hatch retries a command outside the sandbox; strict mode removes it. Credentials can be masked.
- Evidence: vendor mechanism description.
- Relevance: RQ1. The factory should turn on and configure the built-in sandbox for autonomous runs rather than build one. It must still remember that file tools and hooks run outside it.

### 12. Subagents
- https://code.claude.com/docs/en/sub-agents · Anthropic · not shown · official docs
- Key points:
  - A subagent is a Markdown file with frontmatter.
    - Common fields: tools, disallowedTools, model, permissionMode, maxTurns, skills (preloaded in full), mcpServers, hooks, memory, background, isolation, effort, initialPrompt.
    - `isolation: worktree` gives the subagent its own git worktree.
    - Unknown fields are ignored silently.
  - The built-in Explore and Plan agents are read-only and start without CLAUDE.md or git status.
  - Custom subagents get CLAUDE.md and git status, but no output style and no auto memory.
  - Limits:
    - nesting depth 3 (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`)
    - 20 running at once by default (`Concurrent subagent limit reached`)
    - no limit on the total per session
  - Plugin subagents ignore the `hooks`, `mcpServers` and `permissionMode` fields for security. The docs say to copy the agent into `.claude/agents/` to use them.
  - Forks (`/subtask`) inherit the full conversation.
- Evidence: vendor reference.
- Relevance: RQ1 and H1. Factory roles map directly to subagent files. A role that needs hooks or a fixed permission mode cannot ship as a plain plugin subagent; this is a packaging constraint for the core.

### 13. Run agents in parallel
- https://code.claude.com/docs/en/agents · Anthropic · not shown · official docs
- Key points:
  - Compares five ways to run agents in parallel:
    - subagents
    - agent view (research preview)
    - agent teams (experimental, off by default)
    - Projects (cloud or desktop threads)
    - dynamic workflows
  - Gives a choice guide by need: a side task, monitoring many sessions, coordinated peers, or scripted fan-out with cross-checks.
  - Covers how to check on running work from each surface.
- Evidence: vendor decision guide.
- Relevance: RQ1. The orchestration primitives are crowded and still changing. The factory should depend on the stable ones (subagents, worktrees, headless) and keep experimental ones behind adapters.

### 14. Agent teams
- https://code.claude.com/docs/en/agent-teams · Anthropic · not shown · official docs
- Key points:
  - Experimental; turned on with an environment flag.
  - A lead session coordinates teammates, which are separate Claude Code instances.
  - Teammates share a task list and JSON mailboxes, both stored in the local user config.
  - The TeammateIdle, TaskCreated and TaskCompleted hooks can block with exit code 2. This works as a quality gate, for example sending feedback and keeping a teammate working.
  - The docs suggest 3-5 teammates. Teams use far more tokens; the costs page gives about 7x in plan mode.
  - Limitations:
    - no resume of in-process teammates
    - task status can lag
    - one team per session
    - no nested teams
    - a fixed lead
- Evidence: vendor description of an experimental feature.
- Relevance: RQ1 and RQ5. The task-completion hooks are a ready mechanism for "done means verified". Teams are too experimental and too costly to be the factory's backbone.

### 15. Dynamic workflows
- https://code.claude.com/docs/en/workflows · Anthropic · not shown · official docs
- Key points:
  - Claude writes a JavaScript script. The runtime runs subagents from it in the background and returns one result.
  - Scripts are saved in `.claude/workflows/` and can ship in plugins. A bundled `/deep-research` workflow exists.
  - Limits:
    - no user input in the middle of a run
    - no filesystem access or dynamic `import()` from the script itself
    - 16 concurrent agents by default (`CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`, 1 to 256)
    - 1,000 agents per run
  - Warns when a workflow exceeds 25 agents or 1.5M projected tokens. Runs can resume within the same session. Agents share the prompt-cache prefix.
- Evidence: vendor reference.
  - The page carries no experimental or research-preview label, unlike agent teams and agent view.
- Relevance: RQ1, RQ4 and RQ6. Scripted fan-out with cross-checking (several reviewers, then a verifier) is native, and the factory's multi-reviewer gates could be workflows. They cannot pause for a human, so human gates sit between workflows.

### 16. Skills
- https://code.claude.com/docs/en/skills · Anthropic · not shown · official docs
- Key points:
  - Skills follow the Agent Skills open standard; custom commands are now skills.
  - Bundled skills include `/code-review`, `/verify`, `/simplify`, `/batch`, `/debug`, `/loop` and `/run`.
  - When a skill named `verify` or `simplify` exists, Claude is told to run it before each commit, except for docs-only or test-only changes (v2.1.286+).
  - Frontmatter:
    - description and when_to_use, capped together at 1,536 characters
    - allowed-tools and disallowed-tools
    - model and effort
    - `context: fork`, agent, background
    - hooks and paths
  - Other mechanisms:
    - Inline shell injection is written `` !`cmd` ``.
    - A listing budget drops skill descriptions when there are too many.
    - `skillOverrides` and `disable-model-invocation` control who can invoke a skill.
  - Evaluating skills: the skill-creator tooling runs evals, blind A/B comparisons and description tuning. `/skill-doctor` reports usage and cost.
- Evidence: vendor reference.
- Relevance: RQ1, RQ6 and H2. A project `verify` skill is a built-in place to put intent checks before each commit. It is advisory, though: Claude is instructed to run it, nothing enforces it, and docs and test changes skip it. Skill evals and blind A/B give the factory a ready way to improve itself.

### 17. Commands
- https://code.claude.com/docs/en/commands · Anthropic · not shown · official docs
- Key points:
  - Planning and autonomy: `/plan`, `/goal`, `/loop`, `/schedule`.
  - Context control: `/autocompact`, `/compact`, `/rewind`, `/branch`, `/fork`, `/subtask`, `/btw`.
  - Review and shipping: `/code-review`, `/security-review`, `/ultrareview`, `/ship`, `/steward`, `/autofix-pr`.
  - Cloud, insight and team: `/teleport`, `/insights`, `/recap`, `/usage`, `/team-onboarding`.
  - `/ultraplan` has been removed.
- Evidence: vendor reference.
- Relevance: RQ1. Many factory-style flows (ship, steward, review, goal) now ship as built-in commands. The factory should compose them, not duplicate them.

### 18. Hooks reference
- https://code.claude.com/docs/en/hooks · Anthropic · not shown · official docs
- Key points:
  - 34 hook events:
    - Session and setup: SessionStart, Setup, InstructionsLoaded, SessionEnd
    - Prompts and display: UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand (new in v2.1.332), MessageDisplay, Notification
    - Tool calls and permissions: PreToolUse, PermissionRequest, PostToolUse, PostToolUseFailure, PostToolBatch, PermissionDenied
    - Subagents, tasks and teams: SubagentStart, SubagentStop, TaskCreated, TaskCompleted, TeammateIdle
    - Stopping: Stop, StopFailure
    - Environment changes: ConfigChange, CwdChanged, DirectoryAdded, FileChanged
    - Worktrees: WorktreeCreate, WorktreeRemove
    - Compaction and model switches: PreCompact, PostCompact, PreModelSwitch, PostModelSwitch
    - MCP elicitation: Elicitation, ElicitationResult
  - Five handler types: command, http, mcp_tool, prompt, and agent. Agent handlers are experimental.
  - Matching hooks run in parallel. Exit code 2 blocks where the event supports it; other non-zero codes do not block.
  - Stop hooks can continue the turn, but only 8 times in a row; the count resets whenever Claude calls a tool.
  - Stop hook input includes the last assistant message and any background tasks. Agent hooks are marked experimental; the docs prefer command hooks for production.
- Evidence: vendor reference.
- Relevance: RQ1, H1 and H2. Hooks are the factory's only deterministic enforcement point inside a session.
  - Uses: Stop and TaskCompleted gates; PreToolUse pattern guards; PostToolUse checks after edits; SessionStart re-injection after compaction.
  - The 8-continuation cap limits loops that try to force a fix inside the session.

### 19. Goal
- https://code.claude.com/docs/en/goal · Anthropic · not shown · official docs
- Key points:
  - `/goal` sets a completion condition. A separate evaluator model checks it after every turn and continues the session until the condition holds.
  - The evaluator "doesn't run commands or read files independently". It judges only what appears in the conversation.
  - One goal per session. Bounds such as a maximum number of turns go inside the condition itself.
  - The page compares `/goal`, `/loop` and Stop hooks.
- Evidence: vendor mechanism description.
- Relevance: H2 and RQ4. `/goal` judges what Claude claims, not what the system does. Checking intent against behavior needs a check that runs real code (a Stop hook or a verify skill).

### 20. Output styles
- https://code.claude.com/docs/en/output-styles · Anthropic · not shown · official docs
- Key points:
  - Built-in styles: Default, Proactive, Concise, Explanatory, Learning. Custom styles are Markdown files.
  - An output style changes the system prompt. It is advice to the model, not enforced.
  - Subagents do not get output styles (forks excepted).
- Evidence: vendor reference.
- Relevance: RQ5. The Explanatory and Learning styles are a cheap way to help a human keep up with what an agent built. They do not reach worker subagents.

### 21. Plugins overview
- https://code.claude.com/docs/en/plugins/overview · Anthropic · not shown · official docs
- Key points:
  - A plugin is a `.claude-plugin/plugin.json` manifest plus skills, agents, hooks, MCP servers, workflows and an optional hooks module.
  - Plugin components are namespaced by plugin name.
  - An enabled plugin is present in every session and costs context.
  - `--plugin-dir` loads a plugin in development without installing it.
- Evidence: vendor reference.
- Relevance: RQ1. The plugin is the native way to distribute the factory, so the core should be a plugin (or a small set of plugins). Its always-on context cost has to be budgeted.

### 22. Create and distribute a plugin marketplace
- https://code.claude.com/docs/en/plugins/create-marketplace · Anthropic · not shown · official docs
- Key points:
  - A marketplace is a git repository with `.claude-plugin/marketplace.json` listing plugins and their sources.
  - The official marketplace is added automatically. Private and organization marketplaces are supported, and admins can require one.
  - Plugin versions and update flow come from the marketplace entries.
- Evidence: vendor reference.
- Relevance: RQ1 and RQ6. A marketplace gives the factory versioned distribution and an update path, which makes future change cheap without a custom installer.

### 23. Plugin manifest reference
- https://code.claude.com/docs/en/plugins-reference · Anthropic · not shown · official docs
- Key points:
  - Documents the manifest fields: name, version, metadata, defaultEnabled, dependencies, and component paths (commands, hooks, mcpServers, lspServers, monitors).
  - Covers how unrecognized fields are handled and how to validate a manifest.
  - An unrecognized top-level manifest key is stripped with a warning from `claude plugin validate`. Unknown keys inside some nested entries are rejected.
  - `dependencies` lists other plugins that must be enabled, optionally pinned by marketplace and version.
  - `userConfig` declares values the user is prompted for when enabling the plugin. Shell-form hook and monitor commands reject these values directly.
  - Also covers channels, environment variables, the standard directory layout, and how marketplace entries combine with `plugin.json`.
- Evidence: vendor reference (read by section headings and selected sections).
- Relevance: RQ1. Plugin dependencies and user configuration let a small core plugin pull in optional modules with per-project settings, which supports a modular core.

### 24. Plugin evals
- https://code.claude.com/docs/en/plugin-evals · Anthropic · not shown · official docs
- Key points:
  - `claude plugin eval` runs test cases in isolated headless sessions and scores them with graders.
  - Results are compared against a baseline run without the plugin, so the plugin's own contribution is measured.
  - `claude plugin eval init` writes a starter suite. The result can gate CI. Requires v2.1.269+.
- Evidence: vendor reference.
- Relevance: RQ6. This is a built-in harness for measuring whether a factory change helps or hurts. Self-improvement claims should be gated on it rather than on a custom eval runner.

### 25. MCP
- https://code.claude.com/docs/en/mcp · Anthropic · not shown · official docs
- Key points:
  - Server scopes: local, project (`.mcp.json`) and user. Transports: HTTP, SSE, stdio, WebSocket.
  - Tool search is on by default and defers tool schemas until needed. If a server fails to connect, Claude is told which one and why.
  - Output limits:
    - a warning at 10k tokens
    - a default maximum of 25k (`MAX_MCP_OUTPUT_TOKENS`)
    - oversized results spill to a file
  - `claude mcp serve` exposes Claude Code itself as an MCP server. MCP servers can supply skills (beta) and request user input (elicitation).
- Evidence: vendor reference.
- Relevance: RQ1. Connecting external systems is solved. Factory-specific tools (story state, spec lookup) could be an MCP server, but CLI scripts called from skills cost less context.

### 26. Checkpointing
- https://code.claude.com/docs/en/checkpointing · Anthropic · not shown · official docs
- Key points:
  - One checkpoint per prompt; `/rewind` restores code, the conversation, or both.
  - Snapshots are kept for the last 100 checkpoints and deleted after about 30 days.
  - Not tracked:
    - files changed only by Bash
    - most subagent edits
    - external changes
  - The docs say checkpoints do not replace git.
- Evidence: vendor mechanism description.
- Relevance: RQ1. Checkpoints are not reliable rollback for autonomous multi-agent work; git branches and worktrees are.

### 27. Worktrees
- https://code.claude.com/docs/en/worktrees · Anthropic · not shown · official docs
- Key points:
  - `--worktree <name>` creates an isolated checkout under `.claude/worktrees/`. Subagents can use `isolation: worktree`.
  - New worktrees branch from the remote default branch unless `worktree.baseRef` is set to `head`.
  - Isolation checks block edits and git commands aimed at the main checkout, but not shell copies or redirects.
  - Related settings:
    - `.worktreeinclude` copies gitignored files into the worktree.
    - Sparse paths are supported.
    - A WorktreeCreate hook supports VCS other than git.
  - Non-interactive `-p` runs do not clean up their worktrees.
- Evidence: vendor mechanism description.
- Relevance: RQ1. Parallel isolation is native, so the factory should not build its own. Headless runners must clean up their worktrees and should choose the base branch on purpose (an integration branch, not the default).

### 28. Run Claude Code programmatically (headless)
- https://code.claude.com/docs/en/headless · Anthropic · not shown · official docs
- Key points:
  - `-p` with text, JSON or stream-JSON output.
    - `--json-schema` returns validated `structured_output`; the field is absent on failure.
    - JSON output includes `total_cost_usd`.
    - Budget and tool flags: `--max-budget-usd`, `--max-turns`, `--allowedTools`, `--permission-prompt-tool`.
  - `--bare` skips hooks, skills, plugins, MCP, CLAUDE.md and auto memory. It needs an API key and is the recommended mode for scripts.
  - Without `--bare`, `-p` runs a project's hooks and `.mcp.json` servers even in a never-trusted folder, with no trust dialog.
  - In manual mode, an action that would need approval is denied unless a PermissionRequest hook or prompt tool allows it.
- Evidence: vendor reference.
- Relevance: RQ1 and RQ4. Headless runs with a schema are the factory's building block for verifiers and scripted checks. There is a trade-off:
  - bare mode is safe and reproducible but drops the factory's own hooks and skills
  - non-bare runs load them but trust the repository's config
  - the factory must choose per call

### 29. Agent SDK overview
- https://code.claude.com/docs/en/agent-sdk/overview · Anthropic · not shown · official docs
- Key points:
  - Python and TypeScript libraries that run the Claude Code agent loop and tools in your own process.
  - Compares the SDK with the CLI, the plain Client SDK, and Managed Agents.
  - Third-party products may not offer claude.ai login; they need API keys or a supported cloud provider.
- Evidence: vendor reference.
- Relevance: RQ1. If the factory ever needs its own orchestrator process, the SDK gives it the same loop and tools without rebuilding them.

### 30. Agent SDK - how the agent loop works
- https://code.claude.com/docs/en/agent-sdk/agent-loop · Anthropic · not shown · official docs
- Key points:
  - Message types: a system init message and a compact-boundary message, then a result message.
  - The result's subtype distinguishes success, hitting max turns, and hitting the budget cap.
  - Read-only tools run in parallel; state-changing tools run one at a time.
  - Compaction can be steered by CLAUDE.md summary instructions, a PreCompact hook, or a `/compact` prompt.
- Evidence: vendor mechanism description.
- Relevance: RQ1. Budget and turn limits are native stop conditions that a runner can read reliably.

### 31. Agent SDK hooks
- https://code.claude.com/docs/en/agent-sdk/hooks · Anthropic · not shown · official docs
- Key points:
  - In the SDK, hooks are in-process callbacks.
  - A table shows which events each SDK supports. TypeScript supports every event in the table; Python supports about ten (tool use, Stop, subagent start and stop, PreCompact, PermissionRequest, Notification, UserPromptSubmit).
  - Python lacks SessionStart and SessionEnd callbacks, along with task, teammate, worktree and config events. SessionStart and SessionEnd can only be shell command hooks there.
- Evidence: vendor reference.
- Relevance: RQ1. A factory runner built on the SDK should prefer TypeScript, or keep its hooks as shell commands so they behave the same everywhere.

### 32. Agent SDK - use Claude Code features
- https://code.claude.com/docs/en/agent-sdk/claude-code-features · Anthropic · not shown · official docs
- Key points:
  - By default (no `settingSources`), the SDK reads the same filesystem settings as the CLI: user, project and local settings, CLAUDE.md, and `.claude/` skills, agents and commands.
  - `settingSources: []` isolates a run from them; listing specific sources loads only those.
  - A few inputs are read regardless, such as sandbox credential deny and mask entries.
- Evidence: vendor reference.
- Relevance: RQ1. An SDK runner can load exactly the factory's project-level configuration and nothing personal, which helps reproducibility.

### 33. GitHub Actions
- https://code.claude.com/docs/en/github-actions · Anthropic · not shown · official docs
- Key points:
  - The Claude Code GitHub Action is built on the SDK and set up with `/install-github-app`.
  - It runs in interactive mode (an @claude mention) or automation mode (a `prompt` input), on any GitHub event or on a schedule.
  - Triggering requires write access; bots are allowed only when listed.
  - It can run a project skill or a plugin skill installed from a listed marketplace.
  - Cost is Actions minutes plus tokens.
- Evidence: vendor reference.
- Relevance: RQ1 and RQ4. CI can run the same skills as the developer, so factory gates written as skills can run locally and in CI without a second implementation.

### 34. Code Review (managed)
- https://code.claude.com/docs/en/code-review · Anthropic · not shown · official docs
- Key points:
  - A managed service for Team and Enterprise on GitHub.
  - Four stages: parallel agents search for problems, a verification step drops false positives, findings are deduplicated and ranked by severity, and results are posted.
  - Focuses on correctness and is tuned with REVIEW.md and CLAUDE.md.
  - It posts inline comments and a check run; "The check run doesn't conclude as a failure." It never approves on its own.
  - There is no model choice; the review level (Quick, Standard, Deep) sets thoroughness and cost. The companion cost page (skimmed) estimates spend as the average cost per review times the number of PRs.
  - Has read-only access to the repository. Not available with ZDR or HIPAA.
- Evidence: vendor description.
- Relevance: RQ1 and RQ5. A strong review layer exists already, but it does not block merges. A blocking gate needs Approvals, branch protection or a factory check.

### 35. Local code review command
- https://code.claude.com/docs/en/code-review-local · Anthropic · not shown · official docs
- Key points:
  - `/code-review` runs locally on any plan.
  - It reviews in a fresh subagent, so the reviewer does not share the author's context.
  - `--fix` applies findings; `--comment` posts them on the PR. Effort levels scale how many findings are reported.
- Evidence: vendor reference.
- Relevance: H1 and RQ4. A reviewer that does not share the author's context is built in. The factory's review step can call it and add checks against the intent and spec.

### 36. Ship and steward commands
- https://code.claude.com/docs/en/ship-command · Anthropic · not shown · official docs
- Key points:
  - `/ship` commits, pushes, opens a PR, reviews it in the session, fixes real problems, then watches CI, conflicts and comments.
  - `/steward` does the same watching without the first review.
  - Both are told never to merge. CLI only.
- Evidence: vendor reference.
- Relevance: RQ1. The PR-to-green loop is built in, and the factory's own release loop should delegate to it.

### 37. PR Steward (cloud)
- https://code.claude.com/docs/en/pr-steward · Anthropic · not shown · official docs
- Key points:
  - An organization-level cloud agent that fixes failing checks, merge conflicts, review feedback and the Approvals check on watched PRs. It fixes a failing check only when the cause is in code the PR touches.
  - When an Owner turns it on, it starts on new, reopened or ready-for-review PRs. It skips drafts, forks, bot PRs and authors without write access by default.
  - While watching, it pushes commits and replies without asking; a label marks the PR and removing it stops the steward.
  - It is designed never to approve or merge; the docs point to branch protection for required approvals.
- Evidence: vendor reference.
- Relevance: RQ1 and RQ5. Shepherding PRs can be handed to the platform, which leaves human attention for intent and design decisions.

### 38. Claude Approvals
- https://code.claude.com/docs/en/approvals · Anthropic · not shown · official docs
- Key points:
  - A policy in `.claude/approvals.yml` is a list of rules setting how many people must approve which changes: more for risky paths, fewer for routine ones.
  - It adds a "Claude Approvals" check whose title states what is still needed, and a comment with the reasons.
  - Where the policy allows, Claude can post an approving review itself, for example on test fixtures once Code Review passes.
  - Custom classifiers can be added. An observe mode lets a policy be tried before it is enforced.
- Evidence: vendor reference.
- Relevance: RQ5. This is a native, path-based way to decide which changes need a human, and it fits the "where is the line" question directly.

### 39. Cloud scheduled tasks (formerly routines)
- https://code.claude.com/docs/en/routines · Anthropic · not shown · official docs
- Key points:
  - Research preview.
  - Triggers:
    - a schedule (hourly at most often)
    - an API fire endpoint (beta header)
    - GitHub events (with per-task and per-account hourly caps)
  - Each run works on a fresh clone, pushes to `claude/` branches, and uses auto mode by default. Tasks belong to an account; admins can turn them off.
  - `/schedule` creates them from a session.
- Evidence: vendor reference.
- Relevance: RQ6. Recurring maintenance (retros, pattern sweeps, dependency upkeep) can run as cloud scheduled tasks. They are per account and in preview, so the factory should not depend on them alone.

### 40. Session scheduled tasks
- https://code.claude.com/docs/en/scheduled-tasks · Anthropic · not shown · official docs
- Key points:
  - `/loop` and the Cron tools schedule prompts within one session.
  - Up to 50 tasks; they expire after 30 days and fire with jitter.
  - A table compares cloud, desktop and in-session scheduling.
- Evidence: vendor reference.
- Relevance: RQ1. In-session polling (wait for CI, recheck a deploy) is native.

### 41. Claude Code on the web (cloud sessions)
- https://code.claude.com/docs/en/claude-code-on-the-web · Anthropic · not shown · official docs
- Key points:
  - Cloud sessions run in isolated VMs; credentials pass through a proxy.
  - `--cloud` starts one; `--teleport` brings a cloud session to the local machine (one way only).
  - `/autofix-pr` watches a PR from the cloud but cannot resolve merge conflicts.
  - Rate limits are shared with local use.
- Evidence: vendor reference.
- Relevance: RQ1. Long autonomous work can move off the laptop. The factory's state must live in the repository so a fresh clone can pick it up.

### 42. Agent view
- https://code.claude.com/docs/en/agent-view · Anthropic · not shown · official docs
- Key points:
  - `claude agents` shows local background sessions as rows on one screen. Research preview.
  - The loop: dispatch a task, watch its row update, peek and reply, or attach to the full conversation.
  - Sessions keep running after agent view closes. Projects is the cloud alternative where Claude starts the parallel sessions itself.
- Evidence: vendor reference.
- Relevance: RQ5. A native surface for a human to oversee several agents, which the factory need not build.

### 43. Cross-session messaging
- https://code.claude.com/docs/en/cross-session-messaging · Anthropic · not shown · official docs
- Key points:
  - ListAgents and SendMessage let a user's sessions message each other (v2.1.224+), including sessions on other machines or in the cloud.
  - A message is text only, never the sender's history or files; moving context means resuming a session.
  - Intended uses: handing over a finding, telling parallel worktree sessions what landed, and status reports from long runs. Claude may send messages on its own initiative.
- Evidence: vendor reference.
- Relevance: RQ1. Light coordination between parallel sessions exists. Durable shared state still needs files.

### 44. Status line
- https://code.claude.com/docs/en/statusline · Anthropic · not shown · official docs
- Key points:
  - A user script receives session JSON on standard input and prints the status line.
  - The JSON includes context-window usage percentage, total cost, and lines added and removed. Updates are debounced.
  - It renders in its own row above the footer, can span several lines, and suits context, cost, git and session identity.
- Evidence: vendor reference.
- Relevance: RQ5. A cheap, always-visible channel for factory state, such as the current story or gate.

### 45. Costs
- https://code.claude.com/docs/en/costs · Anthropic · not shown · official docs
- Key points:
  - Enterprise averages: about $13 per developer per active day and $150-250 per month; 90% of users stay under $30 a day.
  - `/usage` shows spend (aliases `/cost`, `/stats`).
  - Costs climb with long context, cache misses, scheduled tasks, goals, subagents, workflows and teammates.
  - OpenTelemetry export is the only option that streams per-user cost into your own observability stack.
- Evidence: vendor-reported aggregate figures (method not shown).
- Relevance: RQ1. Fan-out multiplies cost, so the factory's parallelism should be budgeted per story. The vendor figures are a baseline, not independently verified.

### 46. Monitoring (OpenTelemetry)
- https://code.claude.com/docs/en/monitoring-usage · Anthropic · not shown · official docs
- Key points:
  - Telemetry is opt-in. It exports metrics and logs over OTLP, Prometheus or the console. Traces are in beta.
  - Admins can lock the export destination through managed settings.
  - `OTEL_*` variables are not passed to the processes Claude spawns: Bash, hooks, MCP servers and language servers.
  - Supports custom attributes for teams and cardinality controls.
- Evidence: vendor reference (read by headings and quick start).
- Relevance: RQ6. Measuring factory effect (cost, sessions, tool use) can come from native telemetry rather than custom logging.

### 47. Best practices
- https://code.claude.com/docs/en/best-practices · Anthropic · not shown · official docs
- Key points:
  - A table separates deterministic controls from advisory ones.
    - Deterministic: hooks, deny rules, the sandbox, CI and branch protection.
    - Advisory: prompts, CLAUDE.md and skills.
  - Core advice: give Claude a check to run. Options are the prompt, `/goal`, a Stop hook, or a fresh `/code-review`. Ask for evidence, and review against a spec while telling the reviewer to skip style.
  - "What you can stop doing":
    - Context is rarely the constraint with 1M windows.
    - Drop ALL CAPS emphasis.
    - Delegating does not improve answers, though a fresh reviewer does.
    - Do not describe the architecture in CLAUDE.md.
- Evidence: vendor practice guidance (no data shown).
- Relevance: RQ2, H1 and H2. The vendor's own guidance puts verification and fresh-context review at the center, which matches H2. Advisory text is named explicitly as non-enforcing, which matches H1's "patches, not core".

### 48. Large codebases
- https://code.claude.com/docs/en/large-codebases · Anthropic · not shown · official docs
- Key points:
  - Per-directory CLAUDE.md files, with `claudeMdExcludes` to skip unwanted ones.
  - Read deny rules to keep generated code out of context.
  - Code intelligence plugins for navigation in large trees.
  - Sparse worktrees, `--add-dir`, and skills scoped to directories.
  - Centralizing conventions in a plugin on an internal marketplace.
- Evidence: vendor practice guidance.
- Relevance: H1 and RQ3. Blocking generated or legacy code from reads is a native lever against copying bad patterns. Agents cannot imitate code they never read.

### 49. Changelog
- https://code.claude.com/docs/en/changelog · Anthropic · 2026-11-25 (v2.1.332) · release notes
- Key points:
  - v2.1.332 (2026-11-25) adds the PreSkillShellCommand hook, which can refuse a skill's inline shell commands as it loads.
  - The same release adds skills supplied by MCP servers (beta).
  - Announces that marketplaces in managed settings will auto-update by default from on or after 2026-11-30.
  - Releases are frequent (v2.1.331 was two days earlier); features move from experimental or research preview over time.
- Evidence: vendor release notes.
- Relevance: RQ1. The platform changes weekly. The factory should keep a thin layer over documented features and re-check claims against the docs regularly.

## Could not fetch

Every page attempted was fetched. These relevant pages were not read for time and are open
gaps, not failures:
- https://code.claude.com/docs/en/auto-mode-config (classifier configuration detail)
- https://code.claude.com/docs/en/plugins/components (component layout detail beyond the manifest reference)
- https://code.claude.com/docs/en/code-review-pull-requests (severity levels, check-run output)
- https://code.claude.com/docs/en/code-review-setup (review-level setup)
- https://code.claude.com/docs/en/settings-reference (full settings key list)
- https://code.claude.com/docs/en/env-vars (full environment variable list)
- https://code.claude.com/docs/en/agent-sdk/python and https://code.claude.com/docs/en/agent-sdk/typescript (API references)
- https://code.claude.com/docs/en/code-review-costs was only skimmed and is folded into entry 34, not counted separately.

## Stream synthesis

### Findings

1. **Claude Code is already a full agent harness.** Built in: loop, compaction, permissions and classifier, sandbox, subagents, worktrees, skills, hooks, plugins, headless runs, CI, managed review, PR shepherding and scheduling (sources 1, 2, 6, 17). Almost none of this is worth rebuilding. The factory's value is in what sits on top: process, intent and quality policy.
2. **Only harness-level controls are deterministic.** Those are hooks, permission rules, the sandbox, CI and branch protection. CLAUDE.md, skills, output styles and `/goal` are advisory (2, 9, 19, 47). For H1 this means pattern rules must become hooks, deny rules, or checks in CI to hold. Prose principles stay patches.
3. **The built-in checks judge the conversation, not runtime behavior.** `/goal` cannot run commands. Code Review targets correctness and never fails its check. Auto mode judges safety, not intent (10, 19, 34). The H2 gap (intent against runtime semantics) is not covered by the platform. It is the clearest space for the factory core.
4. **There are built-in hook points for intent checks, with different strengths.**
   - Enforced: Stop and TaskCompleted hooks that can block, and CI via the GitHub Action.
   - Programmatic: headless `--json-schema` verifiers, and `claude plugin eval` against a no-plugin baseline.
   - Advisory: a project `verify` skill that Claude is instructed (not forced) to run before each commit, skipped for docs and test changes.

   The factory can plug its intent checks into these rather than invent a runner (16, 18, 24, 28, 33).
5. **Context management is mostly solved and now has known rules.** 1M windows auto-compact near 967K. Root CLAUDE.md, auto memory and plans survive compaction; nested rules and long skill bodies are trimmed (3, 4). Durable factory state should live in repository files and re-injected channels, not in conversation memory.
6. **Memory and learning are per machine.** Auto memory is local, not shared, and invisible to subagents (7). A factory that learns across sessions and people must store lessons as versioned repository artifacts that are reviewed like code.
7. **Packaging has sharp edges.**
   - Plugin subagents ignore `hooks`, `mcpServers` and `permissionMode`, so those must ship as plugin-level hooks or as copied agent files (12).
   - Enabled plugins cost context in every session (21).
   - Bare headless mode drops all project and plugin extensions (28).
8. **The coordination features are still changing.** Agent teams and agent hooks are experimental; agent view and cloud scheduled tasks are research preview (14, 18, 39, 42). Dynamic workflows carry no preview label but are new and version-gated (15). Subagents, worktrees, headless runs and git are the stable base.
9. **Rollback and isolation rely on git, not checkpoints.** Checkpoints miss Bash-only and most subagent edits (26). Worktrees branch from the remote default branch by default and are not cleaned up after `-p` runs (27).
10. **Cost grows with fan-out.** Subagents, workflows, teams, goals and scheduled tasks all multiply tokens. Agent teams run about 7x in plan mode (14, 45). Parallelism needs an explicit budget.

### Where sources conflict

- Best practices says context is rarely the constraint and the 1M window makes careful packing unnecessary (47). The features overview, context-window and costs pages still treat per-request context as a cost to manage (2, 3, 45). The two agree on correctness and disagree on emphasis. Cost and attention still argue for lean always-loaded context.
- Best practices says delegating to subagents does not improve answers (47), while the parallel-agents pages and workflows promote fan-out for large work (13, 15). One reading: fan-out helps throughput and coverage; a fresh-context reviewer helps quality.
- Code Review is presented as a quality layer (34), but its check never fails. Approvals and branch protection (38, 47) are the only blocking mechanisms, so "review" and "gate" are separate concepts on the platform.

### Open questions

- How well does the auto-mode classifier recognize factory-specific risks, such as writes to spec files or edits to generated code? This needs testing; the auto-mode-config page was not read.
- How do plugin-level hooks interact with a project's own hooks, and in what order do they run? Not confirmed from the pages read.
- Can a `verify` skill reliably carry an intent check (spec against observed behavior) within the cost and latency of running before every commit? Only testing will tell.
- How stable are agent teams and agent view? Neither page gives a timeline for leaving experimental or preview status.
- Exact current release and the date it took effect: anchored to changelog v2.1.332 (2026-11-25); the version-gated claims above were not tested locally.

### Implications for the factory core

1. **Build on the platform.** Ship the core as a small plugin on a marketplace:
   - roles as subagent files
   - procedures as skills
   - enforcement as plugin hooks
   - scripted fan-out as workflows

   Do not rebuild compaction, permissions, sandboxing, checkpoints, scheduling, PR shepherding or code review.
2. **Make intent verification the core's main job (H2).** It should be a check that runs real behavior: tests, property checks, or the running app compared against the stated intent. Enforce it at the Stop and TaskCompleted hooks and in CI via the GitHub Action. A `verify` skill can run it early, but only as advice. Do not rely on `/goal` or Code Review for it.
3. **Turn pattern rules into deterministic controls (H1).**
   - Read deny rules on legacy and generated code
   - PreToolUse and PostToolUse hooks for banned patterns
   - CI checks

   Keep CLAUDE.md short and about intent and boundaries, not architecture prose.
4. **Keep durable state in the repository.** Stories, specs, decisions and learned lessons go in versioned files that a fresh clone, a cloud session or a headless runner can read. Use a `compact` SessionStart hook to re-inject the minimum state after compaction.
5. **Measure self-improvement with native tools (RQ6).** Use `claude plugin eval` (with a no-plugin baseline), skill blind A/B tests, and OpenTelemetry. A change to the factory is accepted only if it beats the baseline.
6. **Keep a thin adapter layer over moving features.** Treat agent teams, cloud scheduled tasks and agent view as optional, and keep workflow scripts small so they can be replaced. Pin the documented behavior the core relies on, and re-check it against the changelog on a schedule.
