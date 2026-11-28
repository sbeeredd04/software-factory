# Software Factory

Software Factory is a Claude Code plugin that turns what you mean into verified changes. It
keeps a tracked record of your intent, runs one loop from ticket to report, and has the work
checked by an agent that did not write it.

This is v2: a small core plugin plus modules you add as you need them.

## Why

- **Intent is at the core.** Your spec, decisions and principles live in an append-only record
  under `.factory/intent/`. Every run stores the intent version it read, so you can tell what
  a change was built against. When what you said and what was built disagree, the factory
  asks. It does not pick a side silently.
- **Changes are verified, not claimed.** Each ticket gets acceptance examples, including a case
  that must be rejected. They are frozen before work starts, and a hook stops the builder from
  editing them. A separate verifier agent with no write tools runs them.
- **No permission friction.** Setup adds narrow allow rules for routine commands (git, gh, tests,
  the factory CLI) and deny rules for real risk. The aim is that routine work never prompts.
  Hooks only deny. They never tell the agent to ask you to run a command.

## How it is built

```text
factory          core plugin: the kernel CLI, the loop skills, the verifier, the hooks
factory-ship     module: says ship or hold for a change, with evidence
factory-bugs     module: turns a bug report into a reproducible issue with a failing check
factory-stacks   module: splits work into stacked pull requests and keeps them current
```

- **The kernel** is one CLI, `factory`. It is the only writer of project state in `.factory/`.
- **The loop** is a state machine stored per ticket in `.factory/runs/<id>.json`: ground,
  intake, plan, build, verify, integrate, report. A run that cannot go on parks with one
  question.
- **Modules** are ordinary Claude Code plugins. Each declares `factory` as a dependency and
  lists what it adds in `factory-module.json`. Modules read and write state only through the
  CLI, so the core never changes when you add one.
- **Your settings** go in `.factory/overrides.toml`. Updates never touch that file.

You start everything from one skill, `factory:start`. It checks the project, then routes to
setup, to intake (when there is no approved ticket) or to the loop.

## Quick start

See [INSTALL.md](INSTALL.md). In short:

```bash
claude plugin marketplace add sbeeredd04/software-factory
claude plugin install factory@software-factory --scope project
```

Then open Claude Code in your project and run `/factory:setup`. Setup records your test and
lint commands with `factory config set-checks`, so the loop can run them without prompts.
Add a module the same way, for example
`claude plugin install factory-ship@software-factory --scope project`.

These commands work only once v2 is on the default branch, and they are not yet verified in
the isolated runner. INSTALL.md has the details.

## Status

Built in this repository:

- The kernel CLI, covered by the pytest suite: setup, doctor, repair, uninstall, config,
  intent record, freeze and lock check, run records with claims and checked phase changes,
  risk tier, guard hook, status line, context size, module check.
- The core skills (start, setup, intake, loop, principles), the verifier agent and the hooks.
  The skills are checked by the skill linter; their evals are written but not yet run.
- The three modules, each with one skill and eval cases, listed in the marketplace.
  `factory-ship` also has a report script with tests.
- The skill linter and the verification gate, `scripts/check.sh`.

Not yet verified. These wait for the isolated runner, because nothing here runs Claude Code:

- Plugin install through `claude plugin`, and dependency enforcement: that installing a
  module requires `factory`, and that `factory` cannot be removed while a module depends on it.
- The plugin evals (`claude plugin eval`) and their grader format.
- `claude plugin validate` on each plugin.
- The SessionStart hook output in a live session. The hook calls `factory status --hook`;
  what Claude Code shows from it is checked only in the isolated runner.
- Whether the plugin's `bin/` puts `factory` on the Bash tool's PATH inside a session.
- Whether the bare-shell deny rules still allow `bash scripts/...`.
- Whether a full ticket runs from intake to report with no permission prompts.

Not built yet: event triggers and GitHub Action wiring, full gates, prompt capture and the
benchmark runner. The full list is in [docs/factory-v2/TRACKER.md](docs/factory-v2/TRACKER.md).

## Learn more

- [docs/factory-v2/SPINE.md](docs/factory-v2/SPINE.md): the binding architecture contract
- [docs/factory-v2/PRINCIPLES.md](docs/factory-v2/PRINCIPLES.md): what the factory upholds
- [docs/factory-v2/ARCHITECTURE.md](docs/factory-v2/ARCHITECTURE.md): the wider design
- [AGENTS.md](AGENTS.md): how to work in this repository

## License

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
