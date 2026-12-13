# Audit kinds

Each kind: what `factory audit collect` gives, and how to judge it.

## setup

Facts: test and lint candidates with sources, CI `run:` steps, the recipe summary.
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
Rules: `stale_path`, `dead_command`, `dead_link`, `dead_anchor`, `removed_symbol`,
`stale_import`, `duplicate_rule`, `contradiction`.
Judge: a `contradiction` is yours to find from the rule lines: two rules that cannot both be
followed. It needs `cites` with both file and line. Two rules that say the same thing are a
`duplicate_rule`, not a contradiction.

## comments

Rules: `todo_no_ticket` (a TODO, FIXME, XXX or HACK with no ticket or link),
`bare_suppression` (noqa, type: ignore, eslint-disable and the like with no reason),
`restates_code` (a comment that says what the next line says). Licence headers, tool
directives and comments that give a reason are never findings.

## docs

Same reference rules as `instructions`, over every other tracked Markdown file (CHANGELOG
is skipped). Judge: a path in an example or a placeholder is not stale. Commands in fenced
blocks are checked; prose in them is not.

## deadcode

Rules: `unreferenced` (a module-level Python function or class, or a JavaScript function,
named nowhere else in the repo) and `unused_dependency` (a package.json dependency no file
imports). `doubt` lists names reached by string, decorator or dynamic lookup: keep one only
when you can show it is unreachable. Entry points named in packaging files are never dead.
