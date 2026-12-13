# Unattended Claude Code: what the official docs support (checked 2026-12-04)

**Method.** Sources are code.claude.com, platform.claude.com, claude.com, and github.com/anthropics/claude-code-action (read through `gh`). Quotation marks appear only where the text was read in raw saved form. Everything else is a paraphrase of the fetched page. Tags: **[F]** fact from a cited page; **[I]** my inference; **[U]** not documented in the portion I read.

## 0. Corrections to CONTEXT.md

- **Stop cap.** The docs say 8 consecutive continuations by default. The count resets each time Claude calls a tool. `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` raises it, and `0` disables it [F] (https://code.claude.com/docs/en/hooks.md#stop ; https://code.claude.com/docs/en/env-vars.md). The "releases after 3" report is not supported by anything I read.
- **-p waiting.** "In -p Claude waits only on its own judgment" is incomplete. Print mode waits for background subagents, workflows, Monitor watches and pending `/loop` wakeups, up to an idle ceiling set by `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` (default 600000 ms; `0` waits indefinitely). A background command the main conversation started holds the run open until it exits or reaches its time limit [F] (https://code.claude.com/docs/en/headless.md#background-tasks-at-exit).
- **Stop in -p.** Hooks run in -p unless `--bare` is passed [F] (headless.md). The docs do not say that Stop fires in -p [U]. Treat that as an empirical question.
- **Plugin eval.** A public page exists at https://code.claude.com/docs/en/plugin-evals.md, so "no docs page yet" is out of date [F]. Its availability or kill-switch wording is not on that page [U].
- **Plugin monitors and teammates in -p.** Both are confirmed as not running in -p [F] (https://code.claude.com/docs/en/plugins/components.md ; https://code.claude.com/docs/en/agent-teams.md).

## 1. Ways to run unattended, and how external events wake them

| Mode | Starts from | External event path | Notes |
|---|---|---|---|
| Headless `claude -p` [F] (https://code.claude.com/docs/en/headless.md) | A shell, cron, CI, or your own server | None built in. You wire the event to the command | Exit code 0 on success. `--output-format json` or `stream-json`. `--bg` is rejected with -p |
| Agent SDK, TypeScript `@anthropic-ai/claude-agent-sdk` / Python `claude-agent-sdk` [F] (https://code.claude.com/docs/en/agent-sdk/cost-tracking.md) | Your own process | Your server code calls `query()` | SDK hooks are callbacks. Settings-file hooks load by default [F] (https://code.claude.com/docs/en/agent-sdk/hooks.md). You host the process [F] (system prompt; hosting page not read) |
| GitHub Actions `anthropics/claude-code-action@v1` [F] (https://code.claude.com/docs/en/github-actions.md) | Any `on:` event in your workflow | Mention triggers and automation-mode triggers are both documented below | See the trigger table below |
| Cloud scheduled tasks, formerly routines [F] (https://code.claude.com/docs/en/routines.md) | Schedule, API POST, or GitHub event, on Anthropic cloud | Yes: API `/fire` endpoint, or GitHub `pull_request` and `release` and `issue` events with filters | Research preview. Needs a claude.ai subscription login |
| Cloud sessions, claude.ai/code, `--cloud` [F] (https://code.claude.com/docs/en/claude-code-on-the-web.md) | Browser, mobile, CLI, or GitHub | PR auto-fix receives GitHub events for CI failures and review comments | Keeps running when the laptop is closed |
| Background sessions, `claude --bg` [F] (https://code.claude.com/docs/en/agent-view.md) | Terminal, agent view | No native event trigger | Supervisor process. Stops on machine shutdown |
| Channels [F] (https://code.claude.com/docs/en/channels.md) | A running session | An MCP server pushes events in. Telegram, Discord, iMessage, and fakechat ship. A webhook receiver can be built | Needs claude.ai or Console auth. Team and Enterprise must enable it. Works with -p, with terminal-input tools disabled |
| Claude Tag, Slack [F] (https://claude.com/docs/claude-tag/overview.md) | `@Claude` in a channel | Mention, scheduled jobs (at most hourly), channel watching, PR subscription | Team and Enterprise only. Usage-billed with a spend limit |
| `/loop` and session cron [F] (https://code.claude.com/docs/en/scheduled-tasks.md) | Open session | Polling only | Fires only while the session is open and idle. 50 tasks per session. 30-day expiry |

**GitHub Actions trigger detail [F].**
- Interactive mode (no `prompt` input) answers `@claude` in `issue_comment`, `pull_request_review_comment`, `pull_request_review`, and `issues` (examples use `opened` and `assigned`). Source: repo `examples/claude.yml`.
- Automation mode (a `prompt` input) runs on any GitHub event, including `schedule` (cron). Scheduled runs use the default branch only. Public repos disable schedules after 60 days without activity.
- CI-failure handling is a `workflow_run` example on the "CI" workflow's completion (repo `examples/ci-failure-auto-fix.yml`). Its security note says PR-branch code runs with `contents: write` and `id-token: write`.
- Automatic PR review (quick setup) uses `pull_request` types `opened`, `synchronize`, `ready_for_review`, `reopened`.
- Triggering users need write access. Bot actors are rejected unless listed in `allowed_bots`.
- Pushes made with the default `GITHUB_TOKEN` do not start CI workflows. Use the App token instead.
- Cost: GitHub Actions minutes plus API tokens, or subscription usage if using an OAuth token [F].

**Mapping external events to a documented route.**
- **GitHub issue, PR or comment:** Actions (mention or automation mode), a cloud-task GitHub trigger, or PR auto-fix [F].
- **CI failure:** Actions `workflow_run` example, cloud PR auto-fix, or a `/loop` poll [F].
- **Sentry alert:** the documented route is a POST to the task's `/fire` endpoint. The docs' example literally is "Sentry alert SEN-4521 fired in prod" [F] (routines.md). No native Sentry trigger is documented [U].
- **Slack message:** Claude Tag [F]. Outside Claude Tag, a Slack message reaches Claude Code only through a channel plugin you run [I].
- **Generic webhook:** `/fire` for cloud scheduled tasks, or a channel webhook receiver you build [F] (channels.md links to a webhook-receiver example). Routing to Actions through `repository_dispatch` is not documented for this action [U].

**Claude Tag limits [F]** (https://claude.com/docs/claude-tag/users/proactivity.md): a routine can run at most once an hour, and "You can't set up a routine from Slack that fires on other repository events, such as every new pull request."

## 2. Hooks

**Full event list (34) [F]** (https://code.claude.com/docs/en/hooks.md): SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse, PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch, Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop, StopFailure, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact, PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.

**SDK support [F]** (https://code.claude.com/docs/en/agent-sdk/hooks.md). Python supports PreToolUse, PostToolUse, PostToolUseFailure, UserPromptSubmit, Stop, SubagentStart, SubagentStop, PreCompact, PermissionRequest, and Notification. TypeScript supports all listed events. Python lacks SessionStart, SessionEnd, Setup, PostToolBatch, UserPromptExpansion, MessageDisplay, StopFailure, PostCompact, PermissionDenied, TaskCreated, TaskCompleted, TeammateIdle, Elicitation, ElicitationResult, ConfigChange, InstructionsLoaded, Worktree*, CwdChanged, FileChanged, DirectoryAdded, and the model-switch hooks. Rows 153, 154, 162, 163 and 172 of the saved table were not fully confirmed.

**Stop and SubagentStop [F, raw text read]** (saved hooks page, Stop section):
- Runs when the main agent has finished responding. Does not run on a user interrupt. API errors fire StopFailure instead.
- Input adds `stop_hook_active` (true when already continuing because of a stop hook), `last_assistant_message`, `background_tasks`, and `session_crons`.
- The cap: "after stop hooks have continued the turn eight times in a row, Claude Code overrides the next block and ends the turn." `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` raises it (env-vars default 8; `0` disables).
- `decision: "block"` prevents the stop and requires `reason`. `hookSpecificOutput.additionalContext` continues the conversation. Exit 2 behaves like block, with stderr as the reason.
- SubagentStop follows the same rules. Its input adds `agent_id`, `agent_type`, `agent_transcript_path`, and `last_assistant_message`.
- A prompt or agent hook returning `impossible: true` on Stop lets the turn end instead of feeding back the reason [F] (hooks.md, prompt-hook section).
- `/goal` is a built-in shortcut for a session-scoped prompt-based Stop hook [F] (hooks.md TIP; https://code.claude.com/docs/en/goal.md).
- SDK: a timed-out Stop or SubagentStop callback counts as "no decision", so the agent stops [F] (agent-sdk/hooks.md).

**background_tasks [F]** (hooks.md, Stop input). Each entry has `id`, `type` (shell, subagent, monitor, workflow, teammate, cloud session, MCP task), `status`, `description` (1000-character cap), and type-specific fields (`command`, `agent_type`, `server`, `tool`, `name`). The array is empty when nothing is in flight and is present only when the task registry is reachable. Its stated purpose is letting a hook tell "done" from "paused waiting for background work".

**SessionStart sources [F]:** `startup`, `resume`, `clear`, `compact`, `fork`. Setup fires with `--init-only`, or with `--init` or `--maintenance` under -p.

**PreToolUse decisions [F]** (hooks.md summary, plus env-vars.md for the default prompt):
- `permissionDecision` is `allow`, `deny`, `ask`, or `defer`. Across several hooks the precedence is deny > defer > ask > allow.
- `updatedInput` replaces the entire input object.
- `defer` works only under -p, and only when the turn makes a single tool call. The turn ends with `stop_reason: "tool_deferred"`. Resuming uses `CLAUDE_CODE_RESUME_PROMPT` (default "Continue from where you left off."). Interactive sessions ignore it with a warning. No timeout or retry limit is stated.

**Timeouts [F]** (hooks.md): command, http and mcp_tool hooks default to 600 s. prompt hooks default to 30 s, agent hooks to 60 s. UserPromptSubmit, PreModelSwitch and PostModelSwitch default to 30 s, and MessageDisplay to 10 s. SessionEnd hooks share a 1.5 s budget, raised by per-hook timeouts up to 60 s. Set per handler with `timeout`.

**additionalContext limits [F]** (hooks.md): `additionalContext`, `systemMessage`, `initialUserMessage` and plain stdout are each capped at 10,000 characters, measured separately. Over the limit, output goes to a file with a 2,000-character preview. The docs say there is no setting or environment variable to raise the cap.

## 3. Plugins

**What a plugin can ship [F]** (https://code.claude.com/docs/en/plugins/components.md ; https://code.claude.com/docs/en/plugins/manifest-reference.md): skills (`skills/`), commands (`commands/`, legacy), agents (`agents/`), hooks (`hooks/hooks.json` or the `hooks` key), MCP servers (`.mcp.json` or `mcpServers`), LSP servers (`.lsp.json`), output styles, themes, workflows, monitors (not in -p), `bin/` executables (added to the Bash PATH while enabled), channels, mods (hooks modules), `userConfig`, `defaultEnabled`, `dependencies`, and `experimental.evals`.

**Not shippable, per the manifest fields table [F]:** there is no `settings`, `permissions`, `env` or `model` key. Agent frontmatter ignores `permissionMode`, `hooks`, `mcpServers` and `initialPrompt`. User values from `userConfig` are stored under `pluginConfigs` in user settings [F] (manifest-reference.md). I found no documented way for a plugin to add permission rules or env. This is "not documented" rather than a flat "no".

**Install and scope [F]** (https://code.claude.com/docs/en/plugins/install.md):
- `/plugin install name@marketplace` opens details and asks for a scope. `claude plugin install` works from a shell.
- Scopes: user (`enabledPlugins` in `~/.claude/settings.json`), project (`.claude/settings.json`, committed), local (`.claude/settings.local.json`). Local overrides project, which overrides user. Managed scope is read-only.
- Marketplaces can be GitHub `owner/repo`, a git URL, a local path, or a hosted `marketplace.json`.
- Auto-update is on by default for official marketplaces and off for third-party ones.
- In -p, `/plugin` is unavailable but installed plugins load. `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1` makes -p wait for install [F] (env-vars.md).

**What a user gets on install [F]** (https://code.claude.com/docs/en/plugins/security.md): a trust warning. "A Claude Code plugin you install can execute arbitrary code on your machine with your user privileges." Hooks, monitors, MCP servers and LSP servers run outside the sandbox. Plugins can be enabled by default (`defaultEnabled`).

**Plugin eval [F]** (https://code.claude.com/docs/en/plugin-evals.md): `claude plugin eval` runs a suite under `evals/`. Each case has a `prompt.md` and `graders/*.md`. `claude plugin eval init` writes cases through an interview. Runs use your credentials and count against usage or billing. `--threshold` defaults to 1.0, and any case below it exits 1. Bash grants run under the OS sandbox. A first run asks to trust the plugin directory. Output goes under `evals/results/<timestamp>/` with `report.html`. The docs page does not describe availability gating [U].

## 4. Budgets and limits

| Control | What the docs say | Source |
|---|---|---|
| `--max-budget-usd` | Print mode only. Stops the run once estimated API spend reaches the cap. Subagent spend counts. Spend can pass the cap. At the cap, spawning a subagent fails with `Budget limit reached` and running background subagents stop. Restored spend does not count. | CLI reference; cost-tracking |
| `--max-turns` | Print mode only. No default limit. | CLI reference |
| `total_cost_usd` | Client-side estimate, not billing. Includes subagent requests. A resumed session includes earlier spend. Error results also carry it. Subtype `error_max_budget_usd` is documented. `error_max_turns` was not found. | cost-tracking |
| `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` | Removes `run_in_background` from Bash, PowerShell and subagent tools. Disables automatic backgrounding of subagents, long MCP calls and timed-out shell commands. MCP tasks and Monitor still background. `CLAUDE_CODE_DISABLE_AGENT_VIEW=1` also turns off background sessions. | env-vars.md |
| `BASH_DEFAULT_TIMEOUT_MS` | Default 120000 ms for foreground commands. | env-vars.md |
| `BASH_MAX_TIMEOUT_MS` | Ceiling the model can set. Default 600000 ms. A ceiling above 2 h also becomes the background time limit in unattended sessions. | env-vars.md |
| `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` | Idle-wait ceiling after the final turn in -p. Default 600000 ms. `0` waits indefinitely. A background command the main conversation started holds the run open past the ceiling. | env-vars.md; headless.md |
| Exit on SIGTERM | Exit 143. Records no result for the interrupted turn. SIGINT or `interrupt()` ends the turn cleanly. | headless.md |

**Inference.** A 31-minute cold build would be safe as a main-conversation background command, or with the ceiling raised. Inside a background subagent it hits the 10-minute cap unless raised [I].

## 5. Worktrees, parallel sessions, subagent isolation, agent teams

- **Worktrees** [F] (https://code.claude.com/docs/en/worktrees.md): `claude --worktree <name>` (`-w`) creates `.claude/worktrees/<name>` on branch `worktree-<name>`. -p skips the trust check. -p runs get no exit prompt, so their worktrees are not cleaned up and remain locked until a later sweep or `git worktree remove`. `.worktreeinclude` copies gitignored files such as `.env`.
- **Base branch** [F]: default `worktree.baseRef = "fresh"` (origin default branch). `"head"` branches from local HEAD.
- **Subagent isolation** [F] (https://code.claude.com/docs/en/sub-agents.md): `isolation: worktree` in frontmatter. A clean worktree can be removed right away.
- **Subagent backgrounding** [F]: custom subagents Claude spawns from the main conversation start in the background. In -p, the spawning subagent waits only for foreground nested subagents. Default nesting depth is 3 layers (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`).
- **Background sessions** [F] (agent-view.md): `claude --bg "<prompt>"`. Edits are isolated to a worktree by default. Sessions survive sleep but stop on shutdown. A finished or waiting session that is unattached for about an hour has its process stopped and resumes on attach.
- **Agent teams** [F] (https://code.claude.com/docs/en/agent-teams.md): experimental. Enable with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. Not spawned in -p or the SDK. One team per session. No nested teams. In-process teammates are not restored on resume. Docs suggest 3 to 5 teammates. Teammates have no hard limit, and cost scales linearly.
- **Dynamic workflows** [F] (https://code.claude.com/docs/en/workflows.md): up to 16 concurrent agents by default (`CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`, 1 to 256). 1,000 `agent()` calls per run. 4,096 items per `parallel()` call. No mid-run user input. In -p, the Workflow tool call needs an allow rule, auto mode, bypass, or a hook.

## 6. Permissions and sandboxing for unattended work

- **Modes** [F] (https://code.claude.com/docs/en/permission-modes.md): `default` (Manual), `acceptEdits`, `plan`, `auto`, `dontAsk` (denies anything that would prompt), `bypassPermissions` (containers and VMs only; refuses root on Linux and macOS).
- **Starting mode for -p** [F]: since v2.1.302, a -p run with no mode set starts in Manual. Calls that need approval are denied unless an allow rule, hook, `canUseTool` or `--permission-prompt-tool` covers them.
- **Auto mode** [F]: a classifier reviews actions. Three blocks in a row or 20 total pause prompting, and those thresholds are fixed. In -p with no prompt tool, a blocked action simply does not run and the run keeps going. Requires Opus 4.6 or later, Sonnet 4.6 or later, Haiku 5.5, or Fable on the Anthropic API. On Bedrock, Vertex and Foundry it requires Sonnet 5 or later, Opus 4.7 or later, or Haiku 5.5. Available by default on Team and Enterprise. Admins can disable it with `permissions.disableAutoMode`.
- **`--permission-prompts none`** [F] (headless.md): anything that would prompt is denied, and Claude is told no one can approve it. Removes AskUserQuestion. Persist with `permissions.denyInsteadOfPrompting`.
- **Always denied, in any mode** [F]: explicit ask rules, MCP tools marked `requiresUserInteraction`, critical `rm` paths, and reads or writes outside the working directories when the block settings are on.
- **Sandbox** [F] (https://code.claude.com/docs/en/sandboxing.md): off by default. Enforced with Seatbelt on macOS and bubblewrap on Linux and WSL2. Covers Bash, PowerShell and Monitor only. Not file tools, MCP, or hooks. Reads are broad. Network goes through a proxy that starts with no allowed domains. The docs warn that a sandboxed command can write files later executed, such as shell startup files. Whether it applies to -p is not confirmed [U].
- **Managed settings** [F] (https://code.claude.com/docs/en/managed-settings.md): highest precedence. First-wins across admin sources by default. Locks include `allowManagedHooksOnly`, `permissions.disableBypassPermissionsMode`, `allowManagedPermissionRulesOnly`, and `allowManagedMcpServersOnly`. Plus `channelsEnabled`, `disableWorkflows`, and `disableAutoMode`.

## 7. Memory

- **CLAUDE.md load order** [F] (https://code.claude.com/docs/en/memory.md), broadest first: managed policy, user (`~/.claude/CLAUDE.md`), project (`./CLAUDE.md` or `./.claude/CLAUDE.md`), local (`CLAUDE.local.md`). Ancestor files load at launch. Subdirectory files load on demand when Claude reads a file there.
- **@imports** [F]: relative to the importing file. Maximum depth 4 hops. External imports need one-time approval. Code spans and fences are skipped.
- **.claude/rules/** [F]: discovered recursively. Rules with a `paths:` frontmatter load when Claude reads a matching file. User-level rules live in `~/.claude/rules/`.
- **AGENTS.md** [F]: Claude Code can read it in place of CLAUDE.md. Details were not read [U].
- **Auto memory** [F]: `MEMORY.md` loads its first 200 lines or 25 KB. It is per repository and shared across worktrees. Claude writes it. The enable and disable setting key was not confirmed [U].
- **Compaction** [F] (https://code.claude.com/docs/en/context-window.md#what-survives-compaction):
  - Re-injected from disk: system prompt, root CLAUDE.md, unscoped rules, auto memory, plan-mode plan, skill descriptions (v2.1.304+).
  - Re-read on demand: `paths:` rules and nested CLAUDE.md.
  - Re-read: up to five recently modified files.
  - Skill bodies: capped at 5,000 tokens per skill and 25,000 total.
  - Background commands and subagents keep running.
  - Hook-added context is summarized away. `SessionStart` with the `compact` source re-runs.

**Implication [I].** Invariants for a long unattended run belong in the root CLAUDE.md or unscoped rules, not in path-scoped rules.

## 8. Concurrency, rate limits, cost

**Documented numbers [F].**
- **API tiers** (https://platform.claude.com/docs/en/api/rate-limits). Scale tier Sonnet 5: 10,000 RPM, 10M ITPM, 2M OTPM. Build tier: 5,000 RPM, 5M ITPM, 1M OTPM. Start tier: 1,000 RPM, 2M ITPM, 400k OTPM. Cache reads do not count toward ITPM. Monthly spend caps: Start $500, Build $1,000, Scale $200,000. Over the cap, requests return 429 with no `retry-after`.
- **Claude Code traffic** in the Claude Code workspace counts toward org limits (https://code.claude.com/docs/en/costs.md).
- **Retries** (https://code.claude.com/docs/en/errors.md): transient failures are retried up to 10 times with exponential backoff.
- **Averages** (costs.md): about $13 per developer per active day; $150 to $250 per developer per month; 90% of users under $30 per day. These are per developer, not per PR.
- **Routine caps** (routines.md): 100 scheduled runs per hour per account. 30 per hour per task for Run now and API fires combined. 100 API fires per hour per account. GitHub-event caps exist but no number was on the page I read.
- **Subscription usage.** Scheduled tasks draw down subscription usage the same way interactive sessions do. No quota numbers are published [U].
- **Workflows and teams.** Up to 16 concurrent agents by default (workflows.md). Concurrent-subagent limit value not read [U].

**Sizing 10,000 PRs per month [I; uses CONTEXT.md numbers, not PR data].**
- Averaged over 24 hours, that is about 14 PRs per hour. A per-account routine cap of 100 per hour is not binding on average. A single API-triggered task caps at 30 per hour, so bursts need several tasks or a queue.
- Request rate: 14 runs per hour times 53.7 turns per run is about 750 requests per hour, or about 12.5 RPM. That is far below the Scale-tier 10,000 RPM. ITPM depends on uncached input, which I cannot estimate from the docs.
- Spend: the HARD-51 figures in CONTEXT.md give $28.19 over 46 factory tasks, about $0.61 per task, and $7.84 over 46 baseline tasks, about $0.17 per task. At 10,000 per month that is roughly $6,100 (factory) and $1,700 (baseline). Both exceed the $1,000 Build-tier spend cap. Neither exceeds the $200,000 Scale cap. These are SWE-bench Pro task costs from client estimates, not PR costs or billed amounts.
- GitHub Actions minutes for 10,000 runs are not quantified in the docs [U].
- Conclusion [I]: on subscription routines, the constraint is the unpublished quota. On the API path, the constraint is the spend tier, not RPM.

## Open questions

1. Does a Stop hook with `decision: "block"` keep a -p run alive? Test in the isolated runner.
2. What is the concurrent subagent limit (https://code.claude.com/docs/en/sub-agents.md#concurrent-subagent-limit)?
3. What subscription quota does a scheduled task or -p run draw per window? No numbers published.
4. What are the numeric GitHub-event trigger caps for cloud scheduled tasks?
5. Does auto mode halt a -p run after repeated blocks, or only skip the action? The docs say the action is skipped.
6. Is a native Sentry or generic-webhook trigger planned? None is documented.
7. Does the sandbox apply to -p and background runs?
8. Plugin eval availability: the docs page does not mention gating, while the embedded session reference describes a kill switch. Reconcile.
9. What happens to an unanswered permission prompt in a background session? The docs say the process keeps running while paused, but not whether the prompt times out.
10. Does `error_max_turns` exist as a result subtype?
11. Is there a documented way to run 10,000 unattended runs per month on a Team or Enterprise seat? Not found.

## Pages not fully read

- errors.md: 100k of 655k characters.
- sandboxing.md: last 11,650 characters.
- permission-modes.md: last 22,585 characters.
- sub-agents.md: concurrent-limit section.
- cli-reference.md, env-vars.md, memory.md, plugin-evals.md, managed-settings.md, claude-code-on-the-web.md: targeted greps only.
- hooks.md: first 100k characters read as a model summary, not raw.
- Not fetched: agent-sdk overview, hosting, permissions, remote-control, and claude-code-action docs/usage.md, setup.md, security.md.
