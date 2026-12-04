# Handoff: SWE-bench Pro post-mortem, round table and next plan (2026-12-03)

Branch `feat/factory-v2`. Read this file first; everything else in this folder supports it.

Update: the working paper in [docs/research/factory-v2/paper/](../../research/factory-v2/paper/README.md) combines this post-mortem with the theory and the evaluation plan. Its §15 (E1 Ambig-SWE, E2 todo++ build) and §20 (build order) supersede Phase 1 and Phase 2 below.

## Where things stand

- Factory v2 (Claude Code plugin marketplace, kernel CLI, skills, hooks) is built and was benchmarked on SWE-bench Pro via Harbor.
- HARD-51 pass 1 ran on 47 of 51 tasks; pass 2 and pass 3 never ran. Durable numbers: `bench/swe-pro/results/hard51/summary.md` and `trials.jsonl` (generated from the git-ignored `bench/swe-pro/jobs/hard51-r1/`, about 283 MB, which exists only on the original machine).
- Result: baseline 38/46 (82.6%, $7.84, 9.5 turns), factory 36/46 (78.3%, $28.19, 52.5 turns). Discordant pairs 5 vs 4, McNemar p = 1.0. Factory had 4 timeouts, baseline 0. The summary's network audit flags 17 trials for a human read (not yet done).
- Verdict: no difference in pass rate, at 3.6x the cost. SWE-Pro was the wrong primary measure for the factory's thesis (intent fidelity and drift over many sessions), but it is a valid guardrail, and the factory failed it on cost.
- Nothing in the plugin has changed since the run. No Phase 0 work has started.

## Why the factory lost on cost (forensics)

Data: `analysis/per_trial.json`, `analysis/classified.json`; scripts in `analysis/` (they read `bench/swe-pro/jobs/hard51-r1`).

- Tool calls: baseline 391 total (median 6, dense multi-command Bash); factory 2962 (median 64).
- 43% of factory calls are ceremony. Kernel CLI calls: run 326, intent 166, config 144, verify-lock 75, tier 51, doctor 47, status 43, freeze 41.
- First code edit: median call 4 (baseline) vs 33 (factory). About 14 more ceremony calls after "done" (integrate, report, lesson, commit .factory/next) even with no remote.
- "Run one command per Bash call, with no ;, && or |" appears in every skill (loop:85, start:65, stack:76, setup:38, improve:48, intake:105, principles:55) and `agents/verifier.md:19`. Nothing enforces it; agents ignored it for task work. It only split factory calls.
- `factory tier` runs at plan time on an empty diff (`skills/loop/references/plan.md:16`), so it said "low" in 35 of 47 trials. Adaptive ceremony cannot work as designed. `build.md:72` re-tiers later.
- Verifier and reviewer subagents launched in the background ("Async agent launched"); the session ended and was resumed by notifications in 33/47 factory trials vs 9/47 baseline. Last phase reached: verify 29, build 5, none 5, report 4, parked 2, done 2.
- The cause of the losses is the turn ending with work still running, not the async verifier itself. flipt-3d5a: a cold Go build under amd64 emulation ran 31 minutes in the background; the session ended with "nothing verified" and timed out.
- Frozen examples are written by the same agent from the same reading of the task. In flipt, the accept and reject examples run the identical `go test` command. In ansible-de5858, the agent's own examples passed while 9 hidden tests failed (interface naming).
- Resolve rate when the verifier ran: 23/28, vs 13/19 when it did not (confounded).
- Baseline-only losses: flipt-3d5a (timeout), flipt-cd18 and protonmail-5f07 (stopped in verify), protonmail-c5a2 (loop never started), ansible-de5858 (verifier approved a wrong patch).
- `FACTORY_UNATTENDED=1` removes the developer, which is where intent enters. The bench measured ceremony, not the mechanism.

## Claude Code facts that matter (official docs, via claude-code-guide)

- Subagents start in the background by default; in `-p`, Claude waits only on its own judgment. `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` forces waiting. `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` is the 10-minute idle cap.
- A foreground Bash call that hits its timeout moves to the background, and `-p` may exit; raise `BASH_DEFAULT_TIMEOUT_MS`.
- The Stop hook input includes `background_tasks`; `decision: block` continues the turn (cap 8, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Whether Stop fires in `-p` is not documented: test it.
- Skill frontmatter: model, effort, context: fork, disable-model-invocation. Agent frontmatter: model, effort, maxTurns, background.
- Keep CLAUDE.md under 200 lines; must-always rules belong in hooks or permission rules, not prose. Compound-command splitting only matters for permission prompts.
- `bench/swe-pro/arms.py` `_claude_env` (around :113-118) sets no background-disable variable.

## Round table rulings

Panel digests: `round-table.md`. Full write-ups from the session: `session-answers.md`.

1. Make verify deterministic: a blocking `factory verify` that runs the lock, frozen examples and checks with timeouts and writes the verdict. The LLM reviewer is advisory, medium/high tier only.
2. Collapse ceremony: `factory begin` and `factory seal` replace about 25 calls with about 3. Budget: at most 4 ceremony calls in the fast lane, at most 8 plus 1 reviewer in the full lane. Skip report/integrate/next when there is no remote.
3. Lanes are chosen from the ask; re-tier after the diff exists; escalate on evidence (diff touches recorded invariants, a check fails, size, developer asks).
4. Never end the turn with work running; no backgrounding when unattended; blocking commands with timeouts.
5. Delete the one-command prose; use allow rules or a hook.
6. Only deterministic gates block.
7. Acceptance examples come from the developer or a separate context, never the implementing agent alone.
8. Add `factory drift`: docs naming missing paths or commands, over-budget docs, status that disagrees with run records, superseded intent still quoted, stale "unverified" markers. It proposes tickets, never silent rewrites.

## Docs drift found (fix in Phase 0)

- AGENTS.md:17-18, :45-50 describe a 5-task bench and omit swe-pro.
- bench/README.md:3,15,56,76 say "no real trial yet" and pin CC 2.1.326 (the run used 2.1.332); dontAsk vs bypassPermissions unexplained.
- TRACKER.md:125-129: B1/B2 "idea" or "no trial" though they ran; 0 of 57 rows done; no place to cite evidence.
- README:88-103, INSTALL:49-53, SPINE:454-458 list as unverified things the bench verified (plugin loads, factory on PATH, SessionStart hook).
- NOTICE.md:77 links to a missing site/fonts/SOURCES.md.
- Skill and CLI lists are repeated in AGENTS:11, README:44, INSTALL:38, TRACKER:145, SPINE:324-358.
- 202 plugin markdown files (about 4,500 lines) with no behavioural evidence; plugin evals never run.
- The v1 checkout (~/github/software-factory) has stale untracked Nov-27 copies of the docs: owner decides whether to delete; do not copy back.
- POSITIONS.md:52-55 already predicted SWE-Pro could only show "no worse at bounded cost".

## pstack comparison and poteto's ideas

pstack source: `gh api repos/cursor/plugins/contents/pstack/<path>`. Files read: `skills/poteto-mode/SKILL.md`, `skills/correct/SKILL.md`, `skills/interrogate/SKILL.md`, `skills/create-formal-verification-skill/SKILL.md`, `skills/create-verification-skill/SKILL.md`, `docs/guide/08-principles.md`, `docs/guide/06-verify-and-ship.md`. The talk (youtu.be/O_zcc6Xl12g, "All Code Is Slop (Except Mine)") was not reachable; only its title.

- The factory is not better than pstack yet; there is no evidence either way. Its only distinct bet is state across sessions (intent log, frozen examples, drift). B4 must test that, with pstack pinned as an arm.
- Adopt from `correct`: fix each repeated mistake at the highest level (architecture, types, lint whose error names the fix, test, docs last); prove each check fails on a real past mistake. The factory's lesson step should emit a check, not prose.
- Adopt from formal verification: "able to fail". `factory verify` should require every frozen example to fail on the base commit and pass on the change. "Findings stay findings": never weaken a property to pass.
- Bug lane: require a test that fails before the fix and passes after.
- Adopt from `interrogate`: reviewer findings survive only with a reproducing run.
- Formal verification is opt-in, not a default gate. First target: the kernel's own state machine (lock, freeze, phases).
- poteto's text audit (classify each instruction as restates-code, mechanically enforceable, or judgment; delete or convert; blinded ablation): run it on `plugins/factory`. Caveat: 3 replicates detect only large effects, and on SWE-Pro (83% baseline) everything would look deletable; ablate on B4-style tasks with a pre-registered prune rule.
- "Empirically" and "delusional" prompts: the useful part (make the model run things) should come from structure. Untested; cheap to add as an ablation arm.

## Plan

**Phase 0, no model spend** (branch `chore/...` off `feat/factory-v2`, PR to `dev`):
- Fix the docs drift above; commit result summaries (done for hard51 in this handoff); add a results index.
- `scripts/check.sh` assertions: links and paths resolve, done rows cite artifacts, doc name lists match directories and CLI help, line budgets, version pins in one file.
- Run the poteto text audit on `plugins/factory` (classification and deletions only; ablation waits for Phase 2 tasks).
- Archive the research sources (about 6.4k lines) to docs/archive; one FOUNDATIONS.md of at most 400 lines.

**Phase 1, lean factory and harness fixes:**
- `factory begin`, blocking `factory verify` (with the example fail-on-base check), `factory seal`; lanes with re-tier after build; delete the one-command prose.
- Harness: `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, higher `BASH_DEFAULT_TIMEOUT_MS`, a Stop hook that blocks while `background_tasks` is non-empty, native amd64 if possible.
- Re-run the 9 discordant tasks plus about 6 controls. Exit: cost at most 2x baseline and zero timeouts.

**Phase 2, B4 intent/drift suite (primary eval):**
- 24 tasks x 4 sessions; a scripted simulator with a hidden spec injects a requirement change and a contradiction; simulator-owned held-out examples. Harbor multi-turn infra from EvoCode-Bench (2605.24110) may help.
- Arms: baseline, baseline + notes file, factory, factory-lite, pstack pinned (unpinned reported separately). 24 x 3 x 5 = 360 runs; detects about 15-point effects.
- Metrics: intent fidelity, drift (earlier requirements still pass), cost per accepted change, rework, maintainability.

**Kill criteria (pre-registered; stop if any holds):** fidelity gain under 10 points or its CI includes zero; notes-file baseline matches the factory; factory-lite within 5 points of the factory; pstack beats the factory at equal or lower cost; cost above 2x without a gain of at least 15 points; fixed SWE-Pro guardrail more than 5 points worse or more than 2x cost.

## External research (mostly abstract-level arXiv)

Scaffolds change cost, not pass rate (2607.22585, 2609.40303). Multi-turn benchmarks where vanilla agents break: EvoCode-Bench 2605.24110, FeatureLoop 2610.35488, SWE-Milestone 2603.13428, SWE-EVO 2512.18470, RepoReuse 2609.35357. Context files add about 20% cost without average gain (2602.11988). Cortex keeps a rule only if an A/B shows a gain (2610.14216). OpenAI harness engineering: about 100-line AGENTS.md as a map, CI doc-freshness checks, a doc-gardening agent. For structure: spec-first test generation +9.8 points bug detection (2608.17177).

## Rules still in force

- Never run the claude, codex or cursor-agent CLIs, Harbor, Docker or benchmarks outside the isolated runner.
- Change project state only through `plugins/factory/bin/factory`.
- Run `bash scripts/check.sh` before handing off a change. PRs target `dev`; never push to main; never force-push.
- Keep project and owner names out of web queries.

## Open question for the owner

Start Phase 0 on a `chore/` branch?
