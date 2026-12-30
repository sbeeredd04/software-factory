# Using sstack in Codex

**Local candidate · 29 December 2026 UTC.** This guide separates OpenAI's documented
behavior from the proposed use of each feature in sstack. The release inventory is pinned to
[CLI 0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0), the
[watch checkpoint](../watch/README.md). The online guides can describe newer clients.
Live discovery, automatic selection, review independence and recovery remain unverified.

## Start in a project

Use the [portable installation](../../INSTALL.md) in the target checkout. Confirm
`SSTACK_HOME` points to the trusted source checkout and `sstack` resolves to its
[kernel entry](../../plugins/factory/bin/sstack) on the execution machine. The
[adapter](../../scripts/host_pack.py) maps [start](../../plugins/factory/skills/start/SKILL.md) to
`.agents/skills/sstack/SKILL.md` and the other 15 skills to sibling `sstack-<name>`
directories. Each entry points back to the versioned workflow in the trusted checkout.
Verify that Codex can read those instructions. The kernel runs checks and owns
`.factory/`. This installation supplies no Codex hook enforcement.

1. Inspect the selected skill's path. In CLI or IDE, mention `$sstack` explicitly.
   For example, “$sstack Inspect ticket refunds and tell me which acceptance check is
   still open.” In ChatGPT use the skill picker when it exposes the project skill.
2. Check `sstack assignment` before setup. Inspect any reviewed
   [handoff](../../plugins/factory/references/assignment.md) and reconcile it with the
   request and current revision. For authorized first setup use `sstack setup --portable`.
   Check `sstack doctor` and the configured test command. Treat missing kernel, missing
   skill and missing hooks as separate conditions.
3. For an existing ticket, inspect `sstack assignment refunds --session "$session"`
   with the current session label. Check the selected prerequisite, branch, ownership
   and pending jobs. Use the start workflow to claim eligible work. A status request
   ends with the status. If only the kernel is available, report the exact commands
   and results. If it is absent, restrict work to authorized independent inspection
   and checks. Leave every unperformed sstack gate open.

## What loads and what wins

| Mechanism | Documented behavior | Consequence for sstack |
| --- | --- | --- |
| [Repository guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md) | At session start Codex reads global guidance, then the chain from project root to working directory. Each directory contributes at most one nonempty file. It prefers `AGENTS.override.md`, then `AGENTS.md`, then configured project fallback names. Nearer instructions take precedence. The default combined project budget is 32 KiB. | Check the effective directory and any overrides. Keep essential commands short. Recheck after a new session or change of checkout. |
| [Skill discovery](https://learn.chatgpt.com/docs/build-skills) | Codex searches `.agents/skills` in the current directory and each ancestor up to the repository root. User, admin and bundled scopes also exist. It follows linked skill directories. Duplicate names can appear separately. | Inspect the resolved source before trusting scripts. A nearer copy may share the name. Test from both root and nested folders. |
| [Skill settings](https://learn.chatgpt.com/docs/build-skills) | A `[[skills.config]]` rule can select one absolute file path or every match by name. Last matching rule wins. Bundled skills can be disabled together. Optional `agents/openai.yaml` can set `allow_implicit_invocation` to false and retain explicit selection. | Diagnose disabled or stale entries before reinstalling. Refresh the session after settings changes. Respect exclusions. |
| [Local configuration](https://learn.chatgpt.com/docs/config-file/config-basic#configuration-precedence) | Highest first are CLI overrides, trusted project layers with the closest winning, selected profile, user defaults, cloud-managed defaults, system defaults and built-ins. Untrusted project layers skip local config, rules and hooks. [Managed requirements](https://learn.chatgpt.com/docs/enterprise/managed-configuration) constrain choices. | Check CLI `/debug-config` and `/status`. Preserve local policy. Trust for project code, hook definitions and external services needs separate verification. |

A skill needs YAML `name` and `description`. Codex reads the full file on selection.
Optional scripts, assets and references belong alongside it. The
[pinned parser](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/parser.rs)
limits names to 64 characters. Since CLI 0.176.0 the initial catalog normally includes
names and locations only. The default allowance is 2% of context or 8,000 characters if
size is unknown. Overflow can hide entries. The configurable maximum is 10,000 tokens.
Test both a direct mention and a natural request amid competing skills.
[Skill selection and catalog limits](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli)

## Which skills come with Codex?

The [system scope guide](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)
identifies `skill-creator` and `skill-installer`. The
[pinned release loader](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/lib.rs#L59-L105)
embeds the following seven directories. Packaging establishes which instructions are
present in that source release. Each client can expose a different selection.

| Embedded skill and source | Intended use | sstack decision |
| --- | --- | --- |
| [skill-creator](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/skill-creator/SKILL.md) | Draft or revise reusable workflows. | Evaluate a proposed skill against positive and negative cases before adoption. |
| [skill-installer](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/skill-installer/SKILL.md) | Browse or add skills from a catalog or repository. | Use the project adapter for sstack. Adding a personal skill is a separate choice. |
| [openai-docs](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/openai-docs/SKILL.md) | Look up product behavior and configuration. | Check changed host behavior against the version in use. |
| [imagegen](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/imagegen/SKILL.md) | Make or edit raster assets. | Optional design input. Test the actual rendered interface separately. |
| [review-agent](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/review-agent/SKILL.md) | Inspect a delegated diff and report actionable defects. | Reproduce findings on the verified revision. Check reviewer independence separately. |
| [create-statusline](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/create-statusline/SKILL.md) | Configure a CLI footer through an MCP provider. | Optional display. Keep ownership and job receipts in the kernel. |
| [match-settings-to-the-task](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/skills/src/assets/samples/match-settings-to-the-task/SKILL.md) | Adjust supported settings when the corresponding tools are enabled. | Preserve the approved budget, permission policy and required review. |

## Choose the surface

| Surface | What the host provides | What to verify |
| --- | --- | --- |
| [Interactive CLI](https://learn.chatgpt.com/docs/developer-commands?surface=cli) | Slash commands operate the client. `/skills` opens the selector, `$sstack` names a skill, and `sstack assignment` is a shell command. `/diff` shows changes, `/ps` shows background terminals and `/status` shows settings and usage. | A plan leaves the ticket phase unchanged. Check actual tool results and the selected repository. |
| [IDE extension](https://learn.chatgpt.com/docs/developer-commands?surface=ide) | Editor context, `/plan`, `/review`, `/worktree`, `/local` and eligible cloud sessions. The [skills guide](https://learn.chatgpt.com/docs/build-skills) also describes `$` selection. | Check active folder, selection and execution environment. Use the available picker when the command menus differ. |
| [ChatGPT desktop](https://learn.chatgpt.com/docs/build-skills) and [worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees) | Standalone skills, ChatGPT `@` selection, local and worktree chats. Mobile can steer a connected computer. Worktrees share Git metadata. | Confirm the project skill, trusted binary, branch and claim in the actual checkout. A moved chat may have different files. |
| [Cloud](https://learn.chatgpt.com/docs/environments/cloud-environments) | Each task has a workspace with its own tools, dependencies and access. Legacy cloud still supports specific integrations. | Verify the adapter, kernel, permitted network and checks afresh. Keep raw tickets, claims, credentials and logs local. A shared brief conveys reviewed facts only. |
| [Non-interactive execution](https://learn.chatgpt.com/docs/non-interactive-mode) | The CLI supports read-only defaults, JSON Lines events and structured final output. | A completed turn may describe a failed test. Preserve the actual test result and exit code. Hold work that needs an unavailable interactive decision. No host CLI runs in this repository. |

## Plan, delegate and review one change

- **Plan.** Use [CLI plan mode](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
  to identify downstream readers and a test that distinguishes two interpretations.
  For duplicate refund events, check both the ledger and the operator view. Use
  `$sstack-intake` for the contract and `$sstack-loop` for the active work.
  A plan can transfer to a new chat. Reconcile it with frozen examples and open
  product decisions before implementation.
- **Delegate.** Codex offers [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
  named `default`, `explorer` and `worker`. Give one explorer the ledger reader and
  another the operator view. Request file locations, counterexamples and unresolved
  assumptions. Wait for both before changing their shared input. Keep one claimed writer.
  In CLI, `/subagents` inspects child threads and `/agents` manages chats.
- **Check limits.** A project can define agents in `.codex/agents/*.toml` with
  `name`, `description` and `developer_instructions`. Custom names can shadow built-ins.
  Children inherit parent permissions, provider and MCP servers. A read-only instruction
  alone provides no isolation. Confirm the execution boundary when isolation is required.
  `agents.enabled` and `agents.max_concurrent_threads_per_session` control availability
  and concurrency. Each child spends tokens. Serialize independent investigation when
  capacity is exhausted. Preserve any outstanding requirement for a fresh reviewer.
  [Custom agents and inheritance](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)
- **Review.** [CLI review](https://learn.chatgpt.com/docs/code-review?surface=cli)
  can inspect the merge-base diff, all uncommitted changes including untracked files,
  a commit or a custom scope. [IDE](https://learn.chatgpt.com/docs/code-review?surface=ide)
  and [desktop](https://learn.chatgpt.com/docs/code-review?surface=app) offer branch and
  uncommitted review. A [GitHub review](https://learn.chatgpt.com/docs/third-party/github)
  posts externally and requires separate authorization. Match the diff to the ticket
  and verified patch. Keep `sstack verify`, [fresh reviewer duties](../../plugins/factory/agents/reviewer.md)
  and [finding settlement](../../plugins/factory/skills/loop/references/verify.md) distinct.
  If independence is unavailable, report it. Leave mandatory review open and repeat
  verification after a patch change.

## Permissions and hooks

[Local sandboxing](https://learn.chatgpt.com/docs/agent-approvals-security) constrains
where commands can write and whether they can reach the network. Check the effective
roots and connection policy before starting a build. [Permission profiles](https://learn.chatgpt.com/docs/permissions)
are beta. The legacy sandbox settings can take precedence over a default profile.
Profile domain rules need an active network proxy. [Command rules](https://learn.chatgpt.com/docs/agent-configuration/rules)
are experimental and cover commands outside the sandbox. None of these settings proves
that every write to kernel state passes through sstack.

Check `/permissions` for the approval policy and reviewer. With `on-request`, permitted
local work can proceed and other actions can require approval. [Auto-review](https://learn.chatgpt.com/docs/sandboxing/auto-review)
can assess eligible requests. With `never`, interactive requests are unavailable. A
host decision about a command cannot authorize a product change, release or merge.
Report a refusal, preserve the outstanding gate and continue only independent authorized work.

**No hooks are installed by the portable adapter.** Local Codex [discovers hooks](https://learn.chatgpt.com/docs/hooks)
from system, user, trusted project and enabled plugin sources. Projects can use
`.codex/hooks.json` or inline configuration. Inspect `/hooks` for source and current
trust. Non-managed definitions need review again when their hash changes. Managed
hooks follow policy. Matching command handlers can run concurrently, including duplicate
registrations. Each proposed use below requires an isolated trial.

| Event | Documented boundary | Candidate use or failure case |
| --- | --- | --- |
| [SessionStart](https://learn.chatgpt.com/docs/hooks#sessionstart) and [UserPromptSubmit](https://learn.chatgpt.com/docs/hooks#userpromptsubmit) | After root-session compaction, `SessionStart` with source `compact` can add context before the next model request, even mid-turn. `UserPromptSubmit` can add context at the next user prompt. | Compare both timings for a reminder to check `sstack assignment`. Keep untrusted ticket text out of instructions. |
| [PreToolUse](https://learn.chatgpt.com/docs/hooks#pretooluse), [PermissionRequest](https://learn.chatgpt.com/docs/hooks#permissionrequest), [PostToolUse](https://learn.chatgpt.com/docs/hooks#posttooluse) | An explicit pre-tool denial can block a covered call. Unsupported fields can let it proceed. Permission decisions and post-call observations have separate semantics. [Coverage](https://learn.chatgpt.com/docs/hooks#tool-coverage) includes shell, patch and model-initiated MCP calls. Direct app calls and hosted search fall outside it. | Test a refused edit and inspect actual disk state. A timeout or invalid reply can leave a gap. Preserve independent kernel checks. |
| [PreCompact](https://learn.chatgpt.com/docs/hooks#precompact) and [PostCompact](https://learn.chatgpt.com/docs/hooks#postcompact) | Both handle manual and automatic compaction. Both ignore plain `stdout` and support common JSON fields. | Observe compaction. In the [handoff trial](../watch/README.md), rebuild the brief from current state when the reminder arrives. |
| [SubagentStart](https://learn.chatgpt.com/docs/hooks#subagentstart), [SubagentStop](https://learn.chatgpt.com/docs/hooks#subagentstop), [Stop](https://learn.chatgpt.com/docs/hooks#stop) | A stop decision of `block` can initiate a continuation. | Bound retries, inspect `stop_hook_active` and check whether a job is already running. Record an unfinished review explicitly. |
| [Other lifecycle events](https://learn.chatgpt.com/docs/hooks) | `PreModelRequest` and `PostModelRequest` operate per request attempt. `Interrupt` and `SessionEnd` apply to the main thread. | Avoid logging private requests. An interrupt or missing end event gives no proof of worker exit. |

## Connections and distribution

[MCP](https://learn.chatgpt.com/docs/extend/mcp) connects external tools through configured
stdio processes or Streamable HTTP services. In CLI inspect `/mcp` and verify the selected
server, identity, read scope and a harmless lookup. An advertised tool can still lack
authentication or connectivity. Restrict allowed tools, apply exclusions and review
per-tool approval settings. [Project servers](https://learn.chatgpt.com/docs/non-interactive-mode#permissions-and-safety)
can execute outside the sandbox. Keep credentials out of the repository. If a tracker
is unavailable, preserve the known job ID and mark its state unknown. Avoid scheduling a
replacement until the original result is checked.

[Plugin packaging](https://developers.openai.com/plugins/build/plugins) supports root
`plugin.json`, `skills/`, optional `mcp.json` and assets. A Codex compatibility
manifest can live under `.codex-plugin/`. Desktop can read a repository marketplace
at `.agents/plugins/marketplace.json` and a legacy catalog at
`.claude-plugin/marketplace.json`. The installed copy may be cached. Recognizing a
catalog proves nothing about executing this project's Claude hooks or role prompts.
Inspect `/plugins` for overlapping installed copies. The portable path needs neither
a marketplace install nor an MCP connection.

## Recovery and release watch

CLI `/compact`, `/resume`, `/fork` and `/goal` manage conversation state. A [CLI goal](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
can hold up to 4,000 characters. [Persistent mode](https://learn.chatgpt.com/docs/long-running-work)
can change how a supported desktop model handles `/goal` and increase usage.
[Scheduled tasks](https://learn.chatgpt.com/docs/automations) can run separately.
After any transition, reload the ticket, recheck the claim and inspect
[progress](../../plugins/factory/references/progress.md) and
[recovery](../../plugins/factory/references/recovery.md). A second defect stays separate
unless it blocks the goal. A quiet terminal, completed chat or old brief grants no lease.

Static inspection can check paths, metadata and references. The
[assignment](../../tests/test_assignment.py), [claim](../../tests/test_claim_recovery.py)
and [review](../../tests/test_review.py) tests exercise kernel behavior in fixtures.
Live qualification belongs in a separate authorized checkout. Record the surface, build,
policy, adapter revision, actual skill path, actions, result and cost where observable.

| Watch for changes in the [changelog](https://learn.chatgpt.com/docs/changelog) and [CLI releases](https://github.com/openai/codex/releases) | Test before adoption |
| --- | --- |
| Skill listing, precedence and caching | Compare explicit and inferred selection from root and a nested folder. Add a duplicate, disabled skill and crowded catalog. Check the reference actually read. |
| Compaction, hooks and restarts | Interrupt with a second finding and a pending job. Test duplicate events and a changed or closed goal. Require a single owner, no repeated launch and the correct next check. |
| Reviewer identity, privileges and tool coverage | Deny a write, remove a reviewer and change the patch after verification. Confirm the refused action, open review and invalidated result independently. |
| Desktop, cloud and plugin boundaries | Repeat discovery with no local credentials or global installation. Report unavailable capabilities and retain failures. Record conclusions in the [watch log](../watch/README.md). |
