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

Candidates: every `todo_no_ticket` (a TODO, FIXME, XXX or HACK with no ticket or link), every
`bare_suppression` (noqa, type: ignore, eslint-disable and the like with no code and no reason
on the line or the line above) and every `code_only_suppression` (an error code but no reason;
listed unless `audit.code_is_reason` is true). Read for: `restates_code`, `commented_code`,
`stale_comment`. Licence headers, docstrings, JSDoc, examples, tool directives and comments
that give a reason are never findings. Judge: a commented-out block kept on purpose says why
next to it; a reason in the adjacent comment is not a restatement.

## docs

Candidates: the same reference rules as `instructions`, over every other tracked Markdown file
(CHANGELOG is skipped), plus `unknown_subcommand` and `unknown_flag` (the repo's own CLI invoked
with a subcommand or flag the source never declares). Read for: `removed_symbol`,
`unknown_prop`, `wrong_fact`. Judge: a path in an example or a placeholder is not stale; a
name defined in tool config (tox env, pyproject, package.json scripts) is not stale. Commands
in fenced blocks are checked; prose in them is not.

## deadcode

Candidates: `unreferenced` (a Python function, class or method, or a JavaScript function or class,
named nowhere else in the repo; comments and export lists do not count as uses),
`unreferenced_module` (a JavaScript file that exports code no file imports, or a Python file no
file imports that is not an entry point, a test, `__init__` or `__main__`) and
`unused_dependency` (a dependency of any package.json that no file under it imports).
`doubt` lists names reached by string, decorator, base-class override or a run-time lookup
anywhere in the repo: keep one only when you can show it is unreachable. Entry points named in
packaging files, names in `__all__` and public or back-compat re-exports are never dead.
