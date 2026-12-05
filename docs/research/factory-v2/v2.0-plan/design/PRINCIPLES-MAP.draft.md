# Principles map (draft)

Status: draft for the v2.0 plan. Written 2026-12-04 from a read-only pass over the repository at HEAD (feat/factory-v2), the two rival branches, the working paper, the HARD-51 post-mortem and the planning research notes.

## Scope

One row per rule:
- every principle in docs/factory-v2/PRINCIPLES.md (split where one heading holds two rules), plus the conflict rule in plugins/factory/references/principles.md (section A);
- every rule in docs/factory-v2/SPINE.md at HEAD (section B);
- candidates from the rival branches and the post-mortem rulings R1-R8 (section C);
- candidates from pstack (D), Pocock (E), BMad (F) and other stacks (G), plus the implicit-convention (I), memory (M), and scale and intake (W) studies;
- paper-derived rules and owner direction D1-D7 (section H, which comes last).

Sections run in this order: A, B, C, D, E, F, G, I, M, W, H.

Near-duplicates are merged into one row, and the row names its co-sources. A row from another stack that duplicates an earlier row says "merged into" and points to that row.

## Legend

| Column | Meaning |
|---|---|
| Principle | One rule, stated as an imperative or an invariant. |
| Source | Where the rule is stated. |
| Decision it changes | The design choice the rule settles. |
| Rests on | Paper assumptions A1-A8 (docs/research/factory-v2/paper/01-model.md:65-78) and theorems T1-T13 (docs/research/factory-v2/paper/02-kernel.md:53-99). M1-M7 and P5 (docs/research/factory-v2/paper/02-kernel.md:26-47, :101-104) are named in brackets. "none" means no paper id applies; the design filter (docs/research/factory-v2/paper/01-model.md:36-42) is named where it is the only basis. |
| Enforcement today | The code path that enforces the rule at HEAD, or on a named branch. "prose only" means a skill, agent or doc says it and no code checks it. "none" means the rule is stated nowhere in the factory. "n/a" is used for rejected candidates. |
| Evidence | **measured**: a HARD-51 number or an external result bears directly on the rule. "measured against" means the number shows the rule failing or being broken; "external" means the measurement is not ours. **unit-tested**: the enforcing code has a test, cited as `tests/<file>.py:<line>`. **untested**: neither. |
| v2.0 status | **keep**: unchanged. **revise**: keep the intent, change the rule or its enforcement. **adopt**: a candidate to add. **drop**: remove it or do not take it. |
| Reason | The proposal, in one line. Reasons are inference unless they cite a source. |

Citation forms:
- Repo paths are repo-relative, as path:line, at HEAD.
- origin/feat/factory-gate:path:line and origin/cursor/phase1-lean-factory-8c8c:path:line cite the two rival branches.
- `research/<note>.md:line` and "planning CONTEXT.md" are files in docs/research/factory-v2/v2.0-plan/.
- F1-F14 are the fact-check results (appendix of FEATURE-MAP.draft.md in the same design folder). R1-R8 are the round-table rulings (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:44-51). D1-D7 are the owner direction, defined in the table below; each quotes planning CONTEXT.md exactly.

| Id | Owner direction | Quote (planning CONTEXT.md) |
|---|---|---|
| D1 | Acceptance criteria up front, no mid-run stops. | "the human is NOT in the loop through stops and approvals. The human sets the criteria right up front (ask a lot before)" (:25) |
| D2 | The 20-PR showcase. | "run a full run of about 20 PRs for a building project that can be demoed with video" (:22) |
| D3 | Memory in files, not vector recall. | "its not about vector recall its more about files and evidence" (:22); "must be FILES AND EVIDENCE that can be recalled precisely, NOT vector recall" (:26) |
| D4 | Runs 24/7. | "Running 24/7 autonomously is important." (:25) |
| D5 | 10k PRs a month. | "ship reliably at least 10000 PRs a month without bottlenecks" (:22) |
| D6 | Webhooks. | "any kind of signal that it can based on web hook events that are setup" (:22) |
| D7 | Setup collects the tests, the environment and the judge. | "agent getting everything it needs from the user once they setup like setting up the required tests and environment" and "it can also be another agent just judging" (:22) |

How the fact checks were applied:
- **Turns (F1).** 53.7 = 2,415/45 is over the 45 trials with turn data; the baseline is 9.5; the ratio is 5.6x, not 5.7x. The 52.5 in bench/swe-pro/results/hard51/summary.md:6 is over 46 trials and counts a missing value as 0. HARD-51 had 4 factory timeouts (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:27); the two trials without turn data were not timeouts (F1).
- **Cost (F2).** Factory cost is 3.60x the baseline per valid trial: $0.613 vs $0.170. The factory figure is a lower bound. $7.84 and $28.19 are arm totals and are never quoted as per-trial costs.
- **Ansible miss (F3).** A config-seam miss: the factory read `C.GALAXY_CACHE_DIR` directly where the fixture patches the config accessor. It was not interface naming, so docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:26 ("interface naming") is not cited for the cause.
- **Test-path edits (F4).** 23/47 vs 13/47 are regex counts of edits to test paths, not counts of weakened assertions (research/implicit-slop.md:60). The grader reset test-code and test-data paths, not helpers such as packages/testing/index.ts, so the baseline figure is 13 or 14. Regrade logs exist for only 92 of 94 trials (research/implicit-slop.md:59).
- **Gates (F5).** Every gate (the kernel at HEAD, the gate branch and the phase1 branch) runs only the current ticket's cases, so no row claims regression coverage across tickets.
- **JSONL logs (F6).** merge=union does not apply on GitHub.
- **Stop hook (F7, F8).** Two separate limits: the platform cap is 8 consecutive continuations, reset on each tool call; the gate branch's own `max_blocks = 3` (origin/feat/factory-gate:plugins/factory/defaults.toml:37-39) counts history events, does not reset, and binds first. Whether Stop fires in -p is undocumented and unverified.
- **Done (F10).** "done" in 2/47 trials means the agent issued `factory run advance … done` as its last advance command in the transcript; it is not the kernel's run state.
- **Ids and locks (F11).** Ids are max+1 and the version is a line count; that locks are per checkout is an inference.
- **Approval stops (F12).** All three designs stop mid-run for approval: plugins/factory/factory_cli/runs.py:188-191, origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:183 and origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-343. They conflict with D1.
- **GITHUB_TOKEN (F13).** Its events start no workflows. The exceptions are dispatch, and PR opened, synchronize or reopened, which run only after approval; factory PRs need an App installation token or a PAT (W-8).
- **Manifest (F14).** The plugin manifest cannot ship settings, permissions or env; setup must write them (H-25). Plugin monitors do not start under -p (research/claude-code-24x7.md:11).

## Summary

238 rows: keep 40, revise 37, adopt 129, drop 32.

Evidence: 11 measured, 78 unit-tested, 149 untested. A row is counted by the first label in its Evidence cell. A row from another stack that duplicates an earlier row keeps the candidate status (adopt or drop) and says "Merged into" in its Reason cell; it is counted under that status.

| Section | Rows | keep | revise | adopt | drop |
|---|---|---|---|---|---|
| A | 15 | 5 | 10 | 0 | 0 |
| B | 56 | 35 | 21 | 0 | 0 |
| C | 16 | 0 | 5 | 11 | 0 |
| D | 43 | 0 | 0 | 23 | 20 |
| E | 18 | 0 | 0 | 15 | 3 |
| F | 18 | 0 | 0 | 14 | 4 |
| G | 24 | 0 | 0 | 21 | 3 |
| I | 8 | 0 | 1 | 6 | 1 |
| M | 7 | 0 | 0 | 7 | 0 |
| W | 8 | 0 | 0 | 8 | 0 |
| H | 25 | 0 | 0 | 24 | 1 |

## A. Stated principles: docs/factory-v2/PRINCIPLES.md (and plugins/factory/references/principles.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| A-1 | Every check, review and decision traces back to recorded developer intent. | docs/factory-v2/PRINCIPLES.md:8-14 | Run records carry the intent version; tickets cite intent entries. | T1, T9, A3 | plugins/factory/factory_cli/runs.py (run create reads intent version; tests/test_runs.py:289); the diff-to-entry trace itself is prose only | unit-tested (version recorded only; tests/test_runs.py:289) | revise | Make the trace mechanical (content ids plus covers tags, research/memory-files.md:21-29); the version it records today is a line count (F11). |
| A-2 | When what was said and what was built disagree, raise it; neither side wins silently. | docs/factory-v2/PRINCIPLES.md:10-12; plugins/factory/references/principles.md:32-36 | A mismatch verdict parks the ticket; the answer is recorded as an intent entry. | T4, A8 | plugins/factory/factory_cli/runs.py:240-256 (mismatch parks) | unit-tested (tests/test_runs.py:229) | revise | Keep the rule; the park must not stall the pipeline (D1), only intent-gap findings reach a person (research/bmad.md:279), and supersede needs a mechanical authority event (A8). |
| A-3 | Agents make judgement calls; deterministic machinery protects invariants, not taste. | docs/factory-v2/PRINCIPLES.md:16-20 | What lives in kernel code versus skill prose. | T6, T10, A1 (M6, docs/research/factory-v2/paper/02-kernel.md:46) | plugins/factory/factory_cli/guard.py, plugins/factory/factory_cli/protect.py, plugins/factory/factory_cli/runs.py gates | unit-tested (tests/test_guard.py, tests/test_runs_gates.py); measured against for the prose layer: 43% of factory calls were process prescription (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:19-21) | revise | Keep the split, but the completion verdict moves from an agent-recorded verdict into kernel code (R1, R6; docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:44, :49); the loop reached done in only 2/47 trials (F10). |
| A-4 | A capability joins the default stack only after a measurement shows it helps. | docs/factory-v2/PRINCIPLES.md:24-25 | Default-stack membership of every skill, agent and module. | none (design filter, docs/research/factory-v2/paper/01-model.md:36-42) | prose only (scripts/skill_lint.py treats a missing eval as a warning, tests/test_skill_lint.py:247) | measured against compliance: 202 plugin md files shipped with no evidence (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:61); stack cost 3.6x per valid trial with 36 vs 38 resolved (bench/swe-pro/results/hard51/summary.md:5-6, F2) | revise | The rule held in prose and was broken in practice; make it a check (no default-stack item without a bench record). |
| A-5 | Results are reported with cost and tokens. | docs/factory-v2/PRINCIPLES.md:26 | Bench output schema; PR evidence. | none | bench/swe-pro/summarize.py (arm table with cost, bench/swe-pro/results/hard51/summary.md:5-6) | measured (bench/swe-pro/results/hard51/summary.md:5-6; caveat: bench/swe-pro/summarize.py:188 counts missing turns as 0, F1) | keep | HARD-51 shows cost decides between arms (3.6x, F2); the summarize.py null-as-0 count is a bench bug, not a rule change. |
| A-6 | The core stays small and changes rarely; capability arrives as a module added or removed on its own. | docs/factory-v2/PRINCIPLES.md:32-33 | Plugin boundary; what goes in factory versus `factory-<module>`. | none | factory module check (scripts/check.sh:93-97) | unit-tested (tests/test_modules.py:134 adding a module changes no core file) | keep | Holds and is tested; the open question is only which modules stay in the default stack (A-4). |
| A-7 | A project's own settings sit in an override layer that updates never overwrite. | docs/factory-v2/PRINCIPLES.md:33-34 | Config layering (defaults.toml then overrides.toml). | none | plugins/factory/factory_cli/setup.py | unit-tested (tests/test_setup.py:145) | keep | Needed for upgrades at scale; already enforced. |
| A-8 | Agents pull instructions when needed; every always-on line earns its place. | docs/factory-v2/PRINCIPLES.md:38-41 | SessionStart output, SKILL.md size, reference loading. | T7 | plugins/factory/factory_cli/project.py:21 (one read-intent line); scripts/skill_lint.py:19-20 (120-line cap) | unit-tested (tests/test_status.py:80, tests/test_skill_lint.py:179); measured against total size: 13.5k md lines in the plugin (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:41) | revise | Per-file caps did not cap the loaded total; add zero-call, path-scoped recall of lessons (research/memory-files.md:34-40) since pulled context missed the config seam (F3, inference). |
| A-9 | Use Claude Code primitives (skills, hooks, subagents, plugins, headless runs) before building parallel machinery. | docs/factory-v2/PRINCIPLES.md:47-48 | Stop and PreToolUse hooks over custom supervisors; subagents over custom workers. | A5 | plugins/factory/hooks/hooks.json (PreToolUse, SessionStart; no Stop hook at HEAD) | untested (whether Stop fires in -p is unverified, F7, F8) | keep | Right default; every primitive the design leans on needs a cited doc or a test first (see H-24), and the manifest cannot ship settings, permissions or env (F14). |
| A-10 | Every factory workaround is removable once the platform covers it. | docs/factory-v2/PRINCIPLES.md:48-49 | Workarounds name the platform gap they fill. | none | prose only | untested | keep | Cheap and keeps the core small; add a one-line gap note per workaround (inference). |
| A-11 | Work unattended inside approved scope; come back only for new scope, a principle conflict, an intent mismatch or real risk. | docs/factory-v2/PRINCIPLES.md:55-56; plugins/factory/skills/loop/references/escalate.md:3-11 | Which conditions park a ticket. | A8, T3 (M3) | plugins/factory/factory_cli/runs.py:148-151 (park needs a question); plugins/factory/factory_cli/runs.py:188-191 (approval_required on tier high) | unit-tested (tests/test_runs.py:142, tests/test_runs_gates.py:103); HARD-51 ran unattended with no developer by setup (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:29) | revise | D1: criteria up front, then no mid-build stops; "real risk" is decided at setup (research/pocock.md:211-216), and the tier-high approval stop conflicts (F12). |
| A-12 | When the factory comes back it brings one focused question, a recommendation and the evidence. | docs/factory-v2/PRINCIPLES.md:56-57 | Question format and batching. | A8 | plugins/factory/factory_cli/runs.py:148-151 (question text required; recommendation is prose only) | unit-tested (question present only, tests/test_runs.py:142) | revise | Batch at criteria time (at most 4 per batch with a recommendation, docs/research/factory-v2/paper/04-capture-and-human.md:103; research/pocock.md:90), not one at a time mid-run. |
| A-13 | Developers can find out what was built and why from durable artifacts; code only an agent can follow is a defect. | docs/factory-v2/PRINCIPLES.md:61-63 | Which artifacts a run must leave behind. | T9 (P5) | prose only (intent log and run records exist: plugins/factory/factory_cli/intent.py, plugins/factory/factory_cli/runs.py) | untested | revise | Make legibility checkable: factory drift (R8, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:51), attributed commits (research/other-stacks.md:696) and evidence-cited PR bodies (research/other-stacks.md:701). |
| A-14 | Every shipped skill, prompt and setup file is plain, has one job, and is reviewed and evaluated like code. | docs/factory-v2/PRINCIPLES.md:67-69 | Skill authoring and release rules. | none | scripts/skill_lint.py; scripts/check.sh:93-97; evals run only in the isolated runner (docs/factory-v2/SPINE.md:279-284) | unit-tested (lint rules: tests/test_skill_lint.py:147, :179, :223); measured against: 202 md files with no evidence (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:61) | revise | A lint is not an evaluation; a default-stack skill needs a passing eval and a no-prose ablation (research/pstack.md:537). |
| A-15 | A principle conflict is raised as one question and the answer is recorded as an intent entry. | plugins/factory/references/principles.md:32-36 | How principle conflicts are settled and stored. | T4, A3, A8 | prose only (entries via plugins/factory/factory_cli/intent.py append) | untested (append itself tested, tests/test_intent.py:76) | revise | Record the answer as an authority event, not a plain entry, so supersede is checkable (A8; research/memory-files.md:41-44). |

## B. Stated rules: docs/factory-v2/SPINE.md at HEAD

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| B-1 | The factory CLI is the only writer of project state under .factory/. | docs/factory-v2/SPINE.md:21, :40 | Every state change goes through bin/factory. | A3, T12 (M5) | plugins/factory/factory_cli/guard.py plus plugins/factory/factory_cli/protect.py:21-27 (kernel files denied) | unit-tested (tests/test_guard.py:77, tests/test_guard_protect.py:109) | keep | Single writer is what makes a mergeable ledger possible; the storage change is B-12. |
| B-2 | BMad intake may write ticket files under .factory/tickets/; the CLI then freezes and locks them. | docs/factory-v2/SPINE.md:40 | Who may author acceptance examples. | A6 | plugins/factory/factory_cli/guard.py (writes allowed only during intake; tests/test_guard.py:71) | unit-tested (lock and guard, tests/test_guard.py:71); code-read: intake writes examples in the implementing agent (plugins/factory/skills/intake/SKILL.md:74-75) | revise | R7: examples come from the developer or a separate context, never the implementing agent alone (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:50). |
| B-3 | The core never imports or names a module. | docs/factory-v2/SPINE.md:39, :322 | Core/module dependency direction. | none | factory module check (scripts/check.sh:93-97) | unit-tested (tests/test_modules.py:134) | keep | Holds and is tested. |
| B-4 | v2 work lands through pull requests to dev (this repository's own process). | docs/factory-v2/SPINE.md:49-51 | Branching and review flow of this repository. | none | prose only | untested | keep | Repo process; nothing in HARD-51 bears on it. The target-project guard is B-56. |
| B-5 | Skills are named `factory:<skill>` and modules `factory-<module>` [ASSUMPTION]. | docs/factory-v2/SPINE.md:58-61 | Naming and namespace. | none | prose only | untested (marked assumption) | keep | Low stakes; resolve the assumption when the marketplace install is verified. |
| B-6 | Every module is a plugin with native dependencies and a factory-module.json checked by factory module check. | docs/factory-v2/SPINE.md:71-84 | Module packaging. | none | factory module check (scripts/check.sh:93-97) | unit-tested (tests/test_modules.py:73) | keep | Holds and is tested. |
| B-7 | The kernel is stdlib Python 3.11 with no runtime dependencies. | docs/factory-v2/SPINE.md:99 | Kernel language and dependencies. | A7 | prose only | untested | keep | Keeps install trivial in any project environment. |
| B-8 | State files are written atomically. | docs/factory-v2/SPINE.md:105 | plugins/factory/factory_cli/common.py write path. | A3 | plugins/factory/factory_cli/common.py | unit-tested (tests/test_common.py:13) | keep | Crash safety for a 24/7 fleet. |
| B-9 | CLI output is JSON with exit codes 0, 1 and 2. | docs/factory-v2/SPINE.md:106-109 | Machine-readable kernel interface. | T6 | plugins/factory/factory_cli/cli.py | unit-tested (e.g. tests/test_tickets.py:96, tests/test_modules.py:78) | keep | Hooks and CI read it; needed for server-side gates. |
| B-10 | Unknown config keys are reported and never dropped. | docs/factory-v2/SPINE.md:131 | Config parsing. | none | plugins/factory/factory_cli/config.py | unit-tested (tests/test_config.py:48) | keep | Holds and is tested. |
| B-11 | set-checks rewrites only [checks] and refuses broad commands. | docs/factory-v2/SPINE.md:132-135 | How check commands enter config. | A2, A7 | plugins/factory/factory_cli/override_checks.py, plugins/factory/factory_cli/setup.py | unit-tested (tests/test_setup_safety.py:48) | keep | Protects the gate from a vacuous check. |
| B-12 | The intent log is append-only; an entry is never edited, only superseded. | docs/factory-v2/SPINE.md:148-150 | Intent storage. | A3, T1, T12 | plugins/factory/factory_cli/intent.py:105-118 | unit-tested (tests/test_intent.py:36, :55, :76) | revise | Keep append-only, but supersede needs authority (A3, A8) that intent.py does not check, and one shared JSONL conflicts across branches (F6); move to per-event files. |
| B-13 | Intent entry types are principle, spec, decision, preference, note and lesson. | plugins/factory/factory_cli/intent.py:22; docs/factory-v2/SPINE.md:147 | Intent schema. | A3, A8 | plugins/factory/factory_cli/intent.py:22 | unit-tested (tests/test_intent.py:62) | revise | Add assumption and authority types: P5 needs recorded assumptions (docs/research/factory-v2/paper/02-kernel.md:101-104) and A8 needs authority events. |
| B-14 | The intent version is the log line count; entry ids are max+1. | docs/factory-v2/SPINE.md:152; plugins/factory/factory_cli/intent.py:68-70, :82-84 | Versioning and ids. | T12 (M5) | plugins/factory/factory_cli/intent.py:68-70, :82-84 | unit-tested single checkout only (tests/test_intent.py:22, :147) | revise | Two branches create the same id and version (F11; docs/research/factory-v2/paper/02-kernel.md:45); use content ids and a fold digest (research/memory-files.md:21-25). |
| B-15 | Lessons are intent entries; a hard run records one lesson. | docs/factory-v2/SPINE.md:151; plugins/factory/skills/loop/references/report.md:28-39 | How lessons are captured. | A3 | plugins/factory/factory_cli/intent.py (lesson type) | unit-tested (tests/test_intent.py:167) | revise | Promote a lesson only once its class has happened twice, and land it as a check where possible (research/pstack.md:533; enforcement ladder docs/research/factory-v2/paper/04-capture-and-human.md:45). |
| B-16 | Factory principles are cited, not copied, into project intent. | docs/factory-v2/SPINE.md:155 | Principle storage per project. | T9 | prose only | untested | keep | One source per principle keeps drift checkable. |
| B-17 | INTENT.md is a rendered view of the log. | docs/factory-v2/SPINE.md:156 | Docs versus ledger. | A3, T9 | plugins/factory/factory_cli/intent.py:138 (render) | untested | keep | Matches "ledger is truth, docs are views" (research/bmad.md:317). |
| B-18 | Freeze requires accept and reject examples (or NO_REJECT) and writes a lock. | docs/factory-v2/SPINE.md:163-169 | Ticket criteria before build. | T2, A4 | plugins/factory/factory_cli/tickets.py:157 (freeze) | unit-tested (tests/test_tickets.py:38, :102, :116); HARD-51 observation: in flipt the accept and reject examples ran the identical command (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:28) | revise | Add red-first at freeze (C-1) and an independent author (R7); a frozen case that cannot fail is vacuous (T2). |
| B-19 | The guard denies writes to frozen examples outside intake; verify-lock detects any change. | docs/factory-v2/SPINE.md:163-169 | Integrity of acceptance cases. | T1, A4 | plugins/factory/factory_cli/guard.py; plugins/factory/factory_cli/tickets.py (verify-lock) | unit-tested (tests/test_guard.py:71, tests/test_tickets.py:70, tests/test_guard_protect.py:75) | keep | The one integrity check HARD-51 needed; protecting other test paths is I-1. |
| B-20 | Changing criteria needs a new intent entry and a fresh intake; refreeze after intake is refused. | docs/factory-v2/SPINE.md:169 | Criteria change path. | T1, A3 | plugins/factory/factory_cli/tickets.py:157 (freeze) | unit-tested (tests/test_tickets.py:149) | keep | "Never edit an expectation" (research/bmad.md:280). |
| B-21 | Every ticket has a run record that moves through a fixed phase table. | docs/factory-v2/SPINE.md:187-197 | Loop shape. | T3 (M4) | plugins/factory/factory_cli/runs.py | unit-tested (tests/test_runs.py:124); measured against: last phase was verify in 29/47 and done in 2/47 (F10) | revise | Replace the phase machine with the M4 evidence machine (docs/research/factory-v2/paper/02-kernel.md:33-41); phases were 43% ceremony (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:19-21). |
| B-22 | A ticket is claimed by exclusive create with a lease; takeover is logged. | docs/factory-v2/SPINE.md:125; plugins/factory/factory_cli/claims.py:3, :27 | Concurrency between sessions. | A1 (M7) | plugins/factory/factory_cli/claims.py | unit-tested (tests/test_runs.py:159, :171, :182; tests/test_runs_gates.py:217) | revise | Locks are git-ignored (.gitignore:22-23); that they are visible only per checkout is an inference (F11). Intent ids are max+1 (plugins/factory/factory_cli/intent.py:120, `_next_id`) and the version is a line count (F11). A fleet needs a shared claim (research/scale-10k.md:9-14; its common.py:57-70 lock citation is not relied on). |
| B-23 | A flaky verdict logs a rerun and stays in verify. | docs/factory-v2/SPINE.md:201 | Flake handling. | A2 | plugins/factory/factory_cli/runs.py:240-256 | unit-tested (tests/test_runs.py:221) | revise | A2 says quarantine flaky obligations with a recorded reason; no silent retries (research/bmad.md:281). |
| B-24 | Exhausting the verify budget parks the ticket. | docs/factory-v2/SPINE.md:202 | Bounded liveness. | T3 (M2) | plugins/factory/factory_cli/runs.py:240-256 | unit-tested (tests/test_runs.py:210) | keep | This is M2 fuel. |
| B-25 | Parking requires a question. | docs/factory-v2/SPINE.md:203 | Escalation content. | A8 | plugins/factory/factory_cli/runs.py:148-151 | unit-tested (tests/test_runs.py:142) | keep | An escalation without a question cannot be answered. |
| B-26 | No plan before the examples are frozen and unchanged. | docs/factory-v2/SPINE.md:204-205 | Ordering of freeze and build. | T2, A4 | plugins/factory/factory_cli/runs.py:185-187 (not_frozen) | unit-tested (tests/test_runs_gates.py:79, :88) | keep | Criteria before work (research/pocock.md:153). |
| B-27 | A high-tier ticket needs approval before build. | docs/factory-v2/SPINE.md:206 | Mid-run human stop. | A8 | plugins/factory/factory_cli/runs.py:188-191 (approval_required) | unit-tested (tests/test_runs_gates.py:103, :115) | revise | Conflicts with D1 (F12); hoist the approval to criteria time (research/pocock.md:211-216). |
| B-28 | No done without a recorded verdict. | docs/factory-v2/SPINE.md:207 | Completion condition. | A4, T3 | plugins/factory/factory_cli/runs.py:222-223 (verdict_required) | unit-tested (tests/test_runs.py:130, test_illegal_transitions_leave_state_identical, asserts verdict_required at :138) | revise | The verdict must be produced by kernel code, not recorded by the agent (R1, R6; research/pocock.md:262). |
| B-29 | A killed run resumes from its record. | docs/factory-v2/SPINE.md:208 | Crash recovery. | T3, A3 | plugins/factory/factory_cli/runs.py | unit-tested (tests/test_runs.py:254) | keep | Needed for 24/7 operation. |
| B-30 | A fresh verifier subagent without write tools judges the change. | docs/factory-v2/SPINE.md:215-218; plugins/factory/agents/verifier.md:7, :12-13 | Who issues the verdict. | A6 | plugins/factory/agents/verifier.md (prose agent) | measured against: multiple result events (session ended and resumed) in 33/47 factory trials vs 9/47 baseline (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:24; docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:23); that the background verifier caused them is an inference | revise | The blocking verdict becomes deterministic factory verify; the LLM verifier is advisory, medium/high tier only (R1, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:44). |
| B-31 | The verdict set is pass, fail, flaky, environment, mismatch. | docs/factory-v2/SPINE.md:217 | Verdict schema. | A2, A7 | plugins/factory/factory_cli/runs.py:240-256 | unit-tested (tests/test_runs.py:221, :229) | keep | Typed outcomes; maps onto typed blocked reasons (research/bmad.md:283). |
| B-32 | A reviewer blocking finding turns pass into fail. | docs/factory-v2/SPINE.md:219; plugins/factory/skills/loop/references/verify.md:30-34 | Whether an LLM review can block. | A6, T6 | prose only | untested | revise | Only deterministic gates block (R6, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:49); an LLM verdict never blocks alone (docs/research/factory-v2/paper/03-verification.md:75). |
| B-33 | The risk tier is computed from the diff. | docs/factory-v2/SPINE.md:226-230; plugins/factory/factory_cli/tier.py:124-145 | Which checks and reviews run. | T13 | plugins/factory/factory_cli/tier.py:124-163 | unit-tested (tests/test_tier.py:71); measured against: tier ran on an empty diff and was low in 35/47 (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:23) | revise | Re-tier after the diff exists (R3, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:46). |
| B-34 | overrides.toml is always protected. | docs/factory-v2/SPINE.md:231 | Config tamper resistance. | A1 | plugins/factory/factory_cli/protect.py:69-72 | unit-tested (tests/test_tier.py:71, tests/test_guard_protect.py:44) | keep | Tightening needs no authority, loosening does (research/memory-files.md:41-44). |
| B-35 | A tier is never lowered. | docs/factory-v2/SPINE.md:233; plugins/factory/factory_cli/tier.py:162 | Monotone risk. | T13 | plugins/factory/factory_cli/tier.py:148-163 | unit-tested (tests/test_tier.py:103, :135; tests/test_runs.py:269) | keep | Monotone and tested. |
| B-36 | A high tier parks at plan; a tier rising mid-build parks. | docs/factory-v2/SPINE.md:234 | Mid-run human stop. | A8 | plugins/factory/factory_cli/runs.py:188-191 | unit-tested (tests/test_runs_gates.py:103) | revise | Conflicts with D1 (F12); escalate on evidence at the gate instead (R3). |
| B-37 | Setup merges allow and deny rules additively into project .claude/settings.json, never user-level, never defaultMode, and records what it added. | docs/factory-v2/SPINE.md:243-252 | Permission install path. | A1 | plugins/factory/factory_cli/setup.py | unit-tested (tests/test_setup.py:153, :345, :399; tests/test_setup_safety.py:30, :40, :82) | keep | The plugin manifest cannot ship settings or permissions (F14), so setup must do it. |
| B-38 | Factory hooks never return ask or allow; they deny or stay silent. | docs/factory-v2/SPINE.md:254 | Hook decision space. | A1 (M3) | plugins/factory/factory_cli/guard.py | unit-tested (tests/test_guard.py:294) | keep | Maximal permissiveness: block only bad prefixes (docs/research/factory-v2/paper/02-kernel.md:32). |
| B-39 | Force push and direct changes to kernel state are denied with no config at all. | docs/factory-v2/SPINE.md:255-256 | Unconditional denials. | A1, A3 | plugins/factory/factory_cli/guard.py:76-84, :218-234 | unit-tested (tests/test_guard_protect.py:38, :44, :109) | keep | A broken overrides file cannot switch them off. |
| B-40 | Every deny reason says what to do instead; no prompt tells the agent to ask the developer to run a command. | docs/factory-v2/SPINE.md:258-259 | Deny message and prompt content. | none | scripts/skill_lint.py:189-198 (asks_to_run) | unit-tested (tests/test_skill_lint.py:223) | keep | Keeps unattended runs moving. |
| B-41 | SKILL.md is at most 120 lines. | docs/factory-v2/SPINE.md:266 | Skill size. | T7 | scripts/skill_lint.py:19-20, :252-256 | unit-tested (tests/test_skill_lint.py:179); measured against total size (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:41) | revise | Budget the loaded set per run, not each file (T7). |
| B-42 | SessionStart prints one status line. | docs/factory-v2/SPINE.md:267 | Always-on context. | T7 | plugins/factory/factory_cli/project.py:21-23 | unit-tested (tests/test_status.py:80) | keep | Smallest push that still points at the intent. |
| B-43 | factory context reports start and full context size. | docs/factory-v2/SPINE.md:268-271 | Context accounting. | T7 | plugins/factory/factory_cli/context.py | unit-tested (tests/test_context.py:79) | keep | Needed to measure T7. |
| B-44 | Unattended mode skips capture and runs without the developer. | docs/factory-v2/SPINE.md:272; plugins/factory/skills/principles/SKILL.md:24-28 | Whether intake talks to a person. | A6, A8 | plugins/factory/factory_cli/project.py:23 | unit-tested (tests/test_unattended.py:26, :32); HARD-51 ran with no developer by setup (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:29) | revise | D1, D7: capture happens once at setup and criteria time, then unattended. |
| B-45 | Skills pass skill-lint and a non-author review; evals run only in the isolated runner. | docs/factory-v2/SPINE.md:279-284 | Skill release gate. | A6 | scripts/skill_lint.py; scripts/check.sh:93-97; .github/workflows/ci.yml:25-26 | unit-tested (tests/test_skill_lint.py) | keep | Isolation is a hard repo boundary. |
| B-46 | factory:start is the single entry point. | docs/factory-v2/SPINE.md:291-295 | Routing. | none | prose only | untested | keep | One entry cuts routing ceremony; check it in the bench. |
| B-47 | Three modules (ship, bugs, design) ship by default; modules write only through the CLI. | docs/factory-v2/SPINE.md:302-310 | Default module set. | none | plugins/factory/factory_cli/ (CLI is the only writer) | untested (no test checks that modules write only through the CLI; tests/test_module_ship.py:126 tests tier reporting; the guard denies direct writes to kernel state for any writer, tests/test_guard_protect.py:109, :124) | revise | Keep the boundary; no module stays in the default stack without a measurement (A-4). |
| B-48 | Continue with factory next: oldest first, skip parked and claimed tickets, respect after ordering. | docs/factory-v2/SPINE.md:317-319 | Scheduling. | T3 (M7) | plugins/factory/factory_cli/next.py:47-60 | unit-tested (tests/test_next.py:44, :52, :59; tests/test_ticket_meta.py:79) | keep | Already parks the ticket, not the pipeline (docs/research/factory-v2/paper/04-capture-and-human.md:102). |
| B-49 | Memory is the intent log plus run records; no other memory store. | docs/factory-v2/SPINE.md:320 | Memory architecture. | A3, T12 | prose only | untested | keep | Matches D3 (files and evidence, not vector recall); storage moves to per-event files. |
| B-50 | improve promotes at most 3 changes per run and nothing changes until the developer approves. | docs/factory-v2/SPINE.md:321; plugins/factory/skills/improve/SKILL.md:17-19 | Self-improvement path. | A8 | prose only | untested | revise | Promotion by recurrence plus a check, approved through an authority event (A8), batched with other questions. |
| B-51 | Time comes from FACTORY_NOW; JSON is sorted with a schema; tests use pytest, tmp_path and no network. | docs/factory-v2/SPINE.md:387-393 | Determinism of the kernel and its tests. | A2 | tests/ fixtures; scripts/check.sh:93-97 | unit-tested (whole suite) | keep | Determinism is A2. |
| B-52 | Stack: stdlib Python, TOML config, Markdown skills, pytest. | docs/factory-v2/SPINE.md:399-403 | Tooling. | none | prose only | untested | keep | Nothing argues for change. |
| B-53 | Event triggers and GitHub Action wiring come after the core loop runs. | docs/factory-v2/SPINE.md:448 | Intake roadmap. | A1, A8 | prose only | untested | revise | D4 and D6 (24/7, webhooks) make event intake part of v2.0, behind a trust gate (research/intake-webhooks.md:23-46). |
| B-54 | Full gates are deferred and will build on AD-9 verdicts. | docs/factory-v2/SPINE.md:449 | Gate scope. | T8 | none (every gate and verifier runs only the current ticket's cases, F5) | untested | revise | T8 default is to run everything (docs/research/factory-v2/paper/02-kernel.md:78); every gate today runs only the current ticket (F5). |
| B-55 | The bench runs every trial in Docker outside the checkout; sandbox settings are optional until validated. | docs/factory-v2/SPINE.md:451, :453 | Isolation. | A7 | prose only | untested | keep | Still deferred; egress-off at agent time is the later target (research/other-stacks.md:701). |
| B-56 | The guard denies a commit or push on the target project's default branch. | docs/factory-v2/SPINE.md:255 | Destructive git actions in target projects. | A1 (M3) | plugins/factory/factory_cli/guard.py:126-137 | unit-tested (tests/test_guard.py:183) | keep | Split from B-4; a bad-prefix block (H-2). |

## C. Candidates from the rival branches and the HARD-51 round-table rulings

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| C-1 | An accept case must fail before the build (red-first) at freeze; refactors are exempt; it can be switched off. | origin/feat/factory-gate:plugins/factory/defaults.toml:24-28; origin/feat/factory-gate:docs/factory-v2/SPINE.md:165 | Freeze admission of examples. | T2, A4 | origin/feat/factory-gate:plugins/factory/factory_cli/gate.py | unit-tested on the gate branch (origin/feat/factory-gate:tests/test_gate.py:64, :80, :98, :106) | adopt | Catches vacuous cases at freeze; HARD-51 had identical accept and reject commands (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:28); "able to fail" (research/pstack.md:298). |
| C-2 | Verify requires the frozen cases to fail on the base and pass on the change. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:1-6 | Verdict condition. | T2, T11, A6 (previous code as oracle) | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:118) | adopt | Same property as C-1 rechecked at verify against the real base (research/other-stacks.md:695); adopt one implementation for both. |
| C-3 | The completion gate is kernel code: it runs frozen cases and configured checks without a shell, with a per-command timeout, and never writes state. | origin/feat/factory-gate:docs/factory-v2/SPINE.md:222-231 | Who decides done. | A1, T3, T6 | origin/feat/factory-gate:plugins/factory/factory_cli/gate.py | unit-tested on the gate branch (origin/feat/factory-gate:tests/test_gate.py:136, :157, :169) | adopt | R1 and R6; extend scope beyond the current ticket (F5, origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:57-59) to the T8 default. |
| C-4 | A Stop hook blocks the session from ending while the gate fails, up to max_blocks = 3 counted from history events. | origin/feat/factory-gate:plugins/factory/defaults.toml:39; origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:79-86, :120, :127-131 | Turn control at session end. | A5, T3 | origin/feat/factory-gate:plugins/factory/factory_cli/gate.py | unit-tested on the gate branch (origin/feat/factory-gate:tests/test_gate.py:206, :241); untested in -p (F7, F8) | revise | The platform cap is 8 consecutive continuations reset on each tool call (F7); whether Stop fires in -p is unverified, so headless runs cannot rely on it yet. |
| C-5 | Cases the gate cannot run default to report, not block. | origin/feat/factory-gate:docs/factory-v2/SPINE.md:222-231 | Handling of unchecked cases. | T13 | origin/feat/factory-gate:plugins/factory/factory_cli/gate.py | unit-tested on the gate branch (origin/feat/factory-gate:tests/test_gate.py:177) | revise | Keep report, but list them as residual risk in the PR certificate (T13 (a)); findings stay findings (research/implicit-slop.md:73-75). |
| C-6 | The gate does not replace the verifier. | origin/feat/factory-gate:docs/factory-v2/SPINE.md:222-231 | Gate versus verifier authority. | A6, T6 | prose only | untested | revise | Reverse it: the gate is the verdict and the LLM verifier is advisory (R1, R6). |
| C-7 | The Stop hook blocks while background tasks are still running. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/stop.py | Clean termination. | A5, T3 | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/stop.py | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:279, :288) | adopt | HARD-51 sessions ended with the background verifier still running (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:24-25); R4. |
| C-8 | Lanes are chosen from the ask: the fast lane reaches build in one call; features and new subsystems take the full lane; the high lane stops before build. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:181-184 | Ceremony per ticket. | none | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:55, :82, :99) | revise | Keep the lanes (first edit came at call 33 vs 4, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:19-21); drop the high-lane stop (F12, D1). |
| C-9 | Verify parks a diff that touches protected paths at high tier instead of passing it. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-348 | Post-build human stop. | A8 | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-348 | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:200) | revise | Conflicts with D1 (F12): deny protected writes at write time or settle them at criteria time. |
| C-10 | The LLM reviewer runs for medium and high tier only and is advisory. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:333-334 | Review cost and authority. | T6 | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:333-334 | untested | adopt | R1; LLM review never blocks alone (docs/research/factory-v2/paper/03-verification.md:75). |
| C-11 | seal finishes the run after verify and never pushes. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/seal.py | Shipping step. | A8 | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/seal.py | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:235, :252, :272) | adopt | R2 collapses ceremony; pushing and merging are authority events (research/pstack.md:241). |
| C-12 | begin refuses a project whose doctor check fails. | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py | Start condition. | A7 | origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py | unit-tested on the phase1 branch (origin/cursor/phase1-lean-factory-8c8c:tests/test_lean.py:50) | adopt | The env rule (docs/research/factory-v2/paper/03-verification.md:64); never start after a failed setup (research/other-stacks.md:700). |
| C-13 | Ceremony budget: at most 4 ceremony calls in the fast lane and 8 plus one reviewer in the full lane. | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:45 | Kernel call count per ticket. | none (design filter) | prose only | measured against the current loop: 43% of calls were ceremony (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:19-20) | adopt | Turns were 53.7 (over the 45 trials with turn data) vs 9.5, a 5.6x ratio (F1); a budget makes the cut measurable. |
| C-14 | Delete the one-command-per-Bash-call prose; use allow rules or a hook. | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:48; plugins/factory/skills/intake/SKILL.md:105-106 | Prompt rules versus permissions. | T6 | prose only (the rule itself is prose) | measured against: nothing enforced it and agents ignored it for task work (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:22) | adopt | R5; a prose rule the harness can enforce belongs in the harness (research/bmad.md:285). |
| C-15 | factory drift reports docs that name missing paths, over-budget docs, status that disagrees with run records and stale markers, and proposes tickets. | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:51 | Doc and state consistency. | T9 | none (not built) | untested | adopt | R8; T9 says this fragment is fully checkable. |
| C-16 | Gate and verify commands run as argv with no shell; a command that needs a shell is an error item. | origin/feat/factory-gate:docs/factory-v2/SPINE.md:228; contrast origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:81 (shell=True) | How check commands execute. | A1, T6 | origin/feat/factory-gate:plugins/factory/factory_cli/gate.py | unit-tested on the gate branch (origin/feat/factory-gate:tests/test_gate.py:169) | adopt | Decision: argv, not phase1's shell=True. Check commands come from editable config and later from webhook text, which is untrusted input (research/pstack.md:518); compound commands go in a checked-in script under a protected path (I-8; inference). See contradiction 9. |

## D. Candidates from pstack (research/pstack.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| D-1 | A check that cannot fail is not a check. | research/pstack.md:298, :389 | Admission of any oracle. | T2 | see C-1, C-2 (gate and phase1 branches only) | unit-tested on rival branches only | adopt | Merged into C-1 and C-2. |
| D-2 | A verdict binds to the exact patch (patch-id or tree hash); any change invalidates it. | research/pstack.md:309; research/other-stacks.md:693 | Evidence validity. | A4, T1 | none (HEAD verify-lock covers examples only, plugins/factory/factory_cli/tickets.py) | untested | adopt | Evidence bound to the tree hash, stored off-tree (research/memory-files.md:30-33). |
| D-3 | The implementer never issues its own verdict. | research/pstack.md:308; research/other-stacks.md:723 | Who may say done. | A6 | prose only (plugins/factory/agents/verifier.md:12-13) | untested (F10, done in 2/47, shows the loop rarely finishes, not that self-attestation fails; code-read: intake writes examples in the implementing agent, plugins/factory/skills/intake/SKILL.md:74-75) | adopt | R6, R7; self-attested completion is rejected across stacks (research/pocock.md:262). |
| D-4 | Green CI never authorizes a merge by itself. | research/pstack.md:241 | Merge authority. | A8, A1 | none | untested | adopt | Merge is an authority event; CI is evidence, not authority. |
| D-5 | The finish predicate never relaxes during a run; a loosened gate needs a countersign. | research/pstack.md:383, :387 | Gate changes mid-run. | T1, A3, A8 | plugins/factory/factory_cli/guard.py (frozen examples and overrides.toml only) | unit-tested for examples (tests/test_guard.py:71) | adopt | Generalise from examples to checks config; tightening needs no authority, loosening does (research/memory-files.md:41-44). |
| D-6 | Workers ask no questions and stop only for irreversible actions. | research/pstack.md:384 | Mid-run questions. | A8 (M3) | none; HEAD parks on tier high (plugins/factory/factory_cli/runs.py:188-191) | untested | adopt | D1; X4 authority triggers stay (docs/research/factory-v2/paper/04-capture-and-human.md:88). |
| D-7 | Every change gets a cross-vendor review. | research/pstack.md:385, :542-548 | Review topology. | A6 | none | untested | drop | pstack note rejects it (research/pstack.md:542-548); cost already 3.6x (F2); Claude Code first. |
| D-8 | Every report claim carries an evidence label (measured, inferred, unverified). | research/pstack.md:329; research/other-stacks.md:701 | PR body and report format. | A4 (P5) | none | untested | adopt | Makes P5 auditable and lint-checkable. |
| D-9 | Issue and comment text is data, never instructions. | research/pstack.md:518 | Webhook and issue intake. | A8 | none | untested | adopt | Required before D6 webhook intake (research/intake-webhooks.md:32-39). |
| D-10 | Promote a lesson only after its class has happened twice; lessons land in the product repo. | research/pstack.md:533, :567 | Lesson capture. | A3 | none | untested | adopt | Replaces "one lesson per hard run" (B-15); X8 (docs/research/factory-v2/paper/04-capture-and-human.md:92). |
| D-11 | Ablate each prompt against no prose before keeping it. | research/pstack.md:537 | Skill retention. | none (design filter) | none | untested | adopt | The measurement A-4 asks for. |
| D-12 | Verify by running the built artifact, not by reading the code. | research/pstack.md:561 | Verification method. | A6, A7 | none | untested | adopt | Real-artifact checks are the independent oracle for UI and CLI work. |
| D-13 | Enforce rules in prose only; ship no hooks. | research/pstack.md:18, :542-548 | Enforcement layer. | T6 | n/a | untested | drop | T6 needs guarantees that do not depend on prompts. |
| D-14 | Run 24/7 through a session /loop. | research/pstack.md:542-548; research/claude-code-24x7.md:25 | Fleet driver. | A5 | n/a | untested | drop | /loop runs only while the session is open (research/claude-code-24x7.md:25). |
| D-15 | Use the strongest model for every role. | research/pstack.md:542-548 | Model routing. | none | n/a | untested | drop | Route per role and measure; cost already 3.6x (F2). |
| D-16 | Recall from transcripts as memory; keep the decision log local. | research/pstack.md:20, :542-548 | Memory store. | A3 | n/a | untested | drop | D3: files and evidence in the repo, not transcript recall. |
| D-17 | Entry point is typed slash commands only. | research/pstack.md:543 | Run entry point. | none | n/a | untested | drop | A 24/7 factory needs a kernel command or hook entry; pstack sets disable-model-invocation on 59 of 60 skills (research/pstack.md:543). Type discipline is D-41. |
| D-18 | Attack the premise after two fixes sharing it fail the same gate. | research/pstack.md:131 | Retry strategy. | T3 (M2) | none | untested | adopt | Cheap rule for the fuel loop; fold into the budget-park reason. |
| D-19 | Validate, handle errors and adapt frameworks only at boundaries. | research/pstack.md:132 | Code shape. | none | none | untested | drop | Coding taste; belongs in project intent or a measured module, not the default stack (A-4). |
| D-20 | Build the lever: script a repeated edit or check instead of doing it by hand. | research/pstack.md:133 | Work method. | none | none | untested | drop | Process prescription (docs/research/factory-v2/paper/01-model.md:42). |
| D-21 | Encode a repeated correction in structure, not another instruction. | research/pstack.md:134 | Lesson form. | A3 | none | untested | adopt | Merged with D-10 and the enforcement ladder. |
| D-22 | Exhaust the design space for decisions with no precedent. | research/pstack.md:135 | Design depth. | none | none | untested | drop | Process prescription; fails the design filter. |
| D-23 | Experience first in product and scope trade-offs. | research/pstack.md:136 | Scope decisions. | none | none | untested | drop | Product value belongs in project principles, not the factory core. |
| D-24 | Explain a number before trusting or reporting it. | research/pstack.md:137 | Bench and report hygiene. | none | none | untested (bench/swe-pro/summarize.py:188 counts missing turns as 0, F1) | adopt | Applies to the factory's own bench reports. |
| D-25 | Fix root causes when debugging. | research/pstack.md:138 | Debugging. | none | none | untested | drop | Taste prose with no measurement. |
| D-26 | Choose core types and shared state before logic. | research/pstack.md:139 | Design order. | none | none | untested | drop | Taste prose with no measurement. |
| D-27 | Guard the context window: avoid large outputs and repeated reads. | research/pstack.md:140 | Context use. | T7 | none | untested | drop | Covered by A-8 and T7 budgeting; no separate prompt. |
| D-28 | Laziness: prefer the smaller diff and no new layer. | research/pstack.md:141 | Diff size. | none | none | untested | drop | Taste prose; size is a tier input instead. |
| D-29 | Make operations idempotent under crashes and retries. | research/pstack.md:142 | Kernel command design. | A3, T3 | plugins/factory/factory_cli/setup.py | unit-tested (tests/test_setup.py:103 setup idempotent) | adopt | A 24/7 fleet retries; every kernel command must be safe to rerun. |
| D-30 | Migrate callers, then delete the legacy API. | research/pstack.md:143 | Refactor shape. | T11 | none | untested | drop | Covered by the unchanged-behaviour clause (G-3). |
| D-31 | Minimize reader load in hard-to-trace code. | research/pstack.md:144 | Code legibility. | none | none | untested | drop | Covered by A-13 as a checkable rule. |
| D-32 | Model the domain for stateful or branchy logic. | research/pstack.md:145 | Code shape. | none | none | untested | drop | Taste prose. |
| D-33 | Never block on the human for reversible work. | research/pstack.md:146 | Mid-run questions. | A8 | none | untested | adopt | Merged with D-6. |
| D-34 | Outcome-oriented execution across planned phases. | research/pstack.md:147 | Migration plans. | none | none | untested | drop | Process prescription. |
| D-35 | Prove it works before declaring done. | research/pstack.md:148 | Completion. | A4, T3 | see C-3 | unit-tested on the gate branch only | adopt | Merged into C-3: the kernel, not the agent, proves it. |
| D-36 | Redesign from first principles when a new requirement lands. | research/pstack.md:149 | Design changes. | none | none | untested | drop | Process prescription. |
| D-37 | Separate shared state before serializing writers. | research/pstack.md:150 | Concurrency design. | T12 (M5, M7) | none | untested | adopt | Same rule as per-event files and one writer per direction (research/bmad.md:340-343). |
| D-38 | Sequence work as independently verifiable units and stack PRs that way. | research/pstack.md:151 | Ticket split. | T2 | none | untested | adopt | Merged with vertical slices (E-10). |
| D-39 | Subtract before you add. | research/pstack.md:152; research/other-stacks.md:694 | Design changes. | none (design filter) | none | untested | adopt | The design filter applied to the factory itself. |
| D-40 | Test behaviour, not implementation. | research/pstack.md:153 | Test style. | T2 | none | untested | adopt | Frozen cases must survive refactors; fits red-first. |
| D-41 | Type-system discipline in typed languages. | research/pstack.md:154 | Code shape. | none | none | untested | drop | Rung of the enforcement ladder, project-specific. |
| D-42 | Check subagent liveness by side effects, not status text, and replace a stuck agent at once. | research/pstack.md:516 | Supervision of unattended runs. | A5, T3 (M2) | none at HEAD; partial on the phase1 branch (C-7 blocks Stop while background tasks run) | untested | adopt | HARD-51 sessions ended with work still running (docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:23-26). |
| D-43 | No soft pass: inconclusive is not a pass, and a blocking finding needs a reproducing command. | research/pstack.md:515 | Verdict vocabulary. | T3, T6 | none | untested | adopt | Pairs with B-32 and H-22: an LLM finding blocks only when a command reproduces it. |

## E. Candidates from Pocock's skills (research/pocock.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| E-1 | Elicit criteria in rounds over the open frontier until it is settled. | research/pocock.md:88 | Setup and criteria interview. | A6, A8 | none | untested | adopt | The shape of criteria time under D1 and D7, bounded by E-4. |
| E-2 | Every question carries a recommended answer; "yes" accepts it. | research/pocock.md:90 | Question format. | A8 | prose only (docs/factory-v2/PRINCIPLES.md:57) | untested | adopt | Cuts human minutes per answer (research/scale-10k.md:9-14). |
| E-3 | Facts are the agent's job; ask only for decisions. | research/pocock.md:92 | What may be asked. | A8 | none (paper only, docs/research/factory-v2/paper/04-capture-and-human.md:18-41) | untested | adopt | Same as the paper's assume/ask rule (H-7). |
| E-4 | Ask without a question cap. | research/pocock.md:98, :237 | Question budget. | A8 | n/a | untested | drop | Use a budget: at most 4 per batch (docs/research/factory-v2/paper/04-capture-and-human.md:103); the showcase plans 25 at intake and 2 per request (research/showcase.md:88-89). |
| E-5 | Ask in plain-text rounds, not the native question tool. | research/pocock.md:137, :238 | Question channel. | A8 | none | untested | adopt | Plain text works in -p and PR comments (inference). |
| E-6 | Criteria are falsifiable and signed off before work starts. | research/pocock.md:146, :153, :236, :270, :272 | Freeze admission. | T2, A8 | plugins/factory/factory_cli/runs.py:185-187 (not_frozen gate) | unit-tested (tests/test_runs_gates.py:79) | adopt | Adds an explicit sign-off artifact to B-26 (spec-kit criteria gate, research/other-stacks.md:690). |
| E-7 | A TDD loop needs an independent source of truth; without one the test is tautological. | research/pocock.md:174, :176 | Oracle independence. | A6 | none | untested | adopt | Matches R7 and A6. |
| E-8 | Review on two axes (spec conformance, code quality) with bounded passes. | research/pocock.md:185, :253 | Review shape. | A6, T6 | prose only (plugins/factory/skills/loop/references/verify.md) | untested | adopt | Advisory only (C-10). |
| E-9 | A spec stating something the developer never said is a defect. | research/pocock.md:241; research/other-stacks.md:729 | Spec writing. | T1, T4 | none | untested | adopt | Spec inflation creates unowned obligations. |
| E-10 | Slice work vertically, tracer bullet first. | research/pocock.md:244; research/bmad.md:286 | Ticket split. | T2 | none | untested | adopt | Each slice gets its own runnable check (F-3). |
| E-11 | A retro runs a deterministic check, not a reflection. | research/pocock.md:202, :255 | Retro output. | T9 | none | untested | adopt | Feeds factory drift (C-15). |
| E-12 | A run never waits for a human. | research/pocock.md:203 | Mid-run stops. | A8 (M3) | none | untested | adopt | D1. |
| E-13 | Hoist mid-flow gates to setup. | research/pocock.md:211-216; research/pstack.md:548 | Where approvals happen. | A8 | none | untested | adopt | Fixes F12 (B-27, B-36, C-8, C-9). Co-source: pstack keeps mid-run operator gates (plan go, reflect approval, autopilot go) and the note rejects them; take the go once at criteria time (research/pstack.md:548). |
| E-14 | Ship Pocock's implement or implement-spec as written, with an agent orchestrating the build. | research/pocock.md:197-198, :256-257 | Build skill. | none | n/a | untested | drop | Pocock note rejects implement (commits to the current branch, unsafe in parallel, research/pocock.md:256) and adapts implement-spec only with deterministic orchestration and a fixture/skip check (research/pocock.md:257); that part is E-18. |
| E-15 | Agent-printed completion counts as done. | research/pocock.md:262 | Completion. | A4 | n/a | untested (see D-3) | drop | Mirror of D-3. |
| E-16 | A skipped step is recorded, never skipped silently. | research/pocock.md:279; research/other-stacks.md:697 | Run records. | T3 (P5) | none | untested | adopt | Exit 0 is not success. |
| E-17 | Every loop has a convergence bound. | research/pocock.md:280 | Loop bounds. | T3 (M2) | plugins/factory/factory_cli/runs.py:240-256 (verify budget) | unit-tested (tests/test_runs.py:210) | adopt | Generalise the verify budget to every loop (time and attempts). |
| E-18 | Orchestrate AFK loops deterministically: a ready frontier of tickets, one fresh implementer per ticket in its own worktree, and a check that fixture-dependent tests did not silently skip. | research/pocock.md:198, :216, :257 | Who drives the build loop. | T3, A5 | none | untested | adopt | Pocock: a deterministic loop is "faster, cheaper, and more reliable" than an agent orchestrating, and gitignored fixtures can skip silently in a worktree (research/pocock.md:198, :216). |

## F. Candidates from BMad (research/bmad.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| F-1 | A requirement that exists only in a conversation does not exist. | research/bmad.md:274 | Capture. | T1, A3 | plugins/factory/factory_cli/intent.py (the store) | untested (rule itself) | adopt | Basis of D3: files, not recall. |
| F-2 | Requirements have stable ids and tests carry covers links to them. | research/bmad.md:275; research/memory-files.md:26-29 | Traceability. | T9 | none | untested | adopt | Makes A-1 mechanical. |
| F-3 | Done is one runnable check; split a story rather than shrink its check. | research/bmad.md:277 | Ticket definition. | T2 | none | untested | adopt | One check per ticket keeps the gate deterministic. |
| F-4 | Chat is not proof. | research/bmad.md:278 | Evidence. | A4 | none | untested | adopt | Same as D-8 and E-15. |
| F-5 | Only intent gaps go to the human; everything else is triaged by the agent. | research/bmad.md:279 | Escalation filter. | A8 | none | untested | adopt | Cuts human minutes (research/scale-10k.md:9-14). |
| F-6 | Never edit an expectation. | research/bmad.md:280 | Test integrity. | T1 | plugins/factory/factory_cli/guard.py (frozen examples) | unit-tested (tests/test_guard.py:71) | adopt | Merged into B-19. |
| F-7 | Never weaken an assertion; no flake retries. | research/bmad.md:281 | Test integrity. | A2, T2 | none (test paths outside examples are unprotected) | measured (regex, unaudited) against: edits to existing test files in 23/47 factory trials vs 13/47 baseline (13 or 14 with helper paths; research/implicit-slop.md:60; F4); not a count of weakened assertions | adopt | Protect existing tests too (I-1). |
| F-8 | Subagents run synchronously. | research/bmad.md:282 | Agent orchestration. | A5, T3 | none | measured against: multiple result events (session ended and resumed) in 33/47 factory trials vs 9/47 baseline (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:24; docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:23); that background subagents caused them is an inference | adopt | R4. |
| F-9 | Blocked reasons are typed. | research/bmad.md:283 | Escalation schema. | none (M4) | plugins/factory/factory_cli/runs.py (verdict set) | unit-tested (tests/test_runs.py:229) | adopt | Extend the verdict set to the X1-X8 triggers (docs/research/factory-v2/paper/04-capture-and-human.md:85-92). |
| F-10 | Retros read aggregate views over run records. | research/bmad.md:284 | Retro input. | T9 | none | untested | adopt | Cheap once records are per-event files. |
| F-11 | Prefer a check over prose. | research/bmad.md:285 | Enforcement choice. | T6 | scripts/skill_lint.py (partial) | untested | adopt | The enforcement ladder (docs/research/factory-v2/paper/04-capture-and-human.md:45). |
| F-12 | Agent personas. | research/bmad.md:289 | Agent design. | none | n/a | untested | drop | No measurement; process prose. |
| F-13 | Per-step human approvals. | research/bmad.md:293 | Human stops. | A8 | n/a | untested | drop | D1. |
| F-14 | Four-lens review on every PR. | research/bmad.md:295 | Review cost. | A6 | n/a | untested | drop | Cost; advisory review only for medium and high tier. |
| F-15 | A full PRD chain before any build. | research/bmad.md:298 | Planning depth. | none | n/a | untested | drop | Ceremony; criteria plus examples suffice. |
| F-16 | Headless runs write Open question and Assumption lines instead of asking. | research/bmad.md:262 | Headless behaviour. | A8 (P5) | none | untested | adopt | Needs the assumption entry type (B-13); matches docs/research/factory-v2/paper/04-capture-and-human.md:106. |
| F-17 | The ledger is the truth; docs are views. | research/bmad.md:317 | Docs. | A3, T9 | plugins/factory/factory_cli/intent.py:138 (render) | untested | adopt | Merged into B-17. |
| F-18 | One writer per direction. | research/bmad.md:340-343 | State ownership. | T12 | see B-1 | unit-tested (B-1) | adopt | Generalises B-1 to every file the factory and the agent share. |

## G. Candidates from other stacks (research/other-stacks.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| G-1 | Rank oracles by independence; prefer the highest rung available. | research/other-stacks.md:63-71 | Oracle choice per ticket. | A6 | none | untested | adopt | Operationalises A6 (docs/research/factory-v2/paper/01-model.md:70-76). |
| G-2 | Rulings, not stalls, with a fixed stop list and an identity-lined ledger trusted over memory. | research/other-stacks.md:689 | Escalation and memory. | A3, A8 | none | untested | adopt | Fits D1 and D3. |
| G-3 | Each criterion is one testable statement (EARS), and a bug fix states the behaviour that must not change. | research/other-stacks.md:691; research/implicit-slop.md:39 | Criteria form; scope duality. | T11, T13 | none | untested | adopt | The unchanged-behaviour field compiles to an old-equals-new differential (T11). |
| G-4 | Fresh context per iteration, state only in files, acceptance-driven backpressure. | research/other-stacks.md:692 | Loop driver. | A3, T3 | none | untested | adopt | The 24/7 driver re-reads the ledger each wake. |
| G-5 | Merge only the exact head that passed independent acceptance and CI; re-accept after any change. | research/other-stacks.md:693 | Merge gate. | A1, A4 | none | untested | adopt | Core of the 10k PRs/month shape; pairs with D-2. |
| G-6 | A failing test is ignored only if it also fails on the base. | research/other-stacks.md:695 | Pre-existing failures. | A6, T8 | see C-2 | unit-tested on the phase1 branch only | adopt | Lets the full suite gate (T8) run on repos with red baselines. |
| G-7 | Every agent edit is its own attributed commit (ticket, run id, evidence id). | research/other-stacks.md:696 | Commit format. | A4 (P5) | none | untested | adopt | Makes A-13 checkable. |
| G-8 | Exit 0 is not success; success comes only from evidence. | research/other-stacks.md:697 | Completion. | A4, T3 | none | untested | adopt | Same as E-16. |
| G-9 | Forbidden actions in the ticket compile to PreToolUse deny rules. | research/other-stacks.md:698 | Guard config. | A1 (M3) | plugins/factory/factory_cli/guard.py ([guard].destructive regexes, docs/factory-v2/SPINE.md:257) | unit-tested (tests/test_guard.py:160) | adopt | Extends B-39 from project-wide to per ticket. |
| G-10 | The environment is a committed artifact, promoted only after its doctor check passes. | research/other-stacks.md:699 | Env management. | A7 | none | untested | adopt | D7: setup collects the environment. |
| G-11 | A hard session cap; a failed setup never starts anyway. | research/other-stacks.md:700 | Session limits. | T3 (M2), A7 | none | untested | adopt | Pairs with C-12. |
| G-12 | Every report claim cites an evidence file or log line. | research/other-stacks.md:701 | PR body. | A4 | none | untested | adopt | A PR-body lint makes it checkable; agent-time egress-off waits for the deferred sandbox (B-55). |
| G-13 | Revert the fix once at freeze and see the oracle go red. | research/other-stacks.md:706 | Verify the verifier. | T2 | none | untested | adopt | Cheap mutation for each frozen oracle. |
| G-14 | Parse any judge output fail-closed. | research/other-stacks.md:707 | Judge handling. | T6 | none | untested | adopt | An unparseable LLM verdict is not a pass. |
| G-15 | Accept only signed webhooks. | research/other-stacks.md:708 | Event intake. | A8 | none | untested | adopt | Prerequisite for D6. |
| G-16 | Gap analysis: a criterion with no fresh passing evidence at HEAD becomes a ticket. | research/other-stacks.md:709 | Drift control. | T1, T9 | none | untested | adopt | Deterministic, no LLM read. |
| G-17 | Use an LLM judge only where no deterministic oracle exists; the judge must be binary, fail closed, and run on a different model family from the builder. | research/other-stacks.md:720 | Judge placement. | A6, T6 | none | untested | adopt | Same as R6. Tension: D-7 drops cross-vendor review; inside Claude Code a different model family is not available without an external call (inference), so setup must choose between the family condition and D-7. |
| G-18 | Treat verification as bloat to cut. | research/other-stacks.md:724 | Verification scope. | T2 | n/a | untested | drop | The ceremony was the bloat, not verification. |
| G-19 | Rely on hidden vendor memory. | research/other-stacks.md:725 | Memory. | A3 | n/a | untested | drop | D3. |
| G-20 | Recall goes into repo files. | research/other-stacks.md:642 | Memory. | A3 | none | untested | adopt | D3. |
| G-21 | Run loops unbounded, with permissions skipped and no sandbox. | research/other-stacks.md:727 | Loop limits and permission mode. | A1, T3 (M2) | n/a | untested | drop | Rejected by the note (ralph-loop unlimited by default, snarktank --dangerously-allow-all); every loop gets a cap (G-11) and skipping permissions needs a sandbox (B-55). |
| G-22 | Size the acceptance criteria by blast radius. | research/other-stacks.md:729 | Criteria count per ticket. | A8 | none | untested | adopt | Counters spec inflation (16 criteria for a small bug, research/other-stacks.md:729); pairs with the question budget (contradiction 7). |
| G-23 | Run parallel same-playbook attempts only as a disagreement detector on high-blast-radius tickets, never by default. | research/other-stacks.md:719 | Parallel attempts. | A6 | none | untested | adopt | Cost: the stack already costs 3.60x per valid trial (F2). |
| G-24 | Steer with path-scoped .claude/rules. | research/other-stacks.md:716 | Where steering text lives. | T7 | none | untested | adopt | Rules load on file read and edit (planning CONTEXT.md:40); loading on Bash reads (rg, sed, python) is unverified (planning CONTEXT.md:14), so the design needs a fallback. |

## I. Candidates from the implicit-convention and slop study (research/implicit-slop.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| I-1 | Test-integrity edits (weakened, skipped or rewritten tests) are caught only by a hidden or protected oracle. | research/implicit-slop.md:46-48 | Which test paths are protected. | A6, T1 | plugins/factory/factory_cli/protect.py (kernel files and examples only) | measured (regex, unaudited) against: test-path edits in 23/47 factory trials vs 13/47 baseline (13 or 14; F4); invisible to the grader only for test-code and test-data paths, which it reset; helpers such as packages/testing/index.ts were not reset; regrade logs exist for 92 of 94 trials (research/implicit-slop.md:59-60) | adopt | Protect existing test paths and baselines too (research/implicit-slop.md:636). |
| I-2 | Flag swallowed errors deterministically. | research/implicit-slop.md:49-54 | Error-hiding check. | T2 | none | measured (external; research/implicit-slop.md:49-54) | adopt | A lint rung of the enforcement ladder; tune per project. |
| I-3 | Gate on generic slop markers. | research/implicit-slop.md:55 | Quality gate. | none | n/a | measured against: markers did not separate HARD-51 outcomes (research/implicit-slop.md:55) | drop | No signal on our own data. |
| I-4 | Ratchet quality checks: new violations block, existing ones carry dated exceptions. | research/implicit-slop.md:73-75 | Quality ratchet. | T2, A2 | none | untested | adopt | Lets a project tighten without blocking on old debt; "able to fail" is D-1. |
| I-5 | The gate never blocks on items that need a person ("ask" bucket); they become questions. | research/implicit-slop.md:600-607 | Gate scope. | A8, T6 | none | untested | adopt | Only deterministic gates block (R6). |
| I-6 | Setup asks at most 12 implicit-convention questions. | research/implicit-slop.md:609-621 | Setup interview size. | A8 | none | untested | revise | Reconcile with 4 per batch (docs/research/factory-v2/paper/04-capture-and-human.md:103) and the showcase budget (research/showcase.md:88-89): 12 total over 3 batches (inference). |
| I-7 | Implicit conventions live in an [implicit] table in overrides.toml; no new store. | research/implicit-slop.md:627-632 | Convention storage. | A3, T9 | plugins/factory/factory_cli/config.py (unknown keys kept, tests/test_config.py:48) | untested | adopt | The ansible miss was a config-seam convention (F3); a recorded convention plus a check would have caught it (inference). |
| I-8 | Protect conftest, test-runner and lint configs, check scripts, proofs and baselines in the no-config denial list. | research/implicit-slop.md:636 | Which paths the guard protects. | A6, T1 | none: protect.py guards only kernel state and frozen examples (plugins/factory/factory_cli/protect.py:26-27, :66-74) | untested | adopt | Otherwise the agent can edit its own bar (research/implicit-slop.md:636); I-1 covers existing test files. |

## M. Candidates from the memory-as-files study (research/memory-files.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| M-1 | Separate fast-changing run state from slow-changing intent. | research/memory-files.md:14-17 | State layout. | T12 | none | untested | adopt | Different merge and retention rules. |
| M-2 | PRs only add files; union merge is not a fix. | research/memory-files.md:18-20 | Ledger merge. | T12 (M5) | none | untested | adopt | merge=union is local only; GitHub ignores it (F6). |
| M-3 | Entries use content ids and the version is a fold digest. | research/memory-files.md:21-25 | Ids and versions. | T12 (M5) | none | untested | adopt | Replaces B-14. |
| M-4 | Coverage tags go suspect when their target changes. | research/memory-files.md:26-29 | Traceability upkeep. | T9 | none | untested | adopt | Keeps F-2 honest over time. |
| M-5 | Evidence binds to the tree hash and is stored off-tree. | research/memory-files.md:30-33 | Evidence storage. | A4 | none | untested | adopt | Same as D-2. |
| M-6 | Zero-call recall: the kernel pushes the few path-scoped lessons, no search call needed. | research/memory-files.md:34-40 | Context for a ticket. | T7 | none | untested | adopt | Bounded push that A-8 lacks. |
| M-7 | Authority is mechanical (code owner or signed event); tightening needs none. | research/memory-files.md:41-44 | Supersede and loosen. | A8, A3 | none | untested | adopt | Gives A8 an implementation. |

## W. Candidates from the scale and intake studies (research/scale-10k.md, research/intake-webhooks.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| W-1 | Human minutes are the inelastic stage; budget them per PR. | research/scale-10k.md:9-14 | Throughput design. | A8 | none | untested | adopt | 10k PRs/month is about 13.9 per hour (research/scale-10k.md:9-14). |
| W-2 | Merges go through a queue keyed to the exact head. | research/scale-10k.md:9-14; research/other-stacks.md:693 | Merge path. | A1 | none | untested | adopt | Conflicts dominate at scale. |
| W-3 | Persist an event first, then process it. | research/intake-webhooks.md:23-31 | Event intake. | A3 | none | untested | adopt | No automatic webhook redelivery; manual redelivery covers 3 days (F13). |
| W-4 | Actions intake sits behind a deterministic trust gate. | research/intake-webhooks.md:32-39 | Who may start work. | A8, A1 | none | untested | adopt | GITHUB_TOKEN events start no workflows except dispatch, and PR opened, synchronize or reopened, which need approval; check_run does not fire for Actions suites, so use workflow_run (F13). |
| W-5 | Criteria from an event count as settled only through a differential oracle or human-approved examples. | research/intake-webhooks.md:40-45 | Unattended criteria. | A6, T11 | none | untested | adopt | Keeps R7 under webhook intake. |
| W-6 | Ship record, triage and ask first; let events wake the build loop only after the loop passes its own acceptance. | research/intake-webhooks.md:46 | When webhook intake starts builds. | T3 | none | untested | adopt | The loop reached done in only 2/47 HARD-51 trials (F10). |
| W-7 | Cloud tasks cannot be the intake. | research/intake-webhooks.md:47-50 | Intake host. | A5 | none | untested | adopt | Per-task and per-account hourly caps drop GitHub-trigger events beyond them (research/intake-webhooks.md:47-50); use Actions plus an App token. |
| W-8 | Open factory PRs with a GitHub App installation token or a PAT, not GITHUB_TOKEN. | research/intake-webhooks.md:106, :115; F13 | Factory GitHub identity. | A8 | none | untested | adopt | A PR opened with GITHUB_TOKEN gets pull_request runs (opened, synchronize, reopened) only after approval, so CI would wait on a person mid-build (D1). |

## H. Paper-derived and owner-direction rows (docs/research/factory-v2/paper/, planning CONTEXT.md)

| ID | Principle (one rule) | Source | Decision it changes | Rests on | Enforcement today | Evidence | v2.0 status | Reason |
|---|---|---|---|---|---|---|---|---|
| H-1 | A component survives only if it supplies information or a guarantee the model cannot give itself. | docs/research/factory-v2/paper/01-model.md:36-42 | What ships in the default stack. | none (filter) | none (paper only) | measured against: 43% of factory calls were ceremony (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:20; restated in docs/research/factory-v2/paper/01-model.md:42) | adopt | The cut rule for v2.0. |
| H-2 | Block exactly the actions that complete a bad prefix; allow everything else. | docs/research/factory-v2/paper/02-kernel.md:32 | Guard design. | A1, T10 (M3) | plugins/factory/factory_cli/guard.py | unit-tested (tests/test_guard.py:294) | adopt | Merged into B-38. |
| H-3 | A ticket moves open, frozen, verified, shipped (or escalated, superseded), each step needing evidence. | docs/research/factory-v2/paper/02-kernel.md:33-41 | Loop state machine. | A3, A4, A6, A7, T3 (M4) | none | untested | adopt | Replaces the phase table (B-21). |
| H-4 | Contracts, not scripts: specify the precondition and check the postcondition; the head is unrestricted. | docs/research/factory-v2/paper/02-kernel.md:46 | Skill content. | T6 (M6) | none | untested | adopt | Removes ceremony prose. |
| H-5 | Tickets run concurrently; claims serialise only shared regions. | docs/research/factory-v2/paper/02-kernel.md:47 | Concurrency. | none (M7) | plugins/factory/factory_cli/claims.py | unit-tested (tests/test_runs_gates.py:217) | adopt | Needs fleet-wide claims (B-22). |
| H-6 | Every behaviour-relevant choice is determined by the ledger, derived with evidence, or recorded as an assumption. | docs/research/factory-v2/paper/02-kernel.md:101-104 | Run output. | none (P5) | none | untested | adopt | Needs the assumption type (B-13). |
| H-7 | Assume and record unless the ask rule says ask; batch at most 4 questions, each with a recommendation. | docs/research/factory-v2/paper/04-capture-and-human.md:18-41, :103 | Questions. | A8 | none (paper only) | untested | adopt | Common core of A-12, E-2, E-3. |
| H-8 | Enforcement climbs prose, test, lint, type, architecture. | docs/research/factory-v2/paper/04-capture-and-human.md:45 | Where a rule lives. | T6 | none | untested | adopt | Same as F-11. |
| H-9 | Park the ticket, never the pipeline. | docs/research/factory-v2/paper/04-capture-and-human.md:102 | Scheduling. | T3 | plugins/factory/factory_cli/next.py:47-53 | unit-tested (tests/test_next.py:52) | adopt | Merged into B-48. |
| H-10 | Kernel-checkable escalation triggers X2, X4-X8 are safety properties; judgement triggers are measured. | docs/research/factory-v2/paper/04-capture-and-human.md:85-96 | Escalation. | A6, A7, A8, T4 | partial: plugins/factory/factory_cli/runs.py (park reasons) | unit-tested (tests/test_runs.py:229) | adopt | Typed blocked reasons (F-9). |
| H-11 | Verify the verifier: witnesses, mutation, flake quarantine, canaries. | docs/research/factory-v2/paper/03-verification.md:77-82 | Gate assurance. | T2, A2, A4 | none | untested | adopt | G-13 is the cheap first step. |
| H-12 | If the project cannot verify, the first ticket builds verification. | docs/research/factory-v2/paper/03-verification.md:64 | Onboarding order. | A7 | see C-12 | unit-tested on the phase1 branch only | adopt | D7: setup collects tests, environment and judge. |
| H-13 | A vision or LLM verdict never blocks alone. | docs/research/factory-v2/paper/03-verification.md:75 | Gate authority. | T6 | none | untested | adopt | Same as R6. |
| H-14 | The gate runs everything by default; narrowing needs coverage-based selection. | docs/research/factory-v2/paper/02-kernel.md:78 | Gate scope. | T8 | none (per-ticket only, F5) | untested | adopt | Fixes F5. |
| H-15 | Graduated autonomy levels L0-L3 (paper §9.5). | docs/research/factory-v2/paper/04-capture-and-human.md:108-119 (§9.5) | Autonomy model. | A8 | n/a | untested | drop | Superseded by owner direction D1. |
| H-16 | Criteria up front, then no stops. | owner direction D1 (planning CONTEXT.md:25) | Human role. | A8 | none | untested (HARD-51 ran with no developer by setup, docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:29; a setup fact, not a measurement) | adopt | Owner direction. Today all three designs stop mid-run for approval (F12): plugins/factory/factory_cli/runs.py:188-191, origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:183, origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-343; contradiction 1 resolves them through E-13. |
| H-17 | A 20-PR showcase is the acceptance test for v2.0. | owner direction D2 (planning CONTEXT.md:22) | Release gate. | none | none | untested | adopt | Owner direction; the bench measures it. |
| H-18 | Memory is files and evidence, not vector recall. | owner direction D3 (planning CONTEXT.md:22, :26) | Memory. | A3, T12 | prose only (docs/factory-v2/SPINE.md:320) | untested | adopt | Matches B-49. |
| H-19 | Run 24/7, started by webhooks. | owner directions D4, D6 (planning CONTEXT.md:25, :22) | Driver and intake. | A1, A5, A8 | none | untested | adopt | Needs W-3 to W-7. |
| H-20 | Design for 10k PRs per month. | owner direction D5 (planning CONTEXT.md:22) | Throughput target. | A1, T12 | none | untested | adopt | Needs W-1, W-2, M-2. |
| H-21 | Setup collects the tests, the environment and the judge. | owner direction D7 (planning CONTEXT.md:22) | Setup scope. | A6, A7 | none | untested | adopt | Hoisted gates (E-13) land here. |
| H-22 | Only deterministic gates block. | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:49 | Gate authority. | T6 | see C-3 | unit-tested on the gate branch only | adopt | R6. |
| H-23 | Acceptance examples come from the developer or a separate context, never the implementing agent alone. | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:50 | Oracle authorship. | A6 | none | untested (code-read: intake writes examples in the implementing agent, plugins/factory/skills/intake/SKILL.md:74-75) | adopt | R7. |
| H-24 | Every platform behaviour the design relies on has a cited doc or a test before it ships. | owner working rule (verify platform behaviour in docs); F7, F8, F13, F14 | Platform assumptions. | A5 | none | untested | adopt | Stop in -p, GITHUB_TOKEN triggers and manifest limits each changed a design. |
| H-25 | Ship settings, permissions and env through setup, never through the plugin manifest; do not rely on plugin monitors under -p. | F14; research/claude-code-24x7.md:11, :76 | Install path for settings and env. | A5, A7 | partial: setup writes project settings and permissions (B-37, plugins/factory/factory_cli/setup.py); env none | untested (the settings merge is tested under B-37; env and the monitor fallback are not) | adopt | The manifest has no settings, permissions or env key (F14); monitors do not start in -p (research/claude-code-24x7.md:11). |
## Contradictions this map surfaces

### 1. Mid-run approval stops versus D1 (F12)

These rules stop a run in the middle for a person:
- B-27 and B-36 (plugins/factory/factory_cli/runs.py:188-191);
- C-8 (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:181-184);
- C-9 (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:337-348).

They contradict A-11's "real risk" return path as D1 reads it. Proposed: hoist every approval to criteria time (E-13). At run time, X4 authority actions are denied by the guard; they no longer park mid-build.

### 2. Who writes the oracle, and who decides

- B-2 has the implementer author its own oracle: intake writes the examples in the implementing agent (plugins/factory/skills/intake/SKILL.md:74-75). This contradicts A6 and R7 (H-23).
- B-30 makes an LLM verdict the blocking one, and C-6 keeps the verifier above the deterministic gate. These contradict R1 and R6 (H-22, C-3).

### 3. The gate sees one ticket (F5)

Every gate and verifier runs only the current ticket's frozen cases, so a regression elsewhere passes. T8's default is to run everything (H-14, B-54).

### 4. The ledger does not merge (F6, F11)

Under parallel work the ledger collides:
- ids are max+1 and the version is a line count (B-14);
- the intent log is one JSONL file (B-12);
- claims are git-ignored locks (B-22).

T12 needs collision-free ids, tombstone supersedes and add-only files (M-2, M-3).

### 5. Stop as turn control is unproven headless (F7, F8)

- C-4 counts history events against a cap of 3, but the platform cap is 8 consecutive continuations, reset on each tool call.
- Whether Stop fires in -p is unverified.

A5 therefore holds only interactively until H-24 settles it.

### 6. Prove-it versus the default stack

A-4 and A-14 require a measurement before default-stack membership. The default stack measured 3.6x cost with 36 vs 38 resolved (F2), and 202 md files carried no evidence (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:61). Both rules are stated, and neither is enforced.

### 7. Question budgets disagree

The sources set different limits:
- the paper: at most 4 per batch (docs/research/factory-v2/paper/04-capture-and-human.md:103);
- the implicit study: at most 12 setup questions (research/implicit-slop.md:609);
- the showcase plan: 25 at intake and 2 per request (research/showcase.md:88-89);
- Pocock: no cap (research/pocock.md:98).

Proposed: 4 per batch, with a total budget per setup and per request (E-4, I-6).

### 8. Status of the two documents

docs/factory-v2/PRINCIPLES.md is marked draft (docs/factory-v2/PRINCIPLES.md:6), while SPINE.md is the binding contract. Several SPINE rules (B-21, B-30, B-44) break PRINCIPLES rules (A-3, A-11) as HARD-51 measured them. v2.0 should revise both together.

### 9. Shell versus argv in the gate

- The phase1 branch runs verify commands through a shell (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:81, shell=True).
- The gate branch runs them as argv with no shell and treats a command that needs one as an error item (origin/feat/factory-gate:docs/factory-v2/SPINE.md:228).

Proposed: argv (C-16). Compound commands live in a checked-in, protected script (I-8).

## Unverified items this map depends on

- Whether the Stop hook fires in -p; it is undocumented (F8). This affects C-4, C-7 and A-9.
- Whether path-scoped .claude/rules load on Bash reads (rg, sed, python) (planning CONTEXT.md:14). This affects G-24.
- Whether rules written by a SessionStart hook load in that same session (planning CONTEXT.md:14).
- Whether two blocking Stop hooks count twice against the platform cap of 8 (planning CONTEXT.md:14). This affects C-4 and C-7.
- Whether /pstack:poteto-mode expands under -p (planning CONTEXT.md:14). This affects any pstack comparison run headless.
- That claim locks are per checkout across worktrees and machines (F11). This is an inference and affects B-22.
- The external error-hiding rates cited in research/implicit-slop.md:49-54 (I-2).
- B-5: the naming assumption is marked [ASSUMPTION] in docs/factory-v2/SPINE.md:58-61.


## Checked

Corrections applied 2026-12-04 from a fact-check list. Sources were read this session: the files themselves, and `git show` for the two rival branches. Nothing was run.

Verified against the source this session:
- D1-D7: each quote is a verbatim substring of planning CONTEXT.md, at lines 22, 25 and 26 (checked by script).
- research/pstack.md:515, :516, :543 and :548; research/pocock.md:197-198, :216, :256-257; research/other-stacks.md:716, :719, :720, :727, :729; research/implicit-slop.md:59-60, :636.
- origin/feat/factory-gate: SPINE.md:165 (red-first) and :228 (no shell); defaults.toml:24-28 (red_first) and :37-39 (max_blocks = 3); tests/test_gate.py:169 (test_gate_refuses_a_check_that_needs_a_shell).
- origin/cursor/phase1-lean-factory-8c8c: verify_run.py:81 (shell=True) and :337-343 (park for tier); begin.py:183.
- At HEAD:
  - plugins/factory/factory_cli/runs.py:188-191, guard.py:126-137, protect.py:26-27 and :66-74, claims.py:3 and :27, intent.py:120 (`_next_id`, defined at :82);
  - .gitignore:22-23;
  - docs/factory-v2/SPINE.md:49-51, :125, :255, :302-310;
  - tests/test_guard.py:183, tests/test_module_ship.py:126, tests/test_runs.py:124-139;
  - HANDOFF.md:20, :24, :26; evidence.md:23, :27; bench/swe-pro/results/hard51/summary.md:6; paper 01-model.md:42 and 04-capture-and-human.md:108-119.
- The row counter reproduced the old totals before any edit (226 rows; 43/37/115/31; 11/78/137). After the edits every row has nine cells and every ID is unique.

Taken from the fact-check appendix (FEATURE-MAP.draft.md, F1-F14) or the correction list, not re-derived from raw logs:
- 53.7 over 45 trials, and the 5.6x ratio;
- $0.613 vs $0.170 as a lower bound, and the 3.60x ratio;
- the two trials without turn data were not timeouts;
- the ansible seam detail (C.GALAXY_CACHE_DIR);
- the helper path packages/testing/index.ts, and the 13-or-14 baseline;
- the meaning of "done" in 2/47 (the last `factory run advance … done` in the transcript);
- the GITHUB_TOKEN approval rule. research/intake-webhooks.md:106 states it, but GitHub's docs were not re-read.
- The figure 92 of 94 regrade logs comes from research/implicit-slop.md:59 (92 logs) and 47 x 2 trials.

Where a correction's premise did not match the draft, nothing was invented:
- Item 7 (B-28): line :138 sits inside test_illegal_transitions_leave_state_identical (tests/test_runs.py:130), not test_transitions_match_spine (:124). Line :124 does not check verdict_required, so the row now cites :130.
- Item 13: C-4 and contradiction 5 already stated both limits. Only the fact-check line was changed.
- Item 18: no row cited "§9", and A-11 does not cite L0-L3. Only H-15 cites them, and it now says §9.5.
- Item 19: no H or F row cites HANDOFF.md:26 for the ansible miss. The fact-check line (F3) and I-7 already called it a config-seam miss. The F3 line now names the seam.
- Item 20: "5.7x", per-trial use of arm totals and "4 factory timeouts" did not appear in any row. C-13 and the F1 and F2 lines now carry the denominators.
- Item 10: the merged rows (F-6, F-17, H-2, H-9) follow the D-1 and D-35 form, with status adopt and "Merged into B-xx" in the Reason cell. Their old "keep" was replaced, which moves 4 rows from keep to adopt.
- Item 14: some of these points were merged into existing rows rather than given new ones:
  - mid-run operator gates (pstack.md:548) went into E-13;
  - the F12 reconcile went into H-16;
  - settings through setup is H-25, which points to B-37;
  - the GITHUB_TOKEN identity is a new row, W-8, beside W-4.
- New rows: B-56 (split from B-4), C-16, D-42, D-43, E-18, G-21 to G-24, I-8, W-8 and H-25.

Still unverified (they need the isolated runner):
- Stop firing in -p;
- .claude/rules loading on Bash reads;
- rules generated by SessionStart loading in the same session;
- two blocking Stop hooks counting twice against the cap;
- /pstack:poteto-mode under -p;
- that claim locks are visible only per checkout (inference).

Not re-checked: every unchanged row's citations, beyond those listed above.
