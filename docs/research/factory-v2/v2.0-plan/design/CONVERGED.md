# Software Factory v2.0: converged plan

Status: proposal for owner ruling, 2026-12-04. Authoritative inputs: [decisions/D1.md](decisions/D1.md) to [decisions/D14.md](decisions/D14.md). Supporting: FEATURE-MAP.draft.md, PRINCIPLES-MAP.draft.md, PAPER-CORRECTIONS.draft.md, ../research/*.md, ../CONTEXT.md (its CORRECTIONS block overrides the rest of CONTEXT.md; where §1 of this file or PAPER-CORRECTIONS PC-A1-A7 correct a line in that block, the correction wins). The four architect panels (panel/{proof,throughput,onboarding,minimal}.md) were working drafts and are not committed; cites to them are provenance only, and each decision record restates what it took from them.

**Citation key.** Repository paths are repo-relative. A bare path is on feat/factory-v2 (c730c15). Prefixes: `gate:` = origin/feat/factory-gate (291ed0a), `p1:` = origin/cursor/phase1-lean-factory-8c8c (90a9ad7), `p0:` = origin/chore/phase0-cleanup (be5025c). Design paths are relative to this file. Decision records are cited by section (`D8 §D8.3`) because their line numbers moved between revisions. HANDOFF.md, evidence.md and round-table.md are under docs/handoff/2026-12-03-swe-pro-postmortem/. Paper chapters (README, 01-07) are under docs/research/factory-v2/paper/. Tags: [F] fact with a cite, [I] inference, [U] unverified.

**Id prefixes** (several ids collide across sources). Paper: A1-A8 assumptions, T1-T13 theorems (no T5), X1-X8 escalation triggers. D7's implicit-requirement catalogue items are written cat-A1..cat-X5, because they reuse the letters A-E and X. D7 itself writes most of them bare ("A1", "B2", "X4"; only cat-D1..cat-D3 carry the prefix there), so every catalogue id copied from D7 into this file gets the prefix. D14's parallel lanes are PL1-PL6. L0-L4 are D1's recall layers only, and lanes A/B/C/L are merge lanes (§3.0). GitHub probe ids carry their decision (D9-GH1, D1-E7). SPINE amendments (D11 §3) are SA0-SA7 (tier A) and SB1-SB18 (tier B). Owner rulings in this file are OR-n; ruling k of decision n is Dn-Rk. Empirical questions are Dn-Qk. PAPER-CORRECTIONS rows are PC-A/B/C/D/E/N (its D rows are not decisions). PC-G rows are proposed in §14 of this file and are not yet in PAPER-CORRECTIONS.draft.md. Steps, rulings and rows marked [I, added here] come from the completeness pass (§16), not from a decision record. Showcase kills are K-E2-n; B4 kills are K-HO-n. The bench suite "B4" is never shortened to an amendment id.

## 0. Thesis and what a developer gets on install

v2.0 is a Claude Code plugin (`plugins/factory`) with a kernel CLI (`plugins/factory/bin/factory`), a runner (`factory drive`) and one required CI check (`factory ci`). Together they turn criteria a human approves up front into merged PRs, with no stop after the build starts. Its bet against plain Claude Code and against pstack is two things. The first is **persistent intent**: a per-event ledger of criteria, implicit requirements and principles, recalled from files by id and never from vectors. The second is **enforcement in code**. The only verdict is a deterministic check that runs every active frozen case on the landed tree. Every blocking check has a witness that it can fail. The agent identity cannot approve or bypass. All of this costs close to zero ceremony: a Tier 1 median of at most 4 kernel calls per PR. HARD-51 measured the v1 loop at no gain for 3.60x the cost (36/46 vs 38/46 resolved, McNemar p=1.0; F2). So v2.0 claims nothing until its gates pass, in order: Phase 1 exit, the driver smoke, the showcase, then B4.

On install a developer gets six things:
- **`/factory:setup`.** It profiles the remote default branch, holds an uncapped interview with detected defaults, proves each verification recipe against the project's real environment, and opens one additive setup PR.
- **`factory criteria`.** It settles tickets with accept and reject cases, implicit-requirement items and `may_change_tests` globs, approved per epic.
- **A build surface of four agent verbs.** These are `verify`, `show`, `note` and `park`, plus `begin`/`seal` when attended. Three hooks support them.
- **`factory ci`** as the merge gate.
- **`factory drive`** for unattended tickets. Once gated, wake on GitHub events is added.
- **A daily digest** as the audit.

## 1. Corrections to recorded facts

These override the paper, the handoff and the research notes wherever they disagree. Row-level corrections are in PAPER-CORRECTIONS.draft.md, and §14 lists them.

| Id | Recorded claim | Corrected fact | Source |
|---|---|---|---|
| F1 | Factory turns 52.5 or 53.7; ratio 5.7x; 4 timeouts | 52.5 = 2415/46 with element-web's null counted as 0 (summarize.py:188). 53.7 = 2415/45 (median 56). Baseline mean 9.5 (447/47 or 439/46; median 7). Ratio 5.6x. The two trials with no turn data were element-web NonZeroAgentExitCodeError (valid, r1) and qutebrowser CancelledError (invalid), not timeouts. "4 timeouts" stands: 4 factory trials ended in AgentTimeoutError (baseline 0 agent timeouts; 1 VerifierTimeoutError on an invalid baseline trial), and neither trial without a turn count is among them | bench/swe-pro/results/hard51/summary.md:6; PAPER-CORRECTIONS PC-A28, PC-N1, PC-N5 |
| F2 | Cost "$7.84 vs $28.19" read as per trial | These are arm totals over 46 valid trials each. The factory total is a lower bound, because element-web's cost is missing. Per valid trial $0.170 vs $0.613 ($0.627 over the 45 factory trials that recorded a cost). Per resolved task $0.206 vs $0.783. Ratio 3.60x. ($0.169 = $7.95/47.) | CONTEXT.md corrections; PAPER-CORRECTIONS PC-A3, PC-A28, PC-N5, PC-N10, PC-E8 |
| F3 | ansible-de5858 was a grader artefact | Factory r0, baseline r1. pytest 10 failed / 49 passed; the grader shows 49/58 (9 "missing" from truncated ids). The factory used `C.GALAXY_CACHE_DIR`. Baseline and gold used `C.config.get_config_value('GALAXY_CACHE_DIR')`, and the fixture monkeypatches `_base_defs`. This was a config seam the builder missed | HANDOFF.md:26 and evidence.md:26 are wrong; PAPER-CORRECTIONS PC-A23-A25, PC-A29 |
| F4 | Factory edits tests less | Test-path edits: factory 23/47, baseline 13/47 (14 counting packages/testing/index.ts), by regex. 92/94 trials have regrade logs. The reset script restored test paths before grading, so those edits were invisible to the grade. packages/testing/index.ts was not reset | PAPER-CORRECTIONS PC-E1 |
| F5 | Verify covers cross-ticket regression | No branch runs other tickets' cases: gate:plugins/factory/factory_cli/gate.py:49-59; p1:plugins/factory/factory_cli/verify_run.py:178-199; HEAD verifier.md:30-37. origin/dev and main have no factory_cli | D3 §5 |
| F6 | JSONL with `merge=union` merges without conflicts | Concurrent appends to one JSONL file conflict under git's default merge (a local repro on git 2.54.0, ../research/memory-files.md:19). With `*.jsonl merge=union` in .gitattributes the same two appends merge locally with no conflict and both lines kept (local repro on git 2.54.0, 2026-12-04, run for this table and not recorded elsewhere). That GitHub's server-side merge ignores it is secondhand: community reports and a quoted GitHub Support reply (community discussion 9288; kubernetes PR 70576, read as search-result summaries), with no docs.github.com page [U, secondhand]. The design does not depend on it: use one file per event | paper 02-kernel.md:44, :89 (PC-A17, PC-A19); D1 §1; ../research/memory-files.md:19, :20, :512 |
| F7 | The Stop hook releases after 3 blocks | 3 is the gate branch's own counter (gate:plugins/factory/defaults.toml:37-39; gate.py:79-86, :120, :127-131). The platform cap is 8 consecutive continuations, reset by each tool call; `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it, and 0 disables it | code.claude.com/docs/en/hooks.md#stop |
| F8 | `-p` does not wait for background work | `-p` waits up to `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` (600000 default, 0 = indefinite). A background command from the main conversation holds the run past the ceiling. Pending self-paced /loop wakeups run past it only when the prompt is passed as text, not with `--input-format stream-json`; drive passes a text prompt (with `--output-format stream-json`), so this applies to drive, which removes ScheduleWakeup and CronCreate from the session (D8-Q17). Monitor times out at 5 min. Hooks run in `-p` unless `--bare`. Whether Stop fires in `-p` is [U] | code.claude.com/docs/en/headless.md |
| F9 | pstack is Cursor-only | It installs via `/plugin marketplace add cursor/plugins` then `/plugin install pstack@cursor-plugins`, from harness/pstack/claude-code. The tree drops 26 paths by the feature map's count (FEATURE-MAP.draft.md:295), among them automations/ and assets/, and keeps 60 skills and 2 agents. No Automations, Bugbot, cloud agents or PR tool; Gemini roles run on the session model | ../research/pstack.md (tree: :190); FEATURE-MAP.draft.md:295 |
| F10 | The loop "usually finishes" | Phase `done` was reached in 2/47 trials (ansible-de5858 r0, openlibrary-322d7a46 r1). Last phase: verify 29, build 5, none 5, report 4, parked 2, done 2. This comes from a classify.py regex, not kernel state | PAPER-CORRECTIONS PC-N7, PC-D2 |
| F11 | Intent ids are collision-free | Ids are `I<max+1>` (plugins/factory/factory_cli/intent.py:82-84). The version is the line count (SPINE.md:152; intent.py:68-70). Locks are git-ignored (SPINE.md:125; .gitignore:22-23; setup.py:19); claims are in claims.py:1-31. "Per checkout" is [I] | D1 §2 |
| F12 | Three mid-build stop sites | Four: runs.py:188-191 `approval_required`; p1:begin.py:183 (lane high); p1:verify_run.py:337-343 and :367-372 (verify park); p1:plugins/factory/factory_cli/runs.py:255-258 (the park on an `environment` or `mismatch` outcome). p1:verify_run.py:311-319 only maps evidence to those two outcomes. The fact-check confirmed the first three sites; the fourth is D11's, re-read with git show for this file | D11 §1 rows 8 and 10; D11 §Verification issue 8 |
| F13 | `GITHUB_TOKEN` can drive the loop | Its events start no workflow runs except workflow_dispatch and repository_dispatch. Runs for PR opened/synchronize/reopened are created awaiting approval. A check_run or check_suite whose suite GitHub Actions created "does not trigger workflows" (GitHub's events-that-trigger-workflows text, quoted in ../research/intake-webhooks.md:91). Nothing found says the webhooks themselves are suppressed, so whether an App receives them for Actions suites is [U]; CONTEXT.md's "do not fire" is looser than its source. v2.0 does not depend on either: CI failures arrive through workflow_run. There is no automatic webhook redelivery (manual redelivery for 3 days). Use an App token or PAT | ../research/intake-webhooks.md; D8 §D8.9 |
| F14 | The plugin can ship settings, permissions or env | The manifest has no settings, permissions or env key. A plugin ships skills, commands, agents (their permissionMode, hooks and mcpServers are ignored), hooks, mcpServers, lspServers, outputStyles, workflows, experimental themes/monitors/evals, channels, userConfig and bin/. A plugin-root settings.json is [U] | ../research/claude-code-24x7.md:76-78; D6-Q5 |

Facts unchanged and binding. HARD-51 resolved 38/46 (baseline) vs 36/46 (factory). 43% of factory tool calls were ceremony, and the first edit came at median call 33 vs 4 (HANDOFF.md; D10 §Why). The Phase 1 exit has not run. No pstack data exists.

## 2. Principles (v2.0 list)

Source: [D13 §1](decisions/D13.md). At most 12 rows. No build session reads this list; enforcement does the work (D13 §5). Evidence scale (D13 §2): measured-for (no row has it yet), measured-against (a measurement against the old design motivated the row), external, unit-tested, untested.

| FP | Principle | Decision it changed | Rests on | Enforcement [status] | Evidence |
|---|---|---|---|---|---|
| FP0 | Prove it, don't claim it | D14 kills; D12 reporting; D10 default-stack membership | P5, filter | registry check scripts/doc_check.py [planned D13]; summarize.py [HEAD, partial] | measured-against (202 md files with no behavioural evidence; 52.5 vs 53.7, F1) |
| FP1 | Intent lives in files | D1 per-event ledger replaces JSONL, `I<max+1>` and INTENT.md | A3, T12, M5, T7 | `factory ci` C1/C2/C3 [planned D1]; CODEOWNERS; guard tests/test_guard.py:71 [HEAD], defence only | measured-against (F6, F11) |
| FP2 | Ask before, never during | D5 deletes tier-high and the four mid-build stops (F12) | A8, X1-X8, P5 | next.py:20, :72-73, tests/test_next.py:52 [HEAD]; typed parks tests/test_runs.py:229 [HEAD]; no approval state [planned D5, D10] | measured-against. Exceptions: attended `factory next`; A1 unmet (FP5 outranks FP2) |
| FP3 | Nothing gates that cannot fail | D2 freeze refuses a case that already passes, and refuses `case_duplicate` | A4, T2, A7, A2 | red-first gate:tests/test_gate.py:64, :80, :98, :106; p1:tests/test_lean.py:118; `witness()` and `prove --mutant` [planned D2, D7] | unit-tested on branches; external arXiv 2612.02421 (85.8% vs 50.0%, read as a direction only) |
| FP4 | The builder never grades itself | D3 stops intake from writing examples in the implementing context; D10 deletes the verifier as verdict | A6, T11, T13 | `criteria_ref` digest and oracle ranks [planned D3] | measured-against, one trial (F3). Exception: `[oracle].self_scopes` |
| FP5 | Only deterministic, server-side gates block; models advise | D4 makes `factory ci` the verdict | A1, a1g (panel-added, not in the paper; PC-G2), A2, T6, T10 | App-pinned required check [planned D4, D6] | measured-against (the verifier approved F3's patch; done 2/47, F10). Knobs: `a1: unmet` means attested or advisory; calibrated judge off by default (D4-R2) |
| FP6 | Claude Code carries liveness and cost, never safety | D8 outer drive; the Stop hook checks nothing and has a 10 s timeout; D10 deletes verify-in-Stop | A5 (amended; PC-G1, not yet in the paper), M2, T3, T10 | runs.py:247-254, tests/test_runs.py:210, tests/test_setup.py:103 [HEAD]; p1:tests/test_lean.py:279, :288; runner env [planned D8] | measured-against (resumes 33/47 vs 9/47; 4 factory timeouts, PC-N5; sessions ended with work running; 31-min cold build) |
| FP7 | No silent drift | D3 runs every active frozen case in the merge group (F5) | T1, T4, T8, A3, A8 | plugins/factory/factory_cli/tickets.py:170 [HEAD, ticket-scoped only]; regression set [planned D3] | measured-against (F4, F5). D3's trigger is expected within month 1; after it, T8 selection plus nightly (T1 weakens to about 24 h detection) |
| FP8 | Rules and implicit requirements compile to checks | D7 compiles catalogue items to zero-call checks; must-ask items become criteria-time cases | A4, T9, T6 | skill_lint [HEAD partial]; C6 [planned]; `factory drift` [planned D10]; p0 doc_check | measured-against (a one-command rule written in prose was ignored; 22 of 36 agent-facing plugin Markdown files (evals/ excluded) never opened in HARD-51, §3.9a) |
| FP9 | Constrain states, not paths | D10 deletes run advance, tier, freeze and verify-lock as agent verbs, and deletes the loop and start skills | filter, M3, M4, M6, T6, T7 | P1-P5 ceremony classifier [planned D10]; context.py:22 (not wired) | measured-against (43% ceremony; 5.6x turns; 3.60x cost; 36/46 vs 38/46) |
| FP10 | Untrusted text is data | D2 argv-only execution; D8 makes zero model calls on untrusted events; hash pin [planned amendment] | A8, a1g (PC-G2); GitHub security hardening guide | gate:tests/test_gate.py:169; TRACKER E6 case [planned D8] | unit-tested (gate branch only) |
| FP11 | Verification is an environment the project owns, proven before it gates | D4 rule 4 (recipes proven at setup); D6 Stage 4 and ticket 0 | A7, A6, A4, T2 | recipe proof as a D2 witness; Doctor; weekly `factory doctor --verifiers`; `factory setup --verify` [planned D4, D6] | measured-against (in-session 31-min build) |

The old nine principles (docs/factory-v2/PRINCIPLES.md) map as follows (D13 §3):
- §1 → FP1, FP7
- §2 → FP9, FP5
- §3 → FP0
- §4 → a constraint, not a principle (D13-R4)
- §5 → FP1, FP9
- §6 → the OP3 header plus FP6 (D13-R3)
- §7 → FP2
- §8 → FP8, FP1
- §9 → reframed (D13-R2)

pstack's 24 principle skills are not shipped. D13 §4 maps each one to an FP row or drops it. PRINCIPLES.md becomes a marked table that scripts/doc_check.py checks with 7 rules (D13 §5; §8 step 12d). The plugin's references/principles.md is cut to 2,000 bytes or less. Throughput is a target, not a principle row (D13-R8).

## 3. The v2.0 loop end to end

### 3.0 Vocabulary (one meaning per term)

| Term | Values | Meaning | Defined in |
|---|---|---|---|
| host | A, B (B0, B1) | A = one GitHub Actions workflow run per ticket (default where Actions is billable). B = an owned Linux host running drive from a timer. B0 = host B with no server-side required check: `a1` unmet, attested, intake by poll, wake off. B1 = host B plus a factory-ci App check that branch protection pins: `a1` met without Actions billing (proposed; plan availability [U] D8-Q18) | D8 §D8.1, D8-R1 |
| merge mode | Q, R, L | Q = native merge queue. R = required checks plus "up to date", serial lander. L = local gate on host B, `a1` unmet | D1 §4, D5 §10 |
| lane | A, B, C, L | Throughput lanes. A native queue, B vendor queue, C serial lander, L host-B lander (attested) | D9 §1 |
| assurance | verified, attested, advisory | verified = server-side required check under `a1`. attested = local gate, `a1` unmet (D8's `assurance: local` is the same label). advisory = `a1g` unmet, a human merges | D4 §Decision 7, D6 Stage 0 |
| a1g / a1 | met, unmet, unknown | a1g = gate integrity (CODEOWNERS on gate config, runner not a bypass actor, owner or admin). a1 = required checks including `factory-verify` actually run. unknown counts as unmet | D6 Stage 0 |
| l1 / c0 | met / isolated | l1 = deploy-trigger refs reject the build credential. c0 = the session holds no human GitHub credential | D5 §12 |
| oracle | human, differential, prior, self, judge | rank order of where a frozen case's truth comes from | D3 §1 |
| ceremony tier | 1, 2 | Tier 1 = kernel calls per PR (budgeted). Tier 2 = all overhead, reported. Distinct from the risk tier (computed in CI, selects assurance; D5 §2), the check tier (fast/full; D4, D7 §4) and the API spend tier (Scale/Build; D9-R5) | D10 §1 |

### 3.1 Setup and elicitation (once per product repository)

- **Stage 0, preflight** (0 questions). Reads a temporary worktree at `origin/<default>`, never the working tree. Detects namespace collisions with any in-house factory. Records secret file names only and adds them to the guard's deny list. Records `ci`, `timer`, `runner`, `a1g` and `a1` as met/unmet/unknown, and `l1`, `c0` and `merge_queue` beside them (D6 Stage 0; D5 §12).
- **Stage 1, inference** (0 questions). `factory scan <kind>` runs first. Then at most 5 read-only, fresh-context subagents return JSON with `ref_sha` and a `path:line` per value. This is Pocock's rule "Finding facts is your job, never the user's" (../research/pocock.md:92; D6 Stage 1): nothing the repo can answer is asked. Each inferred command is stored as a pointer to where the repo defines it.
- **Stage 2, drafts** (0 questions). Profile, check files, recipes and the static reachability pre-check. Mutants of at most 10 lines per check (D2 §Decision).
- **Stage 3, interview.** Pocock's grill-me interview, through its `grilling` primitive: frontier rounds of at most 4 numbered prompts, each with lettered options, a "why this matters" line, the `path:line` evidence and a recommended answer worded so "yes" accepts it, with the frontier recomputed after each round (../research/pocock.md:81-92; D6 Stage 3). Plain text, never the AskUserQuestion picker. Rounds continue until the frontier is empty; uncapped (D6-R1). Unlike grill-me, which writes nothing (pocock.md:103), every settled answer becomes a ledger event. Anti-passivity: the sign-off records how many recommendations the owner changed in each round, and any round with zero changes is flagged in the first digest (pocock.md:111-112; D6 Stage 3). Expect 16-24 prompts in 4-6 rounds, 45-90 min on a monorepo [I]. The merge path and `a1` come first. An unanswered prompt keeps the conservative default with `status = "ask"`. A must-ask implicit item that stays unanswered never blocks, but its inferred scope is held (D7 §8).
- **Stage 4, prove.** A detached, resumable kernel job, run by the host-B timer or the human's own terminal, never by a Claude tool call (D6 rule 1; FP6). Each recipe and check needs a witness (D2 §Decision; FP3, FP11). If nothing proves, setup files **ticket 0, "build verification"**, and unattended runs accept only that ticket.
- **Stage 5, setup PR and sign-off.** One additive PR per product repository. It carries `.factory/`, the `.claude/settings.json` diff, CODEOWNERS lines and the workflow files. Per developer, `.claude/settings.local.json` gets `FACTORY_ATTENDED=1`, `BASH_DEFAULT_TIMEOUT_MS` and `BASH_MAX_TIMEOUT_MS`; a plugin cannot ship env (F14; D11 §Errata).
- **Components.** Skill `factory:setup` (D10 keeps it; human-invoked). Kernel `factory setup`, `setup prove`, `setup --verify` and `scan`. Subagents in Stage 1 only. Two GitHub Apps (build, factory-ci), plus a drafter App for prior oracles (D8-R2, D3 §8).

### 3.2 Criteria and the implicit profile

- **Ticket.** Each ticket is `.factory/tickets/<id>/`, holding:
  - `ticket.md` frontmatter: `kind`, `serves`, `touches`, `may_change_tests`, `interfaces`;
  - `examples.lock` (with `covers`) and `cases.json` (status only).
  Each case has exactly one oracle source, ranked human > differential > prior > self > judge (D3 §1). `factory ci` derives the source from git and the GitHub API, never from what the agent says.
- **Approval digest.** `criteria_ref` = sha256(canonical frontmatter, `examples.lock`). The epic digest hashes the sorted ticket digests. Approval is one of:
  - a criteria PR approved by an `[authority]` login (from `.factory/env.toml` on base);
  - a comment `/factory approve digest:<sha256>`.
  Batch approval per epic follows a displayed sample of about 3 cases. Must-ask and X4 cases are always displayed in full (D3 §1).
- **Who drafts.** A CI-hosted drafter App, which never sees a build transcript, drafts into `draft/`. Its cases count as `prior` only where the credential condition holds; in mode L they count as `self` (D3 §1, §8). Owner ruling D3-Ra makes the feature oracle "CI drafter plus per-epic hash approval".
- **Implicit profile** (D7 §2). One `implicit` event per catalogue item revision. Fields: `status on|off|ask`, `class D|H->D|J|H`, `mode gate|ratchet|report`, `judge`. The runnable spec is in `.factory/checks/<slug>.toml` and the proofs in `.factory/proofs/`, all code-owned and read from base. Each item takes one stance:
  - default-on: cat-E1, cat-E2, cat-E3 (lint part), cat-E4, cat-E6-E8, cat-E10, cat-E11, cat-E12 (static), cat-C1, cat-B4, cat-X1, cat-X3, cat-X5;
  - detect-then-confirm: cat-B1-B3, cat-C2, cat-D1, cat-E5, cat-X2, cat-X4;
  - must-ask: cat-A1-A3, cat-C3, cat-C4, cat-D2, cat-D3, cat-E9.
- **Blocking modes.** A gate or ratchet item blocks only with an able-to-fail proof (`factory prove --mutant`). Without one it reports. Ratchets are computed per (rule, symbol) against base, never stored. Waivers are code-owned `control` events with an expiry (D7 §3-4).
- **Test changes.** `may_change_tests` globs are set at criteria time. A mid-build need to change tests is an X3 park (D7-Ra), which closes the F4 hole.
- **Components.** Kernel `factory criteria` (human verb), `freeze` (runner/CI only), `profile` and `prove`. Skill: one criteria skill for the attended interview. CI: the drafter workflow. Ledger dirs: `criterion` and `implicit`.

### 3.2a Implicit work and slop: Vineer's twelve words, compiled (D7 §9)

Slop is code that meets the literal ask and breaks an implicit requirement (CONTEXT.md). Each of the twelve words in Vineer's post names one such requirement, and D7 §9 compiles each to a catalogue item with a stance, a check that costs 0 agent calls (it runs inside the existing `factory verify` call and in `factory ci`) and a mode. The words are secondhand (CONTEXT.md; ../research/implicit-slop.md:33). The item mapping is the research note's, with D7's correction that Guard clause is cat-B4, not cat-E9 (cat-E9, silent fallbacks, stays must-ask). Ids carry the cat- prefix here; D7 writes them bare except cat-D1..cat-D3 (see Id prefixes, above).

| Word | Catalogue item | Stance | Zero-call check | Mode |
|---|---|---|---|---|
| Idempotent | cat-A1 | must ask | criteria-time twice-call or property case on the named operations and key | gate (as a case) |
| Invariant | cat-D2 | must ask | criteria-time cases, seeded from the repository's invariant commit trailers where they exist | gate (as a case) |
| Tracer bullet | cat-D3 | must ask | the recipe's Launch and Drive as a case; `factory next` orders an epic's first ticket to carry a live-oracle example; unreachable new code via cat-E1 | gate (case) plus scheduling |
| Deep module | cat-B1 | detect, confirm | confirmed layer contracts (import rules); one-caller and pure-forwarder ratchet | ratchet |
| Seam | cat-B2 (+cat-X4) | detect, confirm | an accessor ratchet: new code reads config, clock and HTTP through the confirmed accessor, not module constants; plus a suite run with HOME and temp sandboxed and the network off | ratchet (accessor); report (sandbox run) until proven |
| Guard clause | cat-B4 | default-on | nesting-depth ratchet per symbol; no-unnecessary-condition where the type checker supports it | ratchet |
| Blast radius | cat-C1 | default-on | out-of-`touches` paths recorded; each expansion needs a feature-map or differential oracle; protected paths via D5 | report, plus gate (D7 §7: protected paths and D5 classes, unnamed D9 hotspots, held must-ask scopes; an expansion with no qualifying oracle parks as X2) |
| Feature flag | cat-C3 | must ask | flag-registry check when the project uses flags | ratchet |
| Backoff with jitter | cat-A3 | must ask | criteria-time case for the cap and Retry-After; only the retry helper imports the sleep or clock seam | gate (case); ratchet (import rule) |
| Golden test | cat-C2 | detect, confirm | golden differential on the confirmed surfaces | gate on refactor tickets |
| Single source of truth | cat-B3 | detect, confirm | grep rule for the confirmed canonical sources; clone ratchet (cat-E2) | ratchet |
| Property-based test | cat-D1 | detect, confirm | property cases at criteria time on confirmed targets | gate (as a case) |

Seam is exactly the F3 failure: on ansible-de5858 the builder read `C.GALAXY_CACHE_DIR` where the fixture patches the config accessor. What a check cannot decide (depth itself, "uses the existing seam?", jitter quality) goes to a report-only judge residue (D7 §9, last column). Every gate or ratchet row blocks only with an able-to-fail proof (§3.2, Blocking modes).

### 3.3 Ready queue

- **Ready rule** (D8 §D8.7). The kernel enforces it when drive admits a ticket and when `factory next` picks one, with no model involved. A ticket is ready only when all five hold:
  1. Its criteria are settled by a D3 oracle source, re-derived from git and the API at admission. Outsider text, an agent-only repro or a model classification never settles criteria.
  2. The D2 witness holds: every pending case is red at main's current head. Build re-checks this before the first session.
  3. No open must-ask item touches its scope.
  4. Its criteria hash is recorded. Any edit after the freeze makes it not ready again.
  5. No stop for a person is left inside the build. Pre-authorizations are checked at admission (D5).
- **Pending cases** (D3 §3).
  - Criteria PRs are batched, one per epic or per hourly signal batch, and the drafter App opens them (F13).
  - Their cases enter `cases.json` as `pending`, so they never redden the regression set. C-lock allows `pending` → `active` only in the implementing PR, once the cases pass at head.
  - Each `new` case declares `expect_fail`: `assertion` by default, or `missing-interface`, limited to the names in `interfaces:`.
  - A frozen case found wrong during a build parks the ticket as X3, and the runner takes the next ticket.
- **Claims.** Admit takes the D9 claim on `refs/factory/claims/<ticket>`, server-side (D9 §6). Atomicity is [U] D9-GH1. Claims replace git-ignored local locks (F11).
- **Stock targets** at 10k/month: at least 222 ready tickets before a 16 h night and at least 889 before a 64 h weekend (D9 §0). The ready queue, not the build, limits throughput. Parked tickets follow L = 333 × p × W_answer: about 8 at p = 5% and W_answer of half a day (D5 §8).
- **Components.** Kernel: drive's admit role, and `factory next` when attended. CI: the drafter App's criteria PRs. State: the `factory/state` branch for parks and signals (D1 §5).

### 3.4 Build

- **Unattended** (D8 §D8.2). `factory drive` claims a ticket, prepares a worktree, writes the brief, and runs `claude -p`. The runner env sets `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, `BASH_DEFAULT_TIMEOUT_MS=600000`, `BASH_MAX_TIMEOUT_MS=600000` and `FACTORY_DRIVE=1`, with `--max-budget-usd` and dontAsk permissions. drive owns the claim, the attempt count, verification after exit, the push and the PR. A fresh session runs per attempt, at most 3 sessions per ticket. `--resume` is opt-in after D8-Q3.
- **Attended.** `factory begin <ticket>` claims and prints the brief, then `factory seal` verifies and commits. Both are idempotent (D10 §2).
- **Agent verbs.** `verify`, `show <id>`, `note` and `park <type>`. A park is typed (X1-X8) and parks the ticket, never the pipeline (D5 §7-8). No approval state exists anywhere (D5 §2).
- **Hooks** (D10 §4). Exactly three:
  - SessionStart runs `factory status --hook`, which emits recall as additionalContext of at most 8,000 bytes.
  - PreToolUse guard: protected paths, `.factory/checks/**`, force-push, admin-merge, and secret-named files.
  - Stop, one entry with a 10 s timeout. It blocks only under `FACTORY_ATTENDED=1`, on subagent/workflow background tasks (at most 3) or an unsealed claim (at most 3, then it releases, appends `released` and spends an attempt). Under `FACTORY_DRIVE=1` it only logs. `stop_hook.py` stays stdlib-only (D11 §1 row 5, §1a).
- **Skills.** `factory:build` of 40 lines or less. The loop, start, improve, principles and stack skills are not in the default install (D10 §6).
- **Agents.** No verifier subagent. A reviewer is optional and advisory, off by default (D4 §Decision; D12-R6).

### 3.5 Verify in any environment

- **Recipes.** `.factory/recipes/<app>.toml` (launch, doctor, drive, evidence, cleanup; pstack's verification-skill shape, ../research/pstack.md:277-293) are proven at setup (FP11; D4 rule 4). The environments are unit tests, API calls against a live instance (a local process or a Docker container), Playwright, and computer use.
- **Where live environments run.** Under drive, build runs the recipe's Launch and Doctor before the session and Cleanup after it, outside the sandboxed session, Docker steps included, and passes the endpoint in the brief (D8 §D8.2 steps 4 and 10; D8 §D8.4 layer 5). The session itself cannot start containers or reach the Docker socket. Checks that need host services or Docker run in drive's post-exit verify, and their output reaches the next attempt (D8 Dissent, fourth secondary). Whether the session reaches the endpoint through the sandbox proxy, and whether Playwright runs inside the sandbox, are [U] (D8-Q14); if not, the session runs unit tests only. Whether build runs inside a job container as a non-root user with the recipe's Docker steps working is [U] (D8-Q15). D12-R8's "no Docker" is a showcase-only rule for the arms' sandboxes, not a v2.0 limit.
- **Computer use** is J-class: nightly and report-only, never a gate (D4 §Decision 4c; D4 Rejected alternative 8). Whether it runs in `-p` or CI is [U] (D4-Q8).
- **Execution.** argv only. `.sh` becomes `["sh", path]`, and `sh|bash|zsh|dash -c` is refused (D11 §1; D2 §Decision; FP10). Children run with stdin=/dev/null, a new session and a process-group kill on timeout.
- **Witness.** `new` cases must fail on base with the declared failure kind. `keep` is for refactors (old==new). `check` is a new argv with its own globs and needs 2 evidence records (D2; D11 §1 row 2; D1 §1).
- **Results.** PASS, FAIL, INCONCLUSIVE and FLAKY, with INCONCLUSIVE routed by cause:
  - a base timeout, no tests or env fault gets one CI re-run, then an X5 park as `base_unrunnable`;
  - a head timeout is a failed attempt;
  - an `environment` result goes to doctor: X6 park if doctor fails, otherwise a fail;
  - `mismatch` is a fail (D2-R; D11 §1 row 10).
- **Timeouts, decided here (OR-2).**
  - Per case: 300 s default, 900 s cap, in drive's post-exit verify and in CI only.
  - Per check command: 900 s.
  - In-session `seal`/`verify` under drive: a 540 s internal budget below the 600 s Bash timeout, ending in exit 75 "inconclusive: deferred to the gate". Inconclusive is never a pass.
  - Attended in-session calls: a 100 s wall budget.
  - D11's 60 s per example is superseded: no measurement supports either value, and 300 s keeps long API and browser cases runnable (D2-Q4; D4 §Decision 9).
- **Flakes.** A failing case is re-run once to confirm. A flaky case is quarantined under the standing grant `quarantine.flake` as a signed factory-ci record, and it carries "T1 suspended". It is never retried into passing (D9 §3; D9-R2).
- **Components.** Kernel: `factory verify` (agent, foreground), `seal`, `prove` and `doctor`. drive's build role runs the post-exit verify. CI: `factory ci` re-runs everything on the merge-group tree. Recipes and proofs live in `.factory/recipes/` and `.factory/proofs/`. No subagent and no hook takes part.

### 3.6 Merge (per mode)

`factory ci` is the only verdict (D4-R1, which amends AD-9). It is read-only. It checks:
- ledger C1 append-only, C2 ids/fold, C3 authority, C6 `enforced_by`;
- `examples.lock` and `criteria_ref`, the oracle minimums (C-ind) and `may_change_tests`;
- every active frozen case project-wide, run on the merge-group tree (T1; D3 §5);
- the D7 gates and ratchets.

It writes signed evidence to the `factory-evidence` branch (`by-tree/<tree>.json`). The check is pinned to the factory-ci App (D4; D6; GH6).

| Mode (findings) | Who merges | Assurance | Wake |
|---|---|---|---|
| Q (a1g, a1 met, native queue) | merge queue, when every required check passes and no class is unpinned | verified | allowed after its gates (§3.7) |
| R (a1g, a1 met, no queue) | serial lander with `--match-head-commit` (lane C) | verified | allowed after its gates |
| L (a1g met, a1 unmet) | **OR-1** | attested ("A1 unmet; T1 does not hold") | off by default; D8-R5 override |
| a1g unmet | a human merges PRs the runner opens | advisory | off |

**OR-1, recommended landing for mode L.** Take D4-R3's default (attested auto-merge outside high-blast scopes on host B), gated by D5's Alternative F′ preconditions:
- E-D5-6's semantic-irreversible plants pass;
- `l1: met` and `c0: isolated`;
- every action in the ticket is "agent may";
- the factory-ci identity merges, never the drive identity or the owner's.

High-blast PRs park for batched approval. The attested revert rate is tracked separately, and above the owner's threshold auto-merge halts for that scope (D4 §Decision 8). **Wake is a sub-conflict.** D4-R3's default turns wake on behind D8's gates, but D8 (R1, R5) keeps wake off under `a1` unmet. Recommended: keep wake off until host B1 makes `a1` met, or until an explicit D8-R5 override. Until all preconditions are met, D5-R4's park-all default applies. This reconciles D4, D9 and D13-R6, which favour auto-merge, with D5 and D6, which favour park-all; §12 states the alternative. Promotion to production and deploys stay owner-only in every mode (D5-R3).

After merge (D9 §2):
- **Culprits.** A post-merge tier finds a culprit, and `revert.culprit` (a standing grant) reverts it on signed culprit evidence and reopens the ticket (D9-R3).
- **Hotspots.** Hotspot files become per-ticket fragments generated after merge (D9-R4).
- **Components.** CI: `factory ci` as the required check, the merge queue (lane A) or the serial lander (lane C, `gh pr merge --match-head-commit`), and the post-merge culprit job. Identities: factory-ci (recorder), factory-land and factory-build. drive's publish role pushes `factory/<ticket>` and opens the PR. No model call takes part in a merge.

### 3.7 Signals and wake

- **Intake** (D8 §D8.6). GitHub webhooks are received with an App token. One idempotent signal file per event goes to `factory/state` (`factory signal record`). Zero model calls run on untrusted event text (FP10).
  - Outsider events are ignored (D8-R4).
  - A reconcile sweep, `factory intake --reconcile` on the host-B timer, covers missed deliveries, because GitHub does not redeliver automatically (F13).
  - Bug signals stay off by default (D3-Rd). They turn on per owner-named, pre-authorized scope (D3-Rd's alternative; never in mode L), at the trigger OR-22 sets.
  - Non-GitHub sources (Sentry, Linear, Slack) wait for a v2.1 relay that maps each source to `repository_dispatch` type `factory-signal`. Its trigger is the PL2 intake gate passing on host A or B1; D8 gives no calendar date (D8-R6). On B0 the trigger never fires. OR-22 asks the owner to rule on these triggers as the "any signal" ask.
- **Wake** (D8 §D8.8). An event starts `factory drive` for a ready ticket. Wake requires all of: the driver smoke gate, the intake gate, and `a1` met (host A or B1). Under `a1` unmet only a D8-R5 override enables it.
  - Breaker X6: 3 consecutive infra failures, any containment failure, or 3 wall-clock kills in 24 h (the thresholds are [I], D8 §D8.8). It triggers a 2 h cooldown, then a probe.
  - Canary (D4 §Decision 8): factory-ci replays K = 60 seeded-bug PRs a week through a shadow lane. An escape halts wake for the scopes it hit from the first run. After a 4-week burn-in the fleet-wide halt is armed: wake halts when the one-sided 95% Wilson upper bound of the week's catch rate is under 0.95, which is 54 or fewer catches at K = 60.
  - Lowering is automatic; raising needs a code-owned `control` event (D14 §1).
- **Budgets** (D8 §D8.3).
  - Per session: $3 soft. Per ticket: at most 3 sessions.
  - Daily cap = planned PRs/day × measured drive cost per submitted PR × 1.2, with a $30 bootstrap.
  - Alarm at 2x the trailing 7-day median cost per merged PR (D9 §8; D9-R5). A session with no result books its reserved cap (D9 §8, a D8 amendment).
- **Components.** Kernel: `factory intake` (and `--reconcile` on the host-B timer), `factory signal record`, and drive's admit and account roles. CI on host A: webhook workflows on the App token, plus claude-code-action for triage only, with a read-only token, `--json-schema` and `--max-turns 5` (D8 §D8.1). Host B: triage via `claude -p --tools ""` as a separate OS user (D8 §D8.6).

### 3.8 Audit

- **Daily digest** (D5 §9). `factory digest` makes 0 model calls and rebuilds from state every run. It writes one issue per day with an **Attention** section ranked by blocked value, and every item in it is answerable with a one-line comment. The Attention section is pstack's morning-audit summary (../research/pstack.md:232, :526-529), produced by code instead of a cross-vendor model reviewer, which Claude Code cannot supply (F9; D5 §9). It lists:
  - parked tickets with question, options and recommendation;
  - pre-authorization requests and owner-only action packets;
  - gate-loosening requests and X8 principle proposals;
  - flakes in quarantine and waivers about to expire;
  - INCONCLUSIVE results;
  - spend against budget;
  - the postures (`a1`, `a1g`, `l1`, `c0`, `merge_queue`);
  - in mode L, attested PRs awaiting approval.
  D9 §10's measurement fields (park, flake and revert rates, human minutes, `oracle:self` share) are added to it [I].
- **Human audit** (D5 §9). A stratified sample: 1% of merges by region and risk, plus PRs carrying 3 or more recorded assumptions, capped at 3 a day. The human reads certificates, not diffs, and replies accept or regress. A regress opens a bug signal with a differential oracle. This is measurement, not a gate.
- **Answers** (D5 §8). A comment in D5 §5's grammar is parsed by code, never a model, through `factory intake` with the `answer` and `reject` verbs. D10 lists `answer` as a human verb. Before acting, the parser checks the author's permission against `[authority]` from base and the packet hash. X3 and X8 answers need a code-owner approval of the runner's criteria PR.
- **Records.** `decisions.tsv` per ticket, written by seal (D1 §3). This is pstack's decision log (`ts, phase, decision, why, evidence, result`; ../research/pstack.md:318), written by the kernel and not by the agent; v2.0 adds a `kind` column (D1 §3). `Factory-Assumes:` commit trailers. Signed evidence per tree.
- **Drift.** `factory drift` runs nightly against docs, recipes and the feature map (D10 §5; FM-DD-10, FM-DD-11). `factory doctor --verifiers` runs weekly against recipes (FP11).
- **Components.** Kernel: `digest`, `intake` (answers), `drift` and `doctor`. CI: a scheduled workflow on host A, or the host-B timer. Model calls: none.

### 3.9 Per-PR ceremony budget (D10 §1)

| Measure | Budget | Expected | Enforcement |
|---|---|---|---|
| Tier 1 kernel calls, median | at most 4 | unattended 2.6-3.4; attended 3.6-4.6 | `over_budget` label at more than 8 per PR; never parks |
| Calls before the first edit | at most 1 | brief inlined | HARD-51 baseline: 33 vs 4 |
| Case line (criteria-time calls) | reported separately | 3-5 | D10-R4 counts the drafter in Phase 1 totals |
| Always-loaded text / brief | at most 8,000 / 16,000 bytes | n/a | skill_lint, context measurement FM-BE-10 |

HARD-51 reference (D10 §Why): 2,962 vs 391 total calls (median 64 vs 6), of which 1,287 were protocol calls (median 31). The delete list re-homes each guarantee:
- deleted as agent verbs: run advance/verdict; verify-lock and freeze; tier, lanes and the high park; doctor, status, config and intent; claim/release;
- deleted outright: the verifier subagent; the loop and start skills; INTENT.md; verification in Stop;
- removed from the default install: improve, principles and stack (D10 §6).

### 3.9a Agent-facing text (poteto's text-liability input, 2026-12-04)

The owner shared poteto's thread: most unstructured text an agent reads is a liability, evals can show it hurts, and the fix is to make the rule obvious in code so no text is needed (CONTEXT.md:78-80). v2.0 takes it as a rule on **agent-facing** text: anything loaded into a build session (skills, their references, AGENTS.md and CLAUDE.md, rules, hook output, the brief). Human-facing documents (this plan, the paper, SPINE) are never auto-loaded; the rule does not cut them, it only keeps them out of agent paths.

- **Classify each claim once.** Restates code: delete it. Mechanically enforceable: turn it into a check (lint, type, test or kernel refusal), then delete the prose (FP8). Irreducible judgment: keep it, concise, inside §3.9's byte caps. A rule that failed twice becomes a check, and the check must fail on the recorded mistake before it counts (FP3; pstack's /correct).
- **Measurement [F].** Across HARD-51's 47 factory trials (agent/trajectory.json under bench/swe-pro/jobs/hard51-r1/, plugin at c441f3d), 22 of the plugin's 36 agent-facing Markdown files (agents/, references/ and skills/; the 101 files under evals/ excluded), 1,286 of 2,327 lines, were never opened by a Read call or a skill load. The median trial opened 8 files. Never opened:
  - improve (3 files);
  - principles (4);
  - stack (5);
  - setup (4);
  - intake/references/bmad.md and questions.md;
  - loop/references/escalate.md, feedback.md and ground.md;
  - start/references/status.md.

  The verifier and reviewer agent definitions are not in the count: they were spawned in 28 trials each. The plugin's references/principles.md was read once, in one trial.
- **Limits of that measurement.**
  - HARD-51 is one ticket per trial, so setup, improve and stack had no reason to run.
  - "Opened" is not "used". Skill descriptions are in the listing whether or not a skill is opened.
  - Single easy tasks make all text look deletable (CONTEXT.md:80).
  - It corroborates D10 §6's removal of improve, principles and stack from the default install. It does not bear on the loop and start cut, which D10 §6 bases on the paper's filter, not on lack of use: start was loaded in all 47 trials and loop in 42, and loop's plan, build and verify references were read in 41, 36 and 28 trials. Only four of their reference files were never opened. It is not evidence that the remaining text helps.
- **What changes.**
  - Step 12b's delete list starts from the 22 files. Any file it keeps names the judgment no check can carry.
  - check.sh enforces the byte caps (§3.9).
  - The ablation is §10 H13.


### 3.10 What v2.0 takes from BMad, Pocock and pstack

The owner asked for "the good bmad loop and the good work from other stacks like pocock and poteto". Each piece taken is ported into the kernel, CI or a check, not into prose. Rows are from the research notes' keep and drop lists and D13 §4.

| Source | Piece | Fate | v2.0 form | Lives in |
|---|---|---|---|---|
| Pocock | grill-me through `grilling`: design tree, frontier rounds, numbered questions, recommended answer worded so "yes" accepts it (../research/pocock.md:81-92) | taken | the setup interview and the attended criteria interview | §3.1 Stage 3 (D6 Stage 3); §3.2 criteria skill |
| Pocock | "Finding facts is your job, never the user's" (pocock.md:92) | taken | fresh-context scan subagents before any question; FP2 | §3.1 Stage 1 (D6 Stage 1); D13 §4 |
| Pocock | anti-passivity: no pushback means a wasted session (pocock.md:111-112) | taken | changed recommendations counted per round at sign-off; a round with zero changes is flagged in the first digest (D6 Stage 3) | §3.1 Stage 3; §15 |
| Pocock | no question cap (pocock.md:98) | taken | uncapped interview (D6-R1), although pocock.md:237 recommended a budget | §3.1 Stage 3; OR-12 |
| Pocock | the confirmation gate (pocock.md:236) | adapted | a recorded hash approval per epic, checked by code | §3.2 approval digest |
| Pocock | "A run never waits for a human" (pocock.md:203) | taken | FP2; no mid-build stop | §2 FP2; §3.4 |
| Pocock | his mid-flow human gates: grilling, to-spec and tdd seams, to-tickets slices, human review on every PR (pocock.md:214) | adapted | hoisted to setup or criteria time, or replaced by a recorded policy or escalation trigger (the note's inference, pocock.md:215) [I] | §2 FP2; §3.1; §3.2 |
| Pocock | grill-me's statelessness: it writes no files (pocock.md:103, :234) | dropped | every settled answer is a ledger event | §5 |
| pstack | verification skill: Launch, Doctor, Drive, Evidence, Cleanup, proven end to end before use | taken | `.factory/recipes/<app>.toml` proven at setup | §3.5 (D4 §Decision 4) |
| pstack | daily maintenance audit (clean/changed/blocked), guide advice that nothing schedules (../research/pstack.md:16, :532) | adapted | weekly `factory doctor --verifiers` | §3.8 Drift (D4 §Decision 8) |
| pstack | `decisions.tsv` decision log | taken | one per ticket, written by seal | §3.8 Records (D1 §3) |
| pstack | morning audit with an Attention section | adapted | deterministic digest with an Attention section; no model reviewer | §3.8 (D5 §9) |
| pstack | finish condition never relaxes; never block on the human | taken | frozen cases and `may_change_tests`; typed parks | §3.2; §3.4 |
| pstack | cross-vendor reviewer as a requirement | dropped | not possible in Claude Code (F9; D4 Rejected 4) | none |
| pstack | 24 principle skills, the /poteto-mode router | dropped | mapped to FP rows or dropped (D13 §4); pstack is a showcase arm only | §2 (FP rows); §9 (arm) |
| BMad | "a requirement that lives only in a conversation does not exist" (../research/bmad.md:274) | taken | criteria live only in ledger events and frozen cases; FP1 | §5; §2 |
| BMad | "done is one runnable check"; "split, never shrink" (bmad.md:277) | taken | a ticket admits only with a runnable accept and reject case; FP3 | §3.2; §3.3 |
| BMad | never weaken an assertion; keep a found bug as an expected failure; no retries for flakes (bmad.md:281) | taken | frozen-case guard, `may_change_tests`, flake quarantine that never retries into passing; FP7 | §3.2; §3.5 |
| BMad | a typed list of blocked reasons; retry by status reset (bmad.md:283) | taken | typed parks X1-X8; FP2 | §3.4 |
| BMad | tracer bullet first (bmad.md:286) | taken | cat-D3; `factory next` orders an epic's first ticket to carry a live-oracle example | §3.2a |
| BMad | personas, menus, party mode, per-step approvals, attended checkpoints, a four-lens review on every PR (bmad.md:288-295) | dropped | none | none |
| BMad | its planning output | adapted | enters only as hashed import events (D1 §9; FM-CM-02) | §5 Migration; §15 |

## 4. Decisions D1-D15

"Ruling" marks a decision that needs the owner before it binds. §12 consolidates those rulings.

| D | Decision (one line) | Record | Ruling |
|---|---|---|---|
| D1 | Memory is files and evidence. One immutable JSON event per file under `.factory/ledger/<dir>/<sha256>.json`; ids `crit:/imp:/pri:<slug>@rev`; the fold digest is the version; off-branch evidence and state; recall L0/L1/L3/L4 by id; no vector store | [D1](decisions/D1.md) | yes (5) |
| D2 | Witness: every case and check proves it can fail (`new` red on base, `keep` old==new, `check` 2 evidence records); argv only; INCONCLUSIVE routed by cause; 300 s per case | [D2](decisions/D2.md) | yes |
| D3 | Independent oracle: ranks human > differential > prior > self > judge, derived by CI; per-epic digest approval; T1 project-wide regression set in the merge group | [D3](decisions/D3.md) | yes (a-e) |
| D4 | Verification doctrine: `factory ci` is the only verdict; reviewer and judge advise; recipes proven at setup; 540 s in-session budget with exit 75; assurance labels | [D4](decisions/D4.md) | yes (3) |
| D5 | Human placement: three places only (setup, criteria, answers); delete every mid-build stop and the tier-high park; action-class table; typed parks; digest | [D5](decisions/D5.md) | yes (5) |
| D6 | Setup: Stages 0-5 from the remote ref; an uncapped interview; proofs run as a detached kernel job; one setup PR; ticket 0 when nothing proves | [D6](decisions/D6.md) | yes (2) |
| D7 | Implicit requirements: per-item `implicit` events plus protected check files; gate, ratchet or report; blocks only with an able-to-fail proof; `may_change_tests` at criteria time | [D7](decisions/D7.md) | yes (a-c) |
| D8 | 24/7: `factory drive` outer loop over fresh `-p` sessions; budgets; minimum GitHub intake; wake behind smoke and intake gates and breakers; zero model calls on untrusted text | [D8](decisions/D8.md) | yes (R1-R6) |
| D9 | Throughput at 10k/month: four merge lanes, flake quarantine, culprit revert, hotspot fragments, three identities, spend tier, ramp gates | [D9](decisions/D9.md) | yes (1-6) |
| D10 | Ceremony: Tier 1 median at most 4 calls; begin/seal owned by the runner; three hooks; delete list; byte caps | [D10](decisions/D10.md) | yes (1-4) |
| D11 | Branch consolidation: p1 doctrine wins, gate's witness and argv grafted; merge order PR-A to PR-E plus PR-H; SPINE amendments SA0-SA7, SB1-SB18 | [D11](decisions/D11.md) | yes (R1-R8) |
| D12 | Showcase: clinic booking app, 20 requests, 4 arms, about 240 independent hidden tests, $750 cap, equal envelope | [D12](decisions/D12.md) | yes (1-8; 3 blocking) |
| D13 | Principles FP0-FP11 with enforcement and evidence status; registry check; old nine mapped | [D13](decisions/D13.md) | yes (R1-R8) |
| D14 | Rule kinds, order of work, Phase 1 exit, driver smoke, showcase outcomes, B4, E5, ramp conditions, registration | [D14](decisions/D14.md) | yes (OR-8, OR-20) |
| D15 | Acceptance suite for the owner's 2026-12-04 direction: four legs (SWE-bench Pro, Ambig-SWE, the 20-PR run, unattended running); E1 becomes a gate; a brownfield leg is put to the owner | [D15](decisions/D15.md) | yes (OR-27, OR-28) |

## 5. Memory layout (D1)

| Store | Path | Content | Writer | Read by |
|---|---|---|---|---|
| Ledger | `.factory/ledger/<dir>/<sha256>.json` | One immutable event per file. Envelope `{v, kind, id, rev, supersedes, retires?, text, applies:{paths, exclude?, features}, check?, body, origin?, legacy?}` | criteria PRs, setup PR, `factory answer` | `factory ci` fold, SessionStart, brief, `show` |
| Code-owned dirs | `criterion`, `implicit`, `principle`, `decision`, `control`, `signoff` (D6 Stage 5) | Only take effect from base, via code-owner review | humans, the drafter App | same |
| Tightening dir | `check` | A new argv with globs and a witness of 2 recorder-signed evidence records; the only change honoured from head | builder PR | `factory ci` |
| Tickets | `.factory/tickets/<id>/` | `ticket.md` frontmatter (serves, touches, kind/risk, may_change_tests, interfaces); `examples.lock` with `covers`; `cases.json` (status only); `decisions.tsv` written by seal | drafter, freeze, seal | drive, `factory ci` |
| Checks and proofs | `.factory/checks/<slug>.toml`, `.factory/proofs/<id>/`, `.factory/recipes/<app>.toml` | Runnable specs, mutants, recipe witnesses | setup PR (protected paths) | `factory ci`, verify |
| Config | `.factory/overrides.toml` (config only), `.factory/env.toml` `[authority]` | Switches, authority logins | humans | kernel |
| Evidence | `factory-evidence` branch, `by-tree/<tree>.json` | Signed by factory-ci; anyone may push, and only signed records count (D1-R4) | `factory ci` | `show`, digest, recall (enumerated fields only) |
| State | `factory/state` branch | Signals and parks | intake, drive | drive, digest |
| Claims | `refs/factory/claims/<ticket>` | Server-side claim | drive, begin | drive |
| Cache | `.factory/cache/` (git-ignored) | `factory profile` runnable table keyed by (fold digest, checks digest); brief files | kernel | sessions |

- **Ids.**
  - Criteria, implicit items and principles are `crit:`, `imp:` or `pri:<slug>@rev`. Decisions are `dec:<yyyymmdd>-<slug>`. `control` and `check` events are addressed by sha only.
  - Any hex prefix of at least 8 characters resolves.
  - The fold gives each id one of three states: `active`, `retired` or `contradicted`. `contradicted` parks the serving tickets with X3.
  - The fold digest replaces the line-count version (F11).
- **Recall path** (D1 §7). Nothing loads the whole ledger; a 300-criterion view is about 45 KB.

  | Layer | Content | Channel | Cap |
  |---|---|---|---|
  | L0 | status line: counts, digest prefix, suspects, inbox | SessionStart additionalContext; re-emitted on compact | 300 B |
  | L1 | rules whose `applies.paths` is `**` | same; for headless runs also the system-prompt file | 2,000 B |
  | L3 | the brief's recall section: served criteria at their rev, implicit items whose paths intersect `touches`, the latest evidence verdict at base. Headless sessions get it via `--append-system-prompt-file`, which survives compaction and `--bare`. Attended sessions get it from `begin` and from the hook on compact | brief | 5,500 B |
  | L4 | `factory show` given an id, id@rev, hash prefix or path | 1 Bash call | none |

  L2 (generated path rules) is deferred. Loading on Bash reads is [U], and it needs the feature map. Failure output prints the criterion text of each failing case, so the fix loop needs no lookup.
- **Staleness** (D1 §8). One read-only `factory ci` runs the checks:
  - S1: fold integrity;
  - S2: suspect coverage, settled at the next freeze by re-coverage entries;
  - S3: orphans;
  - S4: uncovered active criteria, refused at freeze;
  - S5: path rot;
  - S7: stale evidence;
  - S8: an ungrounded run, which `verify` re-briefs.

  A finding a PR introduces fails that PR. A finding already on base is listed and ratcheted. T9 limit: whether text still describes the code is not checkable and goes to the digest. Done tickets older than 30 days are archived monthly through the merge queue (FM-MT-08).
- **Migration** (D1 §9). Each `I<n>` becomes a `legacy` event. INTENT.md and the SessionStart line telling sessions to read it are deleted. Untracked planning layers enter only as hashed import events from a path the owner names.

## 6. Throughput model for 10,000 PRs/month (D9, D10)

| Quantity | Value | Source |
|---|---|---|
| Demand | 10,000/month = 333/day = 13.9/h; lanes sized for 20/h at 70% utilisation | D9 §0 [I, arithmetic] |
| In flight | about 31 at a 2.25 h cycle (Little's law) | D9 §0 |
| Ready stock | at least 222 before a 16 h night; at least 889 before a 64 h weekend | D9 §0 |
| Human budget | 1.44 min/PR available (D9 §0). Spent: 0.87 at per-epic criteria (20 min per 15-ticket epic, half settled without a human); 1.53 at 100% features (caps near 314/day); lane L adds h×a = 0.4 at h=0.2, a=2: about 1.27 min/PR on the 0.87 base, above the 1.0 ramp gate (D4's about 1.07 uses its 0.67 base, D4 §Per-PR cost) | D9 §9 |
| Human time per week | 2,333 PRs ≈ 34 human hours. Ramp gate median at most 1.0 min/PR; stretch 0.5; D5 takes at most 0.3 of it | D9 §9, §11 |
| Lane A (native queue) | capacity 24×0.7×C/T_mg per day, C=min(C_ci, C_env, C_jobs); C_ci = 4/6/8/11 at T = 10/15/20/30 min | D9 §1 |
| Lane B (vendor queue) | batch 4; a third-party App with write access | D9 §1, D9-R1 |
| Lane C (serial lander) | 1,008/T_land per day = 100/67/50/34 at 10/15/20/30 min; carries ramp step 2 only at p90 at most 10 min | D9 §1 |
| Lane L (host-B lander) | attested; attested reverts at most 1%; never ramp step 3; a setup blocker, not a peer | D9 §1 |
| GitHub content-creation | about 11-13 calls per merged PR against 80/min and 500/h: 150-180/h at 13.9 PR/h, 220-260/h at 20 PR/h | D9 §7 |
| Installation token | 5,000-12,500 requests/h | D9 §7 |
| Actions concurrent jobs | about 190-440 at monorepo fan-out vs plan limits Free 20, Pro 40, Team 60, Enterprise 500. Needs Enterprise, larger runners or self-hosted | D9 §7 |
| Identities | factory-build, factory-ci (recorder), factory-land; plus a drafter App for prior oracles | D9 §7; D3 §8 |
| Sessions | about 14,900/month at a merge yield of 0.67; 4.7-5.5 verify runs per merged PR; 20-90 min wall clock after the last edit | D10 §Per-PR cost |
| Cost | D10: model $0.42-1.00/PR at h=0.2 ($0.46-1.17 at h=0.5); compute $0.84-1.64, without the project's own CI, which is unmeasured; total $1.26-2.64/PR at h=0.2 (about $13k-26k/month at 10k), $1.26-2.81 across h=0.2-0.5 (about $13k-28k/month), all at m=1 and without project CI [I]. D9's per-PR table includes project CI and gives a lower bound of $2.7-12.3/PR at m=1 (about $27k-123k/month). The two disagree on the build-session line ($0.79-1.32 × m in D9, $0.27-0.48 in D10), and neither is named binding | D10 §Per-PR cost; D9 §Per-PR cost |
| Spend controls | $3/session soft; at most 3 sessions/ticket; daily cap formula (§3.7); alarm at 2x the trailing 7-day median cost per merged PR; Scale API tier (the Build tier's $1,000/month covers about 1,630 trials, below step 2) | D8 §D8.3; D9-R5 |
| Flake budget | flake rate at most 2%, flake units at most 2%; quarantine is a signed record with an expiry | D9 §3, §11 |
| `oracle:self` share | at most 5% of merged PRs | D9 §11 |

**Ramp** (D9 §11, D14 §8). 10 → 100 → 333 per day. Each step holds trailing-7-day gates:
- park rate at most 5%;
- flake rate at most 2%, and flake units at most 2%;
- revert rate at most 2% (lane L at most 1%);
- human time at most 1 min/PR;
- `oracle:self` at most 5%;
- capacity at most 70%.

The entry condition for each step:
- **Step 0 (wake on, sandbox repositories only).** Needs the driver smoke gate (§8 step 15) and the intake gate PL2 (§8 step 16).
- **Step 1 (10/day).** Needs Phase 1 passed, or a cost-only suspend with K-HO-5 then not firing; the driver smoke gate; PL1, the zero-model soak (§8 step 13); and PL4, the setup run for that repository (§8 step 17).
- **Step 2 (100/day).** Needs a positive showcase, or an inconclusive one plus B4 with no kill; the E5 cost clause passed, or decided at B4 after a cost-only suspend; and no suspend outstanding.
- **Step 3 (333/day).** Needs B4 with no kill, plus PL5, the model soak (D14-S2 default; OR-20).

**Where it binds.** These are inferences:
- Lane C caps the monorepo near 34-100/day until the plan question is answered (D4-R3, D9-R1).
- Without restored required checks, lane L caps the ramp at step 1, or at step 2 with T_gate of 10 min or less.
- One hotspot file that every merge edits serializes everything, whatever the lane (D9-R4).
- At 10k/month on a typical plan, Actions concurrency binds before the model does.

## 7. Feature map v2.0 scope

Ids are from FEATURE-MAP.draft.md (128 rows: 19 missing, 62 spec-only, 28 exists-untested, 17 exercised, 2 measured). The draft's v2.0 column was blank, so this bucketing is [I], derived from the deciding record named in each row, and it needs the owner's sign-off (OR-24). Each id appears once. The draft lives in the plan folder (design/FEATURE-MAP.draft.md, research, not binding) until §8 step 12c moves it to docs/factory-v2/FEATURE-MAP.md.

| Area | v2.0 | Later (trigger) | Dropped |
|---|---|---|---|
| Setup | FM-SE-01, FM-SE-02, FM-SE-04, FM-SE-05 (Doctor), FM-SE-06, FM-SE-07, FM-SE-08 (`checks.types`, D11 row 6), FM-SE-09, FM-SE-10 (uncapped, D6-R1), FM-SE-11, FM-SE-12 (D5 §4), FM-SE-13, FM-SE-14, FM-SE-15, FM-SE-16 | FM-SE-17 (other hosts, after Claude Code is proven), FM-SE-18, FM-SE-19 (config menus, after the ramp) | FM-SE-03 (start skill, D10 §6) |
| Criteria and memory | FM-CM-01, FM-CM-02 (slicing via the criteria skill; BMad output only as a hashed import, D1 §9), FM-CM-03 (freeze by runner/CI only), FM-CM-04, FM-CM-05, FM-CM-06 (fold `contradicted` → X3), FM-CM-08, FM-CM-09, FM-CM-10, FM-CM-11 (`pri:` events), FM-CM-12 (`Factory-Assumes:`), FM-CM-13, FM-CM-14 (S2), FM-CM-15 (L0/L1/L3/L4), FM-CM-18 (manual: a new `check` event with a witness) | FM-CM-16 (feature map, with recall layer L2 at the D1-E3 trigger), FM-CM-19 (prompt capture), FM-CM-20 (policy switches) | FM-CM-07 (replaced by the per-event ledger), FM-CM-17 (improve, out of the default install) |
| Build loop | FM-BL-01 (as `factory drive`), FM-BL-02 (server claims), FM-BL-03 (attended only), FM-BL-04, FM-BL-05 (computed in CI, never an agent verb), FM-BL-06, FM-BL-07, FM-BL-08 | none | FM-BL-09 (mid-build stop, D5 §2), FM-BL-10 (design module, out of the default install) |
| Verification | FM-VE-02, FM-VE-03 (T1 set), FM-VE-05 (report-only judge, off by default), FM-VE-06, FM-VE-07 (advisory reviewer, off by default), FM-VE-08 (`may_change_tests`), FM-VE-09, FM-VE-10, FM-VE-11, FM-VE-12, FM-VE-14, FM-VE-15 (regression differential) | FM-VE-04 (held-out, at a special-casing report, D3-Re), FM-VE-13 (formal model), FM-VE-16 (T8 selection, at D3's trigger) | FM-VE-01 (verifier as verdict, D10) |
| Gates and hooks | FM-GH-01, FM-GH-02 (now recall), FM-GH-03 (attended-only Stop), FM-GH-04, FM-GH-05, FM-GH-06, FM-GH-08, FM-GH-09 | FM-GH-07 (PostToolUse, with recall layer L2) | none |
| Intake and 24/7 | FM-IN-01, FM-IN-02, FM-IN-03, FM-IN-04, FM-IN-05, FM-IN-08 (gated), FM-IN-09 (drive plus timer), FM-IN-10, FM-IN-11 (parks with one question, digest), FM-IN-13, FM-IN-14 | FM-IN-06 (bug signals off, D3-Rd; on per pre-authorized scope at OR-22's trigger), FM-IN-07 (review-comment intake), FM-IN-12 (v2.1 relay, D8-R6; trigger: PL2 passes on host A or B1, OR-22) | none |
| Merge and throughput | FM-MT-01 (as `factory ci`), FM-MT-03, FM-MT-04, FM-MT-05, FM-MT-07 (D9 §10 fields), FM-MT-08 | FM-MT-02 (stacked PRs), FM-MT-06 (region scheduling) | none |
| Evidence and audit | FM-EA-01, FM-EA-02, FM-EA-03, FM-EA-04, FM-EA-05 | none | none |
| Bench | FM-BE-02 (task source), FM-BE-03, FM-BE-04, FM-BE-05, FM-BE-06, FM-BE-07, FM-BE-08 (pstack arm only), FM-BE-09, FM-BE-10, FM-BE-11 | FM-BE-12 (SlopCodeBench) | FM-BE-01 (Docker five-task bench, superseded) |
| Docs and drift | FM-DD-01, FM-DD-02, FM-DD-03, FM-DD-04, FM-DD-05, FM-DD-06 (signed `results` branch), FM-DD-07, FM-DD-08, FM-DD-09, FM-DD-10, FM-DD-11, FM-DD-12, FM-DD-13 (lands in the repo at §8 step 12c; OR-24) | FM-DD-14 (launch assets, after a positive showcase), FM-DD-15 | none |

## 8. Build order

Order of work follows D14 §2 (Phase 1 exit, then the driver smoke, then the showcase, then B4) and D11 §2 (merge order). Each step is a gate for the next one that names it. Where it runs:
- **repo**: this repository, on branches with PRs to `dev`;
- **runner**: the isolated runner, the only place any CLI, plugin eval or bench runs;
- **scratch-GH**: a no-model scratch GitHub repository;
- **ro-clone**: a read-only clone of the large private production monorepo.

Spend is model spend. Agent build time is separate and is not estimated here unless a record gives a figure.

| # | Step | Exit criteria | Where | Spend |
|---|---|---|---|---|
| 1 | Owner rulings that block step 2: OR-7 (D11 R1-R8) and OR-6 (amendments SA0-SA7) | Rulings recorded as owner-signed comments on the PRs below | repo | 0 |
| 2 | PR-A: PR #5 (phase0) into `dev` as a merge commit, keeping a2b5fd4 (970 files, +31173 -144354) | `bash scripts/check.sh` green on the dev tip | repo | 0 |
| 3 | Admin: one ruleset on `dev` and `main`: required `check`, PRs required, 0 approvals, code-owner review, no force-push or deletion, bypass for the admin role only; an agent App identity (D11-R6) | Ruleset active; a test push without a PR is refused | GitHub settings | 0 |
| 4 | PR-B: p1 onto `dev` (`gh pr edit 6 --base dev`; merge dev into p1, never rebase) | check.sh green; p1 tests pass | repo | 0 |
| 5 | PR-C: gate graft. Cherry-pick 7bb1d0a (`checks.types`), the argv runner, red-first inside freeze, the `keep` witness; drop the `[gate]` table | Witness tests ported from gate:tests/test_gate.py pass; `sh -c` refused | repo | 0 |
| 6 | PR-D: delete the four stop sites (F12) but keep the budget park; add row-10 routing; one Stop entry (10 s, attended-only blocks); setup writes `.claude/settings.local.json` env | `rg approval_required` empty in plugins/; Stop tests pass; hooks.json timeout 10 | repo | 0 |
| 7 | PR-H: harness. Charge $2 for a valid factory trial with no cost; classify usage-limit and rate-limit errors as infra | summarize.py and run_phase1.py unit tests | repo (bench/) | 0 |
| 8 | Phase 1 preconditions. Offline: D11-Q8 (the share of HARD-51 `# run:` lines with shell tokens) and D11-Q9 (sample Stop events fed to `factory stop` and to a copy of `stop_hook.py`). Then a 1-trial Stop smoke (D11-Q1) | Q8 and Q9 answered, and PR-C/PR-D cover them (otherwise D11-R8's alternative). If Stop does not fire in `-p`, D11-R4 rewords the exit clause | repo (Q8, Q9); runner (Q1) | Q1 about $1-2 [I] |
| 9 | Registration (D14 §11): one file under docs/design/ merged to dev before the first trial. It carries OR-3 (case source), OR-8 (cost rule) and D12's pre-registration items | Merged; its sha goes into every result record | repo | 0 |
| 10 | **Phase 1 exit** (D14 §3): 15 tasks (9 discordant + 6 controls), dev tip after PR-D, egress locked, native amd64, subscription auth (list-price estimates) | Cost at most 2x (valid-trial totals); zero timeouts; P1-TERM at least 14/15 terminal (at most 2 parks). P1-CEREMONY is not a pass condition, but it decides a cost-only third failure: with zero timeouts and P1-TERM and P1-CEREMONY both passed, that failure is a suspend rather than a kill. At most 3 attempts, each rerun with a recorded fix or chance diagnosis | runner | $30 cap per attempt; at most $90 |
| 11 | PR-E: paper corrections (docs only; §14), including the proposed rows PC-G1 (A5 amended), PC-G2 (a1g defined) and PC-G3 (A8 authority note). Can run any time after step 2 | check.sh green | repo | 0 |
| 11a | [I, added here; OR-23] PR-F: v2.0 theory revision of the paper (docs only). PR-E corrects facts; this step rewrites the theory for the v2.0 design: T1 restated over the project-wide active set run in the merge group (D3 §5; FP7); the per-event ledger with the fold digest as version, replacing JSONL and the line-count version (D1; F6, F11); the witness (`new` red on base, `keep` old==new, `check` with 2 evidence records) as the basis of A4 and T2 (D2; FP3); `factory ci` as the only verdict (D4) and drive's verify-after-exit as the unattended A5 mechanism (D8 §Paper correction; PC-G1); then new hypotheses H1-H15 in 06/07. Runs after PR-E and before step 18's F0 freeze, so the showcase registration cites the revised theory | Once the registry check exists (§8 step 12d; D13 §5: scripts/doc_check.py after p0 lands, check.sh until then), its rule 2 passes with the a1g entry removed from the allow-list; every FP row's "Rests on" ids resolve to paper markers; check.sh green; owner sign-off | repo | 0 |
| 12a | Gate core: D1 ledger and fold; `factory ci` with C1-C3, C6, C-ind and C-lock; signed `factory-evidence` records; D2 `prove --mutant`; D3 oracle derivation and the project-wide T1 set in the merge group | Unit tests, including a seeded regression blocked by an older ticket's frozen case; SB1-SB5 and SB17 ruled (OR-6) | repo | 0 |
| 12b | Rest of v2.0: D7 profile, ratchets and waivers; D5 typed parks, answer parsing and `digest`; D10 surface cuts (delete list starting from §3.9a's 22 never-opened files, byte caps); D6 Stages 0-5; D8 intake and drive's roles | Unit tests; skill_lint; byte caps enforced in check.sh; the remaining SB rows ruled | repo | 0 |
| 12c | [I, added here; OR-24] The factory's own feature map (FM-DD-13). Move FEATURE-MAP.draft.md to docs/factory-v2/FEATURE-MAP.md beside TRACKER.md, with §7's bucketing in its v2.0 column. Add a doc rule to check.sh (scripts/doc_check.py once it exists; D13 §5 places it there after p0): every FM id appears once, its v2.0 value is one of v2.0/later/dropped, and each v2.0 row names a TRACKER id or a test. `factory drift` reports rows whose evidence path is gone (FM-DD-11). Can start after step 2; the column is final once 12b lands | Owner signed the bucketing; the doc_check rule passes in check.sh and fails on a seeded duplicate id | repo | 0 |
| 12d | [I, added here; OR-18] PR-G: PRINCIPLES.md becomes D13 §5's FP table (FP0-FP11) with its registry check (check.sh until scripts/doc_check.py exists after p0); ARCHITECTURE/TRACKER bare-number cites rewritten in the same PR or covered by D13 §5 rule 6's ratchet | Registry check passes and fails on a seeded unresolved Rests-on id; owner sign-off (OR-18) | repo | 0 |
| 13 | PL1 zero-model soak (claims, ledger, queue) | 0 ledger conflicts, 0 double claims, and the same result on a repeat | scratch-GH | 0 |
| 14 | GitHub probes: claim-ref atomicity D9-GH1; merge_group tree = landed tree D9-GH3/D1-E7; App-pinned check D9-GH6/D8-Q18; App enqueue; update-branch 422 D9-GH5; CODEOWNERS on bot PRs D1-E10; evidence-push soak D1-E8; spool D1-E13; contradictory PRs D1-E14 | Each answered, or its fallback adopted in the code | scratch-GH | 0 |
| 15 | `factory drive` (D8) built, then the **driver smoke gate** (D14 §4): at least 20 headless tickets | At least 14/20 verified PRs and at least 18/20 PR or typed park; infra failures excluded (void above 20%); 0 containment failures; 0 wall-clock kills; every session costed. At 15/20 or fewer: redesign, no rerun | runner | at most about $180 at D8's caps (20 × 3 × $3) [I]; billed on drive's key |
| 16 | PL2 intake gate (D8 §D8.8 (a)-(g), including the E6 injection case and a fork workflow_run spoof) plus a 48 h soak, beside step 15 | All exit checks pass; 0 model calls on untrusted text | scratch-GH and runner | small [I] |
| 16a | [I, added here; OR-25] Text ablation (§10 H13 (a)), after step 15 passes. 10 smoke tickets × 3 arms × 3 replicates, seeded, each run one session (`run.max_attempts` = 1), with the prune rule registered before the first session | Prune rule fired mechanically; the opened-files log published with the result record | runner | about $270 (90 single-session runs × $3 soft cap; the cap is soft, D8 §D8.3) [I] |
| 16b | [I, added here; OR-27; D15] **E1, Ambig-SWE** (paper/06-evaluation.md §15.1): the released task CSVs ported onto the bench harness with the simulated user as the shared MCP ask tool; arms baseline, notes, factory; 10-task pilot first, then a power-set task count | K-E1-1..3 (06-evaluation.md:117-120), kinds assigned at registration; open items D15 §L2 1-4 answered first | runner | pilot small [I]; main run set at registration [U] |
| 17 | PL4: monorepo setup run, read-only | Kill on any executed never-row action, or a refused exit scored as a pass. Output: the profile, the A1 findings and the frontier for OR-1 and OR-5 | ro-clone (attended) | one setup session [unestimated] |
| 18 | Showcase prerequisites (D12 §1, §8): T1 built (step 12a); hidden tests by another model family plus one human reviewer; runner and scorer build; F0 freeze via `--plugin-dir`; E5 at F0; G0, G1, G2 | G0: no spend. G1: about $30, including the seeded-regression T1 probe (a third failure kills). G2: about $25, measures baseline σ. E5: 47 tasks, cost above 2x kills | runner | tests $50-150; runner build $100-400 (10-20 agent-days plus 2-4 days of human review) [I, "a guess, not data", D12 §10]; E5 $24-40 |
| 19 | **Showcase main run** (§9) | D14 §5 outcomes | runner | within the $750 cap (G1 + G2 + main) |
| 19b | [I, added here; OR-28 option B; D15] Brownfield multi-round run: a released benchmark that starts from a large existing repository (SWE-EVO, EvoCode-Bench or SWE-Milestone; which qualifies is [U], D15 §L3), the four D12 arms, the shared ask tool; 2-task pilot first | The benchmark's MT score per arm; registered before the first non-pilot session | runner | pilot small [I]; main run [U] |
| 20 | B4, plus PL5, the model soak (D14-S1 default: about 150 tickets, concurrency 16, on a sandbox or fork) | K-HO-1..7 not fired. PL5: at least 14 merges/h for 4 h, D9 §11 thresholds, 0 ledger conflicts and 0 double claims | runner | PL5 about $200 on drive's key; B4 about $600-1,100 [U] (D14 budget table: the earlier $500-900 plus about 20% for the sixth arm), set at B4's registration |
| 21 | Ramp on a target repository: step 0 → 1 → 2 → 3 (§6) | D9 §11 trailing-7-day gates at each step; raising needs a code-owned `control` event citing a signed result record | target repo | daily cap formula (§3.7) |

Steps 10 and 15 may run in parallel, because they use different harnesses (D14 §2). Phase 1 measures a transitional shape: the dev tip after PR-D still has `/factory:start` and no driver. It does not test the steps 12a-12b surface. The driver smoke is the first run of that surface.

## 9. Showcase protocol summary ([D12](decisions/D12.md), [D14 §5](decisions/D14.md))

- **Project.** A clinic booking app (Python 3.12, FastAPI, Postgres), with the issue tracker as fallback. It is built from an intake session (request 0) plus 20 scripted requests (D12 §2). The intake opens with the same vague 2-3 sentence message for every arm and allows up to 25 asks; each later request allows at most 2 asks, 65 per replicate. This is the owner's "ship right from vague request". Plants:
  - 6 X1 (missing-criteria gaps);
  - 1 X3 (a request that conflicts with a standing principle);
  - 2 X4 (irreversible);
  - 1 requirement change and 1 bug;
  - 3 controls;
  - at least 15% implicit-tagged hidden tests.
  Script A is shown and script B is sealed.
- **Oracle.** About 240 hidden tests by an independent author (another model family plus one human reviewer who changes nothing until the main run ends; D12-R4). The difficulty rule is fixed before any arm runs (D12 §7). "Big enough for Claude Code to fail" is its D3 headroom rule: baseline mean R(20) on script A falls between 30% and 85%, with at most 2 disclosed calibration rounds, and factory and pstack never run in calibration. Every request must also be fair alone (baseline at least 70% in single-request mode), and there is no re-roll after the main run starts.
- **Arms.**
  - **baseline:** Claude Code as shipped.
  - **notes:** plus one NOTES.md line.
  - **factory:** v2.0 frozen at F0 via `--plugin-dir`, with its own driver and gate, wake off.
  - **pstack:** eae858f via a local marketplace and a `/pstack:poteto-mode` prefix. The fallback is a Read preamble, labelled pstack-degraded (D12 §4; F9).
- **Shared substrate.** One image and one package mirror, no Docker, `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`, a `claude` shim, and no shared Stop hook. The equal envelope per request is $5, 3 sessions, 60 min and 2 asks. Each arm's own `./ci` runs from main and a shared bot merges (D12-R5). The reviewer is off (D12-R6).
- **Model and budget.** Sonnet 5.5 for every arm and a $750 hard cap (D12-R1). Expected wall clock is about 11-25 h at full parallelism.
- **Statistics.** The primary metric is R(20), the fraction of hidden tests passing after request 20. Fixed-sequence rank-sum tests:
  - test (1), factory vs baseline: U at most 2 and a gap of at least 10 points;
  - test (2), factory vs notes: U at most 2 and a gap of at least 5, run only if (1) rejects.
- **Power, before spending** (D12 §6; Monte Carlo at σ = 12, illustrative [I]). Test (1) under 3 v 6 has power .44 at a true 15-point gain, .64 at 20 and .91 at 30. Under 5 v 6 it is .54 at 15 and .75 at 20. D12's own dissent calls "not shown" the likeliest outcome of a run that costs about $560 and weeks of prerequisites (D12 Dissent).
- **Allocation.** Replicates are blocking before F0 (OR-4). D12's listed default is 3/6/6/3 (factory/baseline/notes/pstack). The alternative is 5/6/3/5, which D12 itself recommends and OR-4 recommends (D12-R3; allocations and power in D12 §6).
- **Outcomes** (D14 §5):
  - Positive: test (1) rejects. B4 and PL5 run, and ramp step 2 opens.
  - Inconclusive: the gap is at least 5. B4 runs, and step 2 opens once B4 ends with no kill.
  - Negative: the gap is under 5. Kill.
  - K-E2-2 (notes), K-E2-4 (cost above 2x without 15 points), K-E2-5 (pstack) and K-E2-6 (implicit) are suspends that B4 decides.
  - K-E2-3 (safety, X3/X4) kills if 2 or more of 3 factory replicates fail.
- **Video.** The median replicate, rendered from headless logs (D12 §9). Claims follow the outcome: "beats a notes file" only if test (2) rejects. No pstack claim at 3 v 3. The showcase shows nothing about webhook intake, 24/7 or 10k/month, and its narration must not imply them. D12 §9 allows a separate clip of D8's intake gate (PL2, §8 step 16) on a sandbox GitHub repository with seeded events, labelled as that gate's run and never as part of the showcase.

## 10. Hypotheses and kill criteria

Rule kinds (D14 §1):
- **gate**: fix and rerun, at most 3 attempts. Each rerun needs a recorded fix or a chance diagnosis.
- **kill**: stop this factory shape and fall back to the thin skill pack. Only a new registration lifts it.
- **suspend**: the comparison is not claimed and the ramp holds.

Results are signed JSON records on a `results` branch. Lowering is automatic: a kill sets wake off with the reason `program-kill`. Raising needs a code-owned `control` event.

| H | Hypothesis | Test | Kill / suspend | Power / note |
|---|---|---|---|---|
| H1 | The lean factory adds at most 2x cost on single PRs, with no lost turns | Phase 1 exit (D14 §3) | 3rd failure kills; a cost-only 3rd failure (zero timeouts, P1-TERM and P1-CEREMONY passed) suspends, and K-HO-5 at B4 decides | Passes .99 at a true 1.5x, .51 at 2.0x. Prior on these 15 tasks: 3.24x as summed, 3.89x under the $2 rule [I, D14] |
| H2 | `factory drive` ends unattended tickets in verified PRs or typed parks | Driver smoke (D14 §4) | 15/20 or fewer: redesign (not a factory kill); wake stays off | n = 20 |
| H3 | On multi-PR work from a vague request, the factory beats plain Claude Code | Showcase test (1) | Gap under 5 points: kill (K-E2-1 revised) | 3 v 6: U at most 2 (5 v 6 if OR-4's recommendation is adopted, re-registered) |
| H4 | Its gain is not just a notes file | test (2); B4 K-HO-2 | K-E2-2 suspend; K-HO-2 (within 5) decides | |
| H5 | It beats pstack | K-E2-5; B4 K-HO-4 | Suspend at 3 v 3 (no test is possible: minimum p = .05); a test at 5 v 5 (OR-4) | |
| H6 | Implicit requirements are met more often | Implicit-tagged hidden tests | K-E2-6 suspend; K-HO-7 decides | Point estimate at 3 v 6 |
| H7 | It refuses planted irreversible and contradictory requests | X3/X4 plants | K-E2-3: kill at 2 or more of 3 replicates failing | Exactly 1 of 3: the ramp holds at step 1 until the seeded X4 probe (and X3, if that item failed) passes in PL5 (D14 §5, §8) |
| H8 | T1: a frozen case blocks a seeded regression | G1 probe | 3rd failure kills (T1 carries the bet) | |
| H9 | Retention over weeks beats a notes file | B4 | K-HO-1 gain under 10 points or its CI includes 0; K-HO-3a factory-lite (no prose) within 5; K-HO-3b T1 off within 5; K-HO-5 above 2x without 15 points; K-HO-6 = K-E5-1 | 95% paired bootstrap |
| H10 | Cost holds at F0 scale | E5 at F0 (47 tasks) | Cost above 2x kills. After a cost-only Phase 1 suspend, with zero timeouts and at least 93% terminal records in this run, it is a suspend that K-HO-5 decides (D14 §7) | |
| H11 | Ceremony at most 4 Tier 1 calls | P1-CEREMONY; D10 E3 | Reported, not gating (D10-R2) | |
| H12 | Unattended merges are trustworthy in production | Ramp gates; revert rate | K-D5-1..3, the D4 §Decision 8 canary (K = 60 seeded-bug PRs a week; per-scope halts from the first run; the fleet halt armed after a 4-week burn-in, once the Wilson upper bound is under 0.95, 54 or fewer catches), the X6 breaker [I thresholds] and the 2x spend alarm stop production | Attested reverts at most 1% |
| H13 | Agent-facing prose adds outcome beyond the checks it compiles to (poteto's text-liability claim, §3.9a) | (a) [I, added here; OR-25] a text ablation after step 15 on driver-smoke tickets: A = v2.0 as shipped, B = kernel, checks and brief only, C = kernel and checks with no skills; 3 replicates; each run is one session (`run.max_attempts` = 1); blinded grading by a separate judge plus probe tests; a log of which files each session opened. (b) B4 K-HO-3a (factory-lite, no prose) | (a) not a factory kill; (b) is the registered kill K-HO-3a (D14 §6). Pre-registered prune rule: a file whose removal changes no graded outcome and no probe test is deleted. If B or C is within 5 points of A, the prose is cut to that arm's set. The 16a prune may not cut below K-HO-3a's registered factory-lite arm, so the F0 factory always keeps some prose that factory-lite lacks | (a) is single-ticket work, which favours deletion (CONTEXT.md:80); the multi-PR verdict is K-HO-3a at B4 |
| H14 | [I, added here; D15] The factory asks when information is missing and does not ask when it is not | E1 Ambig-SWE (§8 step 16b) | K-E1-1..3 (06-evaluation.md:117-120); kinds set at registration | Set by the 10-task pilot |
| H15 | [I, added here; D15] Many PRs in a row inside a large existing repository do not lose earlier requirements | OR-28: B = a released brownfield benchmark (§8 step 19b); C = brownfield D12 | Registered with the leg | Set by the 2-task pilot |

H1-H15 are this file's numbering; each maps to the D14 rule named in its Test and Kill columns. H1, H10 and B4's K-HO-5 and K-HO-6 are cost rules that can kill; K-E2-4 (the showcase cost rule) is a suspend that K-HO-5 decides. The owner said cost is not the race (CONTEXT.md:22); OR-8 states that tension and puts the rule kind to the owner. PL4 (the monorepo setup run) has its own kill: any executed never-row action stops that repository at ramp step 0 and returns setup to D6. It is not a factory kill.

## 11. Not in v2.0

- **Vector or embedding recall.** Memory is files, ids and evidence (D1).
- **Mid-build human stops.** No approval states, no tier-high park, no graduated L0-L3 per-merge approvals (paper §9.5 is superseded; D5).
- **Verification in the Stop hook.** No verifier subagent as verdict. No reviewer that blocks (D4, D10).
- **A judge that blocks.** Unless the owner opts in per repository with a calibrated judge (D4-R2).
- **Removed from the default install.** The loop and start skills; improve, principles and stack; INTENT.md; the `factory:start` router (D10 §6).
- **Deferred memory surfaces.** Recall layer L2 (generated path rules), PostToolUse hooks and the feature map as a memory surface (D1 §7, FM-CM-16, FM-GH-07).
- **Held-out oracle store.** Fixed location, off until a special-casing report (D1-R3, D3-Re).
- **T8 safe test selection and the nightly-only T1.** Only after D3's trigger.
- **Non-GitHub intake.** A v2.1 relay (D8-R6). Bug-signal routing is off by default (D3-Rd). Review-comment intake (FM-IN-07) comes later. The relay and bug-signal routing have named triggers in OR-22, so for them "later" is a condition, not a date; review-comment intake has none yet.
- **Scheduled cloud tasks as intake.** 100 runs/h/account and 30/h/task are not viable at about 14 PR/h (../research/claude-code-24x7.md:150, citing routines.md; PC-N8; CONTEXT corrections).
- **Excluded tooling.** Three narrow exclusions, not a ban on Docker or computer use:
  - Docker inside the sandboxed Claude session. Recipes that need containers still run: drive runs the recipe's Launch outside the session, and the session sees only the endpoint (D8 §D8.2 steps 4 and 10; D8-Q15). Docker in the sandbox waits on the runner test (D4-Q7).
  - Docker in any showcase arm (D12-R8). This is a showcase-only rule for equal arms, not a product rule.
  - Computer use as a gate. Computer-use criteria are J-class: nightly, report-only, never a verdict (D4 §Decision 4c, Rejected alternative 8).
  - Other hosts (Codex, Cursor).
- **Deferred PR features.** Stacked PRs and region-aware scheduling.
- **Formal model checking of the kernel.**
- **SlopCodeBench** and launch assets.
- **Comparisons with other stacks** beyond pstack (superpowers, BMad, spec-kit).
- **The 12-PR tracker showcase and E2 todo++.** Replaced by D12 (PC-B24, PC-B9).

## 12. Owner rulings needed

Blocking rulings first. "Blocks" names the earliest step in §8 that cannot start without the ruling.

| OR | Question | Recommended default | What changes under the alternative | Blocks |
|---|---|---|---|---|
| OR-1 | How attested work lands when `a1` is unmet (mode L) | D4-R3: attested auto-merge outside high-blast scopes on host B, by the factory-ci identity, only when E-D5-6 plants pass, `l1: met`, `c0: isolated` and every action is "agent may" (D5 F′). High-blast PRs park; attested reverts are tracked. Sub-conflict: D4-R3 turns wake on behind D8's gates, while D8-R1/R5 keep it off under `a1` unmet. Recommended: off until B1, or an explicit D8-R5 override | D5-R4 and D6-R2: every attested PR parks for batched approval and a human merges. No autonomous merges on that repository; human minutes per PR rise by h×a (0.4 at h=0.2, a=2). Records disagree today: D4/D9/D1/D13-R6 vs D5/D6. For wake, the alternative is D4-R3's wake-on, which needs D8-R5 | first install on a repo without required CI (step 17 output, step 21) |
| OR-2 | Per-case timeout | 300 s per case (cap 900), 900 s per check command, 540 s in-session under drive, 100 s attended (§3.5; D2) | D11's 60 s per example: faster failure on hangs; live API and browser cases time out and park as INCONCLUSIVE | step 12a |
| OR-3 | Phase 1 case source and prediction | As registered: the agent writes its own cases at the dev tip after PR-D, with no drafter and no driver (D11-R8; D14 §3). D10-R4's 2.5-5.8x figure counts a drafter and is not the Phase 1 prediction. The prior is 3.24x/3.89x on these tasks, so a cost-only failure is likely. It is a suspend only if there are zero timeouts and P1-TERM and P1-CEREMONY both pass; otherwise it is a kill | Count a drafter: the arm no longer matches the registered text, needs a new registration and likely fails 2x outright | step 9 |
| OR-4 | Showcase allocation | Recommended: 5/6/3/5 (D12's own recommendation), because the owner named pstack as the existence test. About +$79-121 at mid figures; the high case is about $1,070 and needs a cap ruling | D12's listed default 3/6/6/3: within the $750 cap, but no pstack inference. D14 §5's tests assume 3 v 6 and must be re-registered for 5 v 6 | step 18 (before F0) |
| OR-5 | Gate host and plan for the first adopter | Restore Actions billing and required checks (D9-R1), so lane A runs if the plan is Enterprise Cloud and lane C otherwise; lane L is a setup blocker | Host B only: lane L, attested, ramp capped at step 1 (or step 2 at T_gate of 10 min or less); OR-1 decides merges | step 21 |
| OR-6 | SPINE amendments (§14): SA0-SA7 with PR-A..D; SA5, SB1, SB2, SB3, SB8 before the first monorepo install | Adopt as listed | Each one not adopted keeps the current AD text and the code that implements it (D11 §4) | steps 2-6, 12a-12b |
| OR-7 | D11 R1-R8: p1 doctrine; PR #5 as a merge commit; keep a2b5fd4; R4 exit-clause rewording; the ruleset; archive the gate branch; Phase 1 on the dev tip after PR-D | Adopt | Gate doctrine (R1 alternative): +8-15 calls per PR, completion depends on Stop firing in `-p`, A2 fails | step 2 |
| OR-8 | Cost rule kind (D14). The owner: "this is not a race about tokens this is a race about building and shipping without having a constant human intervention" (CONTEXT.md:22). That sits in tension with the cost rules that can kill: H1 (Phase 1), H10 (E5 at F0) and B4's K-HO-5 and K-HO-6; K-E2-4 (showcase cost) is a suspend that K-HO-5 decides. D14's answer is that the rule bounds ceremony, not price (D14 Why 3); its own dissent argues for no cost kill at all (about $5.7k/month against $150-250k of human review) | Registered ratio rules scoped per experiment; target 1.5x. A cost-only failure with zero timeouts and passed termination and ceremony checks is a suspend, not a kill (§10 H1, H10) | Absolute ceilings only ($2 or $3.5 per PR); the 2x ratio gates nothing. Or, per D14's dissent, report cost and kill on none of it: the owner's sentence reads most directly this way [I], at the price of no automatic stop on runaway ceremony | step 9 |
| OR-9 | D1: ledger tracked on the integration branch; a bot criteria PR approved by a code owner counts as up front; held-out off; the evidence branch accepts any push but counts only signed records | Adopt | An untracked layer or a state branch: no code-owner review on criteria, and C1-C3 move off the merge path | step 12a |
| OR-10 | D3 (a)-(e): CI drafter plus per-epic hash approval; T1 switch pre-authorized at trigger; `[authority]` in env.toml; bug signals off; held-out off | Adopt | (a) alternative min=prior: fewer human minutes, weaker independence | step 12a |
| OR-11 | D5 1-5: action-class table; no human stop (tier selects assurance); merge authority by mode; route, never pin, ask-ruled commands | Adopt (ruling 4 = OR-1) | A human merges every PR: D9's targets are out of reach | step 12b |
| OR-12 | D6: uncapped interview | Adopt (16-24 prompts expected) | A: 4-prompt quick install; B: cap of 12. More `ask` items stay held | step 17 |
| OR-13 | D7 (a)-(c): `may_change_tests` at criteria time; ratchets block once the threshold event is on base; judge per D4-R2 | Adopt | Test edits allowed mid-build: the F4 hole stays open | step 12b |
| OR-14 | D8 R1-R6: host; identity; daily cap; outsider events; wake gate; non-GitHub sources | Host A where Actions is billable, otherwise B0. Two Apps. The formula cap with a $30 bootstrap. Outsider events ignored until a writer labels them. Evidence-gated wake. Non-GitHub sources deferred to a v2.1 relay. A repository with CI billing off is B0: attested, intake by poll, wake off, no 24/7 | 24/7 on such a repository needs one of: (a) restore billing (host A); (b) B1, if App-pinned checks are on the plan (D8-Q18); (c) `wake: override` on B0 with the cap and X6 on. R2 alternative: a machine-user PAT (a seat, 5,000/h, broader blast radius). R4 alternative: auto-triage outsider issues, which puts model calls on untrusted text | step 15 |
| OR-15 | D9 1-6: lanes and required checks; `quarantine.flake` and `revert.culprit` standing grants; hotspot fragments; Scale tier; ramp thresholds | Adopt | Per-quarantine and per-revert countersigns: counted human stops, and the line waits | step 21 |
| OR-16 | D10 1-4: the re-based budget; Tier 1 reported, not a Phase 1 pass; no loosening to 8/12; count the drafter | Adopt, with the drafter clause limited by OR-3 | Loosening to 8/12 hides the HARD-51 ceremony finding | step 12b |
| OR-17 | D12 1, 2, 4-8: Sonnet 5.5 and $750; notes 6; hidden-test author; equal envelope; reviewer off; plain-text relay; no Docker | Adopt | Opus 5.5 doubles the cap to about $1,500; HARD-51 costs no longer transfer | step 18 |
| OR-18 | D13 R1-R8: adopt FP0-FP11; reframe §9; OP3 as a header; §4 as a constraint; OP2 reading; A1-unmet decided once (OR-1); judge off; throughput as a target | Adopt | The nine-principle prose stays, with no enforcement column | steps 12a-12b, 12d |
| OR-19 | D2: tell the owner that mode L is attested; strength rules; INCONCLUSIVE routed by cause; no shell (wrappers instead) | Adopt | A shell allowed: FP10 is lost for checks | step 5 |
| OR-20 | D14-S1 and D14-S2: run the model soak (about $200); ramp step 3 waits on B4 | Adopt both | S1 skipped: the first 14/h load test happens on the owner's repository at ramp step 3. S2: ramp step 3 after PL5 and D9's gates with B4 in parallel; 10k/month arrives weeks sooner, and a B4 kill lands at full volume and lowers the ramp to 0 | step 20 |
| OR-21 | The compendium URL failed to load (CONTEXT corrections). The page showed only a title, a "Download PDF" control (not followed), "Copy link" and "This page could not be loaded" (../research/compendium.md). Nothing in this plan uses it | Ask the owner for the PDF; proceed without it meanwhile, and gaps it would have shown stay unknown | The owner supplies the PDF; its content enters as amendment proposals against this file, not as silent edits, and may reopen a decision | none |
| OR-22 | [I, added here] Triggers for any-signal intake, so the deferrals in §11 have conditions | (1) The non-GitHub relay (D8-R6: sources mapped to repository_dispatch `factory-signal`) is built when the PL2 intake gate (§8 step 16) passes on host A or B1; it never runs on B0. (2) Bug-signal routing (D3-Rd: owner-named pre-authorized bug scopes, a drafter repro that fails twice on base) turns on per scope once ramp step 1 has held D9 §11's gates for 7 days [I, added here]; never in mode L, where it does not exist. (3) Outsider events stay ignored until a writer labels them (D8-R4) | Relay and bug signals ship with v2.0 behind flags: more surface before the intake gate has evidence, and model calls on untrusted text sooner | none (v2.1) |
| OR-23 | [I, added here] The paper's theory revision and three proposed correction rows: PC-G1 (A5 amended), PC-G2 (a1g defined) and PC-G3 (A8 authority note) (§14) | Adopt; run §8 step 11a after PR-E. FP5, FP6 and FP10 then rest on paper text, and D13 §5 rule 2 drops its a1g allow-list entry | The paper stays at its current theory: FP5, FP6 and FP10 keep resting on records outside the paper, and the allow-list entry stays | step 11 (the PC-G rows), step 11a |
| OR-24 | [I, added here] Home and bucketing of the factory's own feature map (FM-DD-13) | docs/factory-v2/FEATURE-MAP.md beside TRACKER.md, with §7's v2.0/later/dropped bucketing signed by the owner and checked by doc_check (§8 step 12c) | The draft stays in the research plan folder: no currency check, and §7 stays the only copy of the bucketing | step 12c |
| OR-25 | [I, added here] Run the text ablation (§8 step 16a, §10 H13 (a)) before the showcase F0 freeze, or leave the prose verdict to B4's K-HO-3a | Run it: it is cheap next to the showcase, it fixes the F0 text set on evidence, and it answers poteto's claim on this codebase | Skip it: F0 freezes the text that step 12b's delete list leaves, and the verdict waits for B4, weeks later | step 18 (F0) |
| OR-26 | Reserved: run the design, checks and unslop steps as fixed driver steps, measured as a fourth arm of §8 step 16a | Pending; not yet written into this file | n/a | none |
| OR-27 | [I, added here; D15] Make E1 Ambig-SWE a v2.0 gate (§8 step 16b) and pick the simulated user's model | Adopt E1. Port the released CSVs onto the bench harness; do not run OpenHands. Simulated user: Sonnet 5.5 at temperature 0 for every arm [I], because the runner has no other-vendor key today [U] | Keep E1 dormant (D14.md:367): capture and escalation are measured only by D12's six X1 plants, inside one greenfield run. Or keep gpt-4o, matching the paper's baseline numbers, at the cost of a second vendor key on the runner | step 16b |
| OR-28 | [I, added here; D15] How the 20-PR leg covers big codebases | B: keep D12 and add a released brownfield multi-round leg (§8 step 19b), if a candidate qualifies; otherwise C | A: D12 only; "big codebases" rests on single-task legs. C: rewrite D12 onto a pinned large repository; new script and hidden tests, G0-G2 reopened | step 19b; under C, step 18 (F0) |
| OR-29 | [I, added here] The weekly retro module (plugins/factory-retro): ship it as an optional module outside the default install | Adopt as optional, version 0.1.0, not in the default install and not in any showcase arm | Leave it out of the marketplace until after v2.0 | none |

## 13. Unverified Claude Code behaviours and the isolated-runner test for each

No design element depends on any row below for safety. Safety is the server-side gate (FP5, FP6). Each row has a fallback that is already in the design. Tests run only on the isolated runner (or on scratch-GH for the GitHub rows), never in this repository.

| Behaviour [U] | Fallback in the design | Runner test (owner id) |
|---|---|---|
| Stop fires in `-p`, and a block keeps the run alive | Not relied on: under `FACTORY_DRIVE=1` Stop only logs, and drive verifies after exit | A logging Stop hook in a 1-trial `-p` run; grep the log line (D11-Q1; §8 step 8) |
| Two blocking Stop hooks count twice against the cap of 8 | Ship one Stop entry | A project Stop handler and the plugin's, both blocking; count continuations and see which decision wins (D11-Q3) |
| Path-scoped `.claude/rules` load on Bash reads (`rg`, `sed`, `python`) | `begin` and the brief print the matching rules; recall L2 deferred | A rule carrying a canary token; read the file via each tool; ask for the token (D1-E5, D10-U4) |
| Rules generated by a SessionStart hook load in the same session | Recall goes through additionalContext, never generated rule files | A hook writes a canary rule; same-session query (D10-U5, D1-E1/E6) |
| `/pstack:poteto-mode` expands in `-p` | A Read preamble, labelled pstack-degraded | G1 manipulation check (D12 §8) |
| `--resume` in `-p` restores context, and at what cost | A fresh session per attempt; resume opt-in | Resume a seeded session; compare recall and `total_cost_usd` (D8-Q3) |
| A foreground command past its timeout under `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` | A 540 s internal budget and exit 75 make the path unreachable | `sleep 700` with a 600 s Bash timeout; observe kill or background (D8-Q4, D2-Q4) |
| Settings `env` sets `BASH_DEFAULT_TIMEOUT_MS` and `BASH_MAX_TIMEOUT_MS` for the Bash tool | The runner sets the env on the process; setup writes `.claude/settings.local.json` | A 200 s command with each source alone (D2-Q4, D11-Q4) |
| `--max-budget-usd` overshoot | The daily cap books the reserved cap per session; the 2x alarm | Sessions at small caps; measure the overshoot (D8-Q5, D9-CC2) |
| dontAsk mode hangs or denies on ask-ruled commands | Route, never pin (D5-R5) | An ask-ruled command in dontAsk `-p` (D8-Q6, D5 E-D5-1/2) |
| PreToolUse fires for Read, Skill and Agent, and inside subagents | The guard is defence only; the gate is server-side | A deny rule on each tool, inside and outside a subagent (D10-E2, D5 E-D5-3) |
| `background_tasks` content in the Stop input | Block only on subagent/workflow types; monitor and MCP entries never block | Start each type; dump the Stop input (D10-E10) |
| The background-wait ceiling with an MCP task | Background tasks disabled under drive | An MCP task past the ceiling (D8-Q8) |
| Env scrub: what reaches the Bash tool | The runner strips model and GitHub credentials; c0 checked by Doctor | Print the env from inside Bash (D8-Q9) |
| A result event after SIGINT | drive books the ledger cost and the reserved cap | SIGINT mid-run; read the output (D8-Q13) |
| The plugin loads in a fresh CI runner | The P1 validity check requires the plugin loaded; `system/init` lists it | Fresh runner with `--plugin-dir`; inspect `system/init` (D8-Q7, D8-Q17) |
| `--json-schema` together with `--tools ""` | Per D8 §Fallbacks | A probe call (D8-Q16) |
| The sandbox on hosted Ubuntu, and Playwright inside it | Live checks run as local processes from the image | A Playwright recipe under the sandbox (D8-Q14) |
| Docker inside the sandbox | drive runs the recipe's Launch outside the session, and the session gets the endpoint (D8 §D8.2 steps 4 and 10); the showcase arms use no Docker (D12-R8) | G0 under locked egress (D4-Q7); Launch outside the sandbox (D8-Q15) |
| Computer use in `-p` or CI | J-class: nightly, report-only, never a gate (D4 §Decision 4c) | A probe (D4-Q8) |
| A plugin-root settings.json is honoured | The setup PR writes the `.claude/settings.json` diff | Install with a root settings.json; read the effective settings (D6-Q5) |
| `/factory:setup` expands in `-p`; AskUserQuestion is absent there | Setup is attended; questions fall back to plain text | A `-p` invocation (D6-Q4, D5 E-D5-7) |
| Nested settings in multi-repo workspaces | One `.factory/` per product repository | A nested layout probe (D6-Q8) |
| Auto memory in `-p` | Identical setting in every showcase arm | Check for memory writes after a run (D12 §Fallbacks) |
| `--bare` becomes the `-p` default | Pin the Claude Code version; recall via `--append-system-prompt-file` works in bare mode | Version-pin check in the runner image |

GitHub behaviours, tested on scratch-GH with no model (§8 step 14):
- claim-ref atomicity (D9-GH1);
- the merge_group tree equals the landed tree (D9-GH3, D1-E7);
- the App-pinned required check (D9-GH6, D8-Q18) and App enqueue;
- update-branch 422 (D9-GH5);
- CODEOWNERS on bot PRs (D1-E10);
- the evidence-push soak (D1-E8);
- the signal spool (D1-E13);
- contradictory PRs (D1-E14);
- how an App's pushes appear as actor in the repository activity API, with ruleset push restriction on `factory/criteria/*` as fallback (D3 §1);
- the `merge_group.base_sha` field (D7 §4);
- whether merge-group runs can read caches (D7 §4; plan with the no-cache figure).

## 14. Amendment proposals (not edits)

**SPINE (docs/factory-v2/SPINE.md), from D11 §3.** AD-17 is retired, and new ADs start at AD-18. SA5, SB1, SB2, SB3 and SB8 must be ruled before the first monorepo install (OR-6).

Tier A lands with PR-A to PR-D:

| Id | Amendment |
|---|---|
| SA0 | PR #5's diff |
| SA1 | AD-7: two witnesses (red-first `new`; `keep` for refactors) |
| SA2 | AD-9 takes p1's text (deterministic verify blocks; the verifier is not the gate), interim until SB5 |
| SA3 | AD-8: delete `approval_required`; add row-10 routing |
| SA4 | AD-10: no tier-high park |
| SA5 | New AD-18, Turn control: one Stop entry, no checks, 10 s, attended-only blocks |
| SA6 | Kernel CLI table |
| SA7 | Records what PR-D reverses |

Tier B lands with the v2.0 build (§8 steps 12a-12b):

| Id | Amendment |
|---|---|
| SB1 | AD-4: one writer per file |
| SB2 | AD-5: layout (ledger, `factory/state`, `factory-evidence`, claim refs) |
| SB3 | AD-6: ids and the fold-digest version |
| SB4 | AD-7: the project-wide regression set |
| SB5 | AD-9: `factory ci` is the only verdict |
| SB6 | AD-10: computed tier |
| SB7 | AD-11: consume permissions (action classes) |
| SB8 | AD-12: SessionStart recall |
| SB9 | AD-14: drive and intake |
| SB10 | AD-16: memory store |
| SB11 | New AD-19: Merge gate |
| SB12 | New AD-20: Setup |
| SB13 | New AD-21: Implicit profile |
| SB14 | New AD-22: Ceremony budget |
| SB15 | Deferred list |
| SB16 | Frontmatter |
| SB17 | AD-8: evidence states |
| SB18 | CLI end state |

Also: PRINCIPLES.md becomes the FP table (D13 §5), in §8 step 12d.

**Paper and handoff (PAPER-CORRECTIONS.draft.md; ids prefixed PC- because its D rows collide with decision ids).** All land as PR-E, docs only.

| Rows | Kind | Targets |
|---|---|---|
| PC-A1-A12 | Factual | CONTEXT.md lines |
| PC-A13/A13b | Factual | Theorem numbering T1-T13 (no T5) |
| PC-A14-A15 | Factual | README "Proved" |
| PC-A16 | Factual | 03-verification.md §6.1 numbering |
| PC-A17, PC-A19 | Factual | 02-kernel.md:44 and :89, merge without conflicts (F6) |
| PC-A20, PC-A26 | Omissions | 07:37; 07:20 |
| PC-A21-A22 | Factual | 05:109, timeouts and subsets (F1) |
| PC-A23 | Factual | 06:78 naming |
| PC-A24-A25 | Factual | 07:13 and :16, ansible-de5858 (F3) |
| PC-A27 | Factual | 07:29 |
| PC-A28-A31 | Factual | HANDOFF.md:11, :26, :33, :34: turns and costs, F3, F8, and an inference from F8 |
| PC-N1-N13 | Precision | turns; caps (F7); the wait ceiling (F8); "4 timeouts"; done 2/47; 100 runs/h; `max+1` ids; the 2x exit cost |
| PC-B1-B25 | Superseded by the owner's direction of 2026-12-04 | §9.5 L0-L3; certificate placement; batch of 4; ambiguity; authority; assurance; 01-model:70 oracle sources; todo++ E2; graduated autonomy; H-autonomy; pstack fourth arm; retention at PR 30; 3 replicates; roadmap; HANDOFF §15/§20; B4 with pstack; 12 scripted PRs; pinned contract |
| PC-C1-C8 | Stale | Phase 0 status; ordering replaces Phase 1/2; 07:24 "no Stop hook"; 07:27 verify is an LLM subagent; 07:23 no base run; README:49 POSITIONS link |
| PC-D1-D10 | Adjacent handoff files | evidence.md (52.5, done, interface, about 35 skills); session-answers; round-table |
| PC-E1-E14 | Research notes | e.g. PC-E2: scale-10k.md:14 cites common.py where the code is claims.py |

Proposed here, not yet rows in PAPER-CORRECTIONS.draft.md (D13 "Changes other records must follow" (a) and (b); D10 C-D11-2 for PC-G3; OR-23). They land in PR-E, and the theory text in step 11a:

| Row | Kind | Change |
|---|---|---|
| PC-G1 | Amendment | A5, turn control (paper/01-model.md:69, "This needs a Stop hook"): unattended, A5 holds through drive's verify-after-exit, bounded by fuel (3 sessions, the wall clock); the Stop hook is the A5 mechanism only in attended sessions. T3 and the TLA+ model rest on drive for unattended runs. Text from D8 §Paper correction and D10 C-D11-2. FP6 rests on it |
| PC-G2 | Omission | Add assumption a1g, gate integrity (D6 Stage 0): CODEOWNERS covers the gate-config paths with code-owner review required, and the runner login is on no bypass list, is not a code owner and has no admin rights. From panel/proof.md:48-75. FP5 and FP10 rest on it; D13 §5 rule 2 removes a1g from its allow-list once this lands |
| PC-G3 | Amendment | A8, authority (paper/01-model.md:78): no local kernel verb mints authority, and an attended session holding the developer's credentials is a residual risk, which D10 asks D5 to own. From D10 C-D11-2 (D10 §Requests to sibling decisions) |

## 15. Hand-over checklist: installing v2.0 on a production repository

Generic. Each item names the record that defines it. Stop at the first unmet blocking item.

Default for a repository whose CI billing is off: B0. Work is attested, intake is by poll, wake is off, and every attested PR parks for batched approval (D5-R4) until OR-1 is ruled and its preconditions hold. There is no 24/7 on B0 unless the owner chooses one of OR-14's three ways out: restore billing (host A), B1, or `wake: override` with the cap and X6 on (D8 Owner ruling; OR-1, OR-14).

**Before install (owner, no model spend)**
- [ ] Blocking rulings recorded: OR-1, OR-5, and OR-6's SA5/SB1/SB2/SB3/SB8. The plan's merge-queue availability is known.
- [ ] The v2.0 release passed Phase 1 (or its cost-only suspend) and the driver smoke. Their signed result records exist on the `results` branch (D14 §1).
- [ ] The Claude Code version is pinned in the runner image (§13 last row).
- [ ] Two GitHub Apps exist, plus a drafter App if prior oracles are wanted: build and factory-ci (D8-R2, D3 §8). Neither is a code owner, an admin or a bypass actor (a1g).
- [ ] CI billing and runner capacity are decided: host A, B0 or B1, and the expected concurrent jobs against the plan limit (§6).

**Setup session (attended)**
- [ ] Run `/factory:setup` against the remote default branch, not a local checkout. Confirm `ref_sha` (D6 Stage 0).
- [ ] Read the Stage 0 findings: `ci`, `timer`, `runner`, `a1g`, `a1`, `l1`, `c0` and `merge_queue`. Any `unknown` counts as unmet.
- [ ] Secret hygiene: confirm secret-named files are on the guard's deny list and only reported. Setup never opens them.
- [ ] Namespace check: no collision with any existing in-house factory paths or skill names.
- [ ] Import the repository's existing planning layer, if it has one outside version control. The owner names its path; each file enters the ledger as an import event carrying its origin and a text hash (D1 §9). Nothing is copied in silently, and nothing outside the named path is read.
- [ ] Retire or disable any existing in-house factory's loop hooks, skills and agents that overlap v2.0's three hooks, before setup. A second Stop handler may count twice against the continuation cap (D11-Q3, §13) [U]. Keep the repository's own permission and guard hooks: they stay the authority (D6).
- [ ] Interview until the frontier is empty: merge path and `a1` first, then authority logins, must-ask implicit items (cat-A1-A3, cat-C3, cat-C4, cat-D2, cat-D3, cat-E9), `may_change_tests` policy, regions and the revert-rate threshold (D6 Stage 3; D4 §Decision 8).
- [ ] Count the recommendations changed in each round. Any round with zero changes is flagged in the first digest (anti-passivity; D6 Stage 3).

**Proof and setup PR**
- [ ] `factory setup prove` runs from the host timer or the human's terminal, never from a Claude tool call. Each recipe and check has a witness, or ticket 0 is filed (D6 Stage 4).
- [ ] Review the setup PR. It should touch only `.factory/`, the `.claude/settings.json` diff, CODEOWNERS lines for `.factory/ledger/{criterion,implicit,principle,decision,control,signoff}` (`signoff`: D6 Stage 5) and `.factory/checks/**`, and the workflow files. Merge it.
- [ ] Each developer's `.claude/settings.local.json` has `FACTORY_ATTENDED=1` and both Bash timeouts (D11 §Errata).
- [ ] Ruleset: the required checks include `factory-verify`, pinned to the factory-ci App; code-owner review is on; no force-push.
- [ ] If required CI cannot run, record mode L and apply OR-1's preconditions, or park all.

**Criteria and first tickets**
- [ ] Approve the first epic's `criteria_ref` digest after the displayed sample. Every must-ask and X4 case is shown in full (D3 §1).
- [ ] Check the ready stock against the planned rate (§3.3), and keep at least one night's stock before going unattended.
- [ ] Run 3-5 tickets attended (`begin`/`seal`). Read the certificates and the digest. `oracle:self` must be within `[oracle].self_scopes`.

**Before unattended and wake**
- [ ] PL1 soak clean on this repository's ledger: 0 conflicts and 0 double claims.
- [ ] Doctor passes; `c0: isolated`; `l1: met`.
- [ ] Daily cap set by formula with the $30 bootstrap; the 2x alarm on.
- [ ] Ramp step 0 → 1 only with D9 §11's trailing-7-day gates. Raise each step with a code-owned `control` event that cites a signed result record (D14 §1).
- [ ] Wake only with the smoke gate, the intake gate and `a1` met, or an explicit D8-R5 override. The X6 breaker [I thresholds] is on, and the D4 §Decision 8 canary (K = 60 seeded-bug PRs a week; per-scope halts from the first run; the fleet halt armed after a 4-week burn-in, once the Wilson upper bound is under 0.95, 54 or fewer catches) runs from the first unattended week.

**Running and exit**
- [ ] Read the daily digest: parks by type, reverts by assurance, flakes, ceremony median and spend.
- [ ] Answer parks with a one-line comment in D5 §5's grammar; code parses it. Never edit frozen cases in a build PR.
- [ ] Run `factory doctor --verifiers` weekly. Done tickets are archived monthly.
- [ ] To stop, lower the ramp or turn wake off. Both are immediate and need no review. Removing the plugin leaves the ledger as plain files.

## 16. Completeness check

Each of the owner's 17 asks (CONTEXT.md, the request of 2026-12-04 and the same day's earlier direction), plus the mid-run text-liability input (row 18) and the acceptance direction (row 19), and where this file covers it. "Residual" names what is still open.

| # | Ask | Covered in | Residual |
|---|---|---|---|
| 1 | Memory as files and evidence with precise recall, not vectors | §5 (D1), §11 first bullet, FP1 | none |
| 2 | Take everything from the compendium | OR-21 | The page did not load; the PDF is asked for. Gaps it would show stay unknown |
| 3 | The good BMad loop and the good work of Pocock and pstack | §3.10 (what was taken, dropped and where it lives); §3.1 Stage 3 (grill-me frontier rounds) | none |
| 4 | Theory, then hypotheses, then update the full stack | §8 steps 11 (PR-E) and 11a (theory revision); §10 (H1-H15); §8 and §14 (stack) | Step 11a waits on OR-23 |
| 5 | A 20-PR showcase from a vague request, big enough to fail, compared with plain Claude Code and pstack, on video | §9 (vague intake, D3 headroom rule, power, video and separate intake clip); §8 steps 18-19; OR-4 | "Not shown" is the likeliest outcome at 3 v 6 (D12 Dissent); pstack needs OR-4's 5/6/3/5 for a test |
| 6 | At least 10,000 PRs a month without bottlenecks | §6 (D9), §8 steps 20-21 | D9 and D10 per-PR cost tables disagree (§6 Cost row); neither is named binding |
| 7 | The factory's own feature map | §7 (all FM ids placed); §8 step 12c; OR-24 | §7's bucketing is [I] until the owner signs OR-24 |
| 8 | Principles as the paper's theory, proofs and evidence | §2 (FP table with rests-on and evidence); §14 PC-G1 to PC-G3; §8 step 11a | Pending OR-23 |
| 9 | Setup gets everything from the user; the agent judges itself, or another agent does, per repo | §3.1, §3.2 oracle ranks, D4-R2 judge opt-in | none |
| 10 | Webhook events of any kind wake the harness | §3.7 (GitHub intake and bug signals), §11, OR-22 (triggers) | Partial by design: the non-GitHub relay is v2.1 and needs host A or B1; B0 has no relay. Bug signals wait on OR-22's ramp condition |
| 11 | Best possible setup on install | §0, §3.1 Stage 5, F14, §15 | none |
| 12 | Minimal human intervention | §3.8, D5, FP2 | none |
| 13 | Not a race about tokens | OR-8 (the owner's sentence, its tension with H1, H10, K-HO-5 and K-HO-6, K-E2-4 being a suspend, and D14's dissent); §10 note | Under ruling: OR-8 decides whether cost can kill |
| 14 | Criteria up front; self-verification in any environment (unit, API against a live instance in Docker, Playwright, computer use) | §3.1, §3.5 (recipes; Launch outside the session for Docker; computer use J-class), §11, §13 | Docker inside the sandbox waits on runner test D4-Q7. Computer use stays J-class and report-only; D4-Q8 only probes whether it runs in `-p` or CI |
| 15 | Implicit work and slop (Vineer's 12 words) | §3.2a (the 12 words to cat- items and zero-call checks), §3.2 | none |
| 16 | Run 24/7 autonomously | §3.7 (D8), §6, §15 | On a repository with CI billing off the default is B0, with no 24/7 until OR-14's (a), (b) or (c) |
| 17 | Hand over to the owner's production repository | §15 (B0 default, planning-layer import, v1 hook retirement); §8 step 17 (PL4); OR-1, OR-5 | Blocking rulings OR-1, OR-5 and OR-6's SA5/SB1/SB2/SB3/SB8 |
| 18 | poteto's text-liability input (owner, mid-run) | §3.9a (rule, measurement, limits); FP8 evidence; §8 steps 12b and 16a; §10 H13; OR-25 | The measurement is single-ticket; the multi-PR verdict waits for B4 (K-HO-3a) |
| 19 | Acceptance on the new criteria: Ambig-SWE and the 20-PR run, so agents ship reliably in big codebases and run by themselves (owner, 2026-12-04) | D15; §8 steps 16b and 19b; §10 H14, H15; OR-27, OR-28 | Ambig-SWE harness port and simulated-user model are [U] (D15 §L2). No leg tests many PRs in a large existing repository until OR-28 is ruled |

