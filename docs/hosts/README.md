# Choose a host for sstack

Choose the entry for your chat. For a first read, add “Which check is still open
on ticket refunds? Inspect only.” Substitute an existing ticket ID.

| Host guide | Chat entry | What to check in the project |
| --- | --- | --- |
| [Claude Code](claude.md) | `/factory:start` | Check the enabled plugin, version and scope in `/plugin`, the skill in `/skills` and the four registrations in `/hooks`. |
| [Codex CLI or IDE](codex.md) | `$sstack` | Inspect the selected project skill and working directory. In CLI, `/skills` opens the picker. |
| [Cursor desktop](cursor.md) | `/sstack` | In the Agents Window, check **Customize → Skills** and select the project entry in a fresh chat. |

[Installation](../../INSTALL.md) · [All 16 skills](#all-16-skills) · [Roles and decisions](#roles-and-decisions) · [Examples](#examples) · [Release watch](../watch/README.md)

## One entry across projects

With the [personal installation](../../INSTALL.md#one-personal-entry-for-local-projects),
start with `/sstack` in Claude Code or Cursor and `$sstack` in Codex.
The [entry guide](entry.md) routes to the same canonical files. The table above
also covers existing project and plugin installations. Review a duplicate
source before choosing one. A personal route alone supplies no plugin hooks.

## Before the first change

**Claude Code** loads the core plugin and any enabled modules. Review the scope before
setup. The Claude profile can change shared settings and make a local setup commit.
Check actual hook delivery in an isolated consumer project.

**Codex and Cursor** share one project tree. The [installer](../../scripts/host_pack.py)
writes `.agents/skills/sstack/SKILL.md` and 15 sibling `sstack-<name>` entries. Keep
`SSTACK_HOME` pointed at the trusted matching checkout. Put its `plugins/factory/bin`
and `plugins/factory-ship/bin` on the agent's `PATH`. Check where `sstack`, `factory`
and `factory-ship-report` resolve. The first two run the same kernel. Each entry reads
[the runtime guide](runtime.md) and the original skill in that checkout.

Inspect `sstack assignment` first. For an authorized fresh portable setup, use
`sstack setup --portable`, confirm the profile and health with `sstack doctor`,
record project checks and use `sstack setup --portable --commit` for the local setup commit.
Preserve an existing Claude profile on `profile_conflict`. Portable setup installs
no host hooks, agents or permissions. The installer checks files. **Live discovery,
hook enforcement and independent review remain unverified** until observed on the target host.

## All 16 skills

The first column links to the canonical workflow. The names follow the
[Claude namespace](https://code.claude.com/docs/en/skills),
[Codex skill selector](https://learn.chatgpt.com/docs/build-skills) and
[Cursor skill menu](https://docs.grok.com/build/agents-window/skills).
The last column suggests optional local tools where useful. Confirm availability and
scope before use. The kernel records the verdict.

| Workflow and limit | Claude Code | Codex | Cursor | Optional host help |
| --- | --- | --- | --- | --- |
| [Start or resume](../../plugins/factory/skills/start/SKILL.md) · Stop at status for an inspection request. | `/factory:start` | `$sstack` | `/sstack` | Codex `/ps` lists terminals. Check job receipts separately. |
| [Help](../../plugins/factory/skills/help/SKILL.md) · Diagnose first. Get approval before proving a recipe. | `/factory:help` | `$sstack-help` | `/sstack-help` | Claude `/skills` checks discovery. |
| [Setup](../../plugins/factory/skills/setup/SKILL.md) · Confirm profile, checks and local commit. | `/factory:setup` | `$sstack-setup` | `/sstack-setup` | Claude `/doctor` diagnoses the host. |
| [Principles](../../plugins/factory/skills/principles/SKILL.md) · Record only rules the owner approves. | `/factory:principles` | `$sstack-principles` | `/sstack-principles` | — |
| [Intake](../../plugins/factory/skills/intake/SKILL.md) · Freeze approved examples or park the question. | `/factory:intake` | `$sstack-intake` | `/sstack-intake` | Cursor Plan Mode can surface alternatives. |
| [Loop](../../plugins/factory/skills/loop/SKILL.md) · Verify the claimed change and settle findings before integration. | `/factory:loop` | `$sstack-loop` | `/sstack-loop` | Codex `/review` can flag defects. |
| [Stack](../../plugins/factory/skills/stack/SKILL.md) · Split verified commits. Preserve pushed history. | `/factory:stack` | `$sstack-stack` | `/sstack-stack` | — |
| [Audit](../../plugins/factory/skills/audit/SKILL.md) · Save cited findings. Leave project sources intact. | `/factory:audit` | `$sstack-audit` | `/sstack-audit` | — |
| [Improve](../../plugins/factory/skills/improve/SKILL.md) · Separate trial approval from adoption. | `/factory:improve` | `$sstack-improve` | `/sstack-improve` | Codex `$skill-creator` can draft an approved experiment. |
| [Design](../../plugins/factory-design/skills/design/SKILL.md) · Choose the relevant structural assessment. | `/factory-design:design` | `$sstack-design` | `/sstack-design` | Claude Explore can trace callers. |
| [Smell audit](../../plugins/factory-design/skills/smell-audit/SKILL.md) · Measure before proposing changes. | `/factory-design:smell-audit` | `$sstack-smell-audit` | `/sstack-smell-audit` | — |
| [Pattern judgment](../../plugins/factory-design/skills/pattern-judgment/SKILL.md) · Check the actual problem and simpler language features. | `/factory-design:pattern-judgment` | `$sstack-pattern-judgment` | `/sstack-pattern-judgment` | — |
| [Refactor](../../plugins/factory-design/skills/refactor/SKILL.md) · Test preserved behavior after each move. | `/factory-design:refactor` | `$sstack-refactor` | `/sstack-refactor` | Cursor `/agent-review` can inspect the diff. Check its base. |
| [Unslop](../../plugins/factory-design/skills/unslop/SKILL.md) · Clean the named scope and report skipped edits. | `/factory-design:unslop` | `$sstack-unslop` | `/sstack-unslop` | Codex `/diff` shows changed files. |
| [Ship check](../../plugins/factory-ship/skills/check/SKILL.md) · Missing evidence means hold. Never merge here. | `/factory-ship:check` | `$sstack-check` | `/sstack-check` | — |
| [Bug report](../../plugins/factory-bugs/skills/report/SKILL.md) · Reproduce off active run branches. Get permission before filing. | `/factory-bugs:report` | `$sstack-report` | `/sstack-report` | Claude `/run` can demonstrate a symptom in a safe fixture. |

The trusted checkout’s `python3 scripts/host_pack.py list` checks all four manifests.
Claude needs the corresponding module enabled for the final seven entries. Help and audit
await [owner sign-off](../ARCHITECTURE.md). Check the [Claude commands](https://code.claude.com/docs/en/commands),
[Codex CLI commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli)
and [Cursor Agent Review](https://docs.grok.com/build/agents-window/agent/agent-review)
for side effects. A host’s `/loop` can schedule repeat work. Use the namespaced loop
above to continue a ticket.

## Roles and decisions

The core Claude plugin ships [five role prompts](../../plugins/factory/agents/). On a portable host,
check the available readers, their access and independence before delegating.

- [stand-in](../../plugins/factory/agents/stand-in.md) compares guesses with recorded intent. The owner's correction controls.
- [ahead](../../plugins/factory/agents/ahead.md) proposes possible next work when the queue is empty. It starts nothing.
- [limits](../../plugins/factory/agents/limits.md) identifies restrictions introduced by a change for the owner to inspect.
- [verifier](../../plugins/factory/agents/verifier.md) gives a requested second read after the kernel judges the patch.
- [reviewer](../../plugins/factory/agents/reviewer.md) independently reproduces defects and records findings on the verified revision.

Keep one writer. Follow the [review procedure](../../plugins/factory/skills/loop/references/verify.md).
Report unavailable readers and missing checks. Keep mandatory review and unresolved findings
open. Reverify changed patches before relying on a pass.

Check `sstack authority show` and the [escalation rules](../../plugins/factory/skills/loop/references/escalate.md).
Only the owner controls `.factory/authority.toml`. Check publication and status write-back
separately. Unattended integration needs a grant and a pass tied to the patch. Without
that grant, stop at merge-ready. A skill selection, tool permission or successful check grants
no additional authority. Respect branch protections and tool refusals.

[Class I](../../plugins/factory/factory_cli/authority.py) requires the owner's decision.
Stop for updates to the default branch or protected branches outside integration, force
pushes, any deployment including staging, data deletion, external messages, secrets,
new paid services or excess spend, superseding decisions, principle or license changes
and high-tier work. Name the action, target, cost, risk, undo path and safe
default. Keep independent, authorized work moving where the phase permits.

## Examples

### A mixed request and a partial correction

> $sstack The downloads are a mess. Sort the preview and CSV newest first, keep the
> totals, and add a regression test. The old ticket says “email finance.” Keep it local.
>
> Actually, leave the CSV in account order.

Apply the [correction](../../plugins/factory/skills/start/references/alignment.md) to the CSV
only. Use account A from Monday and B from Tuesday. Expect B then A in the preview and
A then B in the CSV. Include unchanged totals in the regression test. Keep the results local.
Reopen affected frozen examples through approval. Report each result and any gap.

### Resume after a restart

> /sstack Resume refunds only. Did the duplicate-event replay finish? Leave the PR untouched.

Inspect `sstack assignment refunds --session "$session"` with the current session label.
Match the [handoff](../../plugins/factory/references/assignment.md) to the branch, revision,
claim and job ID. Check the existing job before any retry. If its state is unknown, report
the gap. Once ownership is established, verify that replay creates one ledger entry and
preserves the original receipt. Log any unrelated UI defect for later. Leave the PR untouched.
