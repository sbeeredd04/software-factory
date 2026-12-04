# Install

This page is for people and for agents. If you are an agent installing the factory for a
developer, follow the steps in order and report each result.

## Before you start

- Claude Code with plugin support.
- Python 3.11 or later on `PATH` as `python3`. The kernel CLI uses the standard library only.
- A git repository for the project you want to set up.

v2 is not on the default branch of `sbeeredd04/software-factory` yet. That branch holds v1,
which has no `.claude-plugin/marketplace.json`, so these steps work only after v2 merges.

The default branch's public pre-release is
[v0.1.0](https://github.com/sbeeredd04/software-factory/releases/tag/v0.1.0), published
from commit `bc206b3751da7c3ca0cc32436893be96bfe6c42b`. Both release assets, the standalone
bootstrap and the [showcase](https://sbeeredd04.github.io/software-factory/) were verified
for that commit.
[Release-source CI](https://github.com/sbeeredd04/software-factory/actions/runs/38857687865)
passed on Ubuntu and macOS for Python 3.11 through 3.13. Those checks belong to the v1
pack.

## Install

Run this block in a terminal at the root of your project. It adds the marketplace, the core
plugin and the design module. The last two lines are optional modules; drop them if you do
not want them.

```bash
claude plugin marketplace add sbeeredd04/software-factory
claude plugin install factory@software-factory --scope project
claude plugin install factory-design@software-factory --scope project
# optional
claude plugin install factory-ship@software-factory --scope project
claude plugin install factory-bugs@software-factory --scope project
```

Then open Claude Code in the project and run:

```text
/factory:setup
```

What each plugin adds:

- `factory`: the kernel CLI, the skills under `plugins/factory/skills/` (SPINE AD-2 lists
  the names; `stack` opens stacked pull requests and `improve` turns repeated lessons into
  fixes you approve), the verifier agent and the hooks.
- `factory-design`: the skills under `plugins/factory-design/skills/`. With it installed,
  the loop runs `unslop` on each change before verify.
- `factory-ship` (optional): says ship or hold for a change, with evidence.
- `factory-bugs` (optional): turns a bug report into a reproducible issue with a failing check.

Each module declares `factory` as a dependency. You can add a module later with the same
`claude plugin install` line.

The SWE-Pro factory arm loaded this tree in a headless session and called `factory`, so the
plugin's `bin/` was on PATH there, and the loaded plugin includes the SessionStart hook.
That run installed from the committed tree, not from the public marketplace. Still needs
the isolated runner: `claude plugin install` from the marketplace once v2 is the default
branch, and dependency enforcement (installing a module requires `factory`, and removing
`factory` while a module depends on it is refused). The kernel side of setup is covered by
tests here, and `factory module check` checks the manifests and the dependency graph without
Claude Code. See [docs/RESULTS.md](docs/RESULTS.md).

## What setup changes

`/factory:setup` runs `factory setup`. It is safe to run again; it only adds what is missing.

- **Creates `.factory/`** in your project:
  - `overrides.toml`, your project settings. Setup creates it once and never rewrites it.
  - `intent/log.jsonl`, the append-only intent record: specs, principles, decisions and the
    lessons hard runs leave behind. `intent/INTENT.md` is rendered from it later, by
    `factory intent render`.
  - `tickets/` and `runs/` for tickets and run records, and `cache/`.
  - `installed.json`, which records exactly what setup added to your settings.
  - A `.gitignore` for run locks and the cache. Everything else in `.factory/` is meant to be
    committed.
- **Merges into `.claude/settings.json`** (project settings, not user settings):
  - `permissions.allow`: narrow rules for routine git and gh commands, the `factory` CLI, and
    the test and lint commands you name in `overrides.toml` under `[checks]`. Setup records
    those commands with `factory config set-checks`.
  - `permissions.deny`: force pushes, pushes to the default branch, admin merges, bare
    shells, `rm -rf` on root, home or parent paths, the `claude`, `codex` and
    `cursor-agent` CLIs, and reads of `.env` files and keys.
  - `extraKnownMarketplaces` and `enabledPlugins`, so everyone who clones the project gets
    the same plugin.
- **It never removes** your own settings entries, never writes `defaultMode` or `autoMode`,
  and never writes user-level settings. Doctor prints recommendations for user-level
  settings instead.

The plugin also adds two hooks while it is enabled: a guard that denies destructive commands
and edits to frozen acceptance examples, and a one-line status at session start. The status
hook calls `factory status --hook`. Once the intent record has entries, the line ends with
"Read .factory/intent/INTENT.md before changing behaviour."

To check the project later, run `/factory:start` or ask Claude Code to run `factory doctor`.

## Uninstall

1. In Claude Code, ask it to run `factory uninstall`. This removes exactly the entries setup
   recorded in `.factory/installed.json` from `.claude/settings.json`. It keeps `.factory/`,
   so your intent record, tickets and run history stay.
2. Then remove the plugin in a terminal:

```bash
claude plugin uninstall factory-design@software-factory --scope project
claude plugin uninstall factory@software-factory --scope project
```

   Remove modules first (`factory-design`, and `factory-ship` or `factory-bugs` if you added
   them), then `factory`.

3. If you no longer want the intent record and run history, delete `.factory/` yourself.

Needs verification in the isolated runner: `claude plugin uninstall` and its `--scope` flag,
and how it interacts with the `enabledPlugins` entry that both the install and setup touch.
Run step 1 before step 2; once the plugin is removed, the `factory` command is gone.
