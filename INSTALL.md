# Install

This page is for people and for agents. An agent installing the factory follows the steps in
order and reports each result.

## Requirements

- Claude Code with plugin support.
- Python 3.11 or later on `PATH` as `python3`. The kernel CLI uses the standard library only.
- git, and a git repository for the project.
- `gh`, only for the pull-request steps (integrate, `factory:stack`, `factory-ship`,
  `factory-bugs`).

## Install

Inside Claude Code, at the root of the project:

```text
/plugin marketplace add sbeeredd04/software-factory
/plugin install factory@software-factory
/plugin install factory-design@software-factory
```

Optional modules:

```text
/plugin install factory-ship@software-factory
/plugin install factory-bugs@software-factory
```

From a terminal, the same steps with project scope, so everyone who clones the project gets the
same plugins:

```bash
claude plugin marketplace add sbeeredd04/software-factory --scope project
claude plugin install factory@software-factory --scope project
claude plugin install factory-design@software-factory --scope project
```

Each module declares `factory` as a dependency. Then, in Claude Code:

```text
/factory:setup
```

Setup ends with one local commit of its own files on your current branch
(`chore(factory): set up`). It is never pushed: push it, or let your first pull request carry it.

What each plugin adds:

- `factory`: the kernel CLI (`bin/factory`, on the agent's `PATH` while the plugin is
  enabled), the core skills, the verifier, reviewer, limits and stand-in agents, and four
  hooks.
- `factory-design`: design review and code-slop cleanup. With it installed, the loop runs
  `factory-design:unslop` on each change before verify.
- `factory-ship`: says ship or hold for a change, with evidence.
- `factory-bugs`: turns a bug report into a reproducible issue with a failing check.

## What setup changes

`/factory:setup` runs `factory setup`. It is safe to run again; it only adds what is missing.

- **Creates `.factory/`** in the project:
  - `overrides.toml`, the project's settings. Setup creates it once and never rewrites it. It names
    the branch the repository starts from when that is not `main`; setup says which one it took and
    how to change it.
  - `intent/log.jsonl`, the append-only intent record: specs, principles, decisions and
    lessons. `intent/INTENT.md` is rendered from it by `factory intent render`.
  - `tickets/` and `runs/` for tickets and run records, and `cache/`.
  - `installed.json`, which records exactly what setup added to the settings.
  - A `.gitignore` for run records and locks, the cache and autopilot's state. Everything else that
    setup creates in `.factory/` is committed.
- **Merges into `.claude/settings.json`** (project settings, not user settings):
  - `permissions.allow`: narrow rules for routine git and gh commands, the `factory` CLI, and
    the test and lint commands recorded under `[checks]` with `factory config set-checks`.
  - `permissions.deny`: force pushes, pushes to the default branch, admin merges, bare
    shells, `git reset --hard`, `git clean -f`, `rm -rf` on root, home or parent paths, the
    `claude`, `codex` and `cursor-agent` CLIs, and reads of `.env` files and keys.
  - `extraKnownMarketplaces` and `enabledPlugins`, so everyone who clones the project gets
    the same plugins.
- **It never removes** existing settings entries, never writes `defaultMode` or `autoMode`,
  and never writes user-level settings. Doctor prints recommendations for user-level settings
  instead.

The hooks, active while the plugin is enabled:

- **PreToolUse guard:** denies destructive commands and edits to frozen acceptance examples.
  It only denies; it never asks.
- **SessionStart status line:** one line with the run summary. Once the intent record has
  entries, it ends with "Read .factory/intent/INTENT.md before changing behaviour."
- **Stop:** keeps the session from ending while background work is still running or a run it works
  on is not finished. A question asked before the first edit may end the turn.
- **PreCompact:** puts where the open runs stand into the summary; in an unattended session it
  commits the work so far first.

To check the project later, run `/factory:setup` again or ask Claude Code to run
`factory doctor`.

## Update

Each plugin carries a version in its `plugin.json`. Claude Code installs a new copy when that
version changes. Refresh the marketplace, then update each plugin:

```bash
claude plugin marketplace update software-factory
claude plugin update factory@software-factory --scope project
claude plugin update factory-design@software-factory --scope project
```

The new version loads in the next session.

After an update, run `/factory:setup` once: doctor reports a `version_mismatch` until
`installed.json` records the new core version, and repair fixes it.

## Uninstall

1. In Claude Code, ask it to run `factory uninstall`. This removes exactly the entries setup
   recorded in `.factory/installed.json` from `.claude/settings.json`. It keeps
   `.factory/`, so the intent record, tickets and run history stay.
2. Remove the plugins, modules first:

```bash
claude plugin uninstall factory-design@software-factory --scope project
claude plugin uninstall factory@software-factory --scope project
```

3. Delete `.factory/` yourself if you no longer want the intent record and run history.

Run step 1 before step 2: once the plugin is removed, the `factory` command is gone.

## Troubleshooting

- **`factory: command not found`.** The `factory` plugin is not enabled in this session. Check
  `/plugin`, then start a new session.
- **Doctor reports faults.** Run `/factory:setup`; it repairs what it can and names what is
  left.
- **A command is denied.** The guard or the permission profile blocked it on purpose. The
  agent reports what was blocked; nothing is retried around the deny.
- **claude.ai or Cowork.** They do not install plugins that ship a `bin/` directory, so the
  core plugin works in Claude Code only.
