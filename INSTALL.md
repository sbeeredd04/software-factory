# Install

This page is for people and for agents. An agent installing the factory follows the steps in
order and reports each result.

## Requirements

- Claude Code with plugin support.
- Python 3.11 or later on `PATH` as `python3`. The kernel CLI uses the standard library only.
- git, and a git repository for the project. It may be empty: setup makes the first commit.
- `gh`, only for the pull-request steps (integrate, `factory:stack`, `factory-ship`,
  `factory-bugs`).

## Choose where it is active

A plugin's hooks run in every project where the plugin is enabled, also where you never ran
setup. Claude Code knows three scopes:

| Scope | Active for | How |
| --- | --- | --- |
| user | you, in every project on this machine | `/plugin install` inside Claude Code, or `claude plugin install` |
| project | everyone who works in this repository, once each has installed it | `claude plugin install ... --scope project` |
| local | you, in this repository only | `claude plugin install ... --scope local` |

Use `--scope project` or `--scope local` if you do not want the guard (below) in your other repositories.

## Install

Inside Claude Code, at the root of the project, for you and in every project:

```text
/plugin marketplace add sbeeredd04/software-factory
/plugin install factory@software-factory
```

From a terminal, for this repository only:

```bash
claude plugin marketplace add sbeeredd04/software-factory --scope project
claude plugin install factory@software-factory --scope project
```

Optional modules, installed the same way: `factory-design` (recommended), `factory-ship`,
`factory-bugs`. Each declares `factory` as a dependency.

Then, in Claude Code (run `/reload-plugins` first if the command is not known yet):

```text
/factory:setup
```

Setup ends with one local commit of its own files on your current branch
(`chore(factory): set up`). It is never pushed: push it, or let your first pull request carry it.

What each plugin adds:

- `factory`: the kernel CLI (`bin/factory`, on the agent's `PATH` while the plugin is
  enabled), the core skills, the verifier, reviewer, limits, stand-in and ahead agents, and
  four hooks.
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
  - `intent/log.jsonl`, the append-only intent record: principles, decisions, preferences and
    lessons. `intent/INTENT.md` is written from it each time an entry is added.
  - `tickets/`: each ask word for word, with its acceptance examples.
  - `installed.json`, which records exactly what setup added to the settings.
  - `runs/`, `cache/` and `autopilot/`: run records, claims and caches. They stay on this machine:
    the `.gitignore` that setup writes leaves them out.
- **Merges into `.claude/settings.json`** (project settings, not user settings):
  - `permissions.allow`: narrow rules for routine git and gh commands, the `factory` CLI, and
    the test and lint commands recorded under `[checks]` with `factory config set-checks`.
  - `permissions.deny`: force pushes, pushes to the default branch, admin merges, bare
    shells, `git reset --hard`, `git clean -f`, `rm -rf` on root, home or parent paths, the
    `claude`, `codex` and `cursor-agent` CLIs, and reads of `.env` files and keys.
  - `extraKnownMarketplaces` and `enabledPlugins`, for the `factory` plugin alone. Whoever clones
    the project has it enabled and still installs it once: `claude plugin install
    factory@software-factory --scope project`. Modules are not in the settings.
- **It never removes** existing settings entries, never writes `defaultMode` or `autoMode`,
  and never writes user-level settings. Doctor prints recommendations for user-level settings
  instead.

The hooks, active wherever the plugin is enabled:

- **PreToolUse, the guard.** Denies force pushes, commits and pushes on the default branch, `rm -r` or
  `rm -f` outside the repository and the temporary folders, and direct edits of frozen examples and of
  the factory's own records. It only denies; it never asks. The default-branch rule holds in every
  repository, set up or not; `protect_default_branch = false` under `[guard]` in
  `.factory/overrides.toml` turns it off for one.
- **SessionStart, one line.** The state of the runs and, in a project that is set up and with a person
  in the session, the request to list open choices before the first edit. Once the intent record has
  entries, the line points to it and asks to have a second agent decide that list again before you see
  it, which takes some 40 seconds. It also says whose decisions go on that record: yours, and no pick of
  the agent that you only let stand. `say_back = false` under `[session]` leaves all of this out.
- **PreCompact.** Adds to the summary of a long conversation what is needed to go on with an open run. In an unattended run it also
  commits the edits so far on the run's own branch.
- **Stop.** Keeps the turn going while background work is still running, and while a run that this session claimed is
  unfinished. It lets the turn end when the agent has asked you something and changed nothing yet.

To check the project later, run `/factory:setup` again or ask Claude Code to run
`factory doctor`.

## Branches

Setup finds your default branch and says which one it took. A pull request goes into the integration branch, `dev`, when the
remote has it, and into the default branch when it does not. The remote is `origin`, or the only one there is. To name another integration branch, write it yourself in `.factory/authority.toml`; the agent cannot:

```toml
[run]
integration_branch = "develop"
```

The factory merges a finished lane only into an integration branch that exists, and nothing anywhere else. Without one the work
ends as a pull request, or on its own branch when there is no remote.

## Update

Each plugin carries a version in its `plugin.json`, and Claude Code installs a new copy only when that
version changes. From a terminal, in the project (before Claude Code 2.1.281, add the `--scope` you installed with):

```bash
claude plugin update factory@software-factory
```

The new version loads in the next session, or after `/reload-plugins`.

After an update, run `/factory:setup` once: doctor reports a `version_mismatch` until
`installed.json` records the new core version, and repair fixes it.

## Uninstall

1. In Claude Code, ask it to run `factory uninstall`. This removes exactly the entries setup
   recorded in `.factory/installed.json` from `.claude/settings.json`. It keeps
   `.factory/`, so the intent record, tickets and run history stay.
2. Remove the plugins, modules first. Without `--scope` this means user scope; add `--scope project` or `--scope local` if
   you installed them that way:

```bash
claude plugin uninstall factory-design@software-factory
claude plugin uninstall factory@software-factory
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
- **A commit on `main` is denied in a repository you never set up.** That is the guard at user scope: see "Choose where it is
  active".
- **claude.ai or Cowork.** They do not install plugins that ship a `bin/` directory, so the
  core plugin works in Claude Code only.
