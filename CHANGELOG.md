# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). One version
number covers the marketplace and every plugin in it.

## [Unreleased]

### Added

- `factory diagnose`: read-only JSON of repo facts (languages, package managers, test, lint
  and CI commands found with their source lines), harness state (key names and counts only,
  never values) and factory state. Runs no project command.
- `factory profile prove` and `profile show`: run candidate test and lint commands in a
  scratch worktree of HEAD, leaving the checkout untouched, and write
  `.factory/profile/recipe.toml` (ignored by git) with the sha256 of each command's input
  files at HEAD. Exit 126 or 127, zero tests counted or a missing script marks a command
  broken. Only recognised runner calls or recorded checks are run. `factory begin` and
  `factory verify` re-prove a stale recipe and report it; with no recipe they are unchanged.
- `factory audit collect`, `audit save`, `audit show`, `audit guide` and `audit next`: six read-only audit kinds (setup,
  harness, instructions, comments, docs, deadcode). Saved reports live in `.factory/audit/`,
  which git ignores by default. For instructions, comments, docs and deadcode the pattern rules
  list every candidate of the classes they can enumerate (paths, links, commands, CLI flags,
  TODOs, suppressions, unused definitions) and the skill must keep or drop each one with a
  reason; for instructions, comments and docs it also reads every file in scope (`collect`
  gives the files in directory chunks) for the classes only a read finds. `audit save`
  refuses an unjudged candidate and a citation whose file is missing, whose line is out of
  range, or whose line does not hold the finding's `quote`. It also refuses a hybrid report
  with in-scope files not covered unless given `--partial "<reason>"`, which marks the report
  incomplete in `audit show` and `diagnose` with "N of M files read"; `--partial` is refused
  when no in-scope file is covered. The flow needs only `factory` commands plus Read
  and Write: `audit guide <kind>` prints the judging rules from the skill's references, the
  skill writes its draft to `.factory/audit/drafts/<kind>.json` (the one writable path under
  `.factory/audit/`) and saves with `audit save <kind> --draft`, and `audit next <kind>` names
  the next chunk the draft has not covered. Files over 1 MB are recorded as `skipped_large`.
  `[audit] code_is_reason` (default false) decides whether an error code alone,
  as in `noqa: E402`, counts as a suppression's reason. A `todo_no_ticket`, `bare_suppression`
  or `code_only_suppression` candidate is dropped only with a `quote` of its reason from within
  2 lines (an issue reference such as `#123`, `owner/repo#123` or `ENG-4` counts, and a TODO
  needs one; the error code alone does not); otherwise `save` keeps it as
  a finding marked `drop_refused`. Each hybrid `covered` entry is `{path, lines, last}`, and
  `save` refuses one whose line count or last non-empty line does not match the file.
  `audit save` keeps the findings that hold and lists each one that does not (a quote not on
  its line, a candidate left unjudged) under `rejected` with why; only a draft of the wrong
  shape, a false covered entry or unread chunks refuse the whole save. A quote may be a line's
  whole comment however short. Hybrid kinds can be read one chunk per agent:
  `audit next <kind> --chunk N` gives the chunk's files and candidates, `audit save <kind>
  --chunk N` checks and stores that chunk's draft, and the final `audit save <kind>` merges
  them, keeping the drafts and chunks when items were rejected so a fixed save can follow.
  `--partial` needs at least one whole chunk read. The default permission profile allows
  `Edit(/.factory/audit/drafts/**)` (an `Edit` path rule also covers `Write`), so chunk agents
  can write their drafts without the skill's pre-approval. When a kind has more than one chunk,
  the final save is refused until every chunk is stored with `--chunk N`, so one draft cannot
  stand in for the fan-out. `audit wait <kind> [--timeout S]` blocks until every chunk is
  stored, so the lead waits for its chunk agents with one factory command. Once the report
  for a kind is saved complete at HEAD, `audit save <kind> --chunk N` is refused with
  `report_final` and `audit wait` returns done with `final`; a new commit reopens the audit.
- Skills `factory:help` (front door: diagnose, answer, route; asks once before running a
  project command) and `factory:audit` (judge, save, and turn picked findings into tickets
  through `factory:start`; unattended runs only report).

The audit commands, the `factory:audit` skill and its docs were approved 2026-12-13. The other
new commands, `factory:help` and the AD-14 amendment in `docs/ARCHITECTURE.md` are pending
director sign-off.

## [1.0.0] - 2026-12-13

First release of the Software Factory plugin marketplace.

### Added

- `factory` core plugin:
  - Kernel CLI (`factory`), the only writer of project state under `.factory/`, with setup,
    doctor, repair and uninstall, config overrides, the intent record, frozen acceptance
    examples, run records with claims and checked phase changes, risk tiers, and the
    PreToolUse guard, SessionStart status and Stop hooks.
  - One loop from ask to sealed run: `factory begin` opens a run on a fast, full or high
    lane; `factory verify` checks the change against a fair base, reruns every done ticket's
    examples and the tests of mapped features the change can reach; `factory seal` records
    the result and, in a lane, lands it on the integration branch after checking the merged
    tree.
  - `factory next` continues through the backlog: open runs, then frozen tickets, then
    imported backlog tickets, honouring `after:` dependencies.
  - Feature map (`.factory/features.json`, `factory feature`) for regression selection and
    parallel safety.
  - Skills: `start`, `setup`, `intake`, `loop`, `principles`, `stack`, `improve`.
  - Agents: `verifier` (a second read of a judged ticket) and `reviewer` (advisory findings);
    neither has the Write or Edit tool.
- `factory-design` module: `design`, `smell-audit`, `refactor`, `pattern-judgment`,
  `unslop`.
- `factory-ship` module: `check`, which says ship or hold with evidence, and the
  `factory-ship-report` script.
- `factory-bugs` module: `report`, which turns a bug report into a reproducible issue with a
  failing check.
- Eval cases for every skill (not yet run), the skill linter, the doc checks and the
  `scripts/check.sh` gate, run in CI.

[Unreleased]: https://github.com/sbeeredd04/software-factory/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/sbeeredd04/software-factory/releases/tag/v1.0.0
