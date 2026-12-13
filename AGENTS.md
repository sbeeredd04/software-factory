# AGENTS.md

How to work in this repository. Read it before you change anything. The binding design is
[docs/factory-v2/SPINE.md](docs/factory-v2/SPINE.md); when this file and the spine disagree,
the spine wins.

## What this repository is

Software Factory v2 is a Claude Code plugin marketplace. It holds:

- **The core plugin, `factory`.** It owns the kernel CLI, the loop skills (including
  `stack` for stacked pull requests and `improve` for promoting lessons), the verifier agent
  and the hooks. The CLI is the only writer of project state.
- **Module plugins, `factory-<module>`.** Each adds one capability, depends on `factory`, and
  reaches project state only through the CLI. The first three are `factory-design`,
  `factory-ship` and `factory-bugs`.
- **Two benchmarks under `bench/`.** `run.py` compares Claude Code alone with Claude Code
  plus the factory on five small tasks, one Docker container per trial. `swe-pro/` runs
  SWE-bench Pro V2 tasks through Harbor. Recorded results and the limits on them are in
  [docs/RESULTS.md](docs/RESULTS.md). Trials run only in the isolated runner.

The kernel is plain Python 3.11+ with the standard library only. Skills, agents and evals are
Markdown and JSON.

The default branch still holds the v1 skill pack. Its public pre-release, v0.1.0, was
verified from commit `bc206b3751da7c3ca0cc32436893be96bfe6c42b`: both release assets, the
standalone bootstrap and the showcase. This tree is v2.

## Repository map

```text
.claude-plugin/marketplace.json   the marketplace: lists each plugin by ./plugins/<name>
plugins/
  factory/                        core plugin
    .claude-plugin/plugin.json    plugin manifest
    factory-module.json           module manifest (what the plugin adds)
    defaults.toml                 default config; projects override in .factory/overrides.toml
    bin/factory                   kernel CLI entry point (python3)
    factory_cli/                  CLI package: one module per area, cli.py dispatches
                                  (next.py holds `factory next`)
    skills/                       one directory per core skill (the names are SPINE AD-2)
                                  (SKILL.md + references/)
    agents/verifier.md            independent verify subagent (no write tools)
    hooks/hooks.json              PreToolUse guard, SessionStart status line, Stop hook
    references/principles.md      the factory's own principles, cited by skills
    evals/                        plugin eval cases; run only in the isolated runner
  factory-design/                 module: design, smell-audit, refactor, pattern-judgment,
                                  unslop; references/ shared at plugin level
  factory-ship/                   module: ship readiness (skill check, bin/factory-ship-report)
  factory-bugs/                   module: bug report to reproducible issue (skill report)
bench/
  run.py                          five-task A/B harness: baseline vs factory, one container per trial
  slop.py                         slop metrics (net lines, duplicates, unused imports)
  tasks/<task>/                   repo, prompt, hidden grader tests, reference solution
  test_bench.py                   grader checks without Docker or a model
  Dockerfile, README.md           five-task image and how to run; results/ is git-ignored
  swe-pro/                        SWE-bench Pro V2 harness; committed summaries live in results/
scripts/
  check.sh                        the verification gate
  skill_lint.py                   skill linter (SKILL-STANDARD.md)
tests/
  conftest.py                     runs the real CLI against a temp git project
  test_<area>.py                  one file per CLI area, plus the linter and modules
  fixtures/plugins/<scenario>/    small marketplaces for module check (clean, cycle, ...)
docs/factory-v2/                  SPINE (binding), ARCHITECTURE, PRINCIPLES, TRACKER,
                                  SKILL-STANDARD, VERSIONS (the only version pins)
docs/FOUNDATIONS.md               living summary of the research; at most 400 lines
docs/RESULTS.md                   recorded bench comparisons and the limits on each
docs/archive/research/factory-v2/ archived sources, synthesis and project positions
.github/
  workflows/ci.yml                runs scripts/check.sh on Python 3.11
  ISSUE_TEMPLATE/                 bug_report.yml and feature_request.yml (plugin, version, doctor)
  pull_request_template.md        summary, verification, safety, target branch
  dependabot.yml                  weekly updates for the CI actions
```

Each module plugin has the same shape as the core: `.claude-plugin/plugin.json`,
`factory-module.json`, `skills/<name>/SKILL.md` with `references/`, and `evals/`.
`factory-design` keeps one shared `references/` folder at plugin level, linked from each skill
as `../../references/<file>.md`.

## Commands

Run everything from the repository root.

| Command | What it does |
| --- | --- |
| `bash scripts/check.sh` | The gate: doc checks (links, done-row artifacts, skill and CLI names, line budgets, version pins), pytest, skill lint on every plugin, `factory module check`, JSON validity, and a scan for home-directory paths. It is non-zero on any failure. |
| `python3 -m pytest -q -p no:cacheprovider` | The test suite alone. Do not use `-n` or xdist. |
| `python3 -m pytest tests/test_<area>.py -q -p no:cacheprovider` | One area's tests. |
| `python3 -m pytest bench/test_bench.py -q -p no:cacheprovider` | The benchmark's grader checks, without Docker or a model. Not part of the default suite (`pytest.ini` collects `tests/` only). |
| `python3 scripts/skill_lint.py plugins/<name>` | Lint one plugin's skills. |
| `plugins/factory/bin/factory module check` | Check every plugin manifest against the marketplace. |
| `plugins/factory/bin/factory --project DIR <command>` | Run any kernel command against a project. The full table is in the spine, under Kernel CLI. |

Every CLI command prints one JSON object. Exit 0 is ok, 1 is a refusal with
`{"error": {"code", "message"}}`, 2 is a usage error. A command that reports findings can
exit 0 and still fail: `module check` exits 0 with `"ok": false` when it finds problems, so
read `ok` and `problems`, not only the exit code.

## Hard boundaries

- **Never run the `claude`, `codex` or `cursor-agent` CLIs here.** Not even `--version`. That
  includes `claude plugin validate` and `claude plugin eval`.
- **Evals and benchmarks run only in the isolated runner**, a separate checkout set aside for
  headless runs. Write eval cases here; never run them here. `bench/run.py --dry-run` makes no
  model calls; a real bench run calls Claude Code inside its containers, and only a person
  starts one.
- **Pull requests target `dev`.** Never push to `main` and never force-push.
- **Project state changes only through the `factory` CLI.** Nothing else writes `.factory/`.
  The one exception is BMad intake, which writes ticket files under `.factory/tickets/`;
  the CLI then freezes and locks them with `factory freeze`.
- **The core never imports or names a module.** Modules depend on the core, not the reverse.
- **Python is stdlib only**, version 3.11 or later. pytest is the only dev dependency.
- **Tracked files stay public-clean.** No personal names, emails, home-directory paths or
  credentials. `scripts/check.sh` fails on home-directory paths.
- **Run `bash scripts/check.sh` before handing off a change** and report its real result.

## Conventions

- JSON: 2-space indent, sorted keys, trailing newline. Every stored document has `"schema"`.
- Time: ISO-8601 UTC with `Z`. Tests set it through `FACTORY_NOW`.
- CLI errors: raise `FactoryError(code, message)`. Logs go to stderr, never stdout.
- Tests: pytest under `tests/`, `tmp_path` only, no network.
- Skills: each `SKILL.md` stays under 120 lines and routes to `references/<step>.md`. Every
  skill passes [SKILL-STANDARD.md](docs/factory-v2/SKILL-STANDARD.md).
- Commits: conventional commits, one logical change each.

## Writing style

- Plain words and short sentences. Say what a thing does, not how good it is.
- Skills speak to the agent in the second person and do one job.
- No marketing filler, no emojis, no stacked caveats.
- Never write an instruction that tells the agent to ask the developer to run a command.
- Mark anything not yet proven as unverified, and say where it will be checked.
