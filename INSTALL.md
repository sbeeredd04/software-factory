# Install

Choose one installation path. The [host catalog](docs/hosts/README.md) lists all skills,
role requirements and feature limits. Keep host configuration under the developer's control.

## One personal entry for local projects

Use a trusted, pinned checkout outside the projects you develop in. Keep it
at a stable location with no other installer running. This path requires
local skill discovery, Git, Python 3.11+ and a filesystem that supports
directory symlinks. From the trusted release directory inspect the plan.

```sh
python3 -I -B scripts/entry.py plan
```

Keep the plan privately so you can distinguish existing entries from new
ones after an interruption. If the changes match your intent, install
and check the entries.

```sh
python3 -I -B scripts/entry.py install
python3 -I -B scripts/entry.py check
```

The two copies of [one skill](docs/hosts/personal/SKILL.md) use
[Claude Code personal skills](https://code.claude.com/docs/en/skills)
under `~/.claude/skills/sstack` and the personal skills directory shared by
[Codex](https://learn.chatgpt.com/docs/build-skills) and
[Cursor](https://cursor.com/docs/context/skills) under `~/.agents/skills/sstack`.
The link at `~/.local/share/sstack/entry` points to the trusted checkout.
The adjacent `entry.json` records creation ownership. Host settings, project
files and permissions stay unchanged. The file check cannot verify what
an editor loaded. Use a fresh local session and confirm the selected source,
especially if a project already has a command or skill called sstack.

| Intent | Claude Code and Cursor | Codex |
| --- | --- | --- |
| Assess a repository | `/sstack readiness` | `$sstack readiness` |
| Onboard it | `/sstack setup` | `$sstack setup` |
| Review existing rules | `/sstack principles` | `$sstack principles` |
| Review host capabilities | `/sstack harness` | `$sstack harness` |
| Investigate recurring problems | `/sstack improve` | `$sstack improve` |
| Deliver a change | `/sstack Build this` with the request | `$sstack Build this` with the request |

These are chat requests. The personal installer leaves your shell PATH
unchanged. To inspect a project from the terminal, run this from its checkout.

```sh
python3 -I -B "$HOME/.local/share/sstack/entry/plugins/factory/bin/sstack" readiness
```

The [routing guide](docs/hosts/entry.md) keeps product decisions, tests,
assignments and authority in their own project. Each new project still
needs authorized setup for managed delivery. Skip the project skill
installer below when using this personal route.

For removal run `python3 -I -B scripts/entry.py remove` from the original
checkout. Unchanged borrowed entries stay in place. A conflict, modified
file or missing owned file needs review. Preserve the original checkout
and resolve differences privately. For an upgrade, keep both releases,
remove the old entry with its original installer, then review the new
plan. Reverse those steps to roll back. Never switch a live checkout
under an active assignment. Personal installation does not upgrade any
project's kernel record or [tracked skills](docs/hosts/upgrade.md).

### Interrupted personal installation

If installation stops, run `plan` and `check` from the same trusted release
and compare with the saved plan. A partial receipt or missing owned file
can prevent both install and removal. Stop other installers. Preserve all
pre-existing entries and local edits. If you can establish which partial
files this attempt created, move just those to a private backup outside
the skill directories, including the partial receipt. If ownership is
unclear, leave them in place and check your backup or ask the owner.
Review the fresh plan before retrying. Keep the backup through verification.

## Codex and Cursor portable installation

Use a trusted copy of this review release outside the consumer Git repository.
The portable option targets the local Codex CLI or IDE and Cursor desktop Agents Window.
Python 3.11+, Git and shell access to both folders are required. No remote service is needed.
Use one project installation for both hosts. The adapter leaves host permissions, hooks,
plugins and personal skill directories alone. Live editor discovery remains unverified.

From the sstack source root set the following in the environment the host will inherit.
Set `PROJECT` to a separate Git working tree you control with **at least one commit**.
Check `git -C "$PROJECT" rev-parse --verify HEAD` before installing the entries.
For an empty Git repository, make an approved initial commit of project files first.
With an unborn branch, installing the entries first leaves sixteen untracked files
and the setup commit refuses with `no_commit`. Keep the first commit separate
from the installer and review its paths explicitly.

```sh
export SSTACK_HOME="$(pwd -P)"
export PATH="$SSTACK_HOME/plugins/factory/bin:$SSTACK_HOME/plugins/factory-ship/bin:$PATH"
python3 "$SSTACK_HOME/scripts/host_pack.py" list
python3 "$SSTACK_HOME/scripts/host_pack.py" install --project "$PROJECT"
python3 "$SSTACK_HOME/scripts/host_pack.py" check --project "$PROJECT"
```

The installer creates 16 Markdown entry points under `.agents/skills/`. It checks the
whole set for existing target conflicts before writing and leaves other skills in place.
Reinstalling identical entries is safe. Check for same-name skills from user, nested,
plugin or managed sources separately. Check the project diff before committing entries.
Before an upgrade, [preview the old, local and proposed entries](docs/hosts/upgrade.md).
A new release's `check` alone can miss a retired skill that still exists in the project.
The `conflicts` list still blocks installation. Its `version_only` subset differs
from the new files only in the version label. This includes intentional pins.
The `other_conflicts` list includes edits, extra files and same-name skills.
Compare against the original trusted release before replacing anything.
For tracked, unmodified entries, [review one reversible upgrade](docs/hosts/upgrade.md).
If you already staged part of it, [check what remains](docs/hosts/upgrade.md#stage-or-resume)
with `preview --staged` before resuming.
Neither group authorizes an overwrite. The kernel version in
`.factory/installed.json` does not verify the portable entries.

Treat project preferences in `.factory/intent/log.jsonl` as shared material.
People in the same checkout can read them. Committing them carries them
to other clones. Keep personal instructions out of this log unless the team
wants them as project guidance. Review the setup commit separately from
feature work so a version change cannot surprise an open ticket.

For a fresh project with an approved local setup commit, use the commands below from
its root. Register the project's own checks before the commit. The unittest line is an
example for a Python project with that suite.

```sh
sstack setup --portable
sstack config set-checks --test "python3 -m unittest"
sstack setup --portable --commit
sstack doctor
sstack status --files
sstack assignment
```

**Before your first ticket**, confirm the profile is `portable` and inspect `sstack status --files`.
The setup commit covers four initial project files on a fresh installation. The 16 skill
entries are separate. If your team shares them, review the exact installed files and commit
only the approved entries in a separate setup change. If they stay local, use the project's
agreed local exclusion policy and install them in each checkout that needs them. Keep
unrelated skills intact. Untracked entries can block handoff export. Adding them to
a product ticket can trigger protected-path review. Run the host pack check in each
new checkout. The kernel's doctor checks different things.

[See what travels in Git](docs/DEVELOPER.md#what-goes-into-git).
Git keeps the profile and the approved setup.
After cloning, restore missing runtime directories with `sstack setup --portable`.
Each machine needs access to the matching trusted sstack checkout. A project already
using Claude's managed settings retains that profile. The portable option refuses to
convert it. Do not run a settings merge to make another host work.

In a fresh chat try `$sstack` in Codex CLI or IDE, or `/sstack` in Cursor's Agents Window,
with “Inspect the current assignment and tell me which check remains. Leave files alone.”
Confirm the selected path, project and evidence. See the [runtime guide](docs/hosts/runtime.md)
for session identity, explicit verification, unavailable reviewers and boundaries on automation.
Stop here for the portable path. The remaining sections describe the Claude plugin.

## Claude Code requirements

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

`/factory:setup` runs `factory setup`. It preserves project settings when run again.
On older projects it can stage removal of tracked run records while keeping them on disk.
Check `git diff --cached --name-status` before committing.

- **Creates `.factory/`** in the project:
  - `overrides.toml`, the project's settings. Setup creates it once and never rewrites it. It names
    the branch the repository starts from when that is not `main`; setup says which one it took and
    how to change it.
  - `intent/log.jsonl`, the append-only intent record: principles, decisions, preferences and
    lessons. `intent/INTENT.md` is written from it each time an entry is added.
  - `tickets/` can hold the original request and acceptance examples. Review for private details before sharing.
  - `installed.json`, which records exactly what setup added to the settings.
  - `runs/`, `cache/`, `queue/` and `autopilot/` hold local runtime data as work begins.
    Setup ignores these paths by default. Check `sstack status --files` for exceptions.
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
