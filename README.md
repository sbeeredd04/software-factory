# Software Factory

Software Factory is a set of Claude Code plugins that take an ask to a verified, merged change
and then keep going through the backlog. You act as the director: you say what you want and
settle product calls. The agent owns the codebase: it decides the rest, builds, proves the
change against the code as it was before, and lands it.

It ships as a Claude Code plugin marketplace with one core plugin and three optional modules.

## Why

- **Done means verified, not claimed.** A change ends only through `factory verify`. Verify
  runs the tests the change adds on the base and on the change, so a test that already passed
  before the change does not count as proof. Frozen acceptance examples cannot be edited by
  the agent that builds against them.
- **It keeps going.** After one ticket, the loop asks `factory next` for the next workable one
  and carries on until the backlog is empty or every remaining ticket waits on you.
- **You are asked only what only you can answer.** The agent asks about product calls (what
  users see, a policy, a conflict between the ask, the docs and the code) and about risky,
  hard-to-undo changes. It decides everything else and lists each choice as an assumption.
- **Memory lives in your repository.** Specs, principles, decisions and lessons go into an
  append-only intent record under `.factory/`, next to the run records. Any session on any
  machine picks up where the last one stopped.
- **Few permission prompts.** Setup adds narrow allow rules for routine commands and deny rules
  for real risk. Hooks only deny; they never ask you to run a command.

## Install in 60 seconds

You need Claude Code with plugin support, Python 3.11 or later on `PATH` as `python3`, and a
git repository. Inside Claude Code, at the root of your project:

```text
/plugin marketplace add sbeeredd04/software-factory
/plugin install factory@software-factory
/plugin install factory-design@software-factory
/factory:setup
```

`factory-design` is optional but recommended. Setup creates `.factory/`, merges a permission
profile into `.claude/settings.json` and records your test and lint commands. Commit both.
[INSTALL.md](INSTALL.md) covers project scope, the optional modules, updates and uninstall.

## Quick start

```text
/factory:start add a --version flag to the CLI that prints the package version
```

The agent opens a run, asks at most one message of product questions (each with the default it
would take), builds, adds a test that fails before the change and passes after it, runs
`factory verify`, and seals the run. Then it moves to the next ticket, if there is one.

Ask for status at any time:

```text
/factory:start what's running?
```

## The core loop

1. **Start.** `factory:start` takes the ask word for word and opens a run with
   `factory begin` on a lane: `fast` (edit, verify, seal), `full` (adds a plan and frozen
   acceptance examples) or `high` (stops for you before build). The lane comes from the ask
   and the ticket; a diff that touches a protected path raises the risk tier later.
2. **Feature map.** When the change touches shared code, `.factory/features.json` says which
   existing features it can reach. Verify runs their tests too, so a change that breaks an
   older feature through a shared file or shared data does not pass unnoticed.
3. **Verify on a fair base.** `factory verify` checks the frozen examples' lock, runs the new
   tests on the base and on the change in your own checkout (with your ignored files, such as
   installed dependencies, in place), reruns the frozen examples of every ticket already done,
   and computes a risk tier from the diff. A test that is red on the base too is reported as
   inconclusive, not as a pass.
4. **Land.** `factory seal` records the result. In a parallel lane (a git worktree), seal
   merges the lane into the integration branch, checks the merged tree, and only then marks the
   run done. With a remote, the loop opens or updates the pull request.
5. **Continue.** After a run is done or parked, `factory next` names the next workable
   ticket: an open run, then a frozen ticket, then an imported backlog ticket. Tickets with
   `after:` dependencies wait for them. The loop stops when nothing is left and lists every
   ticket it touched.
6. **Escalate only when needed.** A run parks with one question, a recommendation and the
   evidence when it hits a product call or a risky change (a protected path, a high tier).
   Unattended sessions never wait: they park only for a class-I action, a high-tier run or a
   principle conflict; new scope, an intent mismatch or a spec contradiction is recorded on the
   narrowest reading with `factory assume` and the run goes on.

## Commands

Core plugin, `factory`:

| Skill | What it does |
| --- | --- |
| `/factory:start` | The single entry: build an ask, pick up the next ticket, or report status |
| `/factory:setup` | Set up, check and repair the project; record test and lint commands |
| `/factory:intake` | Turn an ask into a ticket with frozen acceptance examples |
| `/factory:loop` | Drive one ticket through its lane to a sealed run, then continue |
| `/factory:principles` | Capture and change the project's principles in the intent record |
| `/factory:stack` | Split verified work into stacked pull requests and keep them current |
| `/factory:improve` | Turn repeated lessons into at most three changes you approve |
| `/factory:help` | Read the repo, answer plain asks and route them; hand build work to `start` (unreleased) |
| `/factory:audit` | Read-only audits (setup, harness, instructions, comments, docs, dead code) with cited reports (unreleased) |

Modules:

| Plugin | Skills | What it adds |
| --- | --- | --- |
| `factory-design` | `design`, `smell-audit`, `refactor`, `pattern-judgment`, `unslop` | Code-slop cleanup and design review; the loop runs `unslop` before verify when installed |
| `factory-ship` | `check` | Says ship or hold for a change, with the evidence |
| `factory-bugs` | `report` | Turns a bug report into a reproducible issue with a failing check |

You rarely call a skill by name: describe what you want and Claude Code picks the skill. The
kernel CLI, `factory`, is on the agent's `PATH` while the plugin is enabled. Every command
prints one JSON object; the full table is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#kernel-cli).

## How it adapts to your repository

- **Checks.** Setup finds your test and lint commands and records them in
  `.factory/overrides.toml` with `factory config set-checks`, so verify runs the commands
  your project already uses, without prompts.
- **Settings.** `.factory/overrides.toml` overrides any default in the plugin's
  `defaults.toml`. Updates never rewrite it.
- **Principles.** Product values you record with `factory:principles` settle later product
  calls without asking you again.
- **Risk.** The tier comes from the diff and the paths your project protects, outside the
  agent's reach.
- **Lessons.** A hard run (retries, a park, a mismatch) leaves a lesson in the intent record;
  later runs read it, and `factory:improve` turns repeats into a principle, a check or an issue.
- **Modules.** Add only the plugins you need. Each depends on `factory` and reaches project
  state only through the CLI.

## Status

Version 1.0.0. What is checked in this repository, on every change, by
[`scripts/check.sh`](scripts/check.sh) and CI:

- The kernel CLI, covered by the pytest suite.
- Every skill, against the skill linter and the line budgets in
  [docs/SKILL-STANDARD.md](docs/SKILL-STANDARD.md).
- The plugin manifests and the dependency graph, with `factory module check`.

Not yet verified end to end:

- Install from this marketplace with dependency enforcement, and `claude plugin validate`.
- The plugin eval suites under `plugins/*/evals/`. They are written and have not been run.
- Whether a full ticket runs from ask to merge with no permission prompt in a session a person
  drives.

Head-to-head results against other setups are not published yet. This README makes no claim
about accuracy or speed beyond the checks listed above.

Known limit: the `factory` plugin ships a `bin/` directory, and claude.ai and Cowork do not
install plugins that have one. Use it in Claude Code.

## Learn more

- [INSTALL.md](INSTALL.md): install, update and uninstall
- [CONTRIBUTING.md](CONTRIBUTING.md): how the skills and the kernel are maintained
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the binding architecture contract
- [docs/PRINCIPLES.md](docs/PRINCIPLES.md): what the factory upholds
- [CHANGELOG.md](CHANGELOG.md): release notes
- [SECURITY.md](SECURITY.md): reporting a vulnerability

## License

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
