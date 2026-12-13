# Contributing

Thanks for helping. This page covers how the plugins are laid out, how skills and the kernel
are maintained, and what a pull request needs. [AGENTS.md](AGENTS.md) holds the same rules in
the form coding agents read.

## Layout

```text
.claude-plugin/marketplace.json   the marketplace: one entry per plugin, by ./plugins/<name>
plugins/<name>/
  .claude-plugin/plugin.json      plugin manifest: name, version, dependencies
  factory-module.json             what the plugin adds (skills, agents, hooks, checks)
  skills/<skill>/SKILL.md         one directory per skill, with references/ beside it
  agents/, hooks/, bin/           core plugin only (factory-ship also has bin/)
  evals/<case>/                   eval cases for the plugin's skills
scripts/check.sh                  the verification gate
scripts/skill_lint.py             skill linter
scripts/doc_check.py              doc checks: links, skill-name lists, CLI table, budgets
tests/                            pytest suite for the kernel, the linter and the modules
docs/ARCHITECTURE.md              the binding architecture contract
docs/SKILL-STANDARD.md            how skills are written and reviewed
docs/PRINCIPLES.md                what the factory upholds
```

## Set up

You need Python 3.11 or later, git and pytest 8. The kernel uses the standard library only.

```bash
python3 -m pip install "pytest>=8,<9"
bash scripts/check.sh
```

## The gate

`bash scripts/check.sh` runs, in order: the doc checks, the pytest suite, the skill linter on
every plugin, `factory module check`, JSON validity under `plugins/` and `.claude-plugin/`,
and a scan for home-directory paths. Every step runs; the script exits non-zero if any failed.
CI runs the same script on every pull request.

Useful pieces on their own:

| Command | What it does |
| --- | --- |
| `python3 -m pytest -q -p no:cacheprovider` | The test suite |
| `python3 -m pytest tests/test_<area>.py -q -p no:cacheprovider` | One area's tests |
| `python3 scripts/skill_lint.py plugins/<name>` | Lint one plugin's skills |
| `python3 scripts/doc_check.py` | Doc checks only |
| `python3 plugins/factory/bin/factory module check` | Manifests against the marketplace |

## Maintaining skills

Every skill follows [docs/SKILL-STANDARD.md](docs/SKILL-STANDARD.md). The linter enforces the
mechanical part:

- `name` equals the folder name; `description` opens with what the skill does, then the
  triggers starting with `Use when`.
- `description` plus `when_to_use` is at most 1,536 characters.
- `SKILL.md` is at most 120 lines, frontmatter included. Detail goes in `references/<step>.md`,
  which the skill names at the step that needs it.
- Every referenced file exists, and every skill has eval cases.
- `allowed-tools` is as narrow as the job allows: `Bash(factory *)`, never bare `Bash`.

A reviewer who did not write the skill checks the rest against the standard's checklist.

When you add, rename or remove a skill, update the `check:skills` list for its plugin in
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and the plugin's `factory-module.json`. The doc
check fails until the list matches the directories.

Eval cases live in `plugins/<name>/evals/<skill>-<case>/`, each with `prompt.md` and
`graders/`. Write a positive and a negative trigger case and at least one behaviour case per
skill. `tests/test_evals.py` checks their shape. Run the suites with `claude plugin eval` only
in a separate, isolated checkout, never in your working copy.

## Maintaining the kernel

- The CLI lives in `plugins/factory/factory_cli/`, one module per area; `cli.py` dispatches.
- Every command prints one JSON object. Exit 0 is ok, 1 is a refusal with
  `{"error": {"code", "message"}}`, 2 is a usage error. Raise `FactoryError(code, message)`.
  Logs go to stderr.
- Stored JSON: 2-space indent, sorted keys, trailing newline, and a `"schema"` key.
- Time is ISO-8601 UTC with `Z`; tests set it through `FACTORY_NOW`.
- A new or changed command updates the Kernel CLI table in
  [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#kernel-cli) in the same pull request. The doc
  check compares that table with `factory --help`.
- Tests: pytest under `tests/`, one file per area, `tmp_path` only, no network.
- The core never imports or names a module. Modules reach project state only through the CLI.

A change to behaviour the architecture contract describes changes the contract first, in the
same pull request.

## Versions and releases

One version covers the marketplace and every plugin. A release:

1. Sets the same version in each `plugins/*/.claude-plugin/plugin.json`, each
   `factory-module.json`, `plugins/factory/factory_cli/__init__.py` and the top-level
   `version` in `.claude-plugin/marketplace.json`. Marketplace entries carry no version of
   their own; `factory module check` fails when a plugin's versions disagree.
2. Moves the `Unreleased` notes in [CHANGELOG.md](CHANGELOG.md) under the new version.
3. Tags the merge commit `v<version>`.

Users get a new copy only when the version string changes, so every release bumps it.

## Commits and pull requests

- Conventional commits: `type(scope): description`, one logical change each. Types: feat, fix,
  refactor, docs, test, chore, perf, ci, build.
- Branch from `dev` (`feat/<short-description>`, `fix/<short-description>`). Pull requests
  target `dev`. Never push to `main` and never force-push.
- Run `bash scripts/check.sh` and paste its summary in the pull request. Mark anything that
  needs a live Claude Code session as unverified rather than claiming it.
- No secrets, personal names, emails or home-directory paths in tracked files.

## Conduct and security

See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Report vulnerabilities privately as
[SECURITY.md](SECURITY.md) describes.
