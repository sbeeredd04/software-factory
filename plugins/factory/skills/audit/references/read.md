# Judging candidates and reading a repo

For `instructions`, `comments`, `docs` and `deadcode`, `factory audit collect <kind>` gives
`candidates`: every line a rule matched, each with an `id`. The rules cover the classes a
pattern can enumerate in full (paths, links, commands, CLI flags, TODOs, suppressions, unused
definitions). `hybrid` kinds also give `scope` (the files to read, in directory chunks) and
`read_for`: the problems no rule finds, which only a read can.

## How to judge

1. Take the candidates one at a time. Open the cited line and the code it depends on, then
   keep it as a finding or list its `id` in `dropped` with a one-line reason. TODO and suppression drops also
   need `quote`, the reason text from within 2 lines (an issue reference such as `#123` or `ENG-4` counts for both; a TODO needs one). Every candidate
   gets one of the two; `audit save` lists one left out under `rejected` and marks the report
   incomplete.
2. A kept candidate keeps its `path`, `line`, `rule` and `quote`; to change its rule or
   line, add `"candidate": "<id>"` so the kernel can match it.

## How to read (hybrid)

1. Run `factory audit next <kind>` (or `--chunk <n>` for your chunk) for the chunk's `files`
   and `candidates`. Read every file in it in full, from the first line to the last. Do not
   sample, skim or stop early. Then Write the draft (a chunk agent writes `chunk_draft`) with
   those files added to `covered` as `{path, lines, last}` (the line count and the last
   non-empty line, which `save` checks against the file), and save it (`save <kind> --chunk <n>`
   for a chunk). `save`
   refuses in-scope files missing from `covered` unless you pass `--partial "<reason>"`,
   which is only for stopping part way after reading chunks, never instead of reading.
   Files in `scope.skipped_large` are over 1 MB; name them in `notes` instead of reading them.
2. Look for the classes in `read_for`. Judge each problem against the file you just read and
   the code it talks about. Open the other files a problem depends on before you decide.
3. Never edit, create, move or delete a project file, and never run the project's commands.
   Use one `factory` command per Bash call, and Read and Write; no Edit, pipelines, loops or
   heredocs.

Precision matters as much as recall. Many lines look like problems and are not. Report a
finding only when you can say, from what you read, why it is a problem. When unsure, leave it
out.

Every finding cites `path` and the 1-based `line` of the problem itself (the comment line,
the stale link, the definition line) as the Read tool shows it, and `quote`: the text of that
line, or a distinctive part of it, copied exactly. `audit save` rejects a finding whose line
does not hold the quote and lists it with why; re-read the file and fix the line or drop the
finding.
Never guess a line.

## Before you call a name stale or dead

- Check the tool config first: `tox.ini` and `tox.toml` env names, `pyproject.toml` tables and
  scripts, `setup.cfg`, `package.json` scripts, `Makefile` targets, CI workflow steps. A name
  defined there is not stale.
- Names in `__all__`, in a package's public re-exports or in a back-compat re-export are alive
  unless the director says otherwise.

## comments

Scope: every source file (tests included); Markdown is out of scope.

Candidates (every one is listed; judge each):

- `todo_no_ticket`: a TODO, FIXME, XXX or HACK comment with no ticket id, issue link or owner.
- `bare_suppression`: a lint or type suppression (noqa, type: ignore, pylint: disable,
  eslint-disable, @ts-ignore, @ts-expect-error, nolint and the like) with no code and no reason
  on the same line or the line above.
- `code_only_suppression`: a suppression that names an error code (`noqa: E402`,
  `type: ignore[attr-defined]`) but gives no reason. The project setting
  `audit.code_is_reason` (default false) decides whether a code alone is enough; when it is
  true these are not listed.

Read for (no rule lists these):

- `commented_code`: comment lines that are disabled code rather than prose. One finding per
  contiguous block, cited at its first line.
- `restates_code`: a comment that only says what the next line or the code it sits on already
  says, paraphrase included ("increment i", "return the result", "loop over users"). It adds
  no reason, constraint or context.
- `stale_comment`: a comment that is now false about the code it describes: wrong parameter,
  wrong default, wrong return, wrong behaviour, names a function or file that no longer exists.

Never findings: licence headers; docstrings and JSDoc that document an API; usage examples;
tool directives that are not suppressions (shebangs, encoding lines, "use strict",
type-checker pragmas that enable checks); comments that give a reason, a constraint, a
warning or a link; a suppression whose reason is given; a commented-out block that says why
it is kept; section headings that organise a long file. A reason in the comment next to a
line is not a restatement of it.

## docs and instructions

Scope: `docs` reads every documentation file (README, docs/, guides, CONTRIBUTING; CHANGELOG
is history and out of scope); `instructions` reads CLAUDE.md, AGENTS.md and `.claude/` Markdown.
Read the source code they describe so you can check every claim.

- `stale_path`: a link or path to a file or directory that is not in the repository.
- `dead_link`: a relative link whose target does not exist; `dead_anchor`: a #anchor that
  matches no heading in its target.
- `dead_command`: a command (npm run X, make X, python -m X, a script path) that the repository
  does not provide.
Candidates: `stale_path`, `dead_link`, `dead_anchor`, `dead_command`, `unknown_subcommand`,
`unknown_flag`, and for `instructions` `stale_import` and `duplicate_rule`. Read for:
`removed_symbol` and `wrong_fact`, plus `unknown_prop` in `docs` and `contradiction` in `instructions`.

- `removed_symbol`: a function, class, method, export, option key, config field, environment
  variable or endpoint the text names that the code no longer has.
- `unknown_subcommand` / `unknown_flag`: the repository's own CLI shown with a subcommand or
  flag its source does not declare.
- `unknown_prop`: a component shown with a prop the component does not accept.
- `wrong_fact`: a concrete claim the code contradicts: a default value, a limit, a port, a
  return shape, a status code, a file format, a behaviour.
- `instructions` only: `stale_import` (an `@path` import that does not exist),
  `duplicate_rule` and `contradiction` (two rules that cannot both be followed; both need
  `cites` with two entries, each with its own quote).

Never findings: paths in clearly hypothetical examples or placeholders (`<your-file>`,
example.com, foo/bar); external URLs you cannot check; prose inside fenced blocks that is
output, not a command; style or wording opinions; missing documentation.

## deadcode

No scope: the rules are the candidate list. Judge each candidate one by one; add a finding
the rules missed only when you came across it while judging. This is not a free read.
Tests count as users of code.

- `unreferenced`: a function, class, method, constant or component defined but used nowhere in
  the repository. Comments, docs and export lists alone do not count as a use.
- `unreferenced_module`: a source file that nothing imports and that is not an entry point.
- `unused_dependency`: a declared dependency that no file imports or invokes (scripts, config
  files and CLI tools named in package scripts count as uses).

Never findings: entry points named in package manifests, bin fields, scripts, HTML script tags
or framework conventions; public API that the package exports for outside users (the
main/exports entry and what it re-exports); test functions; names reached by string lookup,
decorators, registries, base-class overrides or reflection. When a name might be reached
dynamically and you cannot prove it unreachable, report it with confidence `doubt`.
