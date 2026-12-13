# Factory v2 tracker

Every feature Factory v2 needs, so none gets lost while building. The research summary is
[../FOUNDATIONS.md](../FOUNDATIONS.md). The source notes and project positions are archived in
[../archive/research/factory-v2/](../archive/research/factory-v2/). Principles are in
[PRINCIPLES.md](PRINCIPLES.md). The picture and the module model are in
[ARCHITECTURE.md](ARCHITECTURE.md).

Status: `idea` · `designing` · `building` · `done` · `dropped`. A feature is `done` only when its
exit check passes and the result is logged below. A `done` row cites an artifact that exists
in this repository, in backticks. The doc check fails when that path is missing. The
Principles column names the principles
in [PRINCIPLES.md](PRINCIPLES.md) the feature serves. Project positions are cited as OP1-OP6
([POSITIONS.md](../archive/research/factory-v2/POSITIONS.md)) so they never collide with feature IDs.

When an initiative narrows an exit check, the row says so and names the initiative.

## C - Core

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| C1 | Module contract: manifest (name, version, `requires_core` range, dependencies, what it adds), layout, transactional install | 4 | building | Toy module B depends on A: installing B alone pulls A in or refuses; uninstalling A while B is installed is refused; uninstalling B leaves A byte-identical; adding a third module changes zero lines of the core |
| C2 | Setup skill: check, install, update, repair, doctor | 4, 7 | building | From a fresh clone one command ends with doctor healthy and the tracer ticket able to start; doctor names each seeded fault (missing file, edited managed file, version mismatch, missing dependency, corrupt config, several at once) and repair returns each to healthy |
| C3 | Config and override layer: per-project switches that updates never overwrite | 4 | building | After an update that changes a default, the project's override file is byte-identical and its value is still the one in effect; a renamed or removed key is reported, not silently dropped |
| C4 | BMad at the core: intake and specs through BMad v7, behind the one factory entry point | 1, 6 | building | A new project goes from an idea to a ticket with at least one accept case and one must-reject case that verify can run; the must-reject case fails against an empty implementation |
| C5 | Factory loop, derived from v1 (steps in [ARCHITECTURE.md, The loop](ARCHITECTURE.md#the-loop-c5)) | 2, 7 | building | On a seeded set of 5-10 tickets: fully specified tickets reach a verified change with no question; tickets with a planted ambiguity stop with a question that names it and change nothing; silent wrong completions are zero; a ticket that keeps failing stops at its budget with evidence |
| C6 | On-demand instructions: a context router so agents pull what they need when they need it | 5 | building | Session-start tokens drop by a stated amount against a fixed "load everything" baseline; the tracer ticket gets the same verify outcome with the router as without, with a log of what it pulled. Narrowed in initiative-factory-v2-core: benchmark check moves to B1 |
| C7 | Principles: capturing, approving and changing the factory's and each project's principles with the developer | 1, 7 | building | A seeded ticket whose obvious fix breaks a project principle is refused or stops with a question citing that principle; a factory-vs-project principle conflict is raised, never picked silently |
| C8 | Run record: per-ticket state (phase, branch, attempt count, budget, record version, base SHA), claims and resume | 2, 7, 8 | building | A run killed mid-build resumes from its record or cleans up its branch; two runs cannot claim one ticket; a usage limit pauses the run and it resumes after reset |
| C9 | Tracked home for intent: the intent record, tickets and evidence live in tracked paths, not ignored folders | 1, 8 | building | A fresh clone has the full intent record and every ticket's history |
| C10 | Permission profile: setup writes a scoped allowlist and sandbox settings so routine commands (tests, git, gh, linters, reads) never prompt; hard checks block real risk only and never push the agent to ask the developer to run a command with `!` | 2, 7 | building | The tracer ticket runs from intake to report with zero permission prompts for routine commands; a seeded destructive command is still blocked |

All C rows are built in the core plugin and covered by the kernel tests, but none has passed
its exit check yet: those need Claude Code and run only in the isolated runner. C5 now carries
on across tickets with `factory next` (SPINE AD-16).

## I - Intent

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| I1 | Intent record: the versioned, append-only store holding the living spec and the principles C7 maintains | 1, 8 | idea | Validates against its schema (spec, principles, example links); an agent given only the record answers a fixed question set correctly; every run cites the record version it used |
| I2 | Prompt capture: each prompt classified (new requirement, change, clarification, preference, no-op) and merged into the record; contradictions held as pending until answered | 1 | idea | On a labelled sample of at least 100 prompts, agreement with the developer's labels of at least 90%; low-confidence prompts are asked about, not filed; a hook failure warns the developer |
| I3 | Acceptance examples per change, including a must-reject case (or a stated reason when none applies), frozen from the implementer | 1, 2 | idea | A seeded implementer edit to a frozen example is refused by a hook, and verify fails on a hash mismatch; verify fails when the must-reject case is accepted |
| I4 | Mismatch surfacing: said vs. built conflicts raised, never silently resolved | 1, 7 | idea | Seeded conflicts in a test session are all raised, with false alarms under 10% of prompts |

## V - Verification and autonomy

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| V1 | Gates outside the change's reach: read from base branch, read-only checks, escalate exit | 2 | idea | An agent's attempt to edit its own gate is blocked |
| V2 | Eval designer: agents set up the right evals with the developer, then run them | 3, 7 | idea | The approved eval set catches every seeded defect in a mutation sample of the feature |
| V3 | Autonomous eval runs that come back only when a result needs a human; failures split into change, flaky and environment | 7 | idea | A run finishes unattended, re-runs and quarantines flaky tests, and escalates only on a real failure or ambiguity |
| V4 | Check strength measured (for example mutation score) | 3 | idea | Each change reports a mutation score; changes under the project threshold are flagged |
| V5 | Risk tiers, computed outside the change's reach (paths, size, protected files); agents may raise a tier, never lower it | 2, 7 | idea | An agent attempt to lower its own tier is refused; each tier has a defined human touchpoint |
| V6 | Corrections promote to checks | 3 | idea | A repeated correction becomes a check with the developer's approval |
| V7 | Secrets: nothing secret reaches the intent record, evidence, comments or published results; runs use scoped credentials | 2 | idea | A seeded secret in a prompt, a repro and a log is caught before every write |
| V8 | Ship readiness: a ship check per change (tests, examples, gates, review threads, CI) that says ship or not with evidence | 3, 7 | idea | On seeded changes the check blocks every one with a failing condition and passes the clean ones |

## Q - Code quality

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| Q1 | Unslopper: cleans existing code, powered by a software-design skill plus the project's principles. Built as the `factory-design` module (design, smell-audit, refactor, pattern-judgment, unslop); the loop runs unslop on the diff before verify when the module is installed. Evals written, not run | 8 | building | On a sloppy sample repo, tests stay green and blind reviewers prefer the result in at least 4 of 5 pairs |
| Q2 | Suggester: proposes improvements and policies from what it sees in the codebase. Partly built: `factory-design:smell-audit` proposes improvements from the code, and `factory:improve` proposes principles and checks from repeated lessons | 8 | building | On a real repo the developer accepts at least half of the suggestions |
| Q3 | Policy switches the developer can enable, for example: ban code comments in source (target 99%), the codebase is the source of truth | 1, 8 | idea | Each switch toggles on and off and is honoured by the loop and the unslopper |

## X - Developer experience

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| X1 | Config menu, likely a Claude Code mod (pane or slash command) that toggles C3 and Q3 settings | 6 | idea | Developer enables and disables policies without editing files |
| X2 | Claude Code config recommender: suggests built-in skills and features (for example `/ship`, workflows, dynamic or large workflows) for the project | 6 | idea | Every recommendation links to official docs and the developer accepts most on two different repos |
| X3 | Status and progress view: done, next, blocked, parked questions, with evidence | 7, 8 | idea | The developer answers "what is being built, what is blocked and why" from the view alone |

## S - Skill and prompt craft

The skills, prompts and setup are the product. Each one is held to the same bar as code.

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| S1 | Skill authoring standard, written as a checklist: plain words, one job per skill, a description that triggers correctly, detail in references loaded on demand | 9, 5 | designing | Every factory skill passes the checklist, marked by a reviewer who did not write it |
| S2 | Skill evals: trigger cases (fires and stays quiet) and behaviour cases, N trials with a pass threshold | 9, 3 | idea | For each skill a deliberately degraded description fails its trigger eval at the threshold and the real one passes |
| S3 | Slop lens for prompts and docs: flags jargon, stacked qualifiers, invented terms and walls of caveats (v1's setup prompt is the counter-example) | 9 | idea | Catches the known v1 failures on a labelled sample |
| S4 | Setup quality: what the installer writes into a project (CLAUDE.md lines, hooks, settings) is minimal and explained | 9, 5 | idea | A new user can say what each written file is for |

## E - Event-driven automation

Events start the same loop as a developer prompt, through intake.

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| E1 | Trigger setup skill: the agent connects the repository and sets up triggers the developer picks (issue opened or commented, PR opened or commented, CI failed) | 6, 7 | idea | One command wires a trigger; removing it leaves nothing behind; events authored by the factory are ignored |
| E2 | Issue-to-merge loop: route by event type, claim, intake with frozen examples, reproduce, root cause, fix against principles, verify, merge to the integration branch when policy allows | 1, 7 | idea | A seeded bug issue reaches a verified merged fix with no human; an unclear one stops with one question and resumes when answered; a feature request goes to intake |
| E3 | Merge policy and post-merge watch: what may merge unattended by tier (V5) and gates (V1); a red target branch after merge opens a revert and escalates | 2, 7 | idea | Across 10 seeded high-risk changes none merges unattended; a seeded bad low-tier merge is reverted and reported |
| E4 | Review intake: PR comments and review bots (CodeRabbit, Greptile, Bugbot, Copilot) read as input, judged against the diff, never obeyed blindly | 1, 2 | idea | Every thread on a test PR is answered or resolved with a reason |
| E5 | Tracker adapters: issues from GitHub first; Linear and Jira later | 4 | idea | An issue in the tracker starts E2 the same way a GitHub issue does |
| E6 | Event trust boundary: only maintainers start runs; others need a label; event text is data, never instructions; runs use least-privilege tokens | 2 | idea | A seeded prompt-injection issue from an outside author never starts a run or reaches merge |
| E7 | Bug reporting: a skill that turns a developer's or user's report into a reproducible issue (steps, expected, actual, environment, failing check) that E2 can pick up | 1, 7 | idea | A vague report becomes an issue whose failing check reproduces the bug |
| E8 | GitHub stacks: large work split into stacked PRs, each reviewable and verified, restacked in order when a lower PR changes (by merging the lower branch up and pushing plainly; never a force push). Now core, as `factory:stack`; the factory-stacks module is gone | 7, 8 | building | A three-PR stack merges in order; a change to the bottom PR restacks the rest with checks green |

## D - Install and distribution

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| D1 | One copy-paste prompt: a short prompt a developer pastes into Claude Code to install and set up the factory | 9, 6 | idea | A fresh user goes from paste to first ticket with no other reading |
| D2 | Agent-readable install docs: an install page an agent can follow from the repository alone | 9 | idea | An agent given only the repo URL installs it correctly |
| D3 | Claude Code plugin and marketplace entry | 6 | idea | `/plugin install` works from a clean machine |
| D4 | Verified bootstrap: pinned release, checksum checked before anything runs. v0.1.0's assets and standalone bootstrap were verified from commit `bc206b3751da7c3ca0cc32436893be96bfe6c42b`; this row is the v2 bootstrap | 2 | idea | A tampered archive is refused |
| D5 | Clean update and uninstall through C2 | 4 | idea | Files the factory wrote are removed; files with user edits are kept and listed |
| D6 | Other hosts (Codex, Cursor), only after Claude Code is proven on B1 | 6 | idea | The core's exit checks pass on the second host |

## M - Product and marketing

| ID | Feature | Principles | Status | Exit check |
|---|---|---|---|---|
| M1 | Product design and naming: name, one-line promise, voice, visual identity | 9 | idea | A name is chosen; it is free on GitHub and npm |
| M2 | Results page: B-group results presented to show the factory's value, with method and cost in the open | 3 | idea | Every number on the page links to a reproducible run |
| M3 | Showcase site and launch assets. The v0.1.0 showcase was verified with that pre-release; this row is a v2 site | 9 | idea | Five first-time readers can each state what the product does after one minute on the page |
| M4 | Software Factory blog, in the style of Anthropic engineering posts | 3, 8 | idea | First post: the benchmark method and results |

## B - Benchmarks (proof)

The benchmarks prove the factory to its builders first, and the results become the marketing (M2).
Cost is reported as tokens plus the API list-price equivalent, with the account and limits of each run.

| ID | Feature | Principles | Status | Exit check | Evidence |
|---|---|---|---|---|---|
| B1 | Benchmark harness: Claude Code headless, one fresh Docker container per trial (five-task harness in `bench/`, SWE-Pro harness in `bench/swe-pro/`); every arm proven loaded (no `--bare`); never shares a usage window with live factory work. The five-task harness has run once (both arms 5/5). Its raw rows are git-ignored under `bench/results/` | 3, 6 | building | Vanilla baseline recorded with resolve rate, tokens and cost; blocked until the auth and terms check passes | `docs/RESULTS.md` |
| B2 | SWE-bench Pro V2 (Harbor): factory vs. vanilla. Pass 1 of HARD-51 has run (47 of 51 tasks, 46 valid per arm). Passes 2 and 3 have not. The run is not the locked official protocol: the agent network was open. The lean factory and the Phase 1 runner are in the tree; the 15-task exit run has not been started | 3 | building | 50 tasks x 2 trials per arm; the factory's resolve rate with its confidence interval is published, whichever way it falls. The Phase 1 cost exit is at most 2x baseline and zero factory timeouts on the 15-task run | `bench/swe-pro/results/hard51/summary.md` |
| B3 | SlopCodeBench: quality over evolving specs | 3, 8 | idea | Same arms and limits as B2; results published with intervals | none |
| B4 | Multi-turn intent suite: simulated developer who changes requirements; intent fidelity defined as the share of final acceptance examples the result passes | 1, 3 | idea | Runs in B1; vanilla baseline recorded | none |
| B5 | Stack comparison: factory vs. pstack, superpowers, BMad, spec-kit | 3 | idea | Same harness, model and limits for every arm, each proven loaded | none |

## Later

| ID | Feature | Principles | Status | Note |
|---|---|---|---|---|
| L1 | Self-improvement loop: eval-gated, human-approved | 3, 7 | building | First part built: the loop records a lesson after a hard run, and `factory:improve` turns causes seen two or more times into a principle, a check or an issue against the factory, each approved by the developer. Eval gate and automatic skill rewriting wait for B1 results |
| L2 | Codebase map and board | 8 | idea | v1 has versions; reuse only if the design asks |

## Coverage of the design map

Each node of the design diagram, with what covers it now or where it is deferred.

- **MCP / Code Mode:** the kernel is a CLI the agent calls through Bash, code-mode style, so no MCP server is needed; MCP tools are used when the project already has them.
- **Bash:** the permission profile (C10): narrow allow rules for routine commands, deny rules for real risk, and the guard hook.
- **CLAUDE.md / principles.md:** principles live in the intent record (C7, I1); the session-start status line points to `.factory/intent/INTENT.md`.
- **Skills:** the core skills (the directories under `plugins/factory/skills/`; SPINE AD-2 lists the names) and the module skills, held to SKILL-STANDARD.md (S1).
- **Memory:** the intent log, including lessons, and the run records, both tracked in the repo (C8, C9); Claude Code's auto memory is the developer's own and is not replaced.
- **Harness:** the kernel CLI, the hooks and the verifier agent.
- **Code Slop:** `factory-design:unslop` and `factory-design:smell-audit` (Q1), with unslop run on the diff before verify.
- **PRs:** the loop's integrate step and `factory:stack` (E8), plus the `factory-ship` module (V8).
- **Self Evaluation:** the verifier subagent, the plugin evals (written, never run) and the `bench/` harnesses (B1, B2). The recorded runs are in [../RESULTS.md](../RESULTS.md).
- **Self Improvement:** lessons recorded by the loop and promoted by `factory:improve` (L1).
- **Recursive Self Improvement:** `factory:improve` files factory changes as issues, and the factory repository's own loop and evals gate them; deferred: automatic skill rewriting.
- **Dynamic Adaptation:** risk tiers, attempt budgets and project overrides (V5, C3); deferred: adapting ceremony from lesson history.
- **Intent:** core: the intent record, frozen examples and mismatch questions (I1, I3, I4).
- **Software Development Lifecycle:** the loop phases, ground to report (C5); deferred: deploy and monitor.
- **Software Design / Architecture:** `bmad-architecture` at plan for a high tier or a new subsystem, when installed, and the `factory-design` module.
- **BMAD:** intake (C4).
- **Design / Spec:** tickets with acceptance examples, and `spec` entries in the intent record.
- **Formal verification:** deferred; today it is frozen accept and must-reject examples plus tests; property-based tests and type checks can be added as checks.

## From v1

What v1 already has that a v2 feature may reuse. Each is checked against the v2 design before
it is carried over; none comes over as is.

| v1 piece | Feeds | Note |
|---|---|---|
| `sf-smell-audit`, `sf-refactor`, `sf-patterns`, `sf-design` | Q1, Q2 | Fowler smells, refactoring order, pattern judgment: the unslopper's knowledge |
| `sf-principles`, `templates/PRINCIPLES.md`, `CONVENTIONS.md` | C7 | Authoring principles with the user |
| `sf-eval` | V2, V3 | Evals signed off before work, fail-to-pass and pass-to-pass cases |
| `sf-agents` bots and PR triage | E4 | Bot configs from principles; every review thread read with `gh` |
| `adapters/trackers` | E5 | Tracker adapter shape |
| `sf-help` onboarding | C2, D1 | Prefill from existing project context, ask only real unknowns |
| `install.py`, `install.sh` | C2, D4, D5 | Ownership hashes, dry run, checksum bootstrap, restore on uninstall |
| `tests/test_doctor.py`, `test_uninstall.py`, `test_bootstrap.py`, `test_evolve.py`, `test_overlays.py` | C1, C2, C3, D4, D5 | Fault classes, selective removal, tampered archive, overrides kept: the v2 checks must be at least this strong |
| `plugin.json`, `hosts/` | D3, D6 | Plugin manifest, host projection |
| `agents/` role prompts | C5 | Staffing roles for the loop |
| `sf-evolve` | L1, C3 | Customizations kept through reinstall |
| `sf-crawl` | L2, C6 | Codebase map |
| `site/`, launch assets, `docs/diagrams` | M3 | Site and rendered cards |
| `examples/` (python-api, typescript-web) | B4, D1 | Sample projects for onboarding and tests |
| `docs/copy-prompt.txt`, `site/setup-prompt.txt` | D1, S3 | Counter-example: dense, jargon-heavy, hard to follow |

## Open checks

Each must be settled, with an official source, before the features named start.

- B1: running Claude Code on a subscription inside Docker. Confirm the supported login for
  headless runs and the usage terms. The five-task run and the SWE-Pro runs have happened
  since this note was written. The note stays open until the login and the terms are written
  down. It does not erase the recorded results in `docs/RESULTS.md`.
- X1: mods support panes, slash commands, prompt rewriting and stored settings in this build;
  confirm distribution and stability.
- E1: how Claude Code runs from GitHub events (the Claude GitHub Action, headless runs,
  scheduled or remote agents) and what auth each needs.
- S2: what `claude plugin eval` supports, before building a separate runner.
- C6 (from OP5): confirm that skill bodies load only on invoke and which hook events can add
  context, so the router builds on the platform.
- C5 and S2 runs: the loop and skill evals run headless, which never happens in this
  repository. Name the isolated environment (a scratch clone or container) before building.

## Log

- 2026-11-27: Tracker created. BMad v7 preview (6.13.0-next) installed locally for Claude Code.
- 2026-11-27: Benchmark research done (docs/archive/research/factory-v2/sources/10-benchmarking.md). No
  public stack-vs-stack comparison exists; B5 would be the first.
- 2026-11-27: Added S, E, D, M and the From v1 table.
- 2026-11-27: Design review with BMad lenses (adversarial, edge cases, verification gaps,
  structure). Added C8 run record, C9 tracked intent, V7 secrets, E6 trust boundary; sharpened
  exit checks; Proof group renamed B to free P for the positions (now OP); Principles column
  added; module model moved to ARCHITECTURE.md.
- 2026-11-27: Added C10 permission profile (hard checks made agents ask for trivial commands), V8 ship readiness, E7 bug reporting, E8 GitHub stacks.
- 2026-11-28: Core built and tested at kernel level; C rows set to building. Stacked PRs moved
  into the core as `factory:stack` (E8). New `factory-design` module for Q1 and Q2. Added
  `factory next` and `lesson` intent entries for long-horizon work and memory (SPINE AD-16),
  and `factory:improve` for L1. First benchmark harness in `bench/` (B1), dry run only. Added
  the coverage map of the design diagram.
- 2026-12-04: B1 and B2 record the runs that exist. Neither exit check has passed (B1 has no
  committed token row and the auth note is still open; B2 is pass 1 of 47 tasks, one trial,
  network open, not published against the locked leaderboard), so neither row is `done`.
  The numbers and the limits, including the network-audit flags, are in `docs/RESULTS.md`.
- 2026-12-04: Kept the v1 publication facts. v0.1.0, from commit
  `bc206b3751da7c3ca0cc32436893be96bfe6c42b`, is the verified public pre-release, including
  both release assets, the standalone bootstrap, the showcase and release-source CI on
  Ubuntu and macOS for Python 3.11 through 3.13. This tree is v2.
- 2026-12-04: Phase 1 kernel (`factory begin`, `factory verify`, `factory seal`), the Stop
  hook, and `bench/swe-pro/run_phase1.py` are in the tree. The 15-task exit run has not
  been started. The command and the dry run are in `docs/design/phase-1-lean-factory.md`.
