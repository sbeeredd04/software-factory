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
- **It keeps going and remembers.** After one ticket it asks `factory next` for the next
  workable one, so a session can work through many tickets. A hard run leaves a short lesson
  in the intent record, and later runs read it.
- **No permission friction.** Setup adds narrow allow rules for routine commands (git, gh, tests,
  the factory CLI) and deny rules for real risk. The aim is that routine work never prompts.
  Hooks only deny. They never tell the agent to ask you to run a command.

## How it is built

```text
factory          core plugin: the kernel CLI, the loop skills, stacked PRs, improve,
                 the verifier, the hooks
factory-design   module: finds code slop and design smells, then refactors with judgment
factory-ship     module: says ship or hold for a change, with evidence
factory-bugs     module: turns a bug report into a reproducible issue with a failing check
```

- **The kernel** is one CLI, `factory`. It is the only writer of project state in `.factory/`.
  Agents call it through Bash; no MCP server is needed.
- **The loop** is a state machine stored per ticket in `.factory/runs/<id>.json`: ground,
  intake, plan, build, verify, integrate, report. A run that cannot go on parks with one
  question. When a run ends or parks, the loop runs `factory next` and picks up the next
  workable ticket; it stops when there is none.
- **Memory** is the intent log and the run records, both tracked in the repo. The log holds
  specs, principles, decisions and lessons. The status line at session start ends with
  "Read .factory/intent/INTENT.md before changing behaviour." once the record has entries.
- **The core skills** are the directories under `plugins/factory/skills/`. SPINE AD-2 lists
  the names. `factory:stack` splits a large change into stacked pull requests and restacks by
  merging, never by force-pushing. `factory:improve` looks for causes that repeat across
  lessons and runs, and proposes at most three fixes for you to approve.
- **Modules** are ordinary Claude Code plugins. Each declares `factory` as a dependency and
  lists what it adds in `factory-module.json`. Modules read and write state only through the
  CLI, so the core never changes when you add one. When `factory-design` is installed, the
  build step runs `factory-design:unslop` on the diff before verify.
- **Your settings** go in `.factory/overrides.toml`. Updates never touch that file.

You start everything from one skill, `factory:start`. It checks the project, then routes to
setup, to intake (when there is no approved ticket) or to the loop.

## Quick start

See [INSTALL.md](INSTALL.md). In short, in a terminal at the root of your project:

```bash
claude plugin marketplace add sbeeredd04/software-factory
claude plugin install factory@software-factory --scope project
claude plugin install factory-design@software-factory --scope project
```

Then open Claude Code in your project and run `/factory:setup`. Setup records your test and
lint commands with `factory config set-checks`, so the loop can run them without prompts.

These commands work only once v2 is on the default branch, and they are not yet verified in
the isolated runner. INSTALL.md has the details and the optional modules.

## Published release

v0.1.0 is the verified public pre-release of the v1 skill pack. It was published from
commit `bc206b3751da7c3ca0cc32436893be96bfe6c42b`. Both release assets and the standalone
bootstrap were checked against that commit. Other tags were not part of that check. The
[release](https://github.com/sbeeredd04/software-factory/releases/tag/v0.1.0) and the
[showcase](https://sbeeredd04.github.io/software-factory/) are that publication.
[Release-source CI](https://github.com/sbeeredd04/software-factory/actions/runs/38857687865)
passed on Ubuntu and macOS for Python 3.11 through 3.13. That run leaves native Windows,
WSL, live host loading and provider access unverified.

This tree is v2. The verified release above is the v1 pack on the default branch.

## Status

Built in this repository:

- The kernel CLI, covered by the pytest suite: setup, doctor, repair, uninstall, config,
  intent record (including `lesson` entries), freeze and lock check, run records with claims
  and checked phase changes, `next`, risk tier, guard hook, status line, context size,
  module check.
- The core skills (one directory each under `plugins/factory/skills/`; SPINE AD-2 lists the
  names), the verifier agent and the hooks. The skills are checked by the skill linter. Their
  evals are written and have never been run.
- Three modules listed in the marketplace: `factory-design`, `factory-ship` (check, plus a
  report script with tests) and `factory-bugs`. Skill names are the directories under each
  plugin's `skills/`. Each has eval cases, not yet run.
- The skill linter and the verification gate, `scripts/check.sh`.
- Two benchmarks under `bench/`. The five-task harness and the SWE-bench Pro harness have
  both run. There is no pass-rate difference on the SWE-Pro run, at 3.6x the cost, and the
  factory arm had 4 agent timeouts against 0 for baseline. The baseline rate is possibly
  contaminated: 17 of 94 trials (7 baseline, 10 factory) were flagged by the network audit.
  The comparison holds, and the absolute baseline rate should not be quoted as clean.
  Pass 1 only, 47 of 51 tasks, 46 valid trials per arm, network open, not
  leaderboard-comparable. The numbers and those limits are in
  [docs/RESULTS.md](docs/RESULTS.md).

The plugin tree is about 200 Markdown files and about 4,500 lines. The eval cases have never
been run, so that text has no behavioural result of its own. The SWE-Pro run is the
behavioural evidence, and it measured the unattended loop, not the eval suite.

Observed in the SWE-Pro factory arm (the loop called the kernel in 46 of 46 valid trials,
which requires the plugins to have loaded and `factory` to be on PATH):

- A project-scope install from the committed tree loads in the headless session.
- `factory` is on the Bash tool's PATH inside that session.
- The loaded plugin includes the SessionStart hook (`factory status --hook` in
  `plugins/factory/hooks/hooks.json`). The committed trial rows do not store the status line
  Claude Code showed.

Still not verified. These wait for the isolated runner, or were not what the bench measured:

- Install from the public marketplace. v2 is not on the default branch yet, and the bench
  installed from the committed tree, not from that marketplace.
- Dependency enforcement: that installing a module requires `factory`, and that `factory`
  cannot be removed while a module depends on it.
- The plugin evals (`claude plugin eval`) and their grader format.
- `claude plugin validate` on each plugin.
- Whether the bare-shell deny rules still allow `bash scripts/...`.
- Whether a full ticket runs from intake to report with no permission prompts. The SWE-Pro
  run used `bypassPermissions`, so it did not measure prompts. Whether the loop carries on
  across several tickets with `factory next` in a session a person is driving.

Not built yet: event triggers and GitHub Action wiring, full gates, prompt capture, deploy
and monitoring, and the larger benchmarks. The full list, and how each part of the design
is covered, is in [docs/factory-v2/TRACKER.md](docs/factory-v2/TRACKER.md).

## Learn more

- [docs/factory-v2/SPINE.md](docs/factory-v2/SPINE.md): the binding architecture contract
- [docs/factory-v2/PRINCIPLES.md](docs/factory-v2/PRINCIPLES.md): what the factory upholds
- [docs/factory-v2/ARCHITECTURE.md](docs/factory-v2/ARCHITECTURE.md): the wider design
- [AGENTS.md](AGENTS.md): how to work in this repository

## License

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
