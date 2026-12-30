# Using sstack in Claude Code

Reviewed 29 December 2026 UTC against Anthropic’s documentation and the local sstack candidate.
The [release checkpoint](../watch/README.md) is [Claude Code 2.1.358](https://github.com/anthropics/claude-code/releases/tag/v2.1.358).
This is a source review. Live installation, hook delivery, agent dispatch and provider access
remain unverified for this candidate. Run host trials only in a separate, isolated consumer checkout.

**Start with `/factory:start <request>` in an approved, configured project.** For example,
`/factory:start reject a duplicate refund event and preserve the original audit entry`.
After interruption, inspect `factory assignment` and the named ticket before resuming.
Keep the [verification decision](../../plugins/factory/factory_cli/verify_run.py) in the kernel.
Claude’s bundled skills and advisor are optional.

## Install and check what loaded

1. For a local trial, use a disposable Git project without a remote, with Python 3.11+
   available as `python3`. Keep the local marketplace in a sibling folder. Review its
   [source paths](../../.claude-plugin/marketplace.json) and [hook commands](../../plugins/factory/hooks/hooks.json)
   before enabling it. The guard can run in every project in the chosen scope, even before setup.
2. In the consumer session, `/plugin marketplace add ../sf-sstack` registers that directory.
   Select `factory@software-factory` via `/plugin` and choose local scope for one project and user.
   Check the source and version to catch another marketplace with the same name.
   `/plugin install factory@software-factory` is the direct install form. A project setting
   can enable a plugin without downloading it for every clone. Check the install summary and
   use `/reload-plugins` or a new session for pending changes.
   [Marketplace sources and scopes](https://code.claude.com/docs/en/discover-plugins)
3. Check `/status` for the host version and model, `/skills` for `factory:start` and its source,
   `/hooks` for all four registrations, `/permissions` for effective rules and `/mcp` for connections.
   Inspect `factory status` in Claude’s Bash tool to confirm the executable resolves.
   A missing command warrants checking plugin status and load errors before continuing.
   [Claude Code commands](https://code.claude.com/docs/en/commands)
4. For an authorized fresh Claude setup, [`/factory:setup`](../../plugins/factory/skills/setup/SKILL.md)
   creates project state, records checks, merges shared settings and makes a local setup commit.
   Confirm `factory doctor` reports `healthy`, inspect the commit and check `factory assignment`.
   Verify hook execution separately. A local plugin install still allows setup to change shared files.

If `factory doctor` reports `profile` as `portable`, the [kernel](../../plugins/factory/factory_cli/setup.py)
preserves that profile on repeat setup. Its health check skips Claude settings drift.
Inspect permissions and hook delivery independently in that checkout.

**Check the marketplace source before sharing any setup commit.** The
[setup default](../../plugins/factory/factory_cli/setup.py) and
[settings merge](../../plugins/factory/factory_cli/settings.py) add a GitHub marketplace when
the project lacks that entry. They also add the core to `enabledPlugins` when absent.
A local test copy and this default can resolve to different revisions. Keep the trial local.
The [install guide](../../INSTALL.md) covers maintenance and removal.

### What the host discovers

The [plugin layout](https://code.claude.com/docs/en/plugins-reference) puts metadata in
`.claude-plugin/plugin.json`, with sibling `skills/<name>/SKILL.md`, `agents/*.md`,
`hooks/hooks.json` and `bin/`. Claude Code adds enabled plugin executables to the Bash tool’s
`PATH`. This directory makes the core ineligible for installation in Cowork and claude.ai.
The [sstack executable](../../plugins/factory/bin/sstack) runs the same kernel as `factory`.
The [shipped profile](../../plugins/factory/defaults.toml) allows `Bash(factory *)`.
A command starting with `sstack` needs its own permission evaluation.

Claude [namespaces plugin skills](https://code.claude.com/docs/en/skills) as
`/plugin-name:skill-name`. Project skills in `.claude/skills/` and older Markdown commands
in `.claude/commands/` can coexist with them. Descriptions help Claude select a skill.
Use the explicit name to test routing. The [local skill inventory](../../README.md) includes
`/factory:intake`, `/factory:principles`, `/factory:loop`, `/factory:stack` and `/factory:improve`.
[Help and audit](../ARCHITECTURE.md) await sign-off. The optional modules declare
`factory` in their plugin dependencies. Examples include `/factory-design:unslop`,
`/factory-ship:check` and `/factory-bugs:report`. The extra
[`factory-module.json`](../../plugins/factory/factory-module.json) supports kernel checks.

## Where bundled skills help

Anthropic marks these 26 entries **Skill** in the [command reference](https://code.claude.com/docs/en/commands#all-commands).
A bundled skill gives Claude a prompt and can trigger real actions. Check `/skills` and `/help`
in the target session. The account, provider, interface, feature flags, `disableBundledSkills`
and `skillOverrides` affect availability. [Bundled skill controls](https://code.claude.com/docs/en/skills#bundled-skills)

| Claude Code skill | Use with sstack |
| --- | --- |
| `/doctor` (alias `/checkup`), `/debug` | Diagnose discovery or settings failures. Keep debug logs local. Use `factory doctor` for project state. |
| `/run`, `/verify`, `/run-skill-generator` | Observe the running app against a ticket example. Save a reproducible check for `factory verify`. Review generated recipes before sharing. |
| `/claude-in-chrome` | Reproduce a browser symptom in an approved test account. Record the observed result and protect session data. |
| `/code-review` (alias `/review`), `/eval-builder` | Look for missed bugs on the ticket diff or evaluate review quality on earlier defects. Reproduce findings. Fixes, public comments and cloud review need separate scope. |
| `/simplify` | Apply cleanup during the build phase only. Inspect the diff and rerun checks after edits. |
| `/batch` | Can spawn writers in several worktrees and open pull requests. Keep it out of an active ticket until ownership and publication controls are tested. |
| `/loop` (alias `/proactive`) | For an authorized temporary watch, use an explicit observation such as `/loop 10m report the state of job replay-ride without restarting it`. Keep ticket execution in `/factory:loop`. |
| `/ship`, `/steward` (alias `/ship:steward`) | Both can push changes. Avoid competing with the kernel’s integration path. Use `/factory-ship:check` for a readiness assessment when installed. |
| `/update-config`, `/fewer-permission-prompts`, `/claude-approvals` | Review settings, transcript-derived allow rules or classifier policies only under explicit scope. Keep permission changes separate from delivery. |
| `/claude-api`, `/workflow-authoring` | Consult for API projects or a proposed dynamic workflow. Test with fixtures and preserve the same ticket, evidence and budget rules. |
| `/artifact-capabilities`, `/artifact-diagramming`, `/dataviz` | Plan a dependency diagram or a chart of accepted outcomes. Use reviewed data and retain the underlying measurements. |
| `/design`, `/design-sync`, `/motion`, `/slides`, `/whiteboard` | Optional visual work. Some surfaces publish artifacts or synchronize project assets. Confirm destination and sharing authority before use. |

One important collision involves [app verification](https://code.claude.com/docs/en/skills#run-and-verify-your-app).
Claude can write `.claude/skills/verify/SKILL.md`, replacing the bundled `/verify` at the root.
The generator can commit a launch recipe. Review any generated files for environment details
and unexpected edits. A successful demonstration contributes evidence. The kernel still compares
the candidate with its base and checks protected behavior.

## Advisor and independent review

**Defer advisor integration.** [`/advisor`](https://code.claude.com/docs/en/advisor) is a
configuration command. The [advisor tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/advisor-tool)
runs server-side when Claude chooses to consult another model. That model receives the full
conversation, including tool calls and results. Usage adds cost or consumes plan limits.
Subagents can inherit the setting. A private ticket or tool result can therefore reach a
second model even if the operator never asks for a review.

On supported accounts, `/advisor` opens a picker, `/advisor opus` normally saves a user default
in `advisorModel`, and `--advisor` overrides it for one launch. Check provider, model pairing,
allowlists and billing consent. `/advisor off` turns it off. The
[environment control](https://code.claude.com/docs/en/env-vars) `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`
disables the command and ignores the setting and flag. sstack sets none of these controls.

Anthropic [deprecated advisor in Claude Code](https://code.claude.com/docs/en/advisor).
Default shutoff is **5 January 2027 UTC** for subscriptions and Console accounts,
**20 January** for Enterprise billed through AWS Marketplace, and **20 January** on
Claude Platform on AWS and Anthropic-managed Claude Models on Google Cloud with version
2.1.353 or later. Earlier clients on those two platforms need manual opt-out.
Test any successor against a fresh reviewer and a no-review baseline, measuring escaped bugs,
unnecessary changes, time, cost and data disclosed. [Watch decision](../watch/README.md)

### Agents and permissions

Claude’s [built-in subagents](https://code.claude.com/docs/en/sub-agents) include `Explore`
for locating readers, `Plan` for considering designs and `general-purpose` for delegated work.
Explore and Plan skip project instructions and the Git snapshot at startup. Supply the relevant
constraints explicitly. Both can have Bash and MCP access. Confirm the actual agent selected.
Use the scoped mention `@agent-factory:reviewer` to target the plugin reviewer when review is due.

The [five plugin roles](../../plugins/factory/agents/) have separate jobs. `stand-in` checks
guesses against intent, `ahead` suggests possible work, `limits` lists new restrictions,
`verifier` offers a second read and `reviewer` tests defects. Each lists Bash.
Plugin agents ignore frontmatter `permissionMode`, `hooks` and `mcpServers`.
A read-only instruction alone cannot enforce isolation. If required, verify independent
filesystem and network restrictions and a permitted path for filing findings. Report any
missing review and hold work that requires it.

After a kernel pass, give a fresh reviewer the ticket, branch, base revision, tier and assigned
part from the [start workflow](../../plugins/factory/skills/start/SKILL.md). The reviewer uses
`factory finding add` and `factory finding done`. The builder runs `factory review`.
The [finding logic](../../plugins/factory/factory_cli/findings.py) rejects a prior claimant’s
session label. It cannot authenticate authorship. The [review comparison](../../plugins/factory/factory_cli/review.py)
tests reproduced faults against the base. Preserve open blockers and rerun verification after fixes.

## Context, hooks and recovery

Check `/context all` for loaded instructions and `/memory` for saved notes. By default, applicable
`CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` can suppress direct `AGENTS.md` discovery.
Direct support starts in 2.1.277. This repository’s [pointer](../../CLAUDE.md) uses a prose link,
so read [AGENTS.md](../../AGENTS.md) explicitly. An `@AGENTS.md` import can include it directly.
[Project instructions and auto memory](https://code.claude.com/docs/en/memory)

`/compact` summarizes, `/clear` starts a new conversation and `/resume` reopens one.
[Compaction retains only a bounded set of skill text](https://code.claude.com/docs/en/skills).
The skill placeholder `${CLAUDE_SESSION_ID}` and the
[Bash variable](https://code.claude.com/docs/en/env-vars) `CLAUDE_CODE_SESSION_ID` have different
names. Compare the latter with hook `session_id` after a reset. Inspect
`factory assignment ride --session "$session"` with the actual claimant label. Recheck
ownership, goal, revision, remaining tests and job results before the next edit.
A [portable brief](../../plugins/factory/references/assignment.md) conveys reviewed facts.
Resume edits only with a current claim and permission for the action.

The [four registered hooks](../../plugins/factory/hooks/hooks.json) resolve the kernel through
`${CLAUDE_PLUGIN_ROOT}`. Check their behavior against [Anthropic’s hook contract](https://code.claude.com/docs/en/hooks).

| Event | Expected local effect | What to test in isolation |
| --- | --- | --- |
| [SessionStart](../../plugins/factory/factory_cli/project.py) | `factory status --hook` supplies `additionalContext` with status and recovery hints | A fresh clone discovers a brief without inheriting a claim. |
| [PreToolUse](../../plugins/factory/factory_cli/guard.py) | `factory guard` can deny Write, Edit, MultiEdit, NotebookEdit and Bash actions | A protected edit is denied. Unmatched tools and internal errors can leave this guard silent. |
| [PreCompact](../../plugins/factory/factory_cli/resume.py) | `factory checkpoint --hook` emits resume material and can commit unattended work in progress | Check that the summary preserves the goal and next check. Claude truncates instructions above 10,000 characters per hook. |
| [Stop](../../plugins/factory/factory_cli/stop.py) | `factory stop` charges fuel, checkpoints unattended work and can block a stop for pending work | Test repeated delivery, `stop_hook_active`, missing task data and a spent budget. A killed worker may never reach Stop. |

### Settings and unattended operation

[Shared settings](https://code.claude.com/docs/en/settings) live in `.claude/settings.json`.
Local overrides use `.claude/settings.local.json`. Inspect user and managed policy too.
[Permission rules](https://code.claude.com/docs/en/permissions) check deny, ask, then allow.
Skill `allowed-tools` can grant temporary access. A project rule allowing a Git command does
not supply owner authorization. Verify [standing authority](../../plugins/factory/factory_cli/authority.py)
and server-side protections independently. Managed hook restrictions or disabled hooks can
leave a configured project without its guards.

The core ships no MCP server. [Project MCP servers](https://code.claude.com/docs/en/mcp#project-scope)
in `.mcp.json` normally prompt in interactive sessions. Review tools, credentials and destinations.
Treat responses as untrusted data. Claude’s [non-interactive mode](https://code.claude.com/docs/en/headless)
can run project hooks and connect servers without a trust dialog. The documented future switch
to `--bare` by default would skip automatic discovery. Both cases need an isolated test.

The [waker](../../plugins/factory/factory_cli/waker.py) depends on discovery, a fixed session UUID,
auto mode, `--permission-prompts none` and JSON results. Unanswered approvals are denied.
Its [turn and cost limits](https://code.claude.com/docs/en/cli-reference) and the kernel’s
[transcript estimates](../../plugins/factory/factory_cli/fuel.py) use different inputs.
Check actual usage separately. Avoid assuming another host provides these events or identifiers.

## Next release checks

Recheck the [changelog](https://code.claude.com/docs/en/changelog) and linked references for
skill reclassification, advisor shutoff, plugin dependencies, session identity and headless defaults.
In a disposable checkout, record version, scope, loaded files and observable hook effects.
Test a skipped hook, a denied reviewer, a duplicate event and interruption during a pending job.
Require one writer, no duplicate job, no stale pass and accurate reporting of missing gates.
Keep changes proposed through [sstack improve](../../plugins/factory/skills/improve/references/trial.md)
until the trial passes and the owner authorizes adoption.
