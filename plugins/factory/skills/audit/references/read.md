# Judging candidates and reading a repo

## How to judge

1. One candidate at a time: open the cited line and the code it depends on, then keep it as a
   finding or list its `id` in `dropped` with a one-line reason (TODO and suppression drops
   need `quote`; see `dropped` below). One that gets neither is listed under `rejected`, and
   the report is incomplete.
2. A kept candidate keeps its `path`, `line`, `rule` and `quote`; to change its rule or
   line, add `"candidate": "<id>"`.
3. Report a finding only when you can say, from what you read, why it is a problem; when
   unsure, leave it out.
4. Cite the 1-based `line` of the problem itself (the comment line, the stale link, the
   definition line) as Read shows it, with `quote` copied exactly.
## How to read (hybrid)

1. Read every file that `factory audit next <kind>` names (`--chunk <n>` for your chunk) in
   full, first line to last; do not sample, skim or stop early. Name `scope.skipped_large`
   files in `notes` instead.
2. Open the other files a problem depends on before you decide.
3. Write the draft (a chunk agent writes `chunk_draft`) with those files in `covered`, and save
   it (`factory audit save <kind> --chunk <n>` for a chunk).

## Before you call a name stale or dead

- Check the tool config first: `tox.ini` and `tox.toml` env names, `pyproject.toml` tables and
  scripts, `setup.cfg`, `package.json` scripts, `Makefile` targets, CI workflow steps. A name
  defined there is not stale.
- Names in `__all__`, in a package's public re-exports or in a back-compat re-export are alive
  unless the director says otherwise.

## comments

Scope: every source file, tests included; not Markdown.

Candidates:

- `todo_no_ticket`: a TODO, FIXME, XXX or HACK comment with no ticket id, issue link or owner.
- `bare_suppression`: a lint or type suppression (noqa, type: ignore, pylint: disable,
  eslint-disable, @ts-ignore, @ts-expect-error, nolint, etc.) with no code and no reason
  on the same line or the line above.
- `code_only_suppression`: a suppression naming an error code (`noqa: E402`,
  `type: ignore[attr-defined]`) with no reason. Not listed when `audit.code_is_reason` is true
  (default false).

Read for:

- `commented_code`: disabled code, not prose. One finding per
  contiguous block, cited at its first line.
- `restates_code`: a comment that only says what the code already says, paraphrase included;
  it adds no reason, constraint or context.
- `stale_comment`: a comment now false about its code: wrong parameter, default, return or
  behaviour, or names a function or file that no longer exists.

Never findings: licence headers; docstrings and JSDoc that document an API; usage examples;
tool directives that are not suppressions (shebangs, encoding lines, "use strict", pragmas
that enable checks); comments that give a reason, a constraint, a warning or a link; a
suppression whose reason is given; a commented-out block that says why it is kept; section
headings in a long file. A reason in the adjacent comment is not a restatement.

## docs and instructions

Scope: `docs` reads every documentation file (README, docs/, guides, CONTRIBUTING; not
CHANGELOG); `instructions` reads CLAUDE.md, AGENTS.md and `.claude/` Markdown. Read the
source they describe to check every claim.

Candidates:

- `stale_path`: a link or path to a file or directory not in the repository.
- `dead_link`: a relative link whose target does not exist; `dead_anchor`: a #anchor that
  matches no heading in its target.
- `dead_command`: a command (npm run X, make X, python -m X, a script path) the
  repository does not provide.
- `unknown_subcommand` / `unknown_flag`: the repository's own CLI shown with a subcommand or
  flag its source does not declare.
- `instructions` only: `stale_import` (an `@path` import that does not exist) and
  `duplicate_rule` (two rules that say the same thing).

Read for:

- `removed_symbol`: a named function, class, method, export, option key, config field,
  environment variable or endpoint the code no longer has.
- `wrong_fact`: a concrete claim the code contradicts: a default, a limit, a port, a return
  shape, a status code, a file format, a behaviour.
- `docs` only: `unknown_prop`, a component shown with a prop it does not accept.
- `instructions` only: `contradiction`, two rules that cannot both be followed (not a
  `duplicate_rule`); needs `cites` with two entries, each with its own quote.

Never findings: paths in hypothetical examples or placeholders (`<your-file>`, example.com,
foo/bar); external URLs you cannot check; text in fenced blocks that is output, not a command;
style or wording opinions; missing documentation.

## deadcode

No scope. Add a finding the rules missed only when you came across it
while judging; not a free read. Tests count as users of code.

- `unreferenced`: a function, class, method, constant or component used nowhere. Comments, docs and export lists alone are not a use.
- `unreferenced_module`: a source file that nothing imports and that is not an entry point.
- `unused_dependency`: a declared dependency no file imports or invokes (scripts, config
  files and CLI tools named in package scripts count as uses).

Never findings: entry points named in package manifests, bin fields, scripts, HTML script tags
or framework conventions; public API the package exports (the main/exports entry and its
re-exports); test functions. Names reached by string lookup, decorators, registries,
base-class overrides or reflection are a finding only when you can show them unreachable;
otherwise report them with confidence `doubt`.
