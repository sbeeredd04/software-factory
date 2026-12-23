---
name: 'factory-core'
type: architecture-spine
paradigm: 'microkernel (core plugin + module plugins); the loop is a persisted state machine'
scope: 'Factory core: plugin layout, module contract, setup, project state, intent record, run record, loop, verify, tiers, permission profile, skill evals; modules ship, bugs, design'
status: final
updated: '2026-12-13'
---

# Architecture

The binding architecture contract for the Software Factory plugins. When code, skills or other
docs disagree with this file, this file wins; change it first, in the same pull request. The
R-numbers name the requirements listed in the capability map at the end.

## Design Paradigm

The design is a microkernel.

- **The core plugin, `factory`, owns the kernel.** The kernel is one deterministic CLI, `factory`, and it is the only writer of project state.
- **The core plugin also owns the loop.** That means its skills, agents and hooks.
- **Module plugins add capability.** They declare it through a manifest and reach the kernel only through the CLI.
- **The loop is a state machine.** Inside the kernel, its state is the run record.

```mermaid
flowchart LR
    skills["Core skills, agents, hooks"] --> cli["factory CLI (bin/factory)"]
    mods["Module plugins"] --> cli
    mods -. may invoke .-> skills
    cli --> state[(".factory/ project state")]
    skills -. read only .-> state
    mods -. read only .-> state
```

Dependency rules:

- Arrows point only as drawn.
- The core never imports a module or names one.
- Nothing but the CLI writes `.factory/`. One exception: BMad intake writes ticket files under `.factory/tickets/` through its own skills, and the CLI then freezes and locks them.

## Invariants & Rules

### AD-1: Where the code lives

- **Binds:** all.
- **Prevents:** plugin files scattered outside the marketplace layout.
- **Rule:**
  - The marketplace file is `.claude-plugin/marketplace.json` at the repository root. Each plugin lives in `plugins/<name>/`.
  - This contract is `docs/ARCHITECTURE.md`. The skill standard is `docs/SKILL-STANDARD.md`.
  - Pull requests target `dev`.

### AD-2: Name and addressing [ASSUMPTION]

- **Binds:** all skills, agents, scripts.
- **Prevents:** skill name collisions with other plugins, and renaming skills one by one after release.
- **Rule:**
  - The core plugin is `factory`.
  - Its skills are addressed as `factory:<skill>`. Short names:
    <!-- check:skills plugins/factory/skills -->
    `start`, `setup`, `intake`, `loop`, `principles`, `stack`, `improve`, `help`, `audit`.
    <!-- /check:skills -->
    `help` and `audit` are pending director sign-off (AD-14).
  - Module plugins are named `factory-<module>`.
  - Renaming after release changes plugin names only.

### AD-3: Every module is a Claude Code plugin

- **Binds:** R1, R2.
- **Prevents:**
  - two module formats;
  - a second dependency resolver;
  - modules that install by copying files into `.claude/`.
- **Rule:**
  - **Layout:** each module, the core included, is a plugin directory `plugins/<name>/`. The repo's `.claude-plugin/marketplace.json` lists it with a relative `./plugins/<name>` source.
  - **Dependencies:**
    - They go in the native `dependencies` array of `.claude-plugin/plugin.json`, as bare names.
    - Version ranges are added only once release tags `<plugin>--v<version>` exist, because ranges resolve against those tags.
    - A module depends on `factory`.
  - **Module manifest:** beside plugin.json sits `factory-module.json`: `{"schema": 1, "name", "version", "adds": {"skills": [], "agents": [], "hooks": [], "checks": []}}`. Doctor reads it.
  - **Static check:** `factory module check` validates every plugin under a root. It checks:
    - names agree across plugin.json, the manifest and the marketplace;
    - versions agree across plugin.json and the manifest, and with the marketplace entry when it gives a `version`;
    - every dependency exists in the marketplace;
    - there are no cycles;
    - every `adds` path exists.
  - **Install time:** Claude Code enforces dependencies and refuses to disable a plugin that others depend on.
  - **Missing dependency:** doctor reports a missing dependency as `missing_dependency`.

### AD-4: One writer of project state

- **Binds:** R2, R3, R8, R9, R12, R13, R14.
- **Prevents:**
  - state written in different shapes;
  - races between runs;
  - one giant file that every builder edits.
- **Rule:**
  - **The CLI:** the kernel is `plugins/factory/bin/factory`, a `python3` script.
    - It is on the Bash tool's PATH while the plugin is enabled.
    - Its code lives in the package `plugins/factory/factory_cli/`.
    - The package has one module per area (`project`, `config`, `setup`, `modules`, `intent`, `tickets`, `runs`, `tier`, `guard`, `context`) and a thin dispatcher, `cli.py`.
    - Pending director sign-off: three read-mostly areas, `diagnose` (repo, harness and factory facts; writes nothing), `profile` (`profile prove` runs candidate commands on HEAD, in the checkout when it matches HEAD and in a scratch worktree otherwise, and writes `.factory/profile/recipe.toml`) and `audit` (`audit collect` reads and creates the empty `.factory/audit/drafts/`; `audit save` writes `.factory/audit/<kind>.json`). Their helpers register no command: `facts`, `audit_harness`, `audit_guide`, `audit_comments`, `audit_refs`, `audit_cli`, `audit_dead`, `audit_dead_js`, `audit_cite`, `audit_scope`, `audit_verify`.
    - Helper modules hold what several areas share and register no command: `claims` (claim locks and the per-record write lock), `settings` (the `.claude/settings.json` merge), `shell` (command parsing for the guard), `protect` (kernel-owned and frozen paths), `override_checks` (the `[checks]` splice behind `config set-checks`), `lanes` (frozen examples placed in a lane for a run, and which landed tickets a checkout already holds) and `trailers` (the record-only `Factory-Verify` and `Factory-Feature` lines; approved by the director, 2026-12-13).
    - It uses the Python stdlib only, version 3.11 or later.
  - **Who calls it and how:**
    - Skills run `factory <command>` and grant `allowed-tools: Bash(factory *)`.
    - Hooks run `"${CLAUDE_PLUGIN_ROOT}/bin/factory"`.
    - Tests run the file directly.
  - **Project root:** `--project DIR`, else the project `CLAUDE_PROJECT_DIR` lies in, else the git top level of the cwd. A session started in a subfolder works on the same project: it is the folder itself when that holds `.factory/installed.json`, else the nearest one above it in the repository that does, else the git top level.
  - **State root (approved by the director, 2026-12-13):** when the project is a linked git worktree (a lane: its git dir differs from the common dir) and the main worktree, listed first by `git worktree list --porcelain`, has a `.factory/`, every command reads and writes live state (runs, claims, tickets, features, intent, config, installed.json) in the main worktree's `.factory/`. Git, tests and examples still run in the lane. The base-revert journal (AD-9) stays in the lane's own `.factory/cache/`, so each lane reverts and restores only its own tree. A frozen example's run line names `.factory/tickets/<id>/...` relative to the checkout, so verify and regress place the shared, hashed bytes at that path in the lane for the run and remove them after; a lane copy that differs is refused (`lane_copy_differs`). The guard protects kernel files and frozen examples in both the shared `.factory/` and the lane's copy. Anything else keeps its own `.factory/`, and so does a linked worktree that was set up before the main one and holds run records of its own, which git does not track: they stay there, visible, until they are gone, and are not merged into the main worktree's. Where the main worktree holds a run on the branch checked out there, it is that run's lane, whatever was written into it.
  - **Writes are atomic:** write a temp file in the same directory, then rename it.
  - **Output and exit codes:** every command prints one JSON object on stdout.
    - Exit 0: ok.
    - Exit 1: refused, with `{"error": {"code", "message"}}`. An unexpected Python error is reported the same way with code `internal`, never as a traceback.
    - Exit 2: usage error.

### AD-5: Tracked project state layout

- **Binds:** R3, R8, R9, R12, R13.
- **Prevents:** intent or evidence landing in ignored folders.
- **Rule:** the target project's state lives under `.factory/`:

```text
.factory/
  overrides.toml          # project-owned; setup creates it once and never rewrites it; config set-checks rewrites only [checks]
  authority.toml          # the director's grants and integration branch; kernel-protected, written by hand only, never by a command
  autopilot/sessions.json # the Claude Code sessions the autopilot launcher marked unattended; ignored by git (setup's .gitignore)
  autopilot/heartbeat.json # the unattended session's last hook (SessionStart, Stop, a guarded command), read by the re-waker
  autopilot/waker.json    # when the re-waker launched a session and which results wait to be read; waker.log holds their stderr
  autopilot/results/      # each launched session's stdout (the --output-format json result), deleted once its cost is read
  installed.json          # schema, core_version, settings_added (what setup merged into .claude/settings.json), pending_settings (a merge it could not write)
  intent/log.jsonl        # append-only intent entries
  intent/INTENT.md        # rendered from log.jsonl; never edited by hand
  tickets/<id>/           # BMad output_folder: ticket.md, examples/, examples.lock
  runs/<id>.json          # run records, ignored: only in the main checkout's .factory/, so no branch switch changes them
  runs/<id>.lock          # claim locks, ignored
  features.json           # feature map (AD-17); kernel-owned, written only by factory feature
  profile/recipe.toml     # pending director sign-off: proven test and lint commands with the sha256 of their inputs at HEAD; kernel-owned, written only by factory profile prove; ignored by default (profile/.gitignore holds *), logs in profile/logs/
  audit/<kind>.json       # pending director sign-off: saved audit reports; ignored by default (audit/.gitignore holds *)
  audit/drafts/<kind>.json  # pending director sign-off: the audit skill's draft, written with a file tool; the one writable path under audit/
  cache/                  # ignored
```

- **Lanes (approved by the director, 2026-12-13):** a lane worktree's own tracked `.factory/` is a copy from when its branch was cut; the kernel neither reads nor writes it (AD-4, state root). Run records, tickets and intent for lane work are written in the main worktree and committed there, not on the lane branch.
- **Defaults:** they ship in `plugins/factory/defaults.toml`.
- **Effective config:** the defaults overlaid by `overrides.toml`, deep-merged key by key. One exception: `run.integration_branch`, the branch the guard protects and `land` merges into, comes only from the director's `.factory/authority.toml` (`[run] integration_branch`) or the defaults; a value in `overrides.toml` is ignored, and when it differs and `authority.toml` sets none, doctor reports `ignored_override` and `land` refuses. When `authority.toml` does not parse, the branch is unknown: the guard applies its unattended rules to every branch, and `land` and `preflight` refuse with `corrupt_grants`.
- **Unknown keys:** doctor reports an unknown key in overrides. It is never dropped.
- **Check commands:** `factory config set-checks [--test CMD]... [--lint CMD]...` atomically rewrites only the `[checks]` table of `overrides.toml`.
  - The `[checks]` block (its header line through its last key line) is rewritten whole, so comments and other keys inside it are dropped. Every other byte of the file stays as it was, comments and other tables included; the file and the table are created when missing. A commented `# [checks]` template block is left as it is.
  - A flag not given keeps that key's current value; running it twice with the same commands changes nothing.
  - An empty, `*` or all-of-Bash command is refused (`unsafe_permission`); a `[checks]` it cannot rewrite safely, such as dotted `checks.*` keys, is refused (`unsupported_override`).
- **Ticket ids:** a ticket id is a slug, `[A-Za-z0-9][A-Za-z0-9._-]{0,127}` without `..`; it names `tickets/<id>/` and `runs/<id>.json`. The BMad story it came from is recorded in `ticket.md` frontmatter as `source:`.
- **Ticket order and kind:** `ticket.md` frontmatter may also carry:
  - `after: [id, ...]`: tickets whose runs must reach `done` first (AD-16). It must be a flow list of valid ticket ids, not naming the ticket itself (`invalid_after`).
  - `kind: feature|bug|refactor|spike`, default `feature` (`invalid_kind` otherwise). The kernel only stores and validates it; skills act on it.
  - `factory ticket show <id>` prints `{ticket, kind, after, frozen}`, and `factory freeze` refuses a ticket whose `after` or `kind` is invalid.

### AD-6: Intent record

- **Binds:** R7, R8, R13.
- **Prevents:** edited history, and runs that can't say which intent they used.
- **Rule:**
  - **Entry shape:** each line of `intent/log.jsonl` is `{"id": "I<n>", "at", "type": "spec|principle|decision|preference|note|lesson", "text", "source": "prompt|intake|developer|event", "supersedes": [], "status": "active|pending"}`.
  - **No edits:** lines are never edited.
    - A change appends a line that supersedes an earlier one.
    - A pending entry is resolved by appending an active entry that supersedes it.
  - **What goes in:** everything the director settles while a ticket is worked, as a `decision` in one line with its case: each answer, each correction, each wish that came up once they saw the work, each struck line (`factory strike` writes that one). A rule for more than the ticket is written in general words. The next ticket reads the whole record twice over: for what holds, and for how the director decides (factory:start step 2). Before it picks what nobody has ruled on, the agent looks at the finished ticket with the director's eyes, and names for each pick the entries that make it expect that, or says guess. In the lab this brought the finished code from 53 to 67% of such points, and a short profile written from the record instead did not hold (H67 to H70).
  - **Lessons:** `type: lesson` entries record what a run taught (`--source event` when the loop learns it, `--source developer` when the director says it). The loop's report step writes one after a hard run (retries, a park, a rerun or a mismatch); `factory:improve` promotes repeats into principles, checks or factory issues. INTENT.md shows them under Lessons.
  - **Versions:** the version is the line count, and every run record stores the `intent_version` it read.
  - **Known gap, open for the director:** a run commits the log on its own branch, so a ruling given during one ticket is missing from the log of the next until the first one lands, and two runs that each add a line conflict when the second one lands. Closing it takes a record written when the ruling is given and ids that cannot collide; reading the logs of other branches does not do it, since a branch carries no proof of who wrote a line.
  - **Principles:**
    - Project principles are `type: principle` entries.
    - The factory's own principles ship in the plugin (`references/principles.md`) and are cited, not copied.
  - **Rendering:** `factory intent append` and `factory intent render` rewrite INTENT.md: active entries grouped by type, with pending ones flagged. It prints `version`, `active[]`, `pending[]` and the `path` it wrote. Doctor flags an INTENT.md that differs from its render.

### AD-7: Frozen acceptance examples

- **Binds:** R4, R9.
- **Prevents:** the implementer weakening the checks it is judged by.
- **Rule:**
  - **Examples:** intake writes `tickets/<id>/examples/` with at least one `accept-*` and one `reject-*` case, or a `NO_REJECT.md` stating why there is none.
  - **Freeze:** `factory freeze <id>` writes `examples.lock`, shaped `{"schema": 1, "files": {"<relpath>": "<sha256>"}}`.
  - **Trial run, pending director sign-off:** freeze first runs each example once the way verify will, on the code without the change, and locks nothing (`unusable_example`) while one of them could never pass: it names no command, its run line is no shell command, the program is missing (unless the shell names a path inside the project that does not exist yet and that git does not ignore: the change can add it), the file holds no test or does not parse (asked of the language's own parser: python3, sh, bash, node, ruby, gofmt), it writes into `examples/`, it does not end within a minute, or it passes already. Before, such an example was frozen, nobody could correct it, and the run parked or the ticket was closed and written again. `fails_today` says how each of the others fails; the lock keeps it as `red_at_freeze`. `--undo` takes the lock off to correct a slip, only while the run's branch has no commit outside `.factory/` and the run no verdict, and never once a person has approved the run. It asks the run and not the checkout, and leaves an `unfrozen` event with the hashes it took off. The examples of a `kind: refactor` ticket pass before and after the change; verify takes that as its proof, with the numbered line of `--same-behaviour` (AD-9). Before, it failed them, so such a ticket could not end. For `kind: spike` an example that was red at freeze and passes now is the proof, since the decision lies in `.factory/`, which no base side puts back.
  - **What counts as an example:** only `accept-*` and `reject-*` files are run by freeze, verify and regress. A helper file beside them is locked with them and never run alone.
  - **Guard:** `factory guard` runs as a PreToolUse hook on `Write|Edit|MultiEdit|NotebookEdit|Bash`.
    - It denies writes to a ticket's `examples/` or `examples.lock` unless that ticket's run phase is `intake`.
    - For Bash, it matches the paths that appear in the command.
  - **Verify:** `factory verify-lock <id>` recomputes the hashes. It fails on any mismatch, missing file or extra file.
  - **Changing an example once the run has changed code** takes a new intent entry and a new intake.
  - **Retired examples, pending director sign-off:** an example freezes the agent's own picks with the ask, and the regression set reruns it for good, so a pick the director struck, or a later ruling, met a check nobody could change: the rework failed verify until its run parked. `factory retire` takes such an example out of every check. It needs a principle, decision or preference in force that is newer than the run that froze the example, or the rule of a line struck on that run however old it is, a session with a person, and the claim on the run at work, whose report, pull request and `assumed` list the example with the earlier tests it overturns, by number, so `strike` takes that back too: the example then counts again, and the line keeps its number. The file and its lock stay. When a frozen example fails and such rulings exist, verify's brief names them, a struck line's rule first, and the command, and says it is only for a ruling that says the opposite.

### AD-8: Run record, claims and phases

- **Binds:** R5, R12.
- **Prevents:**
  - two runs on one ticket;
  - lost state after a crash;
  - endless retries;
  - an undefined loop.
- **Rule:**
  - **Record shape:** `runs/<id>.json` is `{"schema": 1, "ticket", "phase", "branch", "base_sha", "intent_version", "tier": "low|medium|high", "attempts", "budget": {"max_attempts"}, "question", "claim": {"session", "lease_until", "host_session", "unattended"} (the last two when set; only the lock holds the checkout path), "unattended": true (set once any claim on the run is unattended, never cleared), "history": [{"at", "phase", "event", "detail"}]}`.
  - **Claims:**
    - A claim creates `runs/<id>.lock` with an exclusive create. The lock records the session, the lease, the Claude Code `host_session`, the `worktree` the claim was made from and, when made unattended, `unattended`. Once a claim on a run is unattended the record keeps `unattended: true`, and every later claim inherits it: a release and re-claim, an expired takeover or an unmark leaves the run unattended, and `land` and `next` read it.
    - An expired lease can be taken over, and the takeover is logged.
    - Another session's writes to a claimed record are refused.
    - The `--session` label alone never proves ownership: two Claude Code sessions can pass the same text. When the calling process has `CLAUDE_CODE_SESSION_ID` and the lock names a different `host_session`, the claim is another session's whatever its label (`claims.foreign`): a claim is `claimed_by_other` while live and `taken_over` once expired, and writes and releases are refused. The one exception is the claim's own lane (a linked worktree, the lock's `worktree`), since `/clear` changes the id and the lane stays. In the main checkout there is no such exception: a session that ran `/clear` sees its own earlier claims as another session's until their lease expires, then takes them over. The id comes from `CLAUDE_CODE_SESSION_ID`, which Claude Code sets in Bash and hook subprocesses to the hook input's `session_id` (env-vars docs). It fails closed: an unattended process with no session id is refused (`no_session`) on every claim, release and run write, since no claim it made could be told apart from another's. The SessionStart line names the session's id as the value to pass to `--session`, and the Stop hook's reason fills it in.
    - One checkout, one working session (live test i6): `begin` and `run claim` are refused (`checkout_in_use`) while another Claude Code session (a different `host_session`) holds a live claim made from the same checkout on a run that is not parked, done or closed, since both would switch the one HEAD and commit on each other's branches. `begin` checks before any branch switch, and one flock per checkout (`claims.checkout_lock`, taken outside the record lock) covers the check through the claim, so two sessions that begin together cannot both pass. The error names the `git worktree add` command for a lane at `<main checkout>.lanes/<id>`, beside the main checkout and never inside it. The same session may hold several tickets in one checkout. In the main checkout, a session that ran `/clear` is refused new tickets there until its earlier claims expire or park.
    - Claims hold across worktrees (approved by the director, 2026-12-13): every lane uses the main worktree's `runs/` (AD-4, state root), so the exclusive create and the per-record write lock serialize lanes as they do sessions.
  - **Phase changes:** only `factory run advance` changes the phase, and it allows only these transitions:

| From | To | When |
| --- | --- | --- |
| (created) | ground | run create |
| ground | intake, plan | no approved ticket / approved ticket |
| intake | plan, parked | examples frozen / intent gap (question set) |
| plan | build, parked | ok / new scope or tier high (question set) |
| build | verify, parked | change ready / blocked, or the diff touches a protected path (question set) |
| verify | integrate, build, parked | pass / fail with budget left (attempts +1) / budget spent, environment, mismatch (question set) |
| integrate | report, ground, build, parked | verified and PR open, or landed (lane) / conflict or base moved / merged tree failed its checks with budget left (attempts +1; lane) / land conflict, or budget spent (question set; lane). The lane moves were approved by the director, 2026-12-13 |
| report | done | report written |
| parked | ground, closed | answered / rejected |

- **Not phases:**
  - Idle means no record exists.
  - A flaky re-run is a `rerun` history event inside `verify`.
- **Budget:** when `attempts > budget.max_attempts`, the run is forced to `parked` with a question and the evidence.
- **Parking:** every move to `parked` requires a `question` (`question_required`).
- **Gates the kernel checks on advance:**
  - intake -> plan needs the ticket's examples frozen and matching `examples.lock` (`not_frozen`).
  - plan -> build at tier `high` needs an answered park (`parked -> ground` with `--answer`) logged after the latest event that raised the tier to high (`approval_required`). An answer given before the raise does not count.
  - verify is left only through `factory run verdict` (`verdict_required`).
  - integrate -> report for a run verified in a lane, or advanced from one, needs a `landed` event after the latest pass verdict (`not_landed`). Approved by the director, 2026-12-13.
- **Landing (approved by the director, 2026-12-13):** in a lane, done means landed. `factory land` (and `factory seal`, which calls it in a lane) merges the lane's committed head with `--no-ff --no-commit` in the worktree that has `run.integration_branch` checked out, then runs every `done` ticket's frozen examples and the run's own (T1) and the tests of every mapped feature the merge touches, then the whole suite when it is quick (AD-17, a red one rerun on the tip) on the merged tree. All green: the merge commit is made with the `Factory-Verify` and `Factory-Feature` trailer lines (record only), a `landed` event names it, and the run moves through report to done before the land lock is released. A conflict aborts the merge and parks the run with the conflicting files; a red check aborts it and leaves integrate as a failed verify would. One lock under `.factory/cache/` serializes lands, and a journal lets the next land abort a merge a killed land left behind. In a checkout's verify, a done ticket that landed after the checkout was cut is skipped from T1 (land checks it on the merge).
- **Resuming:** only `parked -> ground` accepts `--answer TEXT` (what the director decided; blank is `invalid_answer`) and `--max-attempts N` (a new verify budget: attempts reset to 0, and the old budget and attempts are logged). Anywhere else they are refused (`resume_only`).

### AD-9: Independent verify

- **Binds:** R5, R9.
- **Prevents:** the builder grading its own work.
- **Rule:**
  - The blocking gate is `factory verify`. It runs the lock, every frozen example on the base commit and on the change, and the project's test and lint commands, each with a timeout, then writes the verdict through `factory run verdict`. An example that passes on the base does not discriminate: the verdict is `fail`, and the example is not weakened.
  - A bug ticket's reproduction commit is that same check: it fails before the fix and passes after.
  - **No test to write, pending director sign-off:** a corrected README sentence and a refactoring have no test that fails without them, so such a run parked or got a test about nothing. Two changes pass without one. Only documentation changed (`.md`, `.rst` and `.adoc` files that are no prompt): `discriminate` is `skipped`, and the report says that no test covers it. The agent says that nobody can notice the change (`factory verify --same-behaviour`): a test of the changed code, old or new, must pass before and after, and the report, the pull request and `assumed` show the claim by number (`same_behaviour`), so `strike` takes it back. A test is of the changed code when its name (`test_price.py`, `price.test.js`, `PriceTest.java` for `price.*`) or an import ties it to a changed file or, for Go, when it lies in the changed package; any other test does not count, also where the runner runs whole. Every other check runs as usual. A `kind: bug` ticket that changes only documentation needs no reproduction commit. A refusal for want of a failing test lists the changed files it saw and which of them count as tests.
  - **What is judged:** the run's own change. It starts at `base_sha`, with all that the run's branch took in since, by a merge or a rebase, from a shared branch or another ticket's verified one (`unmerged.own_start`): whoever landed that answers for it. Measured from `base_sha` alone, another ticket's landed test earned the pass. verify and seal refuse while another branch than the run's is checked out (`wrong_branch`), and seal while the tree holds work that no commit does (`uncommitted`), since the report says the work is on the branch.
  - **Second try:** a command that hits a time limit of five minutes or less runs once more before its `error` counts, since `error` parks the run for a person and a busy machine is the usual reason.
  - An empty test or lint list is recorded as skipped. Skipped is not a pass.
  - **Fair base:** every base side runs in the project's own checkout, not a separate worktree. For one command at a time, the change's files are put back to the commit the run's own change starts from and then restored, so ignored files (dependencies, build output) and environment paths are the same on both sides. Before the tree is touched, each reverted file is copied to a journal under `.factory/cache/base-revert/`. The restore runs on error, Ctrl-C, SIGTERM and SIGHUP; after a SIGKILL, the next `factory verify` or `factory repair` restores the journal. Files under `.factory/` are never reverted. Frozen examples and change tests keep the change's test files, fixtures and test helpers on the base side; a project check's base run puts them back too. The base side runs with `PYTHONDONTWRITEBYTECODE=1` and its own `PYTHONPYCACHEPREFIX`. After a SIGKILL a copy goes back only where the tree still holds what the base side wrote, on the same branch: newer work stays, the older copy is set aside under `.factory/cache/set-aside-*`, and evidence item `base-revert` names both. In a project that is a folder of the repository every changed file is named from the project, as its test command sees it; files changed beside that folder are not put back.
  - **What the runs leave:** what verify's own runs leave in the tree is not the change. A file of the change that a run changed is put back as it was (one that cannot be is an error). A new file stays where it is and is part of no patch and not of `lane_dirty` while git does not track it (`.factory/cache/left-by-runs.json`). Evidence item `own-runs` names both. A command's process group is stopped when the command ends, however it ends; one that runs out of time gets SIGINT first and SIGKILL five seconds later. After SIGTERM or SIGHUP verify stops its test run, puts the tree back and exits with 128 + the signal.
  - **Scope:** by default pytest and `go test` commands are aimed at the change's own tests and the tests related to the changed files (pytest: test files named for, or importing, a changed module; `go test`: the changed packages). Any other runner (jest, cargo and the rest) cannot be aimed at files, so its configured command runs as before, and its evidence detail starts "scope fell back to the configured command". A changed test file is run by the configured runner of its language (pytest for Python, `go test` for Go, the first other command for the rest); one that no configured command runs is reported as skipped and earns no pass, and so is a file in which pytest collects nothing (exit 5), such as a helper named like a test. The file takes the place of the paths a pytest command names; a command that does more than call pytest, such as `cd app && pytest`, runs whole. When the run of one file is red and names no failing test, as under a coverage threshold, the recorded command is judged whole on both sides. The related-test selection is a name and import heuristic, unverified as a regression net.
  - **Whole suite, pending director sign-off:** last, once nothing else stands in the way, verify and a local landing run the whole suite when it ends within `checks.suite_seconds` (60; 0 leaves it out), as the `suite` item. A red run gets a second try, since a test that fails now and then is no fault of the change; red twice is compared with the base like any project check. A suite that takes longer is stopped, reported as `skipped` and left alone for a day (`.factory/cache/slow-suite.json`); `--whole-suite` or `checks.whole_suite = true` runs it whatever it takes. Without this a test that drives the command line ran nowhere, since neither its name nor an import ties it to the change, and in 23 of 24 measured runs the agent ran the suite by hand, bound to no patch (H58).
  - **No test command on record,** as in a project that began empty: verify runs the tests with the runner the project's own files name (pytest, unittest, `node --test`, the package's test script, `go test`, `cargo test`). Run as a plain script, a pytest file tests nothing and exits 0, so a wrong test earned the pass. One test function outside a class is enough for pytest, which runs TestCase classes too; unittest runs only where every test file is written for it, under every name that counts as a test. A Python file of bare asserts stays a script.
  - **Tier:** verify computes and reports the tier (AD-10). Size alone never parks the run; a diff that touches a protected path parks it for approval.
  - The verifier subagent is a second read a person can ask for. It is not the gate.
  - **Review:** `factory:reviewer` runs before seal only when the stored tier is medium or high. Its findings block only when filed through `factory finding add` and reproduced by the kernel (see Reproduced findings below).
  - **Limits, pending director sign-off:** when a passing change adds five or more lines of product code or prompt text (a `.prompt` file, any file in a folder named `prompts`, or a text file other than a README in one named `agents` or `skills`), or the run's list is from before this verdict, verify reports `limits: advisory` with `limits_base`, the commit the change's own lines start from (`base_sha`, or the commit of the integration or default branch merged in since), and its brief asks for one `factory:limits` before seal. It runs after the reviewer, never beside it: a finding the reviewer files puts the tree back to the base for a moment. That reader has one job: it lists the places where the change refuses, caps or decides something for a user or the product's own agent, and looks each up in the intent record. The agent that wrote the change takes out what goes against a ruling and records the first three that stay with `factory assume --limits`, and the report and the pull request show those to the director. A list stands until the next verdict: the change may have lost a limit by then, so an older list is not shown. When verify asked for a list (a `limits_due` event) and none was recorded since, the report and the pull request say "not listed". Nothing blocks on it, and when git fails on the change verify asks for the list rather than stop; a file git reads as binary holds no line to count. Measured on one project (H50, 90 commits, one run): the limit that was later removed as unwanted stood among the first three in 84% (71 to 92), and as a verdict the reader caught 42% at 9% false alarms, too few for a gate. Changes above 450 added lines, prompt text and projects with no ruling on record are unverified.
  - **Overturned tests, pending director sign-off:** a test the change rewrites earns the pass (red on the base, green on the change) and a deleted one is named nowhere, so an earlier decision could be undone with nobody told. After a pass, when the change edits or deletes test files of the base, verify puts every test file back to its text at the commit the change's own lines start from (as for `limits_base`), runs the edited and deleted ones on the changed code, and runs what fails once more on the base. `overturned` names, a line for each file, the tests that passed there and fail now; it goes on the run as an `overturned` event that stands until the next verdict, and the report, the pull request and `assumed` number it with the assumptions and the limits, so `strike` takes it back. It is never part of the verdict: the ticket may ask for exactly this, and the brief tells the agent to keep the old behaviour only when it does not. pytest and `go test` name the tests; any other runner runs whole, and the line names the files whose old text, put back alone, makes it red. A run that does not finish leaves the verdict as it is, and the report says "not compared". Measured on 120 saved builds of 24 tasks: 16 have a line and none has two; right builds have one as often (13 of 84) as wrong ones (3 of 36), so it says what changed and not whether that is wrong.

### AD-10: Risk tier outside the change's reach

- **Binds:** R14.
- **Prevents:** an agent lowering its own risk.
- **Rule:**
  - **When:** the tier is computed after the diff exists, inside `factory verify`, not at plan time on an empty diff. `factory tier <id>` reads `git diff --numstat` from where the run's own change starts (AD-9) when called.
    - **high:** any changed file matches `tier.protected_paths`, or more than `tier.high_lines` lines changed.
    - **medium:** more than `tier.medium_lines` lines changed.
    - **low:** everything else.
    - **Not counted:** kernel bookkeeping (`.factory/runs/<id>.json` and `.lock`) is left out of the change. Files under `.factory/tickets/` and `.factory/intent/`, `__pycache__/` folders and `.pyc`/`.pyo` files still meet the protected-path check, but their lines do not count toward the size of the change.
    - `.factory/overrides.toml` is always a protected path, whatever the overrides say.
    - A run without a valid hex `base_sha` is refused (`invalid_base`); a failing git call is `git_failed`.
  - **Storing it:** the stored tier is the higher of the stored and computed tiers. `factory run raise-tier` can raise it, never lower it.
  - **High tiers:** a `high` tier sends plan to the director, as `parked` with a question; the plan -> build gate (AD-8) enforces it. `factory verify` reports the tier and sets the advisory reviewer from it. During build it parks only when the diff touches a protected path and no approval was given after the raise; a tier raised to high by size alone does not park (the size park parked correct changes).

### AD-11: Permission profile

- **Binds:** R15.
- **Prevents:**
  - prompts on routine commands;
  - agents asking the director to run commands with `!`.
- **Rule:**
  - **What setup merges:** `factory setup` merges these into the project's `.claude/settings.json`:
    - `defaults.toml` `[permissions] allow`: narrow rules for git (status, diff, log, show, branch, `branch --show-current`, switch, `checkout -b`, add, commit, fetch, merge, rev-parse, worktree, push, stash, rebase), gh (read commands and `pr create`), the `factory` CLI, `factory-ship-report`, and the test and lint commands named in config;
    - `[permissions] deny`: force pushes, pushes to the default branch, admin merges, `git reset --hard`, `git clean -f`, bare `sh`, `bash` or `zsh` after a pipe, `rm -rf` on root, home or parent paths, the `claude`, `codex` and `cursor-agent` CLIs, and secret reads;
    - `extraKnownMarketplaces` and `enabledPlugins` for the factory marketplace.
  - **How it merges:**
    - It only adds; it never removes the project's own entries.
    - Permission overrides are additive only: `[permissions]` in overrides can add allow and deny rules, never remove a shipped one, so `deny = []` keeps every shipped deny. An added allow rule that opens every Bash command (`Bash`, `Bash(*)`, `*` and the like) is refused (`unsafe_permission`), and doctor reports it, or an override that turns off a guard switch, as `unsafe_override`.
    - Setup refuses when the project's settings file is the user-level one, for example a project at the home directory (`user_settings`).
    - It records what it added in `installed.json.settings_added`, so that uninstall and repair are exact.
    - A write-protected settings file does not stop setup. The Claude Code sandbox can refuse a shell command's writes to `.claude` settings files even inside the working directory (Bash sandboxing reference, "Configuration files that sandboxed writes can fail on"), while the Edit and Write tools run outside the sandbox and follow permission rules ("What runs outside the sandbox"). On EBUSY, EPERM, EROFS or EACCES for `.claude/settings.json`, setup writes everything else and returns `pending_settings` (`path`, `errno`, `merge`: the entries to add, `content`: the whole merged file, `next_step`). It never works around the protection. `installed.json.pending_settings` records the step, so doctor reports `settings_pending`. Once the agent (with Edit or Write) or the director applies it, the next setup records those entries in `settings_added` and clears the step.
    - **Setup's own commit:** a diff that holds `.claude/settings.json` or `.factory/overrides.toml` parks verify (AD-10), so with setup's files uncommitted the first change of a new project always parked. `factory begin` now refuses a new run first (`setup_uncommitted`; `no_commit` in a repository without one, `no_repository` in a folder without git), and `factory setup --commit` commits those files on the current branch, the default branch included. This is the one commit the kernel makes there: only while no commit holds `installed.json`, only in an attended session, only when the files hold nothing setup did not write (`not_setups`), never pushed. The first commit of a repository is setup's only when that is empty: where files of the project are in no commit yet, it names them and the director commits the project as it is (`no_commit`). A settings file that the director has committed since, or that git ignores, does not hold it back. Any later change to them parks as before.
    - It never writes `defaultMode` or `autoMode`, which project files ignore, and it never writes user-level settings. Instead, doctor prints user-level recommendations.
  - **Factory hooks:**
    - They never return `ask` or `allow`. They deny or stay silent.
    - `factory guard` denies only the destructive cases that text rules miss: a push or commit on the default branch, `git -C ... push --force`, and `rm -rf` targets that resolve outside the repo and the temp directory. It also enforces the AD-7 freeze. The words that a quoted heredoc gives to `factory assume`, `factory strike`, `factory intent append` or `gh pr|issue create|edit|comment` are not commands and are not read as such, when the call stands alone on its line, after at most a `cd <dir> &&`, and takes only plain words, quoted words in which the shell expands nothing, or `$CLAUDE_CODE_SESSION_ID`. Several such calls may follow one another; everything else is read as commands.
    - Two denials need no config, so a missing or broken `overrides.toml` cannot switch them off: any force push (a force option, `--force-with-lease`, `--force-if-includes` or a `+refspec`), and direct changes to kernel-owned state (run records and claim locks, `intent/log.jsonl`, `INTENT.md`, `installed.json`, `features.json`, the director's `authority.toml`, everything under `cache/` (preflight, stop and land state), `queue/` (the queue's `state.json`) and `autopilot/` (the session marks, merge approvals, fuel ledger, pull request states, heartbeat and wake log)) and to frozen examples, through file tools or Bash. Unattended, a third: only `factory land` changes the integration branch, or the default branch where that stands in for one (git merge, pull, commit, cherry-pick, rebase, reset, revert or am on it, a push naming it, and from anywhere update-ref on it, branch -f/-M/-C/-D naming it, checkout -B, switch -C or worktree add -B/-b to it, or a fetch refspec into it, is denied), no command may run under a wrapper that clears or resets the environment (`env -i`, `env -`, `env -u`, `env -S`, `exec -c`, `sudo`, `su`, `doas`, `runuser`), no agent CLI (`claude`, `codex`, `cursor-agent`) may be started, no command may run `factory autopilot unmark`, `factory land --approve`, `factory remote protect` or `factory autopilot wake`, no command may schedule a job (`launchctl`, `crontab`), no command may merge a pull request with `gh pr merge` or write through `gh api` to a merge, protection, ruleset, status or check-run path, a command may not set or unset `FACTORY_UNATTENDED` or `CLAUDE_CODE_SESSION_ID` (it may read the session id as plain `$CLAUDE_CODE_SESSION_ID` or `${CLAUDE_CODE_SESSION_ID}`, to pass it as `--session`; any other use of either name, such as `${NAME:=x}`, `${!NAME}`, `NAME=`, `export`, `unset`, `read` or `env NAME=`, is denied), nor `unset` or `export` a variable whose name holds a `$`, and no command may run under a terminal wrapper (`script`, `unbuffer`, `expect`, `socat`) in command position. Every Bash rule also reads the body of a shell `-c` call (`bash`, `sh`, `zsh`, `dash`, `ksh`) and the command `xargs` runs, recursively up to four levels, so `bash -c 'git merge ...'` is the merge it runs.
    - `[guard].destructive` holds the project's own extra regex rules and ships empty.
    - Every deny reason tells the agent what to do instead, for example "work on a branch" or "remove only paths inside the repo".
    - **Threat model:** no local check stops a determined agent that runs as the same user on the same host. It can run a command the guard does not parse (a script file, another interpreter, an alias, git plumbing it does not list, a path it cannot resolve), detach a child that is reparented to init and so has no `claude` ancestor and no tie to the session, open a pseudo-terminal, or write kernel files under `.factory/` directly. The guard and the kernel's own refusals (marks, terminal and ancestor checks, `autopilot_active`) catch mistakes and the obvious shortcut; they are not a security boundary. So unattended landing is remote-only: while any session is marked, the process is unattended, or the run was ever claimed unattended, a local `land` merges nothing (`remote_required` with a remote; merge-ready for the director's merge commit with none), and the merge happens only through `land --remote`. The hard gate is server-side: GitHub branch protection on the integration branch requiring the verifier's `factory/verify` check (`factory remote protect`), held by an agent whose token has no admin on the repository and no workflow permission, with the default branch protected too. A local-only project has no hard gate; there the director's merge commit is the gate.
    - **Remote land gate:** protection requires `factory/verify` from the GitHub Actions app, produced by a workflow on `pull_request_target`. That event runs the workflow file of the default branch, not of the pull request or of the integration branch (GitHub docs, events that trigger workflows), so the pull request cannot edit the gate it is checked by. Pinning the check to an app pins the app, not one workflow (GitHub docs, about protected branches: "you can select an app ... as the expected source"). Protection applies to administrators (`enforce_admins`), and land never passes `--admin`.
      - Observed on a private scratch repository (2026-12-14): a `factory/verify` status posted with the owner's token showed success, but the merge stayed blocked under the app pin. `gh pr merge --admin` was refused while the check failed. A pull request whose own `pull_request` workflow emitted a passing job named `factory/verify` was still blocked, because the default branch's gate failed on it. A pull request behind the integration branch was refused under strict checks ("is expected"). A green gate merged.
      - Who can still bypass it: any repository administrator, who can edit or delete the protection (on a personal repository that is the owner and any token carrying the owner's `repo` scope), and any identity that can write workflow files (the `workflow` scope or permission), which can add a workflow that emits a passing `factory/verify` from the same app when the gate does not run. The gate is hard only when the agent's token has neither: no admin on the repository and no workflow permission, with the default branch protected too. A token that is the owner's, as on the scratch repository, is not held by it.
    - **The director's steps outside the guard:** the guard's string rules can be bypassed by indirection (`V=CLAUDE_CODE_SESSION; unset ${V}_ID; F=--approve; factory land t1 $F`), so the authority sits in the kernel too. While autopilot is active (`FACTORY_UNATTENDED=1`, any session marked in `autopilot/sessions.json`, an unreadable mark store, or another run's unexpired unattended claim), `land --approve` is refused (`autopilot_active`) and an approval already on file does not count for `land`, `land --remote` or `next`: the director approves by merging the pull request on GitHub (in a project with no remote, the lane with a merge commit), which land records as landed externally (a pull request only when merged at the bound head; for a remote-only run a local merge of the lane does not count while there is a remote). `land --approve`, `remote protect` and `autopilot unmark` also need a terminal on stdin and no `claude` process among their ancestors, and `autopilot wake` does when it runs inside Claude Code (`CLAUDECODE` set or a `claude` ancestor process), so the launchd job and the shell loop it prints still run. Neither check is a hard gate (Threat model): a process that wants to can write kernel state directly, open a pseudo-terminal for its child, or run the tick from a background child that outlives its parent (reparented to init) with `CLAUDECODE` unset. A mark outlives its session, so after any autopilot session `land --approve` stays refused until the director unmarks each one. They stop a plain call from the agent's Bash tool; an approval obtained around them still only lets `land --remote` ask the server to merge, and the hard gate stays branch protection.
    - **Known gaps** (not closed in code): the secret-name list (`checkpoint`, `secret_in_lane`) leaves out `.npmrc` and `*.tfvars`, which projects often commit on purpose, so a lane that adds a token in one is pushed; the guard does not read `gh api graphql` merge mutations, a `gh` alias or a job queued with `at(1)`; `land --remote` does not check that the integration branch is protected before relying on the server; a merge queue that drops a pull request leaves its run waiting on `merge_queued` until the director acts; and the re-waker's `previous launch alive` check reads a recorded pid, so a pid the system reused for another process keeps the next launch waiting until that process ends.
  - **Running unattended in a container or on a bare host** (Phase A live test): the re-waker and `autopilot.under_claude` read the process table with `ps`, so an image without procps fails closed (`wake_refused`). The launch's liveness is its pid, so the container needs an init that reaps zombies (`docker run --init`); under a PID 1 that does not reap, a finished launch stays a zombie and reads as `previous launch alive` forever. In `claude -p` a workspace that was never trusted ignores the project's `permissions.allow` (Claude Code prints "Ignoring N permissions.allow entries"); `--permission-mode auto` still works, so the waker's default command does not depend on those rules.
  - **Prompts:** no factory skill, reason or prompt tells the agent to ask the director to run a command.

### AD-12: Context pulled per step

- **Binds:** R6.
- **Prevents:** large always-loaded instructions.
- **Rule:**
  - **Skill size:** each `SKILL.md` is at most 120 lines, frontmatter included, and routes to `references/<step>.md`, read only when that step runs.
  - **Session start:** nothing is injected except one status line. The SessionStart hook runs `factory status --hook`, which prints `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": <line>}}` and always exits 0. Plain `factory status` prints `{line}`. In a session with a person the line carries one sentence that asks the agent to say a request back before the first edit (`SAY_BACK` in `project.py`, pending director sign-off): list the choices it leaves open with a pick for each, numbered, wait, and build at once when there are none. It holds with or without a ticket. Measured with the line in the prompt of 80 fresh sessions (H55): on 24 one-line asks 22 listed first and 20 came out right, against 5 and 7 without the sentence; on 20 asks with nothing open one stopped. `[session] say_back = false` in `overrides.toml` leaves it out, and so does `CLAUDE_CODE_ENTRYPOINT=sdk-cli`, which Claude Code sets in a `claude -p` run today and does not document; a script it does not mark should say in its prompt to go on alone. When the intent version is above 0, the line ends with "Read .factory/intent/INTENT.md before changing behaviour."
  - **Measurement:** `factory context-size --plugin-root DIR` reports `{start_bytes, status_bytes, full_bytes}`, which is the R6 baseline.
    - `status_bytes` is the measured status line of the project plus its newline.
    - `start_bytes` counts skill frontmatter descriptions (and `when_to_use`) plus `status_bytes`.
    - `full_bytes` adds every SKILL.md and reference.
  - **Unattended mode:** per Claude Code session, so a person's session in the same project keeps normal behaviour. A session is unattended when its process has `FACTORY_UNATTENDED=1` or its id is marked in `.factory/autopilot/sessions.json`. The launcher starts Claude Code with `FACTORY_UNATTENDED=1`, and `factory status --hook` marks the SessionStart event's `session_id`, again after `/clear`, a resume or a compaction; hooks inside a subagent carry the main session's id. `overrides.toml` and `authority.toml` are not sources. The environment variable marks only the session started from the process that has it: a shell that exported `FACTORY_UNATTENDED=1` makes every Claude Code session started from it unattended, and no other. It fails closed: no source clears another, and an unreadable mark store or `authority.toml` counts as unattended for every session. A run claimed unattended stays so for good (`unattended` in the record and every later lock), and `land` reads it. Clearing a mark is a director step: from their own shell (no `FACTORY_UNATTENDED=1`, not inside a marked session) the director runs `factory autopilot unmark <session id>`; the command refuses in an unattended process and the guard denies it in a marked session. Unmarking does not help a session whose process has `FACTORY_UNATTENDED=1`. `factory status` then prints `"unattended": true` (it always prints the key) and the line ends with the unattended rule (`UNATTENDED` in `project.py`), after a warning when the reason is an `authority.toml` that cannot be read. Skills read the flag: a run parks only for a class-I action (`factory authority show`), a high-tier run or a principle conflict; new scope, an intent mismatch or a spec contradiction is recorded on the narrowest reading with `factory assume` and the run continues.

### AD-13: Skill craft and evals

- **Binds:** R10, R11.
- **Prevents:** skills shipped without review or evals, and eval runs inside this repository.
- **Rule:**
  - **Standard:** every skill passes `docs/SKILL-STANDARD.md`, checked two ways.
    - `scripts/skill_lint.py` checks the frontmatter, the description (it opens with what the skill does, then the triggers starting with `Use when`; `description` plus `when_to_use` at most 1,536 characters), that references exist, and length (at most 120 lines, AD-12).
    - A reviewer who did not write the skill reviews it.
  - **Evals:** each plugin has a `claude plugin eval` suite at `plugins/<p>/evals/<case>/prompt.md` plus `graders/`.
    - It has trigger cases (positive and negative) and behaviour cases.
    - Suites run only in the isolated runner.

### AD-14: Entry point and intake

- **Binds:** R4, R5.
- **Prevents:** two ways to start work.
- **Rule:**
  - `factory:start` is the only entry. It runs `factory doctor`, then routes:
    - to `factory:setup` when the project is unhealthy;
    - to `factory:intake` when the ask has no approved ticket (BMad v7: Sofia writes the ticket into `.factory/tickets/`, then `factory freeze` locks it; the run cannot leave intake for plan until the lock verifies, AD-8);
    - to `factory:loop` when it has one.
  - Events and modules enter through the same skill.
  - **Amendment, pending director sign-off:** `factory:help` sits in front of `factory:start` for plain asks. It reads `factory diagnose`, answers from facts, routes audits to `factory:audit` and setup to `factory:setup`, and hands every build ask to `factory:start` word for word, so build work still has one entry. It asks once before it runs a project command (`factory profile prove`) and never in unattended mode. `factory:audit` only reports; an applied finding becomes a ticket through `factory:start`.
  - **Recipe, pending director sign-off:** when `.factory/profile/recipe.toml` exists, `factory begin` and `factory verify` re-prove it when an input file's sha256 at HEAD changed (prove runs HEAD, so uncommitted edits wait for their commit), before any base window, and report it under `recipe`. Verify marks it broken when a recorded test command, run whole, exits 126 or 127 or counts zero tests; a broken recipe is not re-proved until an input changes. `profile prove` runs only recognised runner calls (no shell syntax) or commands already recorded with `factory config set-checks`. With no recipe both commands are unchanged. Proving never records checks; `factory config set-checks` stays the director's step.
  - **Planted break, pending director sign-off:** a proven command also carries `break.seen_failing`. `profile prove` runs each proven test command on up to six reversible mutants (H41's relational, logical, boolean, negated-condition, return and integer operators) of executable lines in the non-test source files (never inside a string, docstring, comment or `if TYPE_CHECKING:` block, never in config, example, docs or benchmark files), undoing each before the next, and stops at the first kill. When the checkout matches HEAD (no edit or untracked file outside setup's own `.factory/` and `.claude/`, dependency folders such as `.venv`, and `*.egg-info` or `__pycache__` output; recorded as `proven_in = "checkout"`), every command and every mutant runs in the checkout itself, because an editable install of a src layout imports from there and ignored generated files exist only there (H45); each mutant or break patch is written inside the fair base's journal (`fair_base.journaled`), restored on exit, on SIGINT, SIGTERM and SIGHUP, and after a SIGKILL by the next `profile prove`, `verify` or `repair`; a restored file gets the current mtime, so cargo or make rebuild it instead of keeping the mutant's build. A dirty checkout is proven in a scratch worktree of HEAD (`proven_in = "scratch"`) and left as it was. `principle prove` still uses a scratch worktree. Build, collection and 126/127 failures, import crashes at collection (a conftest that fails to import, a circular import), a pytest exit other than 1 and zero tests are invalid, never kills; on a red base a kill needs a new failing test. A lint command, or any command given `--break PATCH`, is seen failing only when that patch, applied with `git apply` and reversed afterwards, makes it fail. The lazy re-prove carries the break record forward without mutating, and a `--break` patch that does not fail a command keeps that command's earlier proof. `principle-checks.json` and `profile/breaks/` are kernel files the guard protects, like the recipe. `status` keeps its meaning (the command runs), since audit, diagnose and begin read it. `factory verify` reports configured test and lint commands never seen failing under `unproven_checks` and in its brief, as advisory: a check never seen failing never fails a verdict and never refuses `land` or `seal`, because on 118 natural model patches the planted break caught nothing the revert check missed (H45n). The break record and the verdict's patch binding are kept as they are.
  - **Principle checks, pending director sign-off:** `factory principle prove` gives an active principle one check, a regex over added lines or a command, and records it proven only when it passes on HEAD and fails with the given break patch. `factory verify` runs each proven check on the change as a `principle <id>` item: a regex match on a line the change adds (untracked files count whole; a text file is read also when an attribute marks it `-diff` or `binary`; a file with a NUL in its first 8000 bytes is not read) fails with file:line; a failing command fails when it passes on the fair base and is inconclusive when the base fails too. These items never count as discrimination. Active principles without a proven check are listed under `principles.advisory` and enforce nothing.
  - **Reproduced findings, pending director sign-off:** a model review finding counts only through `factory finding add`, filed at integrate so its base window never races the author or verify, from a session that never held the run's claim, with a command the kernel reruns. It blocks only when the command fails on the change (not 126/127, a timeout or a collection error) and passes on the fair base; otherwise it is logged as `unreproduced` or `pre-existing`. Verify reruns each blocking finding as a `finding <n>` item (never discrimination), and land refuses a blocking finding newer than the last pass. Freshness rests on the session id the reviewer gives.
  - **Verdict bound to the patch, pending director sign-off:** every verdict records `binding{patch_id, diff_sha256, head}`: `git patch-id --stable` and the sha256 of the exact diff from the run's base to the working tree (untracked files included through a temporary index; `.factory/` excluded). `land` recomputes both for base..lane head and refuses `patch_changed` when either differs from the latest pass, or `unbound_verdict` when that pass has none; the non-lane `seal` checks the working tree the same way. The exact-diff sha covers whitespace edits that patch-id ignores; patch-id lets a reworded or recommitted identical patch through. The landed event records the binding too. An untracked path git cannot add (a dotfile a sandbox masks, a device, an unreadable file, a nested repository) is in no patch: it is listed under `binding.skipped`, stays put in a base window and does not make a lane dirty. No pass is written for a patch git cannot read: `run verdict` refuses it (`unbound_verdict`), and `factory verify` ends in `environment` with a `bind` item that names the git error. When the pass no longer covers the tree, `factory verify` runs again from integrate, by way of build, without spending an attempt; on the verified patch itself it still refuses (`wrong_phase`) and names `factory seal`.

### AD-15: First modules

- **Binds:** R1, R5.
- **Prevents:** ship, bug and design logic leaking into the core.
- **Rule:**
  - **The modules:** three module plugins, each depending on `factory`:
    - `factory-design`: design review and cleanup. Its skills:
      <!-- check:skills plugins/factory-design/skills -->
      `design`, `smell-audit`, `refactor`, `pattern-judgment`, `unslop`.
      <!-- /check:skills -->
    - `factory-ship`: ship readiness. Its skill:
      <!-- check:skills plugins/factory-ship/skills -->
      `check`.
      <!-- /check:skills -->
    - `factory-bugs`: a bug report turned into a reproducible issue with a failing check. Its skill:
      <!-- check:skills plugins/factory-bugs/skills -->
      `report`.
      <!-- /check:skills -->
  - **Stacked PRs are core:** `factory:stack` lives in the core plugin. Stacking is a workflow on top of the loop, not a capability that needs its own install, so it is not a module.
  - **Access:**
    - They read state through `factory run show`, and write only through the CLI's public commands.
    - Their GitHub calls go through `gh`.
  - **Order:** they are built after the core.

### AD-16: Long-horizon work and memory

- **Binds:** R5, R8, R12.
- **Prevents:** a loop that stops after one ticket, and memory kept outside the repo.
- **Rule:**
  - **Continue:** after a run reaches `done` or `parked`, the loop calls `factory next` and keeps going with the ticket it names. A park reports its question and the loop moves on to the next ticket. It stops when `next` returns `ticket: null`, or when the same ticket comes back with its phase unchanged. A `claimed_by_other` on the named ticket means another lane took it first: the loop calls `next` again. `factory:loop` and `factory:start` both end each ticket this way (approved by the director, 2026-12-13).
  - **Pick order:** `factory next [--session S]` returns `{ticket, reason}`. It picks the oldest run (by its `created` event) that is not `done`, `closed` or `parked` and not held by another session's live claim; else a frozen ticket with no run record, by id; else (approved by the director, 2026-12-13) an imported ticket, one with `ticket.md` and no `examples.lock`, with no run record, by id, with a reason naming `factory begin <id> --lane fast`, whose run writes and freezes the examples; else `null`, with a reason naming the parked runs that wait on the director, the blocked tickets with the ids they wait on, and tickets with invalid frontmatter.
  - **Order between tickets:** a ticket whose `after` lists ids (AD-5) is skipped, with or without a run, until every listed id has a run in phase `done`. An unknown id counts as not done; a parked dependency keeps it blocked.
  - **Memory:** the intent log (specs, principles, decisions, lessons) and the run records. The intent log is tracked in the repo, so any session, on any machine, picks up where the last one stopped; the run records are ignored and live in the main checkout's `.factory/`, so every lane and every branch reads the same ones (setup stages the removal of records an older install tracked). There is no other memory store.
  - **Improve:** later runs read lessons through INTENT.md; `factory:improve` proposes at most three promotions of repeated lessons, each approved by the director.
  - **Optional modules:** a core skill may name a module skill only as "when installed" (for example `factory-design:unslop`); the core never depends on one.

### AD-17: Feature map

Status: approved by the director, 2026-12-13.

- **Binds:** R5, R9.
- **Prevents:** a change that breaks an older feature through shared files or data going unchecked, and parallel lanes colliding on the same files or data.
- **Rule:**
  - **Kernel state:** `.factory/features.json` (`schema: 1`) lists each feature with `status` (pending, in_progress, blocked, verified, shipped, regressed), `tests` (shell commands), `files` (paths, directories or globs), `reads` and `writes` (data names), `lane`, an optional `ticket`, and a status `history`. Only `factory feature` writes it; a status move outside the allowed transitions is refused (`invalid_transition`).
  - **Verify rule:** the features whose `files` match the change's files (diff from `base_sha` without rename detection, plus untracked, minus `.factory/`), plus every feature that reads or writes data those features write or data whose path the change touches. The tests of those in verified, shipped or regressed run as `feature <id>` evidence; a test red on the change is run again on the fair base (AD-9) with the base's own test files, and red there too is `inconclusive`. Selected features that are not run are recorded as `skipped`. These items never count as discrimination. With no map, verify is unchanged.
  - **Verify reports and does not write map status.** Marking a feature `regressed` is a `factory feature update`.
  - **Parallel safety:** `factory feature parallel` lists pending features that share no file or data name with in-progress work, and a deterministic mutually conflict-free group of them.

## Kernel CLI

Every command accepts `--session`: one that takes no session ignores it, since agents pass their session id to every call.

<!-- check:cli -->

| Command | Effect | Output keys |
| --- | --- | --- |
| `doctor` | check project and plugins | `healthy`, `faults[{code, path, message, repair}]`, `recommendations[]` |
| `setup [--commit]` | create `.factory/`, overrides once (with `run.default_branch` when the repository starts from another branch than `main`), merge settings; a write-protected settings file leaves the merge to apply by hand; with `--commit`, one local commit of setup's own files (AD-11) | `created[]`, `merged{}`, `pending_settings` when the settings write was refused, `committed` (`branch`, `files[]`, `sha`) |
| `repair` | fix each repairable fault | `repaired[]`, `remaining[]` |
| `uninstall` | remove exactly `settings_added`; keep `.factory/` | `removed{}` |
| `module check [--root DIR]` | static manifest check | `modules[]`, `problems[]` |
| `config show` / `config get KEY` | effective config | `config` / `value`, `unknown_keys[]` |
| `config set-checks [--test CMD]... [--lint CMD]...` | rewrite only `[checks]` in overrides | `path`, `checks{test, lint}`, `changed` |
| `intent append --type --text [--source] [--supersedes I1,I2] [--pending]` | append an entry, or one for each line `- <entry>` on standard input; `--type lesson` records a lesson (AD-6) | `id` (several: `ids[]`), `version` |
| `intent render` / `intent show` | write INTENT.md / read | `version`, `active[]`, `pending[]`, `path` / `version`, `active[]`, `pending[]` |
| `freeze ID [--undo]` / `verify-lock ID` | run each example once without the change, then lock them; `--undo` unlocks until the run has a commit outside `.factory/` or a verdict (`already_frozen`) / check the lock | `files{}`, `fails_today{}` / `ok`, `mismatches[]` |
| `ticket show ID` | read `ticket.md` frontmatter (AD-5) | `ticket`, `kind`, `after[]`, `frozen` |
| `run create ID --branch --base-sha [--max-attempts]` | new record, phase ground | record |
| `run claim ID --session [--lease-minutes]` / `run release ID --session` | claim lock | `claimed`, `taken_over` |
| `run advance ID PHASE --session [--detail] [--question] [--answer] [--max-attempts]` | checked, gated transition; `--answer`/`--max-attempts` only parked -> ground, and out of parked only a session with a person moves a run | record |
| `run verdict ID --session --verdict --evidence-file F` | record verify result, apply budget; the evidence file holds a JSON list of objects (`invalid_evidence` otherwise) | record |
| `run show ID` / `run list` | read | record / `runs[]` |
| `run raise-tier ID TIER --session` | raise only | record |
| `next [--session S]` | pick the next workable ticket (AD-16); first a run in integrate whose pull request `pr sync` found merged elsewhere (`pr_merged`), behind or in conflict with its base (`pr_behind`), with changes requested or an unresolved, current review thread on its head (`pr_review`), red (`pr_red`), or green after `land --remote` released it to wait (`pr_green`), in that order, even at merge-ready; a run waiting on its check or a merge queue (`ci_pending`, `check_rerun`, `merge_queued` since its latest pass) is skipped otherwise; a `<session>` in the reason is filled with `--session S` or this Claude Code session's id | `ticket` (id or null), `reason` |
| `pr sync` | read the pull request of every run in integrate that `land --remote` opened (state, head, merge state, latest reviews, `factory/verify`, and unresolved review threads through `gh api graphql`, since `gh pr view` has none) into `.factory/autopilot/prs.json`, which `next` reads without the network; a review or a thread whose latest comment is on an older head, a resolved thread and an outdated one do not count; a pull request gh failed to answer for (a non-zero exit or no JSON from `pr view` or the thread query) keeps the last sync's entry and is listed in `kept`, never written as UNKNOWN; every gh call the factory makes has a 60 s timeout (`remote.GH_TIMEOUT`; gh runs in its own process group, killed on timeout), which raises `gh_timeout` and leaves `prs.json` as it was, and the waker reports it in `synced` | `prs[]` (`ticket`, `pr`, `state`, `check`, `review`, `behind`, `threads`), `kept[]` |
| `tier ID` | compute, store max | `tier`, `reasons[]` |
| `guard` | PreToolUse hook: stdin event, stdout deny or nothing | `hookSpecificOutput` |
| `status` / `status --hook` | one status line / the SessionStart hook shape, marking the event's session unattended when the process has `FACTORY_UNATTENDED=1` and adding one resume note per open run the session works on (by its claim's host session, or by working in the run's lane even after its claim expired, and, for an unattended session, any run whose unattended claim expired, as after a relaunch): phase, branch, attempts, last verdict, claim state and the next command, with this session's id as `--session` and `--remote` for a remote-only run in integrate; never fails | `line`, `unattended` / `hookSpecificOutput` |
| `context-size --plugin-root DIR` | R6 measure | `start_bytes`, `status_bytes`, `full_bytes` |
| `begin ID --session S [--ask TEXT] [--lane LANE] [--branch B] [--base-sha SHA]` | open the lane from the ask, or from the ticket's own `ticket.md` read from disk when `--ask` is omitted, create and claim the run, advance to its first phase; unattended, refused until a fresh preflight passed. The base is HEAD, or the tip of the branch that `--branch` names when it exists. A ticket that names others in `after` starts from the branch that holds their verified, unmerged work (`after_apart` when no one branch holds all of it). When HEAD is another run's branch, the run gets a branch of its own that starts where that run stands (`unmerged.py`): from its branch once its work is verified, so a second ask builds on the first, else from the commit it was cut from; from the branch finished work goes into, here or on the remote, which begin fetches first, once that holds the work: its commits, the same ones made again (a rebase) or their sum as one (a squash merge). Unattended with a remote, a run that `after` does not name is no base, so that pull requests stay apart. A shared branch that is only behind the remote's, with no change of its own, starts from the remote's tip; an intent entry no commit has yet is no such change, and begin takes it along. begin refuses, before it switches, while the branch of another open run holds loose edits (`uncommitted`), and a base that lacks setup's files (`base_without_setup`). For a run that exists it switches to its branch first, so a ticket committed only there needs no `--ask` | `lane`, `phase`, `session`, `ticket`, `builds_on[]` (verified tickets whose work is in the tree and not merged yet), `left_behind` (`branch`, `commits`: what the branch begin was called on holds and the run does not start from) |
| `verify ID --session S [--timeout N] [--whole-suite] [--same-behaviour]` | block; lock, fail-on-base on the fair base, every other shipped ticket's examples (T1; one that is red without the change too is `inconclusive`), the tests of every mapped feature whose files or data the change touches (AD-17), change and related tests, lint, then the whole suite when it is quick (`checks.suite_seconds`); write the verdict | `verdict`, `phase`, `tier`, `reviewer`, `limits`, `limits_base`, `overturned[]`, `evidence[]` |
| `seal ID --session S` | record the report, with `say`, the text for the director (what was checked, what was not, one numbered list, the branch), and `body`, the same for a pull request with the trailers; its summary says what the run assumed, the limits it added and the earlier tests it overturns, or that a list verify asked for was not made (`limits_missing`), and, outside a lane, which branch holds the work, which other unmerged tickets it holds (`builds_on`) and which branch its pull request goes into (`into`: the integration branch, or the default one when the remote has no such branch); in a lane, land it (approved by the director, 2026-12-13), through `land --remote` when the run is remote-only (`land`) and the project has a remote; with no remote, finish without integrate, push or next. Where the default branch stands in for the integration branch, nothing is merged and seal ends as in the main checkout. Refused while a line was struck after the last pass (`struck_line`). A struck line stays under its number, with the rule that holds instead. `say` claims the whole test suite only when every configured test command ran whole and passed | `sealed`, `phase`, `remote`, `pushed`, `next`, `report`, `land` |
| `land ID --session S [--remote] [--timeout N]` / `land ID --approve` | merge a verified lane into the integration branch, check the merged tree, then mark the run done (approved by the director, 2026-12-13). The kernel merges only into a branch that exists and that `authority.toml` or the defaults name: where the default branch stands in for it, `land` refuses (`no_integration_branch`) and names seal, and `land --remote` pushes, opens or updates the pull request and stops at merge-ready, whatever the grant or an approval. It refuses (`kernel_state_in_lane`) a lane whose commits change `.factory/authority.toml`, `autopilot/`, `cache/`, `queue/` or another run's file under `runs/`; unattended landing is remote-only: while this process or session is unattended, any session is marked (an unreadable mark store counts) or the run or its claim was ever unattended, a local land merges nothing: with a remote it refuses (`remote_required`, use `--remote`; `seal` takes that path itself), and with no remote it records `merge_ready`, releases the claim and leaves the run in integrate for the director's merge commit, grant or not; `authority.merge_integration` lets such a run merge only through `--remote`. Without the grant, `--remote` merges such a run once the director approved its lane head (`--approve`, the director's step from their own shell: refused with `approve_refused` in an unattended process or without a terminal on stdin or below a `claude` process, refused with `autopilot_active` while autopilot is active, refused with `remote_required` when the project has no remote, denied by the guard in a marked session; an approval counts only while autopilot is not active; refused with `not_merge_ready` for any other run; kept in `.factory/autopilot/approvals.json`, valid only for that lane head, cleared on landing) or once the integration branch already contains the lane head (landed externally, by a merge commit; a squash merge is not recognised; for a remote-only run with a remote only the remote's branch counts); `next` picks such a run again only when it can move (`land_approve.cleared`: a remote-only run with no remote only by the director's merge commit, grant or not). With `--remote` it lands through a pull request instead (`remote.py`): it refuses (`secret_in_lane`) a lane any of whose commits not yet on the local or the remote integration branch adds or changes a secret file name, even one a later commit removed or one a merge commit added itself (`git log --cc`) (the `checkpoint` list), then pushes the lane to `origin` without force (`push_refused` otherwise), opens or reuses the pull request into the integration branch (a `pr_opened` event; the body of a new one opens with what the run assumed and the limits it adds and ends with the trailers, and what is recorded later is only in `assumed`), and reads it, ranking blockers conflicts, then review, then CI: whatever the authority, a lane that lacks the remote integration tip, then changes requested or an unresolved review thread on the current head, send it back without spending an attempt, and then a failing `factory/verify` anywhere is rerun once on the unchanged head (`gh run rerun ID --failed`, a `check_rerun` event; the claim is released as for pending) and, red again or when no rerun starts, sends the run back to build as a failed verify would; a pull request already merged counts as landed externally only when it was merged at the bound lane head (`headRefOid`) or the fetched remote integration branch holds the head (a local integration branch that holds it counts only for a run that is not remote-only); one merged at an older head is not reused, and a new pull request is opened; then, with the same authority as a local land, pending releases the claim and waits in integrate (`ci_pending`; `pr sync` and `next` bring the run back when the check finishes) and green merges with `gh pr merge --merge --match-head-commit` at the bound lane head, never `--admin`; the run is landed only when the pull request then reads `MERGED` or the remote branch holds the head, so a merge the server only accepted (a merge queue) is `merge_queued`, waits the same way and is not asked for again at that head; a merge the server refuses is `merge_blocked` and the run stays in integrate; unattended without the grant it stops at merge-ready with the pull request open | `landed`, `merge_ready`, `approved`, `phase`, `into`, `merge`, `tip_before`, `lane_head`, `conflicts[]`, `question`, `next_step`, `recovered`, `trailers[]`, `evidence[]`; with `--remote`: `pr`, `remote`, `check` (`pass`, `fail`, `pending`, `behind`, `review`, `check_rerun`, `merge_queued`) |
| `remote protect [--branch B] [--replace]` | the director's step: set branch protection on the branch finished work goes into (the integration branch, or the default one where there is none) requiring `factory/verify` from the GitHub Actions app (app id 15368), strict, applied to administrators, force pushes and deletion off; setting protection replaces all of it, so it first reads the protection (a 404, per the REST docs for get branch protection, means none) and refuses a protected branch (`protection_exists`) unless `--replace` is given, and any other read failure (`gh_failed`); `--replace` keeps the branch's other required checks (`checks`, and the older `contexts` list) beside `factory/verify`, an integer `app_id` copied as is and a null one left out of the entry, which the REST docs for update branch protection read as the app that recently provided the check, or any app if no GitHub App set it (never sent as -1, which explicitly allows any app), but drops required reviews and restrictions; refused with `protect_refused` in an unattended process or without a terminal on stdin or below a `claude` process and denied by the guard in a marked session; `protection_unavailable` when the plan refuses protection on the repository, to read or to set | `branch`, `check`, `app_id`, `enforce_admins`, `replaced`, `kept_checks[]`, `hard_only_if[]` |
| `ask --action --cost --risk --default --yes-no [--ticket ID --session S]` | render one ask in the 5-line format (action and target, cost and time cap, risk and undo, default if no answer, yes or no); each value folded to one line. With `--ticket` it parks that run with the five lines as its question (the claim rules of `run advance` apply); unattended, an ask without `--ticket` is refused (`ask_not_recorded`), since rendered text alone reaches no one | `text`, `parked`, and with `--ticket` `ticket`, `phase` |
| `authority show` / `authority check ACTION [--usd N]` | the standing authority table: grants, spend caps and the fixed class-I list (an override cannot shrink it); classify one action as R, M or I and say whether the agent may take it. Grants come only from the director's `.factory/authority.toml`, never `overrides.toml`. No factory command writes them. Unattended, `land` merges a bound pass into the integration branch, never main, only with `authority.merge_integration` (D1, default off); `queue` writes to the source ticket only with `authority.status_writeback` (D4, default off) | `merge_integration`, `irreversible[]`, `weakened[]`, ... / `action`, `class`, `allowed`, `reason` |
| `checkpoint ID --session S` / `checkpoint --hook` | crash durability (DE7, DE8): in the run's lane (unattended, from the hooks, also the main checkout when the session owns the claim and the run's branch is checked out there, as the fast lane works), commit the edits outside `.factory/` as `wip(ID): checkpoint at PHASE` with a `Factory-Resume:` note and log a `checkpoint` event (commit hooks run); secret file names (`secret_paths.py`: `.env*` (so `.envrc` too) but not `.example`, `.sample` or `.template`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, SSH private keys `id_rsa*`, `id_dsa*`, `id_ecdsa*` and `id_ed25519*` but not `.pub`, `*.env`, `credentials*.json`, `credentials`, `.git-credentials`, `.pypirc`, `service-account*.json`, `secrets.yaml`, `secrets.yml`, `.netrc`) are unstaged first, never committed, and logged as a `checkpoint_skipped_secret` event (paths read NUL-separated, so a non-ASCII name is matched too; if they cannot be unstaged, nothing is committed and the result carries an `error`); a lane in the middle of a merge, rebase, cherry-pick or revert (`MERGE_HEAD`, `REBASE_HEAD`, `rebase-merge/`, `rebase-apply/`, `CHERRY_PICK_HEAD`, `REVERT_HEAD` under `git rev-parse --git-path`) is not checkpointed, so no conflict markers get committed, and a `checkpoint_skipped_in_progress` event is logged; `--hook` is the PreCompact hook: unattended, it checkpoints every run the session works on, and it always prints the resume notes, which become instructions for the compaction summary; a killed session (SIGKILL, a crash) fires no hook, so the edits since its last Stop or checkpoint, at most one turn, can be lost | `ticket`, `committed`, `commit`, `skipped_secret[]`, `skipped_in_progress` / `checkpoints[]`, `resume` |
| `fuel show` | fuel caps (DE11, D5): the caps (`authority.spend_cap_run_usd` 10, `spend_cap_day_usd` 50, `turn_cap_run` 200, `turn_cap_day` 1000; 0 is no cap) and the turns and USD spent per run and per UTC day, in `.factory/autopilot/fuel.json`. The Stop hook charges each ended turn to the day and, split evenly, to the runs the session owns; the USD is an estimate (`estimate: true`): hook inputs carry no cost, so it prices the assistant usage of the session transcript and of its subagents' transcripts (`<session>/subagents/*.jsonl`, each read from its own offset) at list price, each message id once, an unknown model at the highest rate. The ledger drops offsets a whole session at a time: a session no Stop charged in 7 days, and, while more than 2000 other offsets are kept, settled sessions, oldest first; the charging session and the week's unsettled sessions are never dropped, so no running session is charged again. Offsets are kept one entry per session, each file by its name with its offset and a 10-digit hash of its last message id (a message's lines are adjacent), about 60 bytes a file, and a settled session keeps its offsets without ids; a dropped file read again is charged again from its start, an overcharge, so a cap binds early, never late. A headless run the re-waker launched has its `total_cost_usd` from the `--output-format json` result (headless docs) put in place of its session's estimate, once (`sessions{}` shows `estimate: false`; the figure is Claude Code's client-side estimate, not a transcript parse). Unattended (the session, or a run claimed unattended), a run at its cap is parked at Stop and refused a claim, and a spent day lets the session stop and makes `next` and claims wait for the next UTC day (`fuel_exhausted`) | `estimate`, `caps{}`, `day`, `days{}`, `runs{}`, `sessions{}` |
| `autopilot mark` | mark the calling Claude Code session (`CLAUDE_CODE_SESSION_ID`) unattended in `.factory/autopilot/sessions.json` | `session`, `unattended` |
| `autopilot unmark ID` | the director's step: clear session ID's mark; refused (`unmark_refused`) in an unattended process or without a terminal on stdin or below a `claude` process, denied by the guard in a marked session | `session`, `removed` |
| `autopilot wake [--command CMD] [--stale-minutes M] [--max-per-day N] [--max-turns T]` | one re-waker tick (`waker.py`): first read finished launches' results and put each `total_cost_usd` in place of that session's fuel estimate (all of it to the launched run when no Stop hook charged the session); then, unless the process it launched last is still alive (`previous launch alive`: a long silent command is not a dead session), once the last launch's process is gone, signal its process group (CMD runs in its own session, so the agent's tool children are in it: SIGTERM, then SIGKILL; `reaped`), so they stop writing before a new session starts, and end the live claims of its session (`claims.expire_host`, `claims_ended`), so the relaunch takes those runs over at once and its SessionStart note names them; sync the ticket queue and the pull requests (`queue sync`, `pr sync`; a failure is reported in `synced`, and `next` reads the last sync) before `next` picks; launch CMD detached in a new session through `/bin/sh` in the project with `FACTORY_UNATTENDED=1` only when the heartbeat and the last wake are both older than M minutes (default 20; inside Claude Code or in an unattended process an M below 20 counts as 20, so a session cannot force a relaunch beside itself), `next` names a ticket, its run and the day have fuel left (`fuel show`), and fewer than N wakes happened today (default 24, so a crash loop stops); refused (`wake_refused`) in an unattended process, and inside Claude Code (`CLAUDECODE` or a `claude` ancestor) without a terminal on stdin, and denied by the guard in a marked session, since CMD runs outside the guard; CMD comes only from the command line, never from a project file; the default is `claude -p` with the autopilot prompt (work the ticket until it is done or merge-ready), `--session-id` set to a UUID the tick mints and keeps as `last_session` (cli-reference; the id the hooks receive and the claims record as `host_session`; a custom CMD's session id is its own, so its claims wait out their lease), `--permission-mode auto --permission-prompts none --output-format json --max-turns T` (default 200 agentic turns, a unit apart from the ledger's Stop-hook turns) and `--max-budget-usd` set to the USD left before the run's or the day's cap (cli-reference: a client estimate that can overshoot, so the ledger stays the hard stop) (Claude Code's documented unattended form: without a mode, `-p` starts in Manual mode and denies whatever needs approval; without `--bare` it loads hooks as an interactive session would) | `action` (`launched` or `none`), `reason`, `ticket`, `pid`, `session`, `command`, `settled[]`, `reaped`, `claims_ended[]`, `synced` |
| `autopilot waker --print FORMAT [--interval S] [--command CMD] [--stale-minutes M] [--max-per-day N] [--max-turns T]` | print a schedule (FORMAT `launchd` or `loop`) that runs the tick every S seconds (default 600): a launchd property list (`StartInterval`, `PATH` captured, output to `waker.log`) or a POSIX shell loop; it loads nothing, and unattended the guard denies `launchctl` and `crontab` | `format`, `label`, `interval`, `text`, `loaded` (always false) |
| `preflight [--timeout N]` | fail-closed probes before unattended work (git identity, remote, disk, doctor; gh and docker opt-in) and the base smoke: every `checks.test` command in a scratch worktree on the tip of the branch finished work goes into, here or on the remote, whichever is further (HEAD while no such branch exists), cached per base sha; records a failing result before probing; an empty probe list fails; a pass older than `autopilot.preflight_max_age_minutes` is re-run by an unattended claim or begin | `ok`, `base_sha`, `probes[]`, `smoke`, `ask` |
| `queue pull` / `queue sync` / `queue show` | new or changed tickets of the source (`queue.source`, only `local`: one markdown file per ticket in `queue.dir`) since the cursor, each classified workable, needs-human, duplicate or out of scope; sync imports the workable ones with the body quoted as untrusted data and records the status of the rest, writing it back to the source only with `authority.status_writeback`; show gives the state and the first 4 asks of the inbox | `source`, `items[]` / `items{}`, `inbox[]`, `inbox_total` |
| `queue import ID` / `queue claim ID` / `queue status ID STATE [--note] [--session S]` / `queue link ID --url URL` | import one workable ticket; mark the source ticket claimed (unattended: refused until preflight passed and the base is green); record one state for the run's own imported ticket (any other is refused with `not_imported`) and, with `authority.status_writeback` and `--session S` naming a session that claimed the ticket's run, write it back to the source (the local backend rewrites only its `status` line; `written_back` says which); attach a PR URL | `ticket`, `class`, `status`, `written_back`, `imported`, `links[]` |
| `stop` | Stop hook: first it charges the turn's fuel, checkpoints and writes the heartbeat (below); then, unless the fuel is spent or `stop_hook_active` says a Stop hook already continued this turn, block while background_tasks is non-empty, naming up to five of the tasks; then, counting only runs this Claude Code session owns (the claim's `host_session`, or, since the id changes on `/clear` and may on `--continue`, the event's `cwd` inside the claim's `worktree` or a worktree on the run's branch, never the main checkout), block while an owned run is unparked in build, verify or integrate (attended, not when the turn ends on a question or lists numbered choices and the run has changed nothing outside `.factory/` yet: the agent asked before its first edit and waits; what differed from the base when the run was created is not the run's; a session that owns it only through the lane and is not marked unattended is held once per turn, told that an autopilot run owns the lane); unattended, also when the turn ends on a question (`autopilot.block_questions`) unless every owned run is high tier, or `next` or the queue has workable work; on `stop_hook_active` block again only after this session's work changed; first it charges the turn's fuel (`fuel show`), checkpoints an unattended session's runs in their lanes or, on the run's branch, the main checkout (`checkpoint`), parks an owned run over its cap and, unattended with the day's cap spent, allows the stop; any error allows the stop | `decision`, `reason`, or no output |
| `assume ID --session S` / `assume ID --session S --limits` | record an assumption on a run (an `assumption` event) instead of ending a turn on a question: the words come on standard input, where no shell runs what stands in backticks, a line `- <choice>` for each of several, or in `--text`; with `--limits`, read from standard input the limits the change adds and keeps, a line each (a `limits` event that replaces the last list and stands until the next verdict; `none` empties it, and no line at all is refused as `empty_list`; pending director sign-off); seal's summary, the pull request `land --remote` opens and `assumed` show both to the director, the pull request as plain text: markup, names and issue links are broken and home folders shortened | `ticket`, `assumptions[]`, `limits[]` |
| `assumed [--since T]` | what the runs assumed instead of asking, the limits they added and the earlier tests they overturned, the latest run first; a struck line of a list that was made again stays at its place; `--since` takes a day or a time, UTC unless it names an offset | `runs[]` (`ticket`, `phase`, `assumptions[]`, `limits[]` and `overturned[]` with `n`, the number the report and the pull request show, `at`, `text` and, once struck, `struck`: the rule that holds instead) |
| `strike ID N --session S` | the director takes back line N of what a run decided alone; the rule that holds instead, fit to publish, comes on standard input. Marks the line on the run (a `struck` event; no claim is needed), records the rule as a `decision` unless it is in force already, and names the work. A line struck again has one rule, the last, which supersedes the earlier one unless another struck line rests on it. The work is the run itself while it is open, where seal and land wait for a pass after the strike, else a follow-up ticket `ID-fix-K` on the fast lane; lines struck before its run starts share it. It begins on the run's branch until that is merged, whatever is checked out (`begin --branch`), then from HEAD when that holds the work, else on a branch of its own from the shared branch's tip. Refused in an unattended session (`attended_only`), for a number the run does not have (`no_such_line`) and without a rule (`invalid_strike`) | `struck`, `instead`, `entry`, `follow_up`, `next_step` |
| `retire ID EXAMPLE --entry I7 --session S` | take a frozen example, named as `<ticket>/<file>`, out of the checks because the ruling named with `--entry`, newer than the run that froze it or the rule of a line struck on that run, says the opposite (AD-7); once the director strikes the retirement, the example counts again; a `retired` event on that run, listed by the run ID at work. Refused in an unattended session (`attended_only`), without such a ruling (`no_ruling`) and for an example no run froze (`not_found`) (pending director sign-off) | `ticket`, `example`, `holds_instead`, `next_step` |
| `regress [--exclude ID]... [--timeout N]` | T1 regression set: lock-check then run every `done` ticket's frozen examples, the retired ones left out, on the working tree; refuse on mismatch or any failure | `ok`, `active[]`, `pending[]`, `cases`, `skipped`, `evidence[]`, `note` |
| `feature add ID --title T [--status S] [--lane L] [--ticket T] [--test CMD]... [--file P]... [--reads D]... [--writes D]...` | add one feature; refuse an existing id | `feature`, `path` |
| `feature update ID [--status S] [--title T] [--lane L] [--ticket T] [--test CMD]... [--file P]... [--reads D]... [--writes D]...` | checked transition; a list option given replaces that list | `feature`, `path` |
| `feature show [ID]` | read one or all | `feature` / `features{}`, `counts{}` |
| `feature affected [--base SHA] [--file P]...` | the verify selection for a change, without running it | `changed[]`, `touched[]`, `data[]`, `selected[]`, `skipped[]`, `tests[]` |
| `feature parallel` | which pending features can run beside each other and beside the work in progress | `pending[]`, `busy[]`, `conflicts[]`, `free[]`, `group[]` |
| `diagnose` | read-only repo, harness and factory facts; runs no project command (pending director sign-off) | `repo`, `harness`, `factory`, `recipe`, `audits` |
| `profile prove [--test CMD]... [--lint CMD]... [--timeout N] [--break PATCH]` | run candidates on HEAD (in the checkout when it matches HEAD, else in a scratch worktree); record each proven command's planted break (`break.seen_failing`: seen failing on a mutant, or on `--break PATCH`; advisory, never a gate); write the recipe (pending director sign-off) | `path`, `recipe{status, commands[]}` |
| `profile show` | the recipe and whether an input changed | `status`, `stale`, `changed[]`, `commands[]` |
| `principle prove ID [--grep REGEX] [--scope GLOB]... [--command CMD] --break PATCH [--timeout N]` | prove one check (`--grep` or `--command`) for an active principle in a scratch worktree of HEAD: it must pass untouched and fail with the patch applied; record it in `.factory/profile/principle-checks.json` (pending director sign-off) | `principle`, `proven`, `untouched`, `broken`, `break` |
| `finding add ID --session REVIEWER --command CMD --claim TEXT [--timeout N]` | a fresh reviewer's finding, filed at integrate (after a pass): refused from a session that held the run's claim; the kernel reruns the command on the change and, if it fails, on the fair base; blocking only when it fails on the change and not on the base, which moves the run back to build without spending an attempt (pending director sign-off) | `ticket`, `phase`, `finding{n, status, command, claim}` |
| `finding list ID` | the findings recorded on a run | `ticket`, `findings[]` |
| `principle show` | principles with a proven check, with an unproven one, and advisory (no proven check) | `enforced[]`, `unproven[]`, `advisory[]` |
| `audit collect KIND` | candidates for setup, harness, instructions, comments, docs or deadcode; for the hybrid kinds also the files to read, chunked by directory, and the classes to read for; writes only the empty drafts folder (pending director sign-off) | `kind`, `commit`, `mode`, `draft`, `candidates[]`, `read_for`, `scope` |
| `audit save KIND --draft F [--partial REASON]` | validate a judged report (every cited line must hold its quote; every candidate kept or dropped with a reason; every TODO or suppression drop quotes its reason from within 2 lines, else it stays a finding; every in-scope file covered unless `--partial`, which is refused when no in-scope file is covered; each covered entry's line count and last line matching the file) and store it under `.factory/audit/`; files over 1 MB are recorded as `skipped_large`; a saved draft is deleted (pending director sign-off) | `path`, `kind`, `findings`, `candidates`, `drops_refused`, `uncovered`, `complete`, `skipped_large` |
| `audit guide KIND` | the judging rules for a kind (or `apply`) from the audit skill's references, for sessions that cannot read the plugin folder | `kind`, `mode`, `guide` |
| `audit next KIND [--draft F]` | the first scope chunk with files the draft's `covered` lacks | `chunk`, `files[]`, `chunks`, `chunks_left`, `uncovered`, `done` |
| `audit show [KIND]` | saved reports, stale when a cited file changed, incomplete when saved with `--partial`, with `read` as "N of M files read" | `reports{}` |

<!-- /check:cli -->

Doctor fault codes:

| Code | Meaning |
| --- | --- |
| `missing_file` | a required project file is missing |
| `edited_render` | INTENT.md differs from its render |
| `version_mismatch` | `installed.json` core_version differs from the plugin version |
| `missing_dependency` | a declared dependency is not present |
| `corrupt_config` | a config file does not parse |
| `ignored_override` | `overrides.toml` sets `run.integration_branch` and `authority.toml` does not; the guard and `land` use the director's or the default branch, so `land` refuses |
| `corrupt_grants` | the director's `authority.toml` does not parse: nothing is granted, every session is unattended and the integration branch is unknown until the director fixes it; never repaired |
| `unknown_key` | overrides contain a key the defaults do not |
| `python_version` | Python is older than 3.11 |
| `unsafe_override` | overrides allow every Bash command or turn off a guard switch |
| `settings_drift` | a profile entry setup added is gone from `.claude/settings.json` (repair: yes) |
| `base_revert_pending` | a verify base run was killed with the change's files reverted; repair restores them from the journal (repair: yes) |

Refusal codes added by the review and finishing rounds (exit 1, `{"error": {code, message}}`):

| Code | Meaning |
| --- | --- |
| `user_settings` | the project's settings file is the user-level one; setup will not write it |
| `unsafe_permission` | an override allow rule or check command would allow every Bash command |
| `internal` | an unexpected error inside the CLI, reported as JSON |
| `not_frozen` | intake -> plan without frozen, matching examples |
| `approval_required` | plan -> build at tier high without an answered park after the raise |
| `resume_only` | `--answer` or `--max-attempts` outside parked -> ground |
| `invalid_answer` | a blank `--answer` |
| `verdict_required` | `run advance` out of verify; use `run verdict` |
| `git_failed` | a git call the kernel needs failed |
| `unknown_principle` | `principle prove` names no active principle of the intent record (pending director sign-off) |
| `invalid_check` | `principle prove` got both or neither of `--grep` and `--command` (pending director sign-off) |
| `invalid_grep` | the `--grep` regex does not compile (pending director sign-off) |
| `unbound_verdict` | `land` or `seal` when the latest pass verdict records no patch binding, and `run verdict` for a pass on a patch git cannot read (pending director sign-off) |
| `patch_changed` | `land` or `seal` when the patch (patch-id or exact diff sha256 against the run's base) differs from the one the latest pass verified (pending director sign-off) |
| `not_fresh` | `finding add` from a session that held the run's claim (pending director sign-off) |
| `open_finding` | `land` with a blocking finding recorded after the last pass verdict (pending director sign-off) |
| `struck_line` | `seal` or `land` while the director struck a line after the last pass verdict: hold the rule, commit and verify again |
| `invalid_break` | `profile prove --break` names a patch file that cannot be read (pending director sign-off) |
| `invalid_base` | the run has no valid hex `base_sha` |
| `base_revert_busy` | another live process has the change reverted for a base run |
| `base_revert_nested` | a base window was opened inside another one (a kernel bug) |
| `unsupported_override` | `config set-checks` cannot rewrite this `[checks]` safely |
| `invalid_after` | `ticket.md` `after` is not a list of valid ticket ids, or names the ticket itself |
| `invalid_kind` | `ticket.md` `kind` is not feature, bug, refactor or spike |
| `unhealthy` | `begin` refused because doctor reported a fault |
| `no_repository` | `begin`, `setup --commit`: the folder is no git repository; the director runs `git init` and commits the project |
| `no_commit` | `begin`, `setup --commit`: the repository has no commit. In an empty one `setup --commit` makes the first; where the project's own files are uncommitted, the director commits the project as it is first |
| `base_without_setup` | `begin`: the commit or branch it would move to lacks setup's files that the checkout holds; the checkout was not moved |
| `setup_uncommitted` | `begin` refused: setup's own files are not committed yet, so verify would hold every change |
| `not_setups` | `setup --commit` refused: a file holds more than setup wrote, so the director commits it |
| `attended_only` | `setup --commit`, `strike`, `retire` or any move of a run out of `parked` refused in an unattended session: each is the director's |
| `invalid_text` | an argument or standard input holds bytes that are not UTF-8 text (checked before any command runs), or `intent append` got no text, or several entries with `--supersedes` |
| `invalid_evidence` | `run verdict`: the evidence file holds no JSON list of objects |
| `no_ruling` | `retire` names no principle, decision or preference in force that is newer than the run that froze the example or that a strike on that run named, or the director struck this retirement |
| `no_such_line` | `strike` names a number that the run's list does not have; the message lists it |
| `invalid_strike` | `strike` got no rule on standard input |
| `invalid_lane` | `--lane` is not fast, full or high |
| `invalid_ask` | `begin --ask` is blank |
| `wrong_phase` | `verify` was not called from build (or from integrate with a pass that no longer covers the patch), or `seal` was not called from integrate |
| `invalid_timeout` | `--timeout` is not a positive number of seconds |
| `lane_copy_differs` | a lane's own copy of a frozen example differs from the shared one (approved by the director, 2026-12-13) |
| `not_landed` | integrate -> report for a lane run with no `landed` event after its pass (approved by the director, 2026-12-13) |
| `no_integration_branch` | `land`, `land --approve`: finished work goes into the default branch, into which the kernel merges nothing; seal ends the run |
| `no_integration_checkout` | `land`: no worktree has the integration branch checked out; switch the main checkout to it when no other session works there, else open a worktree of it (approved by the director, 2026-12-13) |
| `corrupt_grants` | `land`, `preflight`: the director's `authority.toml` does not parse, so the integration branch is unknown |
| `integration_branch_ignored` | `land`: `overrides.toml` names an integration branch that `authority.toml` does not, so land refuses rather than merge into the default |
| `not_a_lane` | `land` was called in the checkout that holds the integration branch (approved by the director, 2026-12-13) |
| `wrong_branch` | `verify`, `seal`, `land`: the checkout or lane is not on the run's branch |
| `uncommitted` | `begin`: the branch of another open run is checked out with loose edits; `seal`: the tree holds verified work that no commit does |
| `after_apart` | `begin`: the tickets named in `after` have verified work on branches that stand apart; merge them, or pass `--base-sha` |
| `lane_dirty` | `land`: the lane has uncommitted changes outside `.factory/` (approved by the director, 2026-12-13) |
| `nothing_to_land` | `land`: the lane has no commit past the run's base (approved by the director, 2026-12-13) |
| `integration_dirty` | `land`: the integration checkout has uncommitted or staged changes outside `.factory/` (approved by the director, 2026-12-13) |
| `merge_in_progress` | `land`: the integration checkout holds a merge that land did not start (approved by the director, 2026-12-13) |
| `merge_refused` | `land`: git refused the merge without a conflict (approved by the director, 2026-12-13) |
| `commit_failed` | `land`: the merge commit failed; the merge was aborted (approved by the director, 2026-12-13) |
| `kernel_state_in_lane` | `land`: the lane's commits change the director's `authority.toml` or kernel state (`autopilot/`, `cache/`, `queue/`, another run's file under `runs/`), which the merge would carry into the integration branch |
| `not_imported` | `queue claim`, `queue status`: the ticket was pulled but not imported, so it is no run's own ticket |
| `approve_refused` | `land --approve` was called from an unattended process (`FACTORY_UNATTENDED=1` or a marked session) or without a terminal on stdin or below a `claude` process |
| `autopilot_active` | `land --approve` while autopilot is active (an unattended process, a marked session, an unreadable mark store, or another run's unexpired unattended claim): an approval would not count, so the director merges the pull request (with no remote, the lane) instead |
| `remote_required` | `land` without `--remote` for a remote-only run (an unattended process or session, any marked session, or a run or claim that was ever unattended) in a project with a remote: unattended landing goes through the pull request and branch protection; `land --approve` for such a run when the project has no remote, since only a merge commit can land it |
| `not_merge_ready` | `land --approve`: the run is not at merge-ready (a verified run that land stopped for lack of merge authority) |
| `secret_in_lane` | `land --remote`: a lane commit not on the integration branch adds or changes a secret file name, even one a later commit removed or one a merge commit added itself (`git log --cc`) (`.env*`, `*.pem`, `*.key`, `id_rsa*`, `credentials*.json` and the rest of the `checkpoint` list); nothing was pushed |
| `push_refused` | `land --remote`: git refused the push of the lane (land never forces one), for example when the remote branch has commits the lane lacks |
| `merge_blocked` | `land --remote`: the server refused to merge the pull request (protection, a missing or failing required check, a moved head); the run stays in integrate |
| `gh_missing` | `land --remote`, `remote protect`: the GitHub CLI is not on PATH |
| `gh_failed` | `land --remote`, `remote protect`: a gh call failed (opening the pull request, setting protection) |
| `protection_unavailable` | `remote protect`: the repository's plan refuses branch protection (a private repository on GitHub Free) |
| `protection_exists` | `remote protect` without `--replace` on a branch that already has protection, which it would replace in full |
| `protect_refused` | `remote protect` was called from an unattended process (`FACTORY_UNATTENDED=1` or a marked session) or without a terminal on stdin or below a `claude` process |
| `disk_full` | a write failed with no space left on the device; the atomic write left the old file in place |
| `fuel_exhausted` | `run claim` unattended (the session, or a run claimed unattended): the run spent its fuel cap, or today's cap is spent |
| `unmark_refused` | `autopilot unmark` was called from an unattended process (`FACTORY_UNATTENDED=1` or a marked session) or without a terminal on stdin or below a `claude` process |
| `wake_refused` | `autopilot wake` was called from an unattended process (`FACTORY_UNATTENDED=1` or a marked session), or inside Claude Code without a terminal on stdin |

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Ids | Tickets use slug ids (AD-5), with the BMad story ref in `ticket.md` `source:`; intent entries `I<n>`; history events lower_snake_case verbs (`created`, `claimed`, `advanced`, `verdict`, `rerun`, `taken_over`) |
| Time | ISO-8601 UTC with `Z`; tests inject time via `FACTORY_NOW` |
| JSON | 2-space indent, sorted keys, trailing newline; every stored document has `"schema": <int>` |
| CLI output | one JSON object on stdout; errors `{"error": {"code", "message"}}`; logs to stderr |
| Config | TOML; defaults in the plugin, project values in `.factory/overrides.toml` |
| Skill prose | plain words, second person to the agent, one job per skill; no emojis |
| Tests | pytest under `tests/`, one file per CLI area, `tmp_path` only, no network |

## Stack

| Name | Version |
| --- | --- |
| Python (CLI, lint, tests) | 3.11+ stdlib |
| pytest | 8.x (dev only) |
| Claude Code plugin format | docs as of 2026-11 |
| BMad Method (intake) | v7 preview 6.13.0-next |
| gh CLI (modules) | 2.x |

## Structural Seed

```text
.claude-plugin/marketplace.json
plugins/factory/
  .claude-plugin/plugin.json
  factory-module.json
  defaults.toml
  bin/factory
  factory_cli/{__init__,cli,project,config,setup,modules,intent,tickets,runs,next,tier,guard,context}.py
  factory_cli/{claims,settings,shell,protect,override_checks,lanes,trailers}.py   # helpers, no commands
  factory_cli/{diagnose,profile,audit}.py, {facts,audit_harness,audit_guide,audit_comments,audit_refs,audit_cli,audit_dead,audit_dead_js,audit_cite,audit_scope,audit_verify}.py   # pending director sign-off
  skills/<name>/SKILL.md + references/   # names are AD-2
  references/principles.md
  agents/verifier.md, agents/reviewer.md, agents/limits.md
  hooks/hooks.json
  evals/<case>/prompt.md, graders/
plugins/factory-ship/, plugins/factory-bugs/, plugins/factory-design/
tests/fixtures/plugins/{toy-a,toy-b}/
scripts/skill_lint.py, scripts/check.sh
docs/ARCHITECTURE.md, docs/SKILL-STANDARD.md, docs/PRINCIPLES.md
AGENTS.md, CLAUDE.md (pointer), README.md, INSTALL.md, CONTRIBUTING.md, CHANGELOG.md
```

## Capability → Architecture Map

| Capability | Lives in | Governed by |
| --- | --- | --- |
| R1 module contract | plugin.json dependencies, factory-module.json, `factory module check`, doctor | AD-3 |
| R2 setup and doctor | `factory:setup`, `factory setup/doctor/repair` | AD-4, AD-5 |
| R3 overrides | `.factory/overrides.toml`, defaults.toml | AD-5 |
| R4 intake | `factory:intake` + BMad v7 | AD-7, AD-14 |
| R5 loop | `factory:loop`, `factory run`, `factory next` | AD-8, AD-9, AD-14, AD-16 |
| R6 router | SKILL.md + references, `factory context-size` | AD-12 |
| R7 principles | `factory:principles`, intent entries | AD-6 |
| R8, R13 intent record | `.factory/intent/` | AD-5, AD-6, AD-16 |
| R9 frozen examples | `factory freeze/verify-lock/guard` | AD-7 |
| R10, R11 skill craft | SKILL-STANDARD.md, skill_lint.py, evals/ | AD-13 |
| R12 run record | `.factory/runs/`, `factory run` | AD-8 |
| R14 risk tier | `factory tier` | AD-10 |
| R15 permission profile | `factory setup`, `factory guard` | AD-11 |

## Deferred

- **Event triggers and GitHub Action wiring:** they come after the core loop runs, and they enter through AD-14.
- **Full gates:** they build on AD-9 verdicts.
- **Prompt capture:** when built, it appends `source: prompt` entries through AD-6.
- **Version ranges on dependencies:** they wait until release tags exist.
- **Sandbox settings:** these are optional. They are offered once validated with auto mode in the isolated runner.
- **Not yet verified end to end:**
  - install from the public marketplace, and install-time dependency enforcement, including uninstalling a depended-on plugin;
  - the `claude plugin eval` suites (written, never run);
  - `claude plugin validate`;
  - whether bare-shell denies leave `bash scripts/...` allowed.
