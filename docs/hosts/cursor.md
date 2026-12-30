# Using sstack in Cursor

**29 December 2026 UTC · Local desktop · Live host behavior unverified**

Cursor [became Grok Build](https://forum.cursor.com/t/cursor-is-now-grok-build/179623) on
30 November. The target here is a local project in the desktop **Agents Window**.
[Cursor's skills reference](https://cursor.com/docs/context/skills) now leads to the
[Grok Build documentation](https://docs.grok.com/build/agents-window/skills).
The project can share one skills directory with Codex. Keep the kernel, its evidence
and the authority to act separate from the host's choice of skill.

## Start with a read

1. Use the [portable install](../../INSTALL.md) with the trusted
   [executable](../../plugins/factory/bin/sstack) and its kernel together. Check which
   copy the agent's PATH selects. The [start skill](../../plugins/factory/skills/start/SKILL.md)
   maps to `.agents/skills/sstack/SKILL.md`. Its 15 siblings use the `sstack-` prefix.
   Leave the ticket, host settings and plugin directories alone
   during discovery. In **Customize → Skills**, check the project source and look for
   duplicates. Open a new chat and select `/sstack` from the menu.
   [Discovery and invocation](https://docs.grok.com/build/agents-window/skills)
2. Try `/sstack What remains on ticket ride? Inspect only.` The useful evidence is the
   actual result of `sstack assignment` and `sstack assignment ride --session "$session"`
   in the intended checkout, using the current session label. A menu entry proves only
   discovery. Report any missing executable and end a status request with the status.
   [Assignment guide](../../plugins/factory/references/assignment.md)
3. For an authorized first setup use `sstack setup --portable`. Inspect `sstack doctor`
   for the `portable` profile, health and faults. On `profile_conflict`, preserve the
   existing Claude setup. [Setup and diagnostics](../../plugins/factory/factory_cli/setup.py)
4. For a continuation, match the goal, branch, revision, session claim, next check and
   outstanding jobs. Reconcile a portable brief with the current ticket. Follow the
   [normal claim and recovery process](../../plugins/factory/references/recovery.md)
   before writing. Keep a one-ticket request focused on its original ID. A fresh chat
   or a stopped worker confers no ownership. Only the [kernel](../ARCHITECTURE.md)
   records run state and verification.

This path adds no host hooks, custom subagents, MCP servers or approval rules.
Explicitly account for setup, claims, checkpoints, fresh review and the final verdict.
The [assignment tests](../../tests/test_assignment.py),
[checkout tests](../../tests/test_checkout_claims.py) and [review tests](../../tests/test_review.py)
exercise kernel decisions in temporary projects. They cannot establish which skill
the desktop selected, what it read or whether it enforced a tool decision.

## What gets loaded

| Mechanism | Documented behavior | Choice for sstack |
| --- | --- | --- |
| [Project and personal skills](https://docs.grok.com/build/agents-window/skills) | The editor searches `.agents/skills/` and `.cursor/skills/` at project and user scope. It also recognizes Claude and Codex skill directories. Category folders are transparent. A skills root inside a package scopes discovery to that subtree. | Use one repository-level copy. The reference gives no general tie-breaker for duplicate skill names. Inspect compatibility imports and plugin copies before relying on a name. |
| [Skill file](https://docs.grok.com/build/agents-window/skills) | YAML `name` must match the containing folder and use lowercase letters, digits and hyphens. `description` tells the agent when to choose it. Optional `paths` limits visibility. Resources under `references/`, `scripts/` and `assets/` can load on demand. | Keep the entry visible across the project. Check that a referenced step resolves in the installed copy. A prefix avoids collisions with built-ins such as `/loop`. |
| [Activation](https://docs.grok.com/build/agents-window/skills) | Context can select a skill. `disable-model-invocation: true` restricts it to explicit use. A slash selection attaches to one message. A Custom Mode keeps it active through a session. | Invoke explicitly for a reproducible trial. Recheck the assignment after a reset even if the same mode appears active. |
| [Commands](https://cursor.com/changelog/1-6) and [migration](https://docs.grok.com/build/agents-window/help/customization/skills) | A project prompt in `.cursor/commands/<name>.md` is selected with `/`. Migration gives commands explicit-only skills. It can also convert dynamic rules without globs or always-on scope. | Avoid a second command with the entry's name. Review a proposed migration separately. |
| [Rules and AGENTS.md](https://docs.grok.com/build/agents-window/rules) | The desktop expects `.cursor/rules/*.mdc`. `alwaysApply` wins, then matching `globs`, then a relevance `description`, otherwise manual `@` mention. Team rules take priority over project rules, then user rules. Nested `AGENTS.md` combines with parent instructions, with nearer guidance winning. | Keep durable local conventions here. Never infer a permission grant or a completed check from a rule. |

### Bundled skills

The [desktop inventory](https://docs.grok.com/build/agents-window/skills) names these
17 skills. This is a documentation snapshot. Inspect the actual menu on the target build.

| Built-ins | Application to a ticket |
| --- | --- |
| `/create-skill`, `/create-rule`, `/create-subagent`, `/create-hook`, `/migrate-to-skills`, `/update-cursor-settings` | Draft host configuration for review. Avoid changing a consumer's settings during installation. |
| `/review`, `/review-bugbot`, `/review-security`, `/cursor-blame` | Route a review, investigate bugs or security concerns, or trace an AI-authored change. Reproduce relevant findings against the current ticket. |
| `/automate`, `/autopilot`, `/loop`, `/split-to-prs` | Scheduling, PR follow-up, repetition and splitting work can introduce writers, costs or remote side effects. Keep them outside the local workflow pending authorization. |
| `/canvas`, `/sdk`, `/shell` | Interactive artifacts, SDK assistance and literal shell execution are separate capabilities. Keep reviewed decisions in the brief and use the normal tool approval path. |

## Planning, delegation and review

[Plan Mode](https://docs.grok.com/build/agents-window/agent/plan-mode) is available
through Shift+Tab. It supports exploration, questions and an editable plan. Plans default
to personal storage. Transfer accepted criteria and unresolved decisions into the ticket
before a handoff. Follow [the ticket's plan and approval steps](../../plugins/factory/skills/loop/references/plan.md)
even if the host offers to build immediately.

[Desktop subagents](https://docs.grok.com/build/agents-window/subagents) include
`explore` for code search and `browser` for browser work through MCP. A custom role lives
in `.cursor/agents/<name>.md` or the user equivalent. Its YAML can specify `name`,
`description`, `model`, `readonly` and `is_background`. Project definitions take priority
over user definitions, and Cursor definitions over compatible Claude or Grok definitions.
The parent may delegate by relevance or request `/name`. Children start with their own
context and normally share the checkout. A background launch returns before completion.
Keep the task ID for resumption and check the result before retrying.

For example, ask a fresh reader to trace every consumer of a changed refund event.
Give it the base, candidate revision, protected outcome and relevant paths. Keep one
writer and wait for the reader's evidence. A `readonly` role can investigate, but
filing a kernel finding changes state. Confirm tool access and independence before
assigning the [reviewer's full duties](../../plugins/factory/agents/reviewer.md).

| Review surface | What to check |
| --- | --- |
| [Agent Review](https://docs.grok.com/build/agents-window/agent/agent-review) | `/agent-review` requests a local review. The Source Control comparison uses the main branch. Verify the actual base against the ticket, especially on stacked changes. |
| [Bugbot](https://docs.grok.com/build/agents-window/bugbot) | PR review can be incremental. Check the reviewed commit and scope. A neutral result can mean findings, cancellation or an error. Project review guidance comes from `.cursor/BUGBOT.md` and applicable nested files. Ordinary project rules need explicit links. |
| [Kernel review](../../plugins/factory/skills/loop/references/verify.md) | Follow the verification brief. Report a missing independent review. Leave mandatory approvals and unresolved findings blocking. A self-check or an empty PR comment list cannot clear them. |

## Permissions and tool connections

[Desktop security](https://docs.grok.com/build/agents-window/agent/security) allows
ordinary workspace edits to land immediately. Configuration changes and shell or MCP
actions can require approval. Check the effective Run Mode. For an allowlist, team
controls win. Otherwise user and repository `.cursor/permissions.json` arrays combine
and replace the corresponding settings list. Terminal entries match prefixes. MCP
entries identify a server and tool. Classifier hints are advisory.
[Permission precedence](https://docs.grok.com/build/agents-window/reference/permissions)

Inspect the [sandbox policy](https://docs.grok.com/build/agents-window/reference/sandbox)
separately, including read boundaries, writable paths and network access. A blocked
test or unavailable linked worktree is an environmental gap. Preserve the refusal
and continue independent authorized work. Leave the sandbox and allowlists intact.

[Model Context Protocol](https://docs.grok.com/build/agents-window/mcp) servers can
come from `.cursor/mcp.json`, user configuration or plugins. The desktop supports
local stdio commands and URL-based SSE or Streamable HTTP. Tools can be available
even in Plan Mode. Check server identity, arguments and outgoing data before use.
A tracker lookup can supply a ticket reference. Keep the raw ticket local and send
no history or credentials to an unapproved service.

## Hook behavior to test before integration

[Native hooks](https://docs.grok.com/build/agents-window/hooks) use version 1 JSON
in `.cursor/hooks.json` or the user equivalent. Project command hooks run from the
trusted workspace root, exchanging JSON over standard streams. All matching sources
can run, including enterprise, team, project, user and plugin hooks. A denial wins
over a prompt, which wins over permission. Other fields can be overwritten by a
later response. Inventory every registration before enabling any side effect.

| Documented event | Consequence for a future adapter |
| --- | --- |
| [`sessionStart` and `sessionEnd`](https://docs.grok.com/build/agents-window/hooks) | The host does not wait for a blocking decision. A start hint could surface the ticket. Keep explicit ownership inspection and release. |
| [`preToolUse`](https://docs.grok.com/build/agents-window/hooks) | Use a real denial for a required stop. The host accepts `ask` here without enforcing it. Exercise `Shell`, `Write`, `Delete`, `Task` and MCP tool names separately. Post-tool success and failure events can inform diagnostics. |
| [`beforeShellExecution` and `beforeMCPExecution`](https://docs.grok.com/build/agents-window/hooks) | Permission hooks block malformed responses. Exit 2 blocks. Crashes, timeouts and other nonzero exits normally let the action proceed. Test `failClosed: true`, missing output and a missing registration separately. |
| [`preCompact` and `stop`](https://docs.grok.com/build/agents-window/hooks) | Compaction is observational. A stop response can schedule another prompt with `followup_message`. The default cap is five per script. Keep the kernel's attempt budget across resets and never equate a stop with verification. |

[Third-party imports](https://docs.grok.com/build/agents-window/reference/third-party-hooks)
can also load Claude settings and translate names such as `Bash` to `Shell` and
`Edit` to `Write`. That mapping leaves the [factory plugin hooks](../../plugins/factory/hooks/hooks.json)
unproven. Test the actual payload, paths, response, failure and duplicate registration.
Check the first turn after a restart for late loading. Missing coverage must remain visible.

## Distribution and other surfaces

The [manifest reference](https://docs.grok.com/build/agents-window/reference/plugins)
distinguishes a root `plugin.json` for portable Agent Plugins (skills and MCP) from
`.cursor-plugin/plugin.json` for the desktop's extended bundle. The latter requires
`name` and discovers `skills/`, `agents/`, `rules/`, `commands/`, `hooks/hooks.json`
and `mcp.json`. An explicit component path replaces its default search. Multi-plugin
repositories use `.cursor-plugin/marketplace.json`. No conversion of the Claude
marketplace or dependency checks is assumed.

For a future isolated trial, [local plugin discovery](https://docs.grok.com/build/agents-window/plugins)
uses a folder under `~/.cursor/plugins/local/` and a reload when policy permits.
External symlink targets are skipped. Keep publication, team distribution and
personal skill sync outside a local test.

| Surface | Difference to verify before extending support |
| --- | --- |
| [Legacy CLI](https://docs.grok.com/build/agents-window/customize-cursor) | Reads user skills and hooks but skips user subagents. Desktop discovery cannot establish CLI behavior. |
| [Terminal UI](https://docs.grok.com/build/features/skills-plugins-marketplaces) | Lists project `.grok/skills/`, enabled plugins, extra paths and personal roots. Do not assume the shared project directory loads here. Project hooks require separate trust. |
| [Hosted Cloud Agents](https://docs.grok.com/build/agents-window/hooks) | Early read-only turns can omit hooks. Session start and end and dedicated MCP events are absent on hosted VMs. Local user hooks stay local. [Self-hosted workers](https://docs.grok.com/build/agents-window/customize-cursor) have their own home directory and configuration. |
| [Shared agents](https://cursor.com/changelog/multiplayer-slack) | Team-owned sessions exclude personal skills. A change in who steers the agent calls for a fresh check of identity, authority and run ownership. |

## Next checks for the watch

At each [desktop release](https://cursor.com/changelog) or change to the references
above, record the build, surface, applicable policy, fixture revision and observed
result in the [watch](../watch/README.md). Use an isolated, authorized test project.

- Compare slash and implicit selection with a second same-named skill, an unrelated
  package and a missing reference. Record the file actually loaded and any ambiguity.
- Interrupt a one-ticket run with a second finding and a pending job. Resume in a
  fresh chat. Require the original goal, one owner, one job and the remaining check.
- Exercise a refused tool, late hook, duplicate hook, malformed response and timeout.
  Capture whether the action occurred. Reject any claimed enforcement without proof.
- Change the candidate after review. Check that an old verdict, neutral PR status or
  missing reader leaves the relevant gate open. Retain failed trials alongside passes.
