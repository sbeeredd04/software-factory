# AGENTS.md

Maintainer guidance for coding agents working in this repository. The binding design is
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md); when this file and it disagree, the architecture
wins. Human contributors: [CONTRIBUTING.md](CONTRIBUTING.md) has the same rules at more length.

## What this repository is

A Claude Code plugin marketplace:

- **`factory`, the core plugin.** The kernel CLI (`bin/factory`, package `factory_cli/`),
  the core skills, the `verifier`, `reviewer`, `limits` and `stand-in` agents and the hooks. The
  CLI is the only writer of project state in `.factory/`.
- **Module plugins, `factory-<module>`.** `factory-design`, `factory-ship` and
  `factory-bugs`. Each depends on `factory` and reaches project state only through the CLI.

The kernel is plain Python 3.11+ with the standard library only. Skills, agents and evals are
Markdown and JSON.

## Repository map

```text
.claude-plugin/marketplace.json   the marketplace; lists each plugin by ./plugins/<name>
plugins/factory/                  core plugin: plugin.json, factory-module.json, defaults.toml,
                                  bin/, factory_cli/, skills/, agents/, hooks/, references/, evals/
plugins/factory-design/           module: design, smell-audit, refactor, pattern-judgment, unslop
plugins/factory-ship/             module: check, bin/factory-ship-report
plugins/factory-bugs/             module: report
scripts/check.sh                  the verification gate
scripts/skill_lint.py             skill linter (docs/SKILL-STANDARD.md)
scripts/doc_check.py              links, skill-name lists, CLI table, line budgets
tests/                            pytest; conftest.py runs the real CLI against a temp git project
docs/ARCHITECTURE.md              binding architecture contract
docs/SKILL-STANDARD.md            skill authoring standard
docs/PRINCIPLES.md                product principles
.github/workflows/ci.yml          runs scripts/check.sh on Python 3.11
```

## Commands

Run everything from the repository root.

| Command | What it does |
| --- | --- |
| `bash scripts/check.sh` | The gate: doc checks, pytest, skill lint on every plugin, `factory module check`, JSON validity, home-path scan. Non-zero on any failure. |
| `python3 -m pytest -q -p no:cacheprovider` | The test suite alone. |
| `python3 -m pytest tests/test_<area>.py -q -p no:cacheprovider` | One area's tests. |
| `python3 scripts/skill_lint.py plugins/<name>` | Lint one plugin's skills. |
| `python3 plugins/factory/bin/factory module check` | Check every manifest against the marketplace. Read `ok` and `problems`, not only the exit code. |
| `python3 plugins/factory/bin/factory --project DIR <command>` | Run any kernel command against a project. |

## Hard boundaries

- **Never run the `claude`, `codex` or `cursor-agent` CLIs here**, not even `--version`.
  That includes `claude plugin validate` and `claude plugin eval`. Eval suites run only in a
  separate, isolated checkout.
- **Pull requests target `dev`.** Never push to `main` and never force-push.
- **Project state changes only through the `factory` CLI.** The one exception is BMad intake,
  which writes ticket files that the CLI then freezes with `factory freeze`.
- **The core never imports or names a module.**
- **Python is stdlib only**, 3.11 or later. pytest is the only dev dependency.
- **Tracked files stay public-clean:** no personal names, emails, home-directory paths or
  credentials.
- **Run `bash scripts/check.sh` before handing off a change** and report its real result.

## Conventions

- JSON: 2-space indent, sorted keys, trailing newline; every stored document has `"schema"`.
- Time: ISO-8601 UTC with `Z`; tests set it through `FACTORY_NOW`.
- CLI errors: raise `FactoryError(code, message)`. Logs go to stderr, never stdout.
- A CLI change updates the Kernel CLI table in docs/ARCHITECTURE.md in the same change.
- Skills: `SKILL.md` at most 120 lines, routing to `references/<step>.md`; every skill passes
  docs/SKILL-STANDARD.md and has eval cases.
- Versions: one version for every plugin and the marketplace (see CONTRIBUTING.md).
- Commits: conventional commits, one logical change each.

## Writing style

- Plain words and short sentences. Say what a thing does, not how good it is.
- Skills speak to the agent in the second person and do one job.
- No marketing filler, no emojis, no stacked caveats.
- Never write an instruction that tells the agent to ask a person to run a command.
- Mark anything not yet proven as unverified, and say where it will be checked.
