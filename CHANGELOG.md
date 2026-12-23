# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). One version
number covers the marketplace and every plugin in it.

## [Unreleased]

### Added

- The agent says which of its picks are guesses, and a fresh reader decides those again (pending director sign-off): in `factory:start` each pick
  on the list of choices names the entries of the record that make it expect that, or says guess, guesses first. Before anything is asked or built
  the guesses go to `factory:stand-in`, which reads the whole record for how the director decides and puts the other way beside each one. On
  the lists of 38 runs the guessed points decided as the person wants rose from 44 to 72%, and to 55% with another person's record (H74).
- Everything the director settles during a ticket goes on the record, one line with its case: answers, corrections and later wishes, not only
  lasting rules. `factory intent append` takes several at once, a line `- <entry>` each.
- Every session with a person says a request back (pending director sign-off): the line a session starts with now asks the
  agent to list the choices a request leaves open, each with its pick, before the first edit, and to wait; with nothing open it
  builds at once. No ticket and no command needed. On 24 one-line asks 20 came out right, against 7 without the
  sentence (H55). `[session] say_back = false` turns it off.
- The session line says so when `.factory/authority.toml` cannot be read, and `factory land --remote` says so when no workflow reports
  the `factory/verify` check it waits for.
- Overturned tests (pending director sign-off): when a change rewrites or deletes a test that was there before,
  `factory verify` runs its old text on the new code and lists each test that passed before and fails now. The report, the
  pull request and `factory assumed` number these lines; the director strikes one with `factory strike`. It never
  changes the verdict.
- `factory retire` (pending director sign-off): a frozen example that a newer ruling of the director contradicts is taken out of the
  checks and listed in the report. Without it a struck pick that an example held could not be taken back.
- A change with no test to write passes, and the report says so (pending director sign-off): one that touches only
  documentation, and one the agent verifies with `--same-behaviour`, which needs a test of the changed code that passes
  before and after and is a numbered line the director can strike.
- One numbered list of choices: `factory assume` takes several at once, a line `- <choice>` each, and verify's brief asks for them before
  seal. In 14 of 28 runs the closing message had numbered choices that the record did not hold and `factory strike` did not know; with
  the change in none, and the records hold 51 choices instead of 14 (H59).
- "Take the next story from our BMad backlog": `factory:start` finds it in BMad's files, passes over what waits for a person, puts the
  story, its requirements and its path into the ticket, and leaves the board to BMad. In a rehearsal the old text kept only the
  director's sentence, and 2 of 3 sessions wrote `done` into BMad's plan themselves.
- `factory freeze` runs each example once, on the code without the change, and locks nothing while one of them could never pass
  verify: it names no command, cannot run, does not parse, holds no test or passes already (pending director sign-off). Such an
  example used to be frozen for good, and the run parked or the ticket was closed and written again. `fails_today` says how the
  others fail, and `--undo` unlocks them until the run changes any code.
- A `kind: refactor` ticket can end: its examples pass before and after the change, which verify used to call a failure.
- A check that hits a time limit of five minutes or less gets a second try before the run parks on it.
- The whole test suite at every verify and local landing (pending director sign-off), last and for at most
  `checks.suite_seconds` (60; 0 leaves it out). A test that neither its name nor an import ties to the change ran nowhere before, and two
  lanes that break each other could both land. A suite that takes longer is reported as not run and left alone for a day.
- `factory seal` returns `say`, the text for the director: what was checked, what was not, one numbered list, the branch. The skills
  ask for that and one to three lines on what is different now, nothing else; `body` is the same for a pull request. A median of
  291 words instead of 420, with as many tasks right after one read (H60).
- Each choice is listed once: verify's brief asks for the choices first and then for the limits that no choice says already. In 48
  runs 39 of 58 limits repeated an assumption, so a list grew by half and a struck choice still stood among the limits.
- An unattended session can no longer answer a parked question or give a run a new attempt budget; the director does.
- `factory intent append` reads the entry from standard input when `--text` is left out, and `factory:start` records a rule
  the director says in passing before it builds, so the next session reads it (H54).
- Planted breaks (pending director sign-off): `factory profile prove` records, for each
  proven command, whether it was seen failing on a planted break (a reversible mutant of the
  source, or a `--break PATCH`). `factory verify` lists checks never seen failing as
  `unproven_checks`, as advisory only: it never fails a verdict and never refuses `land` or
  `seal` (H45n).
- Principle checks (pending director sign-off): `factory principle prove ID --break PATCH`
  records a regex or command check for a principle, proven only when it passes on HEAD and
  fails on the patch. `factory verify` blocks a proven violation with file:line and lists
  principles without a proven check as advisory.
- Reproduced findings (pending director sign-off): `factory finding add` records a fresh
  reviewer's finding with a command; it blocks only when the kernel's rerun fails on the change
  and passes on the fair base. Verify reruns blocking findings until they pass.
- Verdict bound to the patch (pending director sign-off): each verdict records the
  `git patch-id --stable` and exact-diff sha256 of the change; `factory land` and the
  non-lane `factory seal` refuse a patch that differs from the one the last pass verified.
  `factory verify` then runs again from integrate, so the refusal has a way forward.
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
- Skills `factory:help` (front door: diagnose, answer, route; asks once before running a
  project command) and `factory:audit` (judge, save, and turn picked findings into tickets
  through `factory:start`; unattended runs only report).

The new commands, skills and the AD-14 amendment in `docs/ARCHITECTURE.md` are pending
director sign-off.

### Fixed

- **32 faults that an outside look at the changes above found in the kernel, 19 of them serious.** Its own 1,700 tests had not. Each is repaired with a test that failed before:
  - *Which change is judged.* `factory verify` counted everything since a run was cut, so another ticket's landed test could earn the
    pass for a change nobody had tested. It now starts after what the run's branch took in since. `verify` and `seal` refuse while another
    branch is checked out (`wrong_branch`), and `seal` while a file of the change is in no commit (`uncommitted`).
  - *Where a run starts.* `factory begin` starts from the work a ticket comes after, from a named branch's own tip, and after a squash or
    rebase merge from the shared branch. It no longer takes an open run's loose edits along, says how many commits of the branch
    it was called on the new run lacks, and takes a run up again whose ticket is committed only on its own branch.
  - *Where work goes.* In a project with only a default branch, preflight, the unattended guard, lanes and landing now use the branch that
    `begin` and `seal` use. The kernel merges only into an integration branch: without one `seal` ends a lane's run on its branch, `land`
    refuses (`no_integration_branch`) and `land --remote` stops at a pull request that is ready to merge.
  - *A project's first hour.* `factory setup --commit` no longer makes a first commit that leaves the project's code out, nor refuses a
    settings file the director committed or git ignores. `begin` names the way out where there is no repository or no commit, and refuses a
    base that lacks the set-up (`base_without_setup`).
  - *Which file is a test.* One answer everywhere, also for names git quotes, other languages' test names, a project in a subfolder of its
    repository, a test path the recorded command names, a coverage threshold, and a helper named like a test. With no test command on
    record a wrong change could pass while its own test was red.
  - *What verify's own runs leave.* It is no part of the pass. After a killed run newer work is never overwritten. What a command started
    stops when the command ends, and SIGTERM or SIGHUP stops the test run and puts the tree back.
  - *Frozen examples.* A helper file beside them is locked and not judged, a spike passes once its decision is recorded, `--undo` judges the
    run and not the checkout, and an example is no longer refused for a script or an export that the change will add.
  - *Struck lines.* `seal` and `land` wait for a pass after a strike (`struck_line`). A struck line stays under its number with the rule that
    holds instead, a line struck again has one rule, and the follow-up starts where the work is. A struck retirement puts the example back.
  - *Sessions.* A turn with a person may end on a numbered list or a question in any script before the first edit. No unattended session
    moves a parked run. Hooks find the project from a subfolder, and the guard no longer reads the words of a ruling or a pull request as
    commands.
  - *Input.* Text that is not UTF-8 is refused before anything is written (`invalid_text`), and no error ends in a traceback.
  - *What the report claims.* It says "the whole test suite passes" only when every configured test command ran whole and passed.
- A wrong test no longer passes in a project with no test command on record, as in one that began empty. `factory verify` ran a pytest or
  unittest file as a plain script there, which tests nothing and exits 0, and ran no JavaScript test at all, so right work could never
  pass. It now uses the runner the project's own files name.
- `factory config set-checks` keeps what else `[checks]` sets. It dropped `timeout_seconds` and `whole_suite`.
- A pull request goes into the branch the remote has: `factory seal` names it (`into`), the integration branch, or the default one
  when there is no such branch on the remote, as in most projects. The loop used to ask for `dev` there and fail.
- A verified run can always finish. One untracked file git cannot add (a dotfile Claude Code's Linux
  sandbox masks, an unreadable file, a nested repository) made the patch binding fail silently, so
  `factory verify` passed with no binding, `factory seal` refused it (`unbound_verdict`) and
  `factory verify` refused to run again (`wrong_phase`). Such paths are now left out and named, no pass
  is recorded without a binding, and verify runs again from integrate when the pass no longer covers
  the patch. The same files no longer break a base window, a lane checkpoint or the lane's clean check.
- The mocha test count reads its summary lines anywhere in the output (`re.M`), so a mocha
  `npm test` that passes is no longer marked broken for zero tests (H45).
- A land refused because only the exact diff changed (a whitespace edit `git patch-id` ignores)
  names the old and new diff sha256 instead of two identical patch-ids (H45).
- A planted mutant that crashes pytest at import (a conftest that fails to import, a circular
  import) is invalid, not a kill; a pytest kill needs exit 1 (H45).
- The planted-break mutator changes executable code only: it skips strings, docstrings, comments
  and `if TYPE_CHECKING:` blocks, and config, example, docs and benchmark files (H45).
- `factory profile prove` runs in the checkout when it matches HEAD, so planted mutants reach
  code an editable src-layout install imports and ignored generated files are present. Each
  mutant or break patch is written inside the fair base's journal and restored on exit, on a
  signal, or by the next prove, verify or repair. A dirty checkout is still proven in a scratch
  worktree; the recipe's `proven_in` says which (H45).
- The fair base's restore stamps each restored file with the current time. It used to put
  back the old mtime, so cargo or make could keep a build of the reverted base or a planted
  mutant (H45 follow-up).
- `factory profile prove` still proves in the checkout after `factory setup` and an editable
  install: their `.claude/`, `.factory/`, `.venv` and `*.egg-info` output does not count as a
  change (H45 follow-up).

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
