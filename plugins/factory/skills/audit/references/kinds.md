# Audit kinds

Each kind: what `factory audit collect` gives. `setup` and `harness` are judged from these
facts. For `instructions`, `comments`, `docs` and `deadcode` the candidates below must each be
judged, kept or dropped with a reason, and the hybrid kinds also read the files for the
classes no rule finds.

## setup

Facts: test and lint `commands` with sources, CI `run:` steps, the recipe summary.
Rules: `no_test_command`, `missing_test_script`, `checks_unset`, `recipe_broken`,
`base_red`, `ci_local_mismatch`, `submodules`, `pythonpath`, `relative_symlink`.
Judge: a mismatch is real only when CI and the local command test different things; a
different flag order is not a finding. A missing or stale recipe is advice to prove, not a
defect.

## harness

Facts: settings keys, rule counts, hook events, env key names, plugin and MCP server names.
Rules: `settings_unreadable`, `check_not_allowed`, `denies_factory`,
`local_settings_tracked`, `plugin_collision`. Cite the settings file with line 0 when the
fact is about the whole file. Values never appear.

## instructions

Facts: stale references in CLAUDE.md, AGENTS.md and `.claude/` skills, commands and agents;
the rule lines; `duplicate_rule` pairs; `always_loaded_bytes`.
Candidates: `stale_path`, `dead_command`, `dead_link`, `dead_anchor`, `stale_import`,
`duplicate_rule`, and the CLI rules listed under `docs`. Read for: `removed_symbol`,
`wrong_fact`, `contradiction`.
Judge: a `contradiction` is yours to find from the rule lines: two rules that cannot both be
followed. It needs `cites` with both file and line. Two rules that say the same thing are a
`duplicate_rule`, not a contradiction.

## comments

Candidates and read-for classes are listed with the reading rules below.

## docs

The same reference rules as `instructions`, over every other tracked Markdown file, plus the
CLI rules; the full list is with the reading rules below.

## deadcode

Candidates cover Python functions, classes and methods, JavaScript functions, classes and
modules, and package.json dependencies. `doubt` lists names reached by string, decorator,
base-class override or a run-time lookup: make one a finding only when you can show it is
unreachable; report the rest with confidence `doubt`.
