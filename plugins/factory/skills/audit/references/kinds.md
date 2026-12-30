# Audit kinds

What `factory audit collect` gives per kind.

## setup

Facts: test and lint `commands` with sources, CI `run:` steps, the recipe summary.
Rules: `no_test_command`, `missing_test_script`, `checks_unset`, `recipe_broken`,
`base_red`, `ci_local_mismatch`, `submodules`, `pythonpath`, `relative_symlink`.
Judge: a mismatch is real only when CI and the local command test different things, not a
different flag order. A missing or stale recipe is advice to prove, not a defect.

## harness

Facts: settings keys, rule counts, hook events, env key names, plugin and MCP server names.
Rules: `settings_unreadable`, `check_not_allowed`, `denies_factory`,
`local_settings_tracked`, `plugin_collision`.
## instructions

Facts: stale references in CLAUDE.md, AGENTS.md and `.claude/` skills, commands and agents;
the rule lines; `duplicate_rule` pairs; `always_loaded_bytes`. Find `contradiction` from the
rule lines. Candidates and read-for classes: "docs and instructions" below.

## comments

Rules: see "comments" below.

## docs

The `instructions` reference rules over every other tracked Markdown file, plus the CLI
rules; see "docs and instructions" below.

## deadcode

Candidates cover functions, classes, methods and modules in Python and JavaScript, and package.json
dependencies. A Python entry point, test, `__init__` or `__main__` is no candidate. `doubt` lists
names reached at run time.
