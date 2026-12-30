# sstack watch

What changed in the tools that run our agents, what it means for delivery, and what we
would test before changing sstack. The [changelog](../../CHANGELOG.md) records changes
to sstack itself. This log records decisions about the surrounding tools.

## 29 December 2026 · Which hosts can run sstack?

**Decision.** Keep the Claude Code plugin. For attended local work, Codex and Cursor
share [project skills](../hosts/README.md) in `.agents/skills/`. The portable install
adds no hooks, agents or permissions. The kernel owns verification on all three hosts.
Live behavior remains unverified for this candidate.

| Host and entry | Watch for changes | Check in an isolated project |
| --- | --- | --- |
| [Claude Code](../hosts/claude.md) · `/factory:start` | [Headless defaults](https://code.claude.com/docs/en/headless) and [hook delivery](https://code.claude.com/docs/en/hooks). The planned default switch to `--bare` skips automatic discovery. | Confirm the intended plugin loads and all [four hooks](../../plugins/factory/hooks/hooks.json) run. Check that a refused edit leaves the file intact. |
| [Codex CLI or IDE](../hosts/codex.md) · `$sstack` | [Skill discovery](https://learn.chatgpt.com/docs/build-skills) and compaction events. | Add a same-named skill. Check the selected file from a nested folder and resume with a job pending. Require one owner and no repeat launch. |
| [Cursor desktop](../hosts/cursor.md) · `/sstack` | [Agents Window skills](https://docs.grok.com/build/agents-window/skills) and [hook failure behavior](https://docs.grok.com/build/agents-window/hooks). | Check the project source after restart. Before relying on a hook, test a timeout and a malformed reply separately and record whether the action ran. |

The [release reader](../../scripts/watch.py) checks stable GitHub releases for Claude Code
and Codex only, on request. Review the [Cursor changelog](https://cursor.com/changelog)
and all three hosts’ documentation manually.

**Correction to the 28 December handoff trial.** Codex ignores plain `stdout` from
[`PreCompact`](https://learn.chatgpt.com/docs/hooks#precompact) and
[`PostCompact`](https://learn.chatgpt.com/docs/hooks#postcompact). Test a reminder to
recheck `sstack assignment` through [`SessionStart`](https://learn.chatgpt.com/docs/hooks#sessionstart)
with source `compact`. In a root session this can reach the very next model request,
even mid-turn. Compare with a reminder at the next user prompt via
[`UserPromptSubmit`](https://learn.chatgpt.com/docs/hooks#userpromptsubmit).
Keep the rejection criteria below. Neither hook is installed by sstack on Codex.

## 28 December 2026 · What belongs in a handoff?

Suppose an agent finds a second defect while working on the first. The conversation gets
shortened and the next step fixes the second defect. We have lost the original assignment
even though every command succeeded.

**Candidate for a trial.** [Codex hooks](https://developers.openai.com/codex/hooks/)
include events before and after compaction. Test whether restoring a short record of the
selected ticket, remaining acceptance check and current blocker keeps the next action on
task. A second discovery stays in the findings log unless it blocks the goal or needs
urgent attention. Match by ticket and revision so a stale record cannot revive closed work.

**What could go wrong.** Codex can run the same hook twice when two sources register it.
Inventory project and plugin hooks before any trial. Compare with a plain restart from
the ticket. Include a completed ticket, a changed goal and a duplicated event. Reject the
change on any duplicate write or revived ticket. Measure the time to a verified handoff
and the fraction of handoffs that resume the correct work. No hook is installed here.

## 28 December 2026 · A second opinion with an expiry date

**Decision to defer.** The [Claude Code advisor documentation](https://code.claude.com/docs/en/advisor)
marks the tool deprecated. It sends the conversation, including tool calls and results,
to another model. The stated end date for subscriptions and Console accounts is 5 January
2027 UTC, with 20 January for Enterprise billed through AWS Marketplace. The documentation
lists 20 January for Claude Platform on AWS and Anthropic-managed Claude Models on Google
Cloud with Claude Code 2.1.353 or later. Older versions there require a manual opt-out.

The engineering question survives the command. When does a fresh review catch a mistake
that would otherwise ship? Keep the normal verification path usable without an advisor.
For any replacement compare a fresh reviewer with the same workflow without one. Count
escaped mistakes, unnecessary changes, review time and cost. Record what leaves the
project. A tool that needs broader access requires its own authorization.

## 24 and 23 December 2026 · Release checkpoints

The first manual check on 28 December found both stable release tags and no later
stable release in the returned pages.

| Project | Last reviewed release | Next review |
| --- | --- | --- |
| Claude Code | [2.1.358](https://github.com/anthropics/claude-code/releases/tag/v2.1.358) · 24 Dec | Check the [changelog](https://code.claude.com/docs/en/changelog) for retirements as well as additions. |
| Codex | [0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) · 23 Dec | Compare changes to hooks and skill loading against the handoff trial. |

## How to maintain this log

From the repository root, the first command prints the offline checkpoints. The second
requests public GitHub release metadata for the two projects. It sends no project data.

```sh
python3 scripts/watch.py
python3 scripts/watch.py --refresh
```

The [reader](../../scripts/watch.py) looks back up to five pages of 20 entries per project.
It skips drafts and prereleases. It reports stable releases published after the checkpoint
and groups them by keywords. A tag can cover several topics. A successful read returns
`checked` and exits 0. A gap, rate limit or failed source returns `partial` and exits 1.
Inspect that source manually before advancing its checkpoint. Documentation changes
can appear without a new release. Check the linked documentation separately.

For each material change, date the entry, link the official source, state who is affected
and explain whether to defer, test, adopt or retire something. A release note can suggest
a [trial for sstack improve](../../plugins/factory/skills/improve/references/trial.md).
Record the result and rollback condition here after review. Advance the tag and UTC time
in the script only when the intervening releases have been reviewed. A refresh never
writes this log, runs a release command, enables an integration or publishes a message.
