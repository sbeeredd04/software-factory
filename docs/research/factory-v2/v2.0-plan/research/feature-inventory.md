# Feature inventory: Software Factory v2 across four branches

Date: 2026-12-04. Scratch note for the v2.0 planning workflow. It builds on
`CONTEXT.md` and does not repeat what that file establishes.

## 0. Scope, refs and conventions

| short name | ref | tip | commits over base | files changed (vs c441f3d) |
| --- | --- | --- | --- | --- |
| base | c441f3d (parent of every branch below) | c441f3d | 0 | 0 |
| v2 | origin/feat/factory-v2 | c730c15 | 1 | 9 |
| gate | origin/feat/factory-gate | 291ed0a | 2 (7bb1d0a, 291ed0a) | 18 |
| p0 | origin/chore/phase0-cleanup | be5025c locally; GitHub tip is now 27c10c8 | 6 at be5025c; 9 at 27c10c8 | 42 |
| p1 | origin/cursor/phase1-lean-factory-8c8c | 90a9ad7 | the 6 p0 commits (through be5025c) + 19dc6d4 + 90a9ad7 | 68 |

Sources: `git log --oneline c441f3d..<ref>`, `git diff --stat / --name-only c441f3d <ref>`,
`git show` and `git grep -n` at each ref (the local remote-tracking refs, not fetched), plus
`gh api` and `gh pr` for the live GitHub state. Nothing was checked out, built, tested or run.

Remote drift (fact, `gh api repos/.../compare`):
- `c441f3d...chore/phase0-cleanup`: status ahead, ahead_by 9, behind_by 0. The 3 commits past
  be5025c are f045d14 "docs: promote verified publication status" (from main), a2b5fd4 "Merge
  branch 'main' into chore/phase0-cleanup" and 27c10c8 "docs: keep the verified v0.1.0
  publication facts". They touch only AGENTS.md (+4), INSTALL.md (+9), README.md (+13) and
  docs/factory-v2/TRACKER.md (+6 -2).
- `c441f3d...main`: status diverged, ahead_by 1, behind_by 27, merge base 65dd670. main is
  dev (65dd670) plus f045d14. So main and dev both sit 27 commits behind the v2 base, and the
  merge a2b5fd4 pulled exactly one new commit (f045d14) into p0.
- p1 sits on be5025c, the pre-merge p0, not on the current p0 tip.

Status vocabulary (used in section 1):
- **spec-only**: described in a doc; no code implements it.
- **exists-untested**: code is in the tree, with kernel-level pytest in the tree (which I did
  not run), but Claude Code has never driven it in a recorded bench or eval.
- **exercised-in-bench**: Claude Code called it during a recorded benchmark run. The only
  per-command record is c441f3d:docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:19
  ("Kernel CLI calls: run 326, intent 166, config 144, verify-lock 75, tier 51, doctor 47,
  status 43, freeze 41") and :21 ("factory:intake 45, factory:loop 42; factory:verifier 33,
  factory:reviewer 29").
- **measured**: a recorded A/B outcome exists. Only whole-arm results exist (HARD-51, pilot,
  five-task); no single feature has its own measurement.

The HARD-51 factory arm ran the base plugin: all 94 rows of
c441f3d:bench/swe-pro/results/hard51/trials.jsonl carry harness_commit f97465d, and
`git diff --stat f97465d c441f3d -- plugins` is empty.

Commits (git log --oneline c441f3d..<ref>) and totals (git diff --shortstat c441f3d <ref>):
- v2: c730c15 docs(research): working paper on reliable autonomous building. 9 files, +818.
- gate: 7bb1d0a feat(config): add checks.types for type-check commands; 291ed0a feat(kernel):
  completion gate, Stop hook and red-first freeze. 18 files, +747 -36.
- p0: 6918798 docs: record bench results and correct stale trial claims; 1e812e0 chore: check
  links, name lists, line budgets and version pins; 75da440 docs: classify factory instructions
  for the text audit; 97623a1 docs: drop unenforced one-command prose from factory skills;
  e706923 docs: archive the research notes and add FOUNDATIONS; be5025c docs: draft the Phase 1
  lean factory and the Phase 2 B4 suite. 42 files, +1574 -121.
- p1: the six p0 commits, then 19dc6d4 feat: add the lean factory kernel and phase 1 bench and
  90a9ad7 fix: let a locked bench reach the model API. 68 files, +3784 -381 against c441f3d;
  its own two commits alone are 38 files, +2234 -284.

Facts carry a citation. Lines starting with **Inference:** are mine.

## 1. Feature table

### 1a. Base plugin and tooling at c441f3d (shared by every branch)

| feature | what it does | where | status | evidence |
| --- | --- | --- | --- | --- |
| Kernel CLI | Python 3.11 stdlib dispatcher; each area registers argparse handlers; one JSON object per command; areas project, config, setup, modules, intent, tickets, runs, next, tier, guard, context | base:plugins/factory/factory_cli/cli.py:1-5; base:plugins/factory/bin/factory (48 lines) | exercised-in-bench | evidence.md:19 call counts |
| setup / doctor / repair / uninstall | create .factory/, merge the permission profile into .claude/settings.json and record it so repair/uninstall are exact | base:plugins/factory/factory_cli/setup.py:262-269; settings.py:1-3 | doctor exercised-in-bench; setup, repair, uninstall exists-untested | doctor 47 (evidence.md:19); the others are not in the counts |
| Permission profile | allow/deny lists; deny includes the claude/codex/cursor-agent CLIs, force push, reset --hard, .env reads | base:plugins/factory/defaults.toml:23-51 | exists-untested | merged by setup; HARD-51 ran in bypassPermissions mode (p0:docs/RESULTS.md:67). **Inference, unverified:** allow rules did not matter in that mode; whether deny rules still applied was not checked |
| config show / get / set-checks | effective config = defaults deep-merged with .factory/overrides.toml; set-checks rewrites only [checks] | base:factory_cli/config.py:112-119; override_checks.py:1-7 | exercised-in-bench | config 144 (evidence.md:19) |
| Intent record | `intent append / render / show`: append-only intent log (principles, decisions), INTENT.md rendered from it | base:factory_cli/intent.py:1-6, 180-190 | exercised-in-bench | intent 166 (evidence.md:19) |
| Frozen examples | ticket show, freeze (sha256 into examples.lock), verify-lock | base:factory_cli/tickets.py:1-8, 228-236 | exercised-in-bench | freeze 41, verify-lock 75 (evidence.md:19); the examples were written by the implementing agent (CONTEXT.md:41) |
| Run records | `run create / claim / release / advance / verdict / show / list / raise-tier` (base:runs.py:346); phases ground..done/parked/closed along TRANSITIONS; verdicts pass/fail/flaky/environment/mismatch; claims with leases and an flock write lock | base:factory_cli/runs.py:23-40, 336-347; claims.py:1-9 | exercised-in-bench | run 326 (evidence.md:19) |
| next | pick the next workable ticket (oldest open run, then frozen tickets; `after:` dependencies) | base:factory_cli/next.py:1-12, 111 | exists-untested | not in evidence.md:19; each bench task is a single ticket |
| tier | risk tier from the diff (numstat + untracked) vs base_sha; protected paths; only rises | base:factory_cli/tier.py:1-6, 144-145, 173; defaults.toml:13-16 | exercised-in-bench | tier 51 (evidence.md:19) |
| Guard (PreToolUse) | deny-or-silent on Write/Edit/MultiEdit/NotebookEdit/Bash: protected .factory paths, destructive commands, default branch, rm outside repo | base:plugins/factory/hooks/hooks.json:3-5; factory_cli/guard.py:1-6, 266; protect.py; shell.py; defaults.toml:52-59 | exists-untested | the factory arm installed the plugin at project scope (base:bench/swe-pro/arms.py:187-190). **Inference, unverified:** its hooks loaded and ran; firings and denials were not recorded |
| status (SessionStart) | one status line; FACTORY_UNATTENDED=1 or run.unattended turns on unattended mode | base:factory_cli/project.py:1-6, 139; hooks.json:14 | exercised-in-bench | status 43 (evidence.md:19); FACTORY_UNATTENDED=1 in both arms (p0:docs/RESULTS.md:50) |
| module check | static check of marketplace and module manifests | base:factory_cli/modules.py:1-6, 184-186 | exists-untested | runs in check.sh and CI (base:scripts/check.sh:39, 95); not a Claude Code path |
| context-size | measures skill bytes for the R6 baseline | base:factory_cli/context.py:1-6, 22 | exists-untested | not in evidence.md:19 |
| Skill start | single entry; routes to setup, intake, loop or status | base:plugins/factory/skills/start/SKILL.md (72 lines) | exists-untested | not in evidence.md:21 |
| Skill setup | setup, doctor, repair, add test and lint commands | base:skills/setup/SKILL.md (52) | exists-untested | not in evidence.md:21 |
| Skill intake | ask to approved ticket with frozen examples | base:skills/intake/SKILL.md (111) | exercised-in-bench | intake 45 (evidence.md:21) |
| Skill loop | ground, plan, build, verify, integrate, report; then next ticket | base:skills/loop/SKILL.md (101) + references (672 lines in total) | exercised-in-bench | loop 42 (evidence.md:21) |
| Skill principles | capture and change principles in the intent record | base:skills/principles/SKILL.md (62) | exists-untested | not in evidence.md:21 |
| Skill stack | split verified work into stacked PRs | base:skills/stack/SKILL.md (82) | exists-untested | not in evidence.md:21 |
| Skill improve (L1) | turn repeated lessons into up to three approved improvements | base:skills/improve/SKILL.md (64); TRACKER.md:135 (L1 building) | exists-untested | not in evidence.md:21 |
| Agent verifier | read-only; lock, examples, bug repro in a worktree, checks, flaky rerun; JSON verdict | base:plugins/factory/agents/verifier.md:6, 45-48, 60, 73, 80 | exercised-in-bench | 33 launches (evidence.md:21); launched async, so sessions ended before the verdict (evidence.md:23) |
| Agent reviewer | findings bug/scope/slop/principle/secret, security at tier high; `blocking` only for real defects | base:agents/reviewer.md:29-53 | exercised-in-bench | 29 launches (evidence.md:21) |
| factory-ship:check + factory-ship-report | evidence bundle to ship or hold over verify_pass, examples_lock, tier, pr_open, ci_checks, mergeable, review, review_threads, up_to_date | base:plugins/factory-ship/skills/check/SKILL.md (68); bin/factory-ship-report:64-181 | exists-untested | SWE-Pro and the five-task bench never open PRs |
| factory-bugs:report | bug report to a reproducible GitHub issue with a failing check | base:plugins/factory-bugs/skills/report/SKILL.md (83) | exists-untested | none |
| factory-design | design router, smell-audit, refactor, pattern-judgment, unslop | base:plugins/factory-design/skills/*/SKILL.md (45, 61, 51, 42, 53) | exists-untested | installed in the five-task bench (base:bench/run.py:25 `MODULES = ("factory", "factory-design")`); invocations not recorded |
| Plugin evals | trigger and behaviour cases per plugin | base:plugins/*/evals/ | exists-untested | "written and have never been run" (p0:docs/RESULTS.md:11) |
| scripts/check.sh | pytest, skill lint, module check, JSON validity, no home paths | base:scripts/check.sh:93-97; .github/workflows/ci.yml:3-7 (pull_request; push to dev, main) | exists-untested | runs in CI; check-run "check" success on 27c10c8, be5025c and 90a9ad7 (gh api check-runs) |
| Five-task bench | A/B, one container per trial; slop metrics | base:bench/run.py:2, 25-26; bench/slop.py:1; 5 tasks in bench/tasks | measured | 5/5 vs 5/5, $0.17 vs $2.35 (p0:docs/RESULTS.md:79-89; directional, rows git-ignored) |
| SWE-Pro harness | Harbor arms, capture, regrade, runner (fail-fast after MAX_CONSECUTIVE_VOID = 3), summarize (McNemar, sign test) | base:bench/swe-pro/*.py; run_swe_pro.py:31, 170; summarize.py:145 | measured | HARD-51 38/46 vs 36/46, $7.84 vs $28.19, turns 9.5 vs 52.5, timeouts 0 vs 4, McNemar p = 1.000 (base:bench/swe-pro/results/hard51/summary.md:6-10; p0:docs/RESULTS.md:22-31); pilot 9/10 vs 9/10 (p0:docs/RESULTS.md:69-73) |

TRACKER state at base: "All C rows are built in the core plugin and covered by the kernel
tests, but none has passed its exit check yet" (base:docs/factory-v2/TRACKER.md:30-31).

### 1b. origin/feat/factory-gate (291ed0a)

| feature | what it does | where | status | evidence |
| --- | --- | --- | --- | --- |
| checks.types | third check key for type checkers; set-checks writes it; the verifier reads it | gate:plugins/factory/defaults.toml:22; factory_cli/override_checks.py:23, 99-114; agents/verifier.md:56 | exists-untested | tests/test_config_set_checks.py (+20 lines); unit tests in tree, not run by me |
| Red-first freeze | freeze runs every pytest accept-* case first and refuses with not_red (already passes) or case_error; skipped for refactor tickets or freeze.red_first = false; refuses if a case wrote into examples/ | gate:factory_cli/tickets.py:157-205; defaults.toml:24-28; docs/factory-v2/SPINE.md:165, 395-396 | exists-untested | tests/test_gate.py:64-115 |
| Case runner | runs a case's `# run:` line as argv with no shell (refuses shell tokens); pytest only; exit 1 or 2 counts as red; other cases are "unchecked" | gate:factory_cli/cases.py:3-6, 26, 30, 49-76, 104-138 | exists-untested | tests/test_gate.py:115, 169, 177 |
| factory gate ID | lock check, then frozen pytest cases, then checks.test/lint/types; reports items and failing | gate:factory_cli/gate.py:49; SPINE.md:222, 350 | exists-untested | tests/test_gate.py:136-189 |
| Stop hook gate --hook | silent unless the Stop event's session_id holds an unexpired claim on a run in build/verify/integrate/report; blocks with reason and logs a gate event; releases after gate.max_blocks (3) blocks in a row | gate:factory_cli/gate.py:29, 80-139; hooks.json (Stop, timeout 900); defaults.toml:30-39; SPINE.md:230 | exists-untested; never benched | tests/test_gate.py:196-260 |
| runs.log_event (no session) | append a history event without a session check | gate:factory_cli/runs.py:272 | exists-untested | called by gate.py:129, 133 |
| AD-17 Completion gate | SPINE section; "The gate does not replace the verifier (AD-9): it is a deterministic floor the builder cannot talk past, not a verdict." | gate:docs/factory-v2/SPINE.md:222-231 | exists-untested | spec section backed by gate.py; open items at gate:SPINE.md:475 (whether Stop fires under `claude -p` and how it combines with `/goal`) |
| Skill wiring | build.md: run `factory gate <id>` before verify; intake examples.md: cases run without a shell | gate:plugins/factory/skills/loop/references/build.md:60; skills/intake/references/examples.md:39 | exists-untested | none |

No PR is open from feat/factory-gate and no check-runs exist on 291ed0a (`gh pr list --head`, `gh api .../check-runs`).
CI only runs on pull requests and on pushes to dev and main (base:.github/workflows/ci.yml:3-7).

### 1c. origin/cursor/phase1-lean-factory-8c8c (90a9ad7; contains all of p0 at be5025c)

| feature | what it does | where | status | evidence |
| --- | --- | --- | --- | --- |
| factory begin | one call: health check, ticket and run, branch `factory/<id>`, claim, advance; lane fast/full/high from --lane, a `lane:` line, the ticket kind (bug to fast; feature/refactor/spike to full) or "new subsystem" wording; high sets tier high and stops at plan | p1:plugins/factory/factory_cli/begin.py:19-47, 143-202, 221-225 | exists-untested | tests/test_lean.py:50-111 |
| factory verify (blocking verdict) | lock first; each frozen example on a base_sha worktree (examples overlaid) and on HEAD, must fail on base and pass on the change; bug repro commit; a "discriminate" fail when nothing discriminates; checks.test/lint; runs commands with shell=True; example timeout 60 s, checks 900 s; computes the tier after the diff, raises it one step on fail, parks at high | p1:factory_cli/verify_run.py:4-5, 27, 76-81, 100-131, 160-168, 211-273, 301-347, 351-432 | exists-untested | tests/test_lean.py:118-214 |
| factory seal | records the report; with no remote moves to done and releases; never pushes, opens a PR or calls next | p1:factory_cli/seal.py:3-5, 49-75 | exists-untested | tests/test_lean.py:235-272 |
| factory stop + stop_hook.py | Stop hook; blocks while background_tasks is non-empty; no cap of its own; does not read stop_hook_active; appends to FACTORY_STOP_LOG | p1:factory_cli/stop.py:1-26; factory_cli/stop_hook.py:13-74; plugins/factory/hooks/hooks.json (Stop: `factory stop`, no timeout) | exists-untested; never benched | tests/test_lean.py:279-307 |
| runs.log_event (with session) | same name as gate's, different signature: `(ctx, ticket, session, event, detail)` | p1:factory_cli/runs.py:301 | exists-untested | |
| checks.timeout_seconds | 900 s for each project test or lint command | p1:plugins/factory/defaults.toml:24 | exists-untested | test_lean.py:214 |
| Lean loop and start skills | loop drives the lane; "Do not call factory doctor, factory status, factory intent show, factory tier, factory verify-lock or factory run verdict"; start hands asks to begin | p1:skills/loop/SKILL.md:21-43; skills/start/SKILL.md:4-44 | exists-untested | loop skill total 672 to 569 lines, start 180 to 159 (section 5) |
| AD-9 rewrite | "The blocking gate is factory verify"; "The verifier subagent is a second read a person can ask for. It is not the gate."; reviewer advisory at medium/high only | p1:docs/factory-v2/SPINE.md:213-222 | exists-untested | spec section backed by verify_run.py; contradicts gate:SPINE.md:231 (section 2) |
| Same-harness env | both arms: CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1, BASH_DEFAULT/MAX_TIMEOUT_MS=1500000, FACTORY_STOP_LOG; api.anthropic.com hosts pin; Stop hook merged once | p1:bench/swe-pro/harness.py:12-41, 44-76 | exists-untested | tests in bench/swe-pro/test_swe_pro.py (+15) |
| Baseline gets the Stop hook too | baseline arm installs the same stop_hook.py; stop_hook_fired in bench-meta | p1:bench/swe-pro/arms.py:191-196, 273-275 | exists-untested | |
| Phase 1 runner | 15 tasks, COST_CAP 30.0, PLAUSIBLE_TRIAL_USD 2.0, nft fib check, native amd64 required for the exit | p1:bench/swe-pro/run_phase1.py:9, 34, 37, 96-106, 250-276; results/phase1/ids.txt | exists-untested | code in tree, never run: "has not been started" (p1:docs/RESULTS.md:59-60); "No trial has been started from this repository" (p1:docs/design/phase-1-lean-factory.md:4) |
| Phase 1 exit | cost at most 2x baseline and zero timeouts on 15 tasks | p1:docs/design/phase-1-lean-factory.md:212, 226-234 | spec-only | |
| summarize counts begin/verify/seal | FACTORY_CALL regex extended | p1:bench/swe-pro/summarize.py:146 | exists-untested | |

PR #6 (head 90a9ad7, base chore/phase0-cleanup) is OPEN and CONFLICTING. It has 2 commits and
38 files, and its check run "check" passed (`gh pr view 6`).

### 1d. origin/chore/phase0-cleanup (be5025c; GitHub tip 27c10c8)

| feature | what it does | where | status | evidence |
| --- | --- | --- | --- | --- |
| doc_check.py | links and anchors; TRACKER done rows cite existing files; `check:skills` name lists; the `check:cli` table must equal `factory --help` names and subcommands; budgets FOUNDATIONS <= 400, each SKILL.md <= 120, CLAUDE.md <= 200; version pins | p0:scripts/doc_check.py:8-16, 32-59, 93-326; scripts/check.sh:96-100; tests/test_doc_check.py | exists-untested | runs in check.sh (p0:scripts/check.sh:100); CI check success on PR #5 |
| VERSIONS.md | the only pin file: toy_claude_code=2.1.326, swe_pro_claude_code=2.1.332, swe_pro_model=claude-sonnet-5-5, harbor=0.27.0, toy_node=22.12.0 | p0:docs/factory-v2/VERSIONS.md:9-13 | exists-untested | read by doc_check (p0:scripts/doc_check.py:59) |
| RESULTS.md | index of every recorded comparison, with limits | p0:docs/RESULTS.md:1-89 | measured | it is the record of the three whole-arm results |
| FOUNDATIONS.md + research archive | docs/research/factory-v2/ moved to docs/archive/research/factory-v2/; FOUNDATIONS keeps the binding positions and an archive map | p0:docs/FOUNDATIONS.md:1-169 | spec-only | documentation; FOUNDATIONS budget 400 lines (p0:doc_check.py:58) |
| TEXT-AUDIT + prose cuts | classifies every instruction in plugins/factory; drops unenforced "one command per Bash call" prose | p0:docs/factory-v2/TEXT-AUDIT.md:1-294 | exists-untested | audit doc plus deletions applied to the skills; evidence.md:22 named the prose |
| Phase 1 and Phase 2 drafts | lean factory draft; B4 intent and drift suite (suite, arms, metrics, kill criteria) | p0:docs/design/phase-1-lean-factory.md; docs/design/phase-2-b4-intent-drift.md:1-81 | spec-only | |

PR #5 (head 27c10c8, base dev) is OPEN and MERGEABLE with check success and no review
decision. It shows 36 commits, 970 files, +31173 -144354, because dev (65dd670) is 27 commits
behind c441f3d (`gh pr view 5`). **Inference:** merging PR #5 lands the whole v2 rewrite on dev,
not just the 6 phase-0 commits.

### 1e. origin/feat/factory-v2 (c730c15)

| feature | what it does | where | status | evidence |
| --- | --- | --- | --- | --- |
| Working paper | model, kernel, verification, capture and human, judgment and shipping, evaluation, evidence and roadmap (818 inserted lines) | v2:docs/research/factory-v2/paper/README.md + 01..07 | spec-only | A5 turn control (01-model.md:69); harness mapping (05-judgment-and-shipping.md:103); "There is no Stop hook (A5) and no PostToolUse hook" (07-evidence-and-roadmap.md:24); roadmap item 4 Stop hook (07:40) |

No PR from feat/factory-v2 and no check-runs on c730c15.

## 2. Overlaps and conflicts

### 2a. Files changed on both branches (fact: intersection of `git diff --name-only c441f3d <ref>`)

| pair | shared files | files |
| --- | --- | --- |
| v2 + gate | 0 | none |
| v2 + p0 | 0 | none |
| v2 + p1 (in p1's own commits) | 1 | `docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md` |
| gate + p0 | 3 | `AGENTS.md`, `docs/factory-v2/SPINE.md`, `plugins/factory/agents/verifier.md` |
| gate + p1 (all 8 are in p1's own two commits) | 8 | `AGENTS.md`, `docs/factory-v2/SPINE.md`, `plugins/factory/agents/verifier.md`, `plugins/factory/defaults.toml`, `plugins/factory/factory_cli/cli.py`, `plugins/factory/factory_cli/runs.py`, `plugins/factory/hooks/hooks.json`, `plugins/factory/skills/loop/references/build.md` |
| p0 + p1 | 42 (all of p0) | tautological: p1 contains p0's six commits. p1's own two commits (be5025c..90a9ad7) change 38 files, +2234 -284 |

p0's three newer commits (be5025c..27c10c8) touch AGENTS.md, INSTALL.md, README.md and docs/factory-v2/TRACKER.md (gh compare). p1's own commits touch AGENTS.md and docs/factory-v2/TRACKER.md of those four (`git diff --name-only be5025c 90a9ad7`). **Inference:** those two files are the likely cause of PR #6 being CONFLICTING.

### 2b. Semantic conflicts between gate and p1 (facts with citations; the impact is inference)

1. **Two Stop hooks.** gate adds Stop to `factory gate --hook` with timeout 900. p1 adds Stop to
   `factory stop` with no timeout (both plugins/factory/hooks/hooks.json). gate blocks on a failing
   claimed run (gate:gate.py:115-139). p1 blocks on non-empty background_tasks (p1:stop_hook.py:16-30).
   **Inference:** a merge needs one decision: two entries, or one combined hook.
2. **`runs.log_event` signature.** gate has `log_event(ctx, ticket, event, detail)` with no session
   (gate:runs.py:272). p1 has `log_event(ctx, ticket, session, event, detail)` (p1:runs.py:301). gate.py:129, 133 call the 4-argument form.
   **Inference:** a text merge either fails or breaks one caller.
3. **AREA_NAMES.** gate appends "gate" on one line (gate:cli.py:18). p1 rewrites the tuple across
   several lines (p1:cli.py:18). This is a textual conflict.
4. **Who gives the verdict (AD-9).** gate: "The gate does not replace the verifier (AD-9): it is a
   deterministic floor ... not a verdict" (gate:SPINE.md:231). p1: "The blocking gate is
   `factory verify`" and "The verifier subagent ... is not the gate" (p1:SPINE.md:218, 221). The
   two specs say opposite things.
5. **Shell or no shell.** gate refuses shell tokens and runs argv (gate:cases.py:26, 65-76). p1
   runs examples and checks with `shell=True` (p1:verify_run.py:76-81). An example that p1 accepts
   (for example `# run: cd x && pytest`) gate reports as unchecked or refuses.
6. **Red-first at freeze or at verify.** gate checks the accept cases fail on the current tree at
   freeze (gate:tickets.py:157-184). p1 checks fail-on-base and pass-on-change at verify, on a
   base_sha worktree (p1:verify_run.py:160-190). gate runs only pytest cases with a `# run:` line
   (gate:cases.py:3-6). p1 also runs .sh, .py and executable examples (p1:verify_run.py:131-149).
   **Inference:** both guarantees can coexist, and only gate's catches a self-passing example
   before build.
7. **Timeouts.** gate has [gate] timeout_seconds = 300 (gate:defaults.toml:33). p1 has [checks]
   timeout_seconds = 900 (p1:defaults.toml:24). Both bound the same check commands.
8. **Skill text.** gate's build.md:60 tells the loop to run `factory gate <id>` before verify.
   p1 rewrote the loop around begin/verify/seal and forbids verify-lock, tier and run verdict
   calls (p1:skills/loop/SKILL.md:25-26). Both edit skills/loop/references/build.md and
   agents/verifier.md.

### 2c. Conflicts with p0 and v2

- **gate after p0.** p0's doc_check requires exactly one `check:cli` block whose names equal
  `factory --help` (p0:scripts/doc_check.py:246-280). The block sits at p0:docs/factory-v2/SPINE.md:338-365.
  gate has no such markers. Its `gate` row is at gate:SPINE.md:350.
  **Inference:** after a merge, check.sh fails until the `gate` row sits inside the block.
- **v2 after p0.** p0 moves docs/research/factory-v2/ to docs/archive/research/factory-v2/. The
  paper is new under docs/research/factory-v2/paper/. Its README links `../POSITIONS.md`
  (v2:docs/research/factory-v2/paper/README.md:49), and that file moves under p0.
  **Inference:** doc_check's link check (p0:doc_check.py:93) fails until the paper moves or the link changes.
- **v2 is stale against gate and p1.** v2:07-evidence-and-roadmap.md:24 says there is no Stop
  hook. Both gate and p1 add one. CONTEXT.md also marks paper §9 (L0-L3 approvals) and §15 E2 as
  superseded by the v2.0 goals (G10, G5).
- **Stops versus the no-stops requirement.** CONTEXT.md G10 requires no human stops or approvals mid-flow. Still in code: the base kernel requires "a developer answer before a high-tier build" (base:plugins/factory/factory_cli/runs.py:4-6). p1's high lane sets "lane high: a person approves before build" (p1:begin.py:183). p1's verify parks at high (p1:verify_run.py:337-343). **Inference:** these are the same kind of mid-build stop as paper §9, which CONTEXT.md marks superseded.
- **Numbers.** CONTEXT.md:41 says mean turns "9.5 vs 53.7". Every repo source says 52.5:
  base:bench/swe-pro/results/hard51/summary.md:6; base:docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:9;
  evidence.md:15; p0:docs/RESULTS.md:26. Use 52.5 unless the source of 53.7 is found.

## 3. What each branch needs before it can merge

Facts (gh, 2026-12-04):
- p0: PR #5 to dev is open, MERGEABLE, check success, and has no review.
- p1: PR #6 to chore/phase0-cleanup is open, CONFLICTING, check success.
- gate and v2: no PR, no CI run.

The repo rule is that pull requests target dev (CLAUDE.md, "Pull requests target `dev`"). PR #6 is stacked on p0 instead. dev is 27 commits behind c441f3d.

| branch | needs (fact-based) | needs (inference) |
| --- | --- | --- |
| p0 | Human review of PR #5. Decide whether merge a2b5fd4 belongs: it brings main's publication edits (AGENTS, INSTALL, README, TRACKER) into v2 docs. | Merge first; every other branch must then pass its doc_check. |
| p1 | Rebase onto p0's tip 27c10c8 to clear CONFLICTING. p1's own commits and p0's newer commits both edit AGENTS.md and TRACKER.md (2a). The Phase 1 exit run has never started (p1:docs/RESULTS.md:59-60). It needs a native amd64 host with nft fib (p1:run_phase1.py:96-106, 250-276). | Resolve AD-9 against gate before merging, or the SPINE goes into dev contradicting a branch that may follow. Settle whether Stop fires in -p: p1's exit counts a run where the hook never fires as not met (p1:design:120-123). |
| gate | Open a PR. Rebase onto p0 and put the `gate` row in the check:cli block. Resolve the log_event, AREA_NAMES, hooks.json and defaults.toml conflicts with p1. The open items at gate:SPINE.md:475 are not tested. | Its Stop hook ignores stop_hook_active (only test_gate.py:59 mentions it). Never benched. |
| v2 | Move the paper or fix the `../POSITIONS.md` link. Update 07:24 (no Stop hook) and the superseded §9 and §15 E2. | Docs only, so it can land last at low risk. |

Suggested consolidation order (inference; an open project decision):
1. **p0 (PR #5)**, after deciding on the main merge. It is p1's base, it adds the doc gates
   the others must pass, and CI is green.
2. **One verification design, not two.** Merge p1 (rebased) as the frame: begin/verify/seal and
   the harness changes are what the next measurement needs. Fold gate into it as follows:
   - gate's red-first at freeze and its no-shell pytest floor as options;
   - one `log_event` signature (p1's, which checks the session);
   - one checks timeout;
   - one Stop hook entry that blocks while background_tasks is non-empty or a claimed run in an
     active phase fails the floor, with an explicit cap (section 4).
   If the project prefers gate's doctrine (the verifier subagent stays the verdict), p1's AD-9
   rewrite goes instead.
3. **v2 paper**, moved and updated to match whichever design won.
4. Run the Phase 1 exit (15 tasks) on the merged kernel before any showcase run. No result
   exists for the gate or the lean kernel.

## 4. Stop hook block cap: 3 or 8

There are two counters with different reset rules.

**Platform cap (8), official docs:**
- "Claude Code applies an 8-consecutive-continuation cap: after stop hooks have continued the
  turn eight times in a row, Claude Code overrides the next block and ends the turn. The count of
  consecutive continuations resets each time Claude calls a tool. To raise the cap, set
  CLAUDE_CODE_STOP_HOOK_BLOCK_CAP." (https://code.claude.com/docs/en/hooks)
- "Maximum number of consecutive times a Stop or SubagentStop hook may block the turn from ending
  before Claude Code overrides it and ends the turn anyway (default: 8). Set to 0 to disable the
  cap." (https://code.claude.com/docs/en/env-vars)
- I found no statement on whether Stop fires under `-p` (https://code.claude.com/docs/en/hooks; unverified either way).

**gate's own counter (3):**
- gate:plugins/factory/defaults.toml:37-39: "# The Stop hook blocks at most this many times in a
  row for one run, then lets the / # session end and says why. / max_blocks = 3"
- gate:factory_cli/gate.py:120: `max_blocks = int(config.load(ctx).get("gate", {}).get("max_blocks", 3))`
- gate:gate.py:130-131: "Factory gate: run {ticket} still fails ... after {max_blocks} blocked
  stops; letting the session end. The run is not done."
- gate:SPINE.md:230: "After `gate.max_blocks` blocked stops in a row for one run it lets the
  session end with a `systemMessage` and logs `released: true`; the phase does not change."
- How it counts: trailing `gate` history events with blocked: true (gate:gate.py:80-87). It resets
  on any other history event, such as an advance, a verdict or its own release event
  (gate.py:129 logs `blocked: False`). It does not reset on tool calls.
- The gate branch mentions CLAUDE_CODE_STOP_HOOK_BLOCK_CAP only in inherited handoff text
  (gate:docs/handoff/.../HANDOFF.md:33, round-table.md:33). gate.py, defaults.toml and SPINE do
  not mention it. gate.py never reads stop_hook_active (git grep finds it only in tests/test_gate.py:59).

**What each branch assumes:**

| branch | cap assumed | quote |
| --- | --- | --- |
| base | 8 (no Stop hook in code) | HANDOFF.md:33: "`decision: block` continues the turn (cap 8, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`). Whether Stop fires in `-p` is not documented: test it." round-table.md:33: "cap 8 consecutive blocks (CLAUDE_CODE_STOP_HOOK_BLOCK_CAP)" |
| v2 | 8 | 05-judgment-and-shipping.md:103: "Stop hook with decision:block, cap 8; CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1"; 01-model.md:69: "whether Stop fires in -p is undocumented and must be tested" |
| gate | 3, its own; the platform's 8 is never cited in its code or spec | defaults.toml:39 `max_blocks = 3`; gate.py:120, 128 |
| p0 | 8 | p0:docs/design/phase-1-lean-factory.md:97-98: "The platform caps blocks (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8). Whether Stop fires in `-p` is not documented." |
| p1 | 8, platform only; stop_hook.py has no cap and ignores stop_hook_active | p1:docs/design/phase-1-lean-factory.md:120: "The platform caps blocks (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8)."; p1:bench/swe-pro/harness.py:70: "Add the Stop hook once. A second copy would spend the block cap twice." |

**Inferences:**
- The "releases after 3" that another session reported (CONTEXT.md:48) matches gate's
  `gate.max_blocks`, not the platform. The platform default is 8.
- gate's cap of 3 binds first, because 3 < 8. Tool calls between stops reset the platform count,
  so the platform cap rarely binds for a working agent.
- p1's hook depends only on the platform cap. Its trigger, background_tasks, mostly disappears
  when CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 (p1:harness.py:37). The env-vars page says MCP tasks
  and Monitor still run in the background under that variable
  (https://code.claude.com/docs/en/env-vars).
- harness.py:70's claim that a second copy "would spend the block cap twice" is not supported by
  the docs I read. They count continuations of the turn, not hook invocations. Unverified.
- No branch tests either cap against Claude Code; that needs the isolated runner.

## 5. Size (lines)

Method: `git grep -c -I ''` at each ref (non-empty-file line counts of text files). Plugin files are
classed md, code (.py, .sh, anything under bin/) or data (json, toml and the rest), and split
into shipped and evals/. p0 is measured at be5025c; the 3 newer commits only touch the four
top-level docs.

| group | base c441f3d | v2 c730c15 | gate 291ed0a | p0 be5025c | p1 90a9ad7 |
| --- | --- | --- | --- | --- | --- |
| AGENTS.md / md | 126 | 126 | 126 | 131 | 131 |
| INSTALL.md / md | 107 | 107 | 107 | 110 | 110 |
| README.md / md | 118 | 118 | 118 | 136 | 136 |
| bench/swe-pro / other | 303 | 303 | 303 | 305 | 352 |
| bench/swe-pro / py | 1077 | 1077 | 1077 | 1077 | 1797 |
| bench/tasks / other | 56 | 56 | 56 | 56 | 56 |
| bench/tasks / py | 308 | 308 | 308 | 308 | 308 |
| bench/top / other | 192 | 192 | 192 | 208 | 208 |
| bench/top / py | 668 | 668 | 668 | 668 | 668 |
| docs/FOUNDATIONS.md / md | 0 | 0 | 0 | 174 | 174 |
| docs/RESULTS.md / md | 0 | 0 | 0 | 89 | 93 |
| docs/archive/research / md | 0 | 0 | 0 | 6741 | 6741 |
| docs/design / md | 0 | 0 | 0 | 252 | 324 |
| docs/factory-v2 / md | 1246 | 1246 | 1264 | 1607 | 1619 |
| docs/handoff / md | 4415 | 4417 | 4415 | 4415 | 4415 |
| docs/research/factory-v2 / md | 6741 | 7557 | 6741 | 0 | 0 |
| factory-bugs / evals / md | 69 | 69 | 69 | 69 | 69 |
| factory-bugs / shipped / data | 13 | 13 | 13 | 13 | 13 |
| factory-bugs / shipped / md | 235 | 235 | 235 | 235 | 234 |
| factory-design / evals / code | 95 | 95 | 95 | 95 | 95 |
| factory-design / evals / data | 4 | 4 | 4 | 4 | 4 |
| factory-design / evals / md | 193 | 193 | 193 | 193 | 193 |
| factory-design / shipped / data | 18 | 18 | 18 | 18 | 18 |
| factory-design / shipped / md | 563 | 563 | 563 | 563 | 563 |
| factory-ship / evals / code | 19 | 19 | 19 | 19 | 19 |
| factory-ship / evals / data | 268 | 268 | 268 | 268 | 268 |
| factory-ship / evals / md | 90 | 90 | 90 | 90 | 90 |
| factory-ship / shipped / code | 214 | 214 | 214 | 214 | 214 |
| factory-ship / shipped / data | 13 | 13 | 13 | 13 | 13 |
| factory-ship / shipped / md | 211 | 211 | 211 | 211 | 210 |
| factory / evals / code | 201 | 201 | 201 | 201 | 201 |
| factory / evals / data | 843 | 843 | 843 | 843 | 843 |
| factory / evals / md | 836 | 836 | 836 | 836 | 836 |
| factory / shipped / code | 3272 | 3272 | 3644 | 3272 | 4158 |
| factory / shipped / data | 114 | 114 | 143 | 114 | 127 |
| factory / shipped / md | 2327 | 2327 | 2336 | 2301 | 2182 |
| scripts / other | 107 | 107 | 107 | 115 | 115 |
| scripts / py | 303 | 303 | 303 | 733 | 733 |
| tests / md | 36 | 36 | 36 | 36 | 36 |
| tests / other | 485 | 485 | 485 | 485 | 485 |
| tests / py | 3823 | 3823 | 4106 | 3946 | 4263 |

Component detail (base / gate / p0 / p1):

| component | base | gate | p0 | p1 |
| --- | --- | --- | --- | --- |
| factory-bugs/.claude-plugin | 7 | 7 | 7 | 7 |
| factory-bugs/factory-module.json | 6 | 6 | 6 | 6 |
| factory-bugs/skills/report | 235 | 235 | 235 | 234 |
| factory-design/.claude-plugin | 7 | 7 | 7 | 7 |
| factory-design/factory-module.json | 11 | 11 | 11 | 11 |
| factory-design/references | 201 | 201 | 201 | 201 |
| factory-design/skills/design | 45 | 45 | 45 | 45 |
| factory-design/skills/pattern-judgment | 42 | 42 | 42 | 42 |
| factory-design/skills/refactor | 51 | 51 | 51 | 51 |
| factory-design/skills/smell-audit | 61 | 61 | 61 | 61 |
| factory-design/skills/unslop | 163 | 163 | 163 | 163 |
| factory-ship/.claude-plugin | 7 | 7 | 7 | 7 |
| factory-ship/bin | 214 | 214 | 214 | 214 |
| factory-ship/factory-module.json | 6 | 6 | 6 | 6 |
| factory-ship/skills/check | 211 | 211 | 211 | 210 |
| factory/.claude-plugin | 6 | 6 | 6 | 6 |
| factory/agents | 140 | 141 | 138 | 139 |
| factory/bin | 48 | 48 | 48 | 48 |
| factory/defaults.toml | 59 | 77 | 59 | 62 |
| factory/factory-module.json | 24 | 24 | 24 | 24 |
| factory/factory_cli | 3224 | 3596 | 3224 | 4110 |
| factory/hooks | 25 | 36 | 25 | 35 |
| factory/references | 36 | 36 | 36 | 36 |
| factory/skills/improve | 165 | 165 | 163 | 163 |
| factory/skills/intake | 340 | 344 | 335 | 335 |
| factory/skills/loop | 672 | 675 | 670 | 569 |
| factory/skills/principles | 198 | 198 | 193 | 193 |
| factory/skills/setup | 258 | 259 | 255 | 255 |
| factory/skills/stack | 338 | 338 | 333 | 333 |
| factory/skills/start | 180 | 180 | 178 | 159 |

Notes:
- The factory core ships 3272 lines of code at base: factory_cli 3224 plus bin/factory 48.
  gate adds 372 (gate.py 160, cases.py 155, and edits); p1 adds 886 (begin 228, verify_run 450,
  seal 93, stop 26, stop_hook 78, and edits).
- p1 is the only branch that shrinks plugin markdown: 2327 to 2182 shipped md, with the loop
  skill going from 672 to 569 lines and start from 180 to 159.
- Evals hold 836 md + 843 data + 201 code for factory and are identical on every branch.
- p0's own claim: "The plugin tree is about 200 Markdown files and about 4,500 lines"
  (p0:docs/RESULTS.md:11-12). My count of shipped plugin md at be5025c is
  2301 + 563 + 211 + 235 = 3310 lines (4498 with evals md). The two agree only if the eval
  markdown is counted.

## 6. Open items this note could not settle

- Whether Stop fires under `claude -p` (no doc statement found; gate:SPINE.md:475 and
  p1:design:120-123 both leave it open).
- Whether two Stop hooks that both block on one stop count once or twice against the platform cap.
- Which subcommands the guard actually denied in HARD-51: the raw jobs are not in git
  (p0:docs/RESULTS.md:7-9).
- Where CONTEXT.md's 53.7 turns came from.
