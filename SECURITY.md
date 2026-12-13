# Security Policy

## Reporting a vulnerability

Report privately through GitHub's private security advisories:

1. Open https://github.com/sbeeredd04/software-factory/security/advisories/new
   (the repository's Security tab, "Report a vulnerability").
2. Include the affected file or command, a reproduction, and the impact you see.

**Please do not open a public issue for a vulnerability.** If you are unsure whether something
is a vulnerability, report it privately anyway - a false alarm costs nothing.

What happens after you report:

- We acknowledge the report within 3 days.
- We assess impact and severity within 7 days and tell you the plan.
- Fixes are prioritized by severity. The advisory is published after a fix ships, with credit
  to you unless you prefer to remain anonymous.

## Supported versions

| Version | Supported |
| --- | --- |
| Default branch (`main`) | Yes |
| Latest tagged release | Yes |
| Older tagged releases | No |

Before the first tagged release, the default branch is the only supported version.

## Scope

In scope: the code this repository ships.

- The kernel CLI, `plugins/factory/bin/factory` and `plugins/factory/factory_cli/`.
- The hooks in `plugins/factory/hooks/hooks.json`: the PreToolUse guard, the SessionStart
  status line and the Stop hook.
- The permission profile that `factory setup` merges into `.claude/settings.json`
  (`plugins/factory/defaults.toml`).
- `plugins/factory-ship/bin/factory-ship-report`.
- The scripts under `scripts/` and the CI workflow.

Also in scope, with lower expected severity: prompt-injection-style weaknesses in shipped skill
and agent text. Skills and hooks are guidance for the agent, not a security boundary; text that
could still lead an agent into unsafe behaviour is a reportable issue.

Out of scope:

- Vulnerabilities in Claude Code itself: report them to Anthropic.
- Vulnerabilities in BMad Method or other third-party tools: report them upstream. This
  repository ships none of their code.
- Your own project's configuration and principles.
- Anything exploitable only through settings you deliberately changed to bypass the plugin's
  guarantees.

## How the plugins are designed to fail safe

- The kernel is standard-library Python (3.11 or later). It makes no model calls, sends no
  telemetry and opens no network connection of its own.
- The guard hook only denies. It never allows a command on its own and never asks the agent to
  have a person run a command.
- Setup writes only project settings, records every entry it adds in
  `.factory/installed.json`, and `factory uninstall` removes exactly those entries. It never
  writes user-level settings, `defaultMode` or `autoMode`.
- Frozen acceptance examples are locked by hash; the guard refuses edits to them and verify
  refuses a lock mismatch.
