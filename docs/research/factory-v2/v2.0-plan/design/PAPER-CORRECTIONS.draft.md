# Corrections to the paper, the handoff and CONTEXT.md (draft)

Date: 2026-12-04. Base: `feat/factory-v2` at c730c15, the same as `origin/feat/factory-v2`. Nothing has changed in the paper or the handoff since they were pushed.

**Scope.** Three things are covered:
- docs/research/factory-v2/paper/*.md
- docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md
- v2plan/CONTEXT.md

Section D also lists a few errors in sibling handoff files, outside the scope.

**Conventions.**
- Repository paths are relative to the repository root.
- `v2plan/` stands for docs/research/factory-v2/v2.0-plan/, this plan folder. It holds `CONTEXT.md` and `research/*.md`.
- Line numbers are current: HEAD c730c15 for repository files, and CONTEXT.md as re-read on 2026-12-04 (76 lines). The copy in this plan folder has 80 lines. The 19 rows whose Location is a v2plan/CONTEXT.md line still quote that line correctly in it (machine-checked).
- The quotes in the "Current text" column were machine-checked against the first line each row cites. The "Corrected text" and "Source" columns were not machine-checked.
- A bare file name or line number in a cell refers to the full path in that row's Location or Source column. Short forms: `02-kernel.md` and the other paper files are under docs/research/factory-v2/paper/; `gate.py`, `runs.py`, `intent.py` and `verify_run.py` are under plugins/factory/factory_cli/ on the branch named; `trials.jsonl` and `summary.md` are under bench/swe-pro/results/hard51/; `summarize.py` is bench/swe-pro/summarize.py.
- A citation from a branch other than the current checkout carries a branch prefix.
- F1-F14 are the workflow's fact-check results, which are authoritative.
- "Inference" marks anything no source states.

**Sections.**
- A: factual corrections, by file. A20 and A26 are omissions rather than errors and are labelled so; A31 is labelled Inference.
- N: precision and denominator notes; the text is not wrong but needs a qualifier.
- B: statements superseded by the owner's direction of 2026-12-04.
- C: statements that were true when written but are stale after events since 2026-12-03.
- D: adjacent handoff files, outside the scope.
- E: research-note corrections from F1-F14 that have no row in the three files.
- Then: what was verified unchanged, what was not re-checked, how each F item maps to rows, and the sources.

## A. Factual corrections

### A.1 v2plan/CONTEXT.md

The CORRECTIONS block (:3-16) overrides the rest of the file, but some of its own lines are wrong (A1-A7). Older lines that the block already overrides are still listed (A8-A12, A13b), so the file can be fixed in one pass.

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| A1 | v2plan/CONTEXT.md:6 | "Headless -p DOES wait for background subagents, workflows, Monitor watches and /loop wakeups, up to CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS" | -p waits for background subagents and workflows up to the ceiling (default 600000 ms, 0 = no ceiling). The idle wait restarts each time Claude takes a turn for a background result. Two things run past the ceiling: a background command the main conversation started (it holds the run open until it exits or hits its own time limit), and pending self-paced /loop wakeups (text prompts only, not stream-json input). A Monitor watch ends at its 5-minute timeout or at the ceiling, whichever comes first. Plugin monitors (monitors/monitors.json) do not start under -p. | F8 (code.claude.com/docs/en/headless "Background tasks at exit"; code.claude.com/docs/en/env-vars row CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS); F14 (code.claude.com/docs/en/plugins/components.md, Monitors) |
| A2 | v2plan/CONTEXT.md:7 | "but degraded: no automations, cloud agents, Projects, cursor-team-kit (deslop, control-ui/cli), no cross-vendor review; Claude Code /loop lasts only while the session is open" | "No automations" and "no cloud agents" hold: the benny automation pack is Cursor-only and is dropped from the Claude Code adapter tree, and the adapter skips Cursor cloud agents (environment:cloud maps to a worktree). "No cross-vendor review" holds in part: gemini and other non-Claude panel members run on the session model. The /loop clause is supported (research note, intake-webhooks.md:214): session /loop tasks "fire only while the session runs and is idle, with no catch-up", citing scheduled-tasks.md; F1-F14 did not check it. "Projects" and "cursor-team-kit" are unverified; F9 did not check them. | F9 (cursor/plugins main@eae858f: pstack/README.md:289; harness/pstack/claude-code/docs/harness/claude-code.md, "Cursor-only features"); v2plan/research/intake-webhooks.md:214 |
| A3 | v2plan/CONTEXT.md:8 | "Per trial: about $0.17 (baseline) vs $0.63 (factory)" | Per valid trial: $0.170 (baseline) vs $0.613 (factory), both over 46 valid trials. $0.63 divides by the 45 factory trials that recorded a cost ($0.627), so the pair mixes denominators. $28.19 is a lower bound: element-web QxhRM8Q (valid, reward 1) has no cost_usd and counts as 0. The per-resolved-task figures, $0.21 vs $0.78 over 38 and 36, are correct. | F2 (bench/swe-pro/results/hard51/summary.md:5-6; bench/swe-pro/summarize.py:187; bench/swe-pro/results/hard51/trials.jsonl) |
| A4 | v2plan/CONTEXT.md:9 | "Keep both with denominators until the fact-check settles it." | Settled. Both come from the same 2,415 factory turns. 53.7 = 2,415 / 45 trials that recorded turns (median 56). 52.5 = 2,415 / 46 valid trials, with element-web's missing turn count added as 0. Use 53.7 (45 trials) vs 9.5 (baseline: 447/47 = 9.51; over the 46 valid trials, 439/46 = 9.54). Ratio: 5.64 unrounded, 5.65 from the rounded inputs, so "5.7x" is defensible (N1). | F1 (bench/swe-pro/summarize.py:188; trials.jsonl) |
| A5 | v2plan/CONTEXT.md:12 | "they ship hooks, MCP/LSP servers, skills, agents, monitors, bin/ executables and userConfig" | Add commands, outputStyles, workflows, channels, experimental.themes and experimental.evals. Monitors are experimental.monitors and do not start under -p. userConfig declares values that Claude Code asks the user for; the plugin does not ship them (non-sensitive values go to the user's settings.json under pluginConfigs, sensitive ones to secure storage). A plugin-root settings.json is not documented on the pages read (unverified). The first clause, that the manifest cannot carry settings, permission rules or env, is correct. | F14 (code.claude.com/docs/en/plugins/manifest-reference.md Fields; plugins/components.md; plugins/loading.md) |
| A6 | v2plan/CONTEXT.md:13 | "GITHUB_TOKEN-created events start no workflows (except dispatch events)" | A second exception: a pull_request of type opened, synchronize or reopened made with GITHUB_TOKEN creates runs in an approval-required state. Other pull_request types create no runs. Runs without approval need a GitHub App installation token or a PAT. | F13 (docs.github.com/en/actions/concepts/security/github_token, "When GITHUB_TOKEN triggers workflow runs") |
| A7 | v2plan/CONTEXT.md:13 | "check_run/check_suite do not fire for Actions suites (use workflow_run)" | They do not trigger workflows when the suite was created by GitHub Actions or its head SHA is associated with Actions. The docs do not say the webhooks themselves are suppressed. Also add: GitHub does not redeliver failed webhook deliveries automatically; manual redelivery works for 3 days. | F13 (docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows, check_run and check_suite; docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/redelivering-webhooks) |
| A8 | v2plan/CONTEXT.md:40 | "in -p Claude waits only on its own judgment" | In -p, Claude Code holds the run open for background subagents and workflows after the final turn, up to CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS, and past it for a main-conversation background command (see A1). | F8 |
| A9 | v2plan/CONTEXT.md:40 | "another session reports releasing after 3 - verify" | Settled. The 3 is the gate branch's own counter: gate.max_blocks = 3, read at gate.py:120 and released at :128-131. It counts consecutive blocked gate events in the run history and does not reset on tool calls. The platform cap is 8; it resets on each tool call, CLAUDE_CODE_STOP_HOOK_BLOCK_CAP sets it, and 0 disables it. Inference (F7): the gate's 3 binds first. | F7 (origin/feat/factory-gate:plugins/factory/defaults.toml:39; origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:79-86, :120, :128-131; code.claude.com/docs/en/hooks.md Stop) |
| A10 | v2plan/CONTEXT.md:42 | "a CURSOR plugin; whether it runs in Claude Code is unverified" | pstack documents a Claude Code install: `/plugin marketplace add cursor/plugins`, then `/plugin install pstack@cursor-plugins`. The marketplace entry points at the generated adapter tree ./harness/pstack/claude-code. CONTEXT.md:7 already overrides this heading. | F9 (cursor/plugins main@eae858f: pstack/README.md:24-25; .claude-plugin/marketplace.json:14-15) |
| A11 | v2plan/CONTEXT.md:43 | "~22 playbooks, ~35 skills, 24 one-rule principles" | 22 playbooks; 60 SKILL.md files (36 command skills, 24 principle skills); 2 agents. The Claude Code adapter keeps all 60 skills and both agents. | v2plan/research/pstack.md:15; F9 |
| A12 | v2plan/CONTEXT.md:49 | "Automations: event-driven pipelines" | Add: this is the benny pack. It runs on Cursor Automations, is Cursor-only, and is not in the Claude Code adapter tree. | F9 (pstack/README.md:289; harness/pstack/README.md) |
| A13b | v2plan/CONTEXT.md:31 | "theorems T1-T13" | T1-T4, T6-T13 (12 theorems; there is no T5). Same error as A13. | docs/research/factory-v2/paper/02-kernel.md:65, :67 |

### A.2 Paper (docs/research/factory-v2/paper/)

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| A13 | docs/research/factory-v2/paper/README.md:18 | "theorems T1–T13" | There are 12 theorems; there is no T5 (T4 at 02-kernel.md:65 is followed by T6 at :67). Write "T1–T4, T6–T13" or renumber. Inference: P5 (02-kernel.md:101) may once have been T5. | v2plan/research/paper-and-contract.md:20; docs/research/factory-v2/paper/02-kernel.md:65, :67 |
| A14 | docs/research/factory-v2/paper/README.md:29 | "Proved, under the named assumptions \| T1, T2, T9, T11, T12, T13" | Only T1 (02-kernel.md:55) and T13 (:97) give a proof on the page. T9 (:80) and T12 (:89) are statements only. T2 (:59) has no proof: it is followed directly by T3 at :61 (checked against the file). Move T12 to the existing "Cited result applied here" row at README.md:31 (which already lists T7, T8, T10), since it rests on the cited CRDT result (:43). Put T2 and T9 under a new "Stated, no proof" row, together with T4 and T6 (A15). T11's proof in §7.3 was not re-checked. | v2plan/research/paper-and-contract.md:227 (C15); docs/research/factory-v2/paper/02-kernel.md:55, :59, :61, :80, :89, :97; docs/research/factory-v2/paper/README.md:31 |
| A15 | docs/research/factory-v2/paper/README.md:30 | "Argument sketch only \| T4, T6" | There is no sketch: 02-kernel.md:65 and :67-74 give statements only. Move them to the new "Stated, no proof" row (A14), or add the sketches. | v2plan/research/paper-and-contract.md:227 (C15) |
| A16 | docs/research/factory-v2/paper/03-verification.md:7 (also :15, :31, :48, :66, :77, :85) | "### 6.1 The problem" | Renumber 7.1-7.7 under "## 7." (:5). The cross-references already use §7.x: 01-model.md:57; 02-kernel.md:41, :87, :99; 04-capture-and-human.md:91, :119; 05-judgment-and-shipping.md:58; 07-evidence-and-roadmap.md:9, :42. | v2plan/research/paper-and-contract.md:21 |
| A17 | docs/research/factory-v2/paper/02-kernel.md:44 | "Parallel agents on separate branches can then merge intent without conflicts." | True of the event set, not of the git merge. The ledger is one file, .factory/intent/log.jsonl (plugins/factory/factory_cli/intent.py:39). Two branches that each append a line conflict under git's default merge. `*.jsonl merge=union` fixes local merges only; GitHub's server-side merges ignore it (no official doc; community and Support reports). Conflict-free merging needs one file per event (or per branch), or merges done locally or by a bot. | F6 (local repro on git 2.54.0; github.com/orgs/community/discussions/9288; github.com/kubernetes/kubernetes/pull/70576); v2plan/research/memory-files.md:119 |
| A19 | docs/research/factory-v2/paper/02-kernel.md:89 | "With collision-free ids and tombstone supersedes, merging ledgers is a join on a semilattice" | Add a storage premise: "...and with events stored so that git merges them without textual conflict (one file per event)". Without it, the semilattice holds for the event set but the git merge still conflicts. | F6 |
| A20 (omission) | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:37 | "Collision-free ledger ids; ledger types assumption, feature, escalation, authority" | Omission: add a conflict-free storage layout (one file per event) and a version that is not a line count. Inference: the E0 property tests should include a real two-branch git merge, not only the fold. | F6; F11 |
| A21 | docs/research/factory-v2/paper/05-judgment-and-shipping.md:109 | "two factory timeouts recorded neither" | The two factory trials with no turns or tokens were not timeouts. element-web QxhRM8Q ended with NonZeroAgentExitCodeError (valid, reward 1), and qutebrowser 6znDXUZ with CancelledError (invalid). All four factory AgentTimeoutError trials recorded turns. | F1 (bench/swe-pro/results/hard51/trials.jsonl) |
| A22 | docs/research/factory-v2/paper/05-judgment-and-shipping.md:109 | "both used other trial subsets" | Both used the same 2,415-turn total with different denominators: 52.5 = /46 valid trials (one missing count added as 0), and 51.4 = /47 trials. | F1 (bench/swe-pro/summarize.py:188) |
| A23 | docs/research/factory-v2/paper/06-evaluation.md:78 | "Without this, every arm fails on naming, as ansible-de5858 did (§18)" | ansible-de5858 was not a naming failure, and not every arm failed: the baseline passed 58/58. The factory failed 10 tests because it read the module constant C.GALAXY_CACHE_DIR. The baseline and the gold patch read C.config.get_config_value('GALAXY_CACHE_DIR'), which the hidden fixture redirects. The case for pinning a contract (B13) has to rest on other evidence. | F3 |
| A24 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:13 | "Own examples passed; 9 hidden tests (interface names) missing" | Own examples passed. 10 hidden tests ran and failed (pytest: "10 failed, 49 passed"). The grader shows 49/58 and lists 9 as "missing" because two parametrized IDs truncate to the same name. The cause was a missed config seam, a constant read instead of the config accessor, not interface names. Inference: the verdict column becomes "codebase-convention failure; A6 also applies". | F3 (regrade/test-stdout.txt:13-18 and run-script-stdout.txt:449-459 under the git-ignored bench/swe-pro/jobs/hard51-r1/) |
| A25 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:16 | "The hidden tests expected function names the task did not state." | Wrong premise. The tests exercised behaviour through a config seam: the fixture monkeypatches C.config._base_defs['GALAXY_CACHE_DIR']. The answer "No" can stand, but the class is a codebase-convention miss. Inference: the remedy is a seam or convention check (read config through the accessor the codebase uses, run examples inside the project's own fixtures), not a pinned external contract. | F3; inference |
| A26 (omission) | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:20 | "Current factory against the theory (confirmed in code)" | Omissions (not errors) to add to §19: (a) the completion check runs only the current ticket's frozen cases, and no code path re-runs earlier tickets' cases (true on HEAD, feat/factory-gate, the phase1 branch and chore/phase0-cleanup; dev, main and codex/factory-completion have no factory_cli at all). (b) The kernel stops mid-build for a person: at tier high, plan->build raises FactoryError("approval_required") until an answered park. (c) Intent versions collide as well as ids (N12). | F5 (plugins/factory/agents/verifier.md:30-37; origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:49-59; origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:178-199); F12 (plugins/factory/factory_cli/runs.py:188-191); F11 |
| A27 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:29 | "There are no escalation records, no authority events (A8) and no question inbox." | Partly. The kernel keeps a park/answer pair that works as an approval record: approved() looks for a parked->ground advance with an answer after the tier rose to high. There is no general authority event type and no inbox. Inference: this is a narrow A8 tied to tier, not to an action list. | plugins/factory/factory_cli/runs.py:163-172, :188-191; F12 |

### A.3 HANDOFF.md

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| A28 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:11 | "factory 36/46 (78.3%, $28.19, 52.5 turns)" | 53.7 mean turns over the 45 trials that recorded turns; 52.5 adds element-web's missing count as 0. $28.19 and $7.84 are arm totals over valid trials, and $28.19 is a lower bound because element-web has no recorded cost. | F1; F2 |
| A29 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:26 | "9 hidden tests failed (interface naming)" | 10 hidden tests failed (pytest "10 failed, 49 passed"; the grader lists 9 as missing). The factory patch read C.GALAXY_CACHE_DIR, which the hidden fixture does not redirect. The baseline and gold patches read C.config.get_config_value('GALAXY_CACHE_DIR'). The cause was a config seam, not naming. | F3 |
| A30 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:33 | "in `-p`, Claude waits only on its own judgment" | See A1 and A8. -p holds the run open for background subagents and workflows up to the ceiling, and past it for a background command the main conversation started. | F8 |
| A31 (Inference) | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:34 | "and `-p` may exit" | Inference from F8, not verified at runtime: a foreground Bash call that times out becomes a background command the main conversation started. That holds a -p run open past the ceiling until the command exits or hits its own limit, so -p should not exit while it runs. Raising BASH_DEFAULT_TIMEOUT_MS is still sound. | F8 (code.claude.com/docs/en/env-vars, row CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS); inference |

## N. Precision and denominator notes

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| N1 | docs/research/factory-v2/paper/05-judgment-and-shipping.md:113 | "Mean turns \| 9.5 \| 53.7 \| 5.7×" | Defensible as written: the rounded inputs give 53.7 / 9.5 = 5.65. Unrounded, 53.667 / 9.511 = 5.64 (5.6×). Optionally name the denominators (47 baseline, 45 factory trials). A4 and E3 cite the same ratio. The token rows at :114-115 (+25%, 6.4×) check out. | F1 |
| N2 | docs/research/factory-v2/paper/05-judgment-and-shipping.md:103 | "Stop hook with decision:block, cap 8" | Correct. Add that the count resets on each tool call and that CLAUDE_CODE_STOP_HOOK_BLOCK_CAP=0 disables it. | F7 |
| N3 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:35 | "(cap 8, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`)" | Same as N2. Stop-in-p stays unverified. | F7; F8 |
| N4 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:33 | "`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS` is the 10-minute idle cap" | Correct. Add that the idle wait restarts each time Claude takes a turn for a background result, and that 0 waits indefinitely. | F8 |
| N5 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:11 | "Factory had 4 timeouts, baseline 0." | Correct for agent timeouts (4 AgentTimeoutError). The baseline had 1 VerifierTimeoutError (vuls, invalid, $0.1095). | F2 (trials.jsonl) |
| N6 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:24 | "Last phase reached: verify 29, build 5, none 5, report 4, parked 2, done 2." | Define it as "the last `factory run advance` command the agent issued" (a classify.py regex, not kernel run state), over the 47 factory trials that ran. Unresolved: "none 5" here and "loop never started" at :28 conflict with bench/swe-pro/results/hard51/summary.md:8 ("factory loop ran in 46/46 valid factory trials"). The two use different definitions; not settled here. | F10 (docs/handoff/2026-12-03-swe-pro-postmortem/analysis/classify.py:34-35, :43-44; analysis/classified.json) |
| N7 | v2plan/CONTEXT.md:10 | "reached phase "done" in only 2 of 47 HARD-51 trials" | Read as "issued `factory run advance <id> done` in 2 of the 47 factory trials that ran" (ansible-de5858, reward 0; openlibrary-322d7a46, reward 1). This is not kernel state. | F10 |
| N8 | v2plan/CONTEXT.md:13 | "100 runs/hour/account, 30/hour/task, subscription login" | Not covered by F1-F14. Supported by research notes citing the routines docs (routines.md:466-480). Label them "research note", not "fact-checked". | v2plan/research/intake-webhooks.md:201; v2plan/research/claude-code-24x7.md:150 |
| N9 | v2plan/CONTEXT.md:31 | "§9 graduated approval levels (L0-L3 with per-merge approvals)" | The conflict is §9.5 (04-capture-and-human.md:108-121). Only L0 approves every merge; L1 "merge follows" a certificate read. | docs/research/factory-v2/paper/04-capture-and-human.md:114-115 |
| N10 | v2plan/CONTEXT.md:33 | "Mean turns 9.5 vs 53.7" | Name the denominators: baseline 47 trials (9.54 over the 46 valid), factory 45 trials that recorded turns. The $7.84 and $28.19 on the same line are arm totals over valid trials, and the factory total is a lower bound. | F1; F2 |
| N11 | v2plan/CONTEXT.md:58 | "enforcement in code + weeks-long drift control" | Inference: this is a goal, not a current capability. No branch re-runs earlier tickets' frozen cases. | F5 |
| N12 | docs/research/factory-v2/paper/02-kernel.md:45 | "ids are max+1 (intent.py:82-84), so two branches appending at the same time both create the same id" | Correct as written (moved from A18). Add that versions collide too: the version is the entry count, which equals the line count, so both branches also claim version n+1 with different content. | F11 (docs/factory-v2/SPINE.md:152; plugins/factory/factory_cli/intent.py:68-70, :46-57); v2plan/research/paper-and-contract.md:217 (C5) |
| N13 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:89 | "Exit: cost at most 2x baseline and zero timeouts." | The exit run has not happened, and no result exists. This is a status note, not an error (moved from C3). | v2plan/CONTEXT.md:10 |

## B. Superseded by owner direction 2026-12-04

The direction is in v2plan/CONTEXT.md:22, the owner's verbatim request: about 20 PRs; a pstack comparison is "really important"; "another agent just judging"; 10,000 PRs a month; webhook signals. CONTEXT.md:25-26 adds:
- the human is not in the loop through stops and approvals;
- criteria are set up front, and the agent asks a lot before work starts;
- agents ship alone, around the clock;
- the durable record is files and evidence, not vector recall.

These rows were correct when written. They now conflict with that direction. Only the direction is sourced. The "Corrected text" column is this draft's proposed rewording, inferred from the direction.

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| B1 | docs/research/factory-v2/paper/04-capture-and-human.md:114-115 (§9.5, :108-121) | "L0 Ask \| Approves examples and every merge" | Remove the per-merge human role. The human approves the criteria up front, and merges follow the gate. The L0-L3 ladder goes. By default the human sees only escalations, and agents come back only when required: gaps, contradictions, or irreversible actions not granted up front (CONTEXT.md:22, :56). Most of these are settled at criteria time. Keep the rule-of-three bound (:121) for after-the-fact audit sampling only. | v2plan/CONTEXT.md:22, :25, :56 |
| B2 | docs/research/factory-v2/paper/README.md:12 | "before freeze, at escalations, and at the certificate, never inside the build loop" | The human belongs before freeze, when the criteria are set, and at escalations. The certificate becomes an asynchronous audit record, not a merge step. | v2plan/CONTEXT.md:25 |
| B3 | docs/research/factory-v2/paper/04-capture-and-human.md:72 | "At the certificate \| Reads intent deltas, assumptions and unverified features, not the diff" | The certificate is read as an audit after merge, not as a gate. Make the same change to the Human row at 03-verification.md:29 ("The developer reads the certificate"). | v2plan/CONTEXT.md:25 |
| B4 | docs/research/factory-v2/paper/04-capture-and-human.md:103 (also :41) | "at most 4 per batch" | Keep 1-4 questions per AskUserQuestion call; that is a tool limit and :41 stays. Allow as many rounds as the criteria need before freeze ("ask a lot before"). | v2plan/CONTEXT.md:25 |
| B5 | docs/research/factory-v2/paper/04-capture-and-human.md:85 | "Ambiguity: a decision point (§8) that is not derivable from C or L" | Ask at criteria time. Mid-build ambiguity falls back to assume-and-record (as the headless rule at :106 already does) and is audited afterwards. | v2plan/CONTEXT.md:25 |
| B6 | docs/research/factory-v2/paper/04-capture-and-human.md:88 (also 01-model.md:78) | "Authority: an irreversible or outward-facing action" | Authority is granted up front with the criteria, as a declared action list. Inference: only an action outside the grant escalates, and only for that ticket. The same change applies to A8 at 01-model.md:78 ("valid only with an authority event from the developer"). | v2plan/CONTEXT.md:22, :25 |
| B7 | docs/research/factory-v2/paper/04-capture-and-human.md:91 | "Assurance (§7.7) below the threshold for the change" | Route to a heavier verification lane (more oracles, an independent judge), not to a human. | v2plan/CONTEXT.md:25 |
| B8 | docs/research/factory-v2/paper/01-model.md:70 | "An obligation's oracle comes from one of:" | Add a fifth source: a judge agent working from the criteria the developer approved up front ("it can also be another agent just judging"). | v2plan/CONTEXT.md:22 |
| B9 | docs/research/factory-v2/paper/README.md:14 | "a 30-PR todo++ build for autonomous building, drift and human placement" | An about-20-PR showcase build: plain Claude Code vs the factory, with pstack compared. | v2plan/CONTEXT.md:22 |
| B10 | docs/research/factory-v2/paper/README.md:20 (also :34, :46) | "graduated autonomy" | Use criteria-up-front autonomy. Drop H-autonomy from the table at :34, and make E2 the showcase at :46. | v2plan/CONTEXT.md:22, :25 |
| B11 | docs/research/factory-v2/paper/06-evaluation.md:23 | "H-autonomy \| Regions promoted to L2 or L3 (§9.5)" | Drop it, or restate it as the escaped-defect rate under criteria-up-front autonomy, since there are no L0-L3 levels. | v2plan/CONTEXT.md:25 |
| B12 | docs/research/factory-v2/paper/06-evaluation.md:34 (also :39) | "E2 \| Autonomous building over many PRs" | E2 becomes the ~20-PR showcase. | v2plan/CONTEXT.md:22 |
| B13 | docs/research/factory-v2/paper/06-evaluation.md:57-111 (§15.2) | "15.2 E2: the todo++ build" | Replace with the showcase design. Keep: the one ask channel for every arm (:41), hidden tests and answers kept out of the arms (:68, :76), a request script frozen before any run plus an unseen second script (:80, :136), planted X3/X4 points (:91), and the retention curve R(N) (:103). The pinned contract (:78) needs a new rationale (A23). | v2plan/CONTEXT.md:22 |
| B14 | docs/research/factory-v2/paper/06-evaluation.md:111 (also :127) | "pstack pinned as an optional fourth arm" | pstack is a required arm ("this is really important"). | v2plan/CONTEXT.md:22 |
| B15 | docs/research/factory-v2/paper/06-evaluation.md:123 (§16 E2, :122-127) | "Retention at PR 30" | Restate the kill criteria for the showcase (PR count, arms, pstack required) and pre-register them before any run. | v2plan/CONTEXT.md:22 |
| B16 | docs/research/factory-v2/paper/06-evaluation.md:133 | "E2 has 3 replicates per arm." | Restate for the showcase's replicate count. | v2plan/CONTEXT.md:22 |
| B17 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:44 | "certificate, autonomy levels" | Drop the autonomy levels. The certificate is an async audit, and the question inbox serves criteria time. | v2plan/CONTEXT.md:25 |
| B18 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:47 | "E2 last" | E2 is now the showcase. Its place in the order follows the new plan. | v2plan/CONTEXT.md:22 |
| B19 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:16 | "E2 pins the contract for that reason (§15.2)." | Remove, together with A25. | v2plan/CONTEXT.md:22; F3 |
| B20 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:5 | "Its §15 (E1 Ambig-SWE, E2 todo++ build) and §20 (build order) supersede Phase 1 and Phase 2 below." | E2 todo++ is itself replaced by the ~20-PR showcase. For Phase 1, see C4. | v2plan/CONTEXT.md:22 |
| B21 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:46 | "escalate on evidence (diff touches recorded invariants, a check fails, size, developer asks)" | Escalation raises the lane. Under the owner direction a higher lane must not add a mid-build human approval. Today it does: tier high requires an answered park before build (plugins/factory/factory_cli/runs.py:188-191). The phase1 branch adds "lane high: a person approves before build". | v2plan/CONTEXT.md:25; F12 (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/begin.py:183) |
| B22 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:69 (also :75, :83) | "B4 must test that, with pstack pinned as an arm." | B4 is replaced by the showcase, and pstack stays a required arm. The same applies to "ablate on B4-style tasks" (:75) and "ablation waits for Phase 2 tasks" (:83). | v2plan/CONTEXT.md:22 |
| B23 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:91 (to :96) | "Phase 2, B4 intent/drift suite (primary eval)" | Replaced by the showcase. Restate the kill criteria (:96) for it, and keep the SWE-Pro guardrail clause (the last clause of :96). | v2plan/CONTEXT.md:22 |
| B24 | v2plan/CONTEXT.md:39 | "12 scripted PRs (9-PR fallback)" | Conflicts with the owner's "about 20 PRs" (:22). The Orchestrator design is also unverified; none of its artifacts are on disk. | v2plan/CONTEXT.md:22, :39 |
| B25 | docs/research/factory-v2/paper/06-evaluation.md:137 | "The pinned contract removes interface guessing for every arm." | Restate this for the showcase. ansible-de5858 no longer supports the need for a pinned contract (A23). | v2plan/CONTEXT.md:22; F3 |

## C. Stale since writing (events after 2026-12-03)

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| C1 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:13 | "No Phase 0 work has started." | Stale. origin/chore/phase0-cleanup (be5025c, 2026-12-04) exists. CONTEXT.md:15 reports PR #5 (phase0) as open; not checked here. | git branch -r; git log -1 --date=short origin/chore/phase0-cleanup (read 2026-12-04); v2plan/CONTEXT.md:15 |
| C2 | docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:111 | "Start Phase 0 on a `chore/` branch?" | Answered by events: the chore/phase0-cleanup branch exists. | git branch -r |
| C4 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:33 | "This ordering replaces Phase 1 and Phase 2 of the handoff plan." | origin/cursor/phase1-lean-factory-8c8c implements HANDOFF Phase 1 (:87-88) anyway. The plan has to say which of the two governs. | v2plan/research/paper-and-contract.md:227 (C15) |
| C5 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:24 | "There is no Stop hook (A5) and no PostToolUse hook." | True at HEAD. Both unmerged branches add a Stop hook: gate (`factory gate --hook`, timeout 900) and phase1 (`factory stop`). The two differ (CONTEXT.md:15, "two different Stop hooks"). Update on whichever merges. | origin/feat/factory-gate:plugins/factory/hooks/hooks.json; origin/cursor/phase1-lean-factory-8c8c:plugins/factory/hooks/hooks.json; v2plan/CONTEXT.md:15 |
| C6 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:27 | "Verify is an LLM subagent, not a kernel command." | True at HEAD. The phase1 branch adds a deterministic `factory verify` (verify_run.py), so update this on merge. | F12 (origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py) |
| C7 | docs/research/factory-v2/paper/07-evidence-and-roadmap.md:23 | "It does not run the examples on base, so A4 is not enforced." | True at HEAD. CONTEXT.md:15 reports red-first at freeze on the gate branch and fail-on-base at verify on the phase1 branch. F5 confirms that origin/cursor/phase1-lean-factory-8c8c:plugins/factory/factory_cli/verify_run.py:178-199 runs the examples on base and head. Update on merge. | v2plan/CONTEXT.md:15; F5 |
| C8 | docs/research/factory-v2/paper/README.md:49 | "the owner positions link to `../POSITIONS.md`" | Resolves at HEAD. Fixed when the paper landed on dev (it now points into docs/archive/). origin/chore/phase0-cleanup moves the file to docs/archive/research/factory-v2/POSITIONS.md, so the link breaks when phase0 merges. | git ls-tree origin/chore/phase0-cleanup |

## D. Adjacent handoff files (outside the scope, brief)

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| D1 | docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:15 | "mean 52.5 turns" | Use 53.7 over 45 trials (A28). | F1 |
| D2 | docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:24 | "The loop almost never reaches its own 'done' headless." | Define it as the last advance command issued (N6). | F10 |
| D3 | docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:26 | "interface/naming mismatch with hidden tests" | Config-seam miss; 10 failed in pytest (A29). | F3 |
| D4 | docs/handoff/2026-12-03-swe-pro-postmortem/evidence.md:45 | "~35 skills" | 60 SKILL.md files (A11). | v2plan/research/pstack.md:15 |
| D5 | docs/handoff/2026-12-03-swe-pro-postmortem/session-answers.md:124 | "Earlier examples re-run on every verify." | A proposal. No branch implements it. | F5 |
| D6 | docs/handoff/2026-12-03-swe-pro-postmortem/session-answers.md:189 | "Every later change is checked against all of them" | Same as D5. | F5 |
| D7 | docs/handoff/2026-12-03-swe-pro-postmortem/round-table.md:18 | "F7 ansible loss: interface choice (inline cache vs _init_cache helper); cause unestablished." | Both halves are wrong. The cause is established, and it was not an interface choice: a config-seam miss (the factory read C.GALAXY_CACHE_DIR instead of C.config.get_config_value). | F3 |
| D8 | docs/handoff/2026-12-03-swe-pro-postmortem/round-table.md:31 | "in -p Claude waits only on its own judgment or when asked" | See A8. | F8 |
| D9 | docs/handoff/2026-12-03-swe-pro-postmortem/round-table.md:32 | "-p may exit 0 before it finishes" | See A31 (inference). | F8 |
| D10 | docs/handoff/2026-12-03-swe-pro-postmortem/round-table.md:33 | "cap 8 consecutive blocks (CLAUDE_CODE_STOP_HOOK_BLOCK_CAP)" | Same as N2 and N3: the count resets on each tool call, and 0 disables the cap. | F7 |

round-table.md:4 ("3.8x" per resolved task) is correct: $0.783 / $0.206 = 3.80.

## E. Fact-check items with no row in the three files

| ID | Location | Current text | Corrected text | Source |
|---|---|---|---|---|
| E1 | v2plan/research/implicit-slop.md:59 (also :173, :496) | "So agent edits to tests were invisible to HARD-51 grading" | 2 of 94 trials have no regrade log: baseline vuls-5af1a2 and factory qutebrowser-3e21c8, and the latter is one of the 23 trials that edited tests. The reset script restores test-code and test-data paths only (tasks/*/tests/test.sh:33-55, :60-74, :96-104), so packages/testing/index.ts survives in both arms (protonmail-5f0745). Also qualify :173 and :496: the 13 vs 23 counts are unaudited regex counts. The baseline is 13 under a strict definition, or 14 counting the helper. F4's new-test-file counts are 2 vs 11, against the note's 3 vs 13. | F4 (tasks/ under the git-ignored bench/swe-pro/jobs/hard51-r1/) |
| E2 | v2plan/research/scale-10k.md:14 | "plugins/factory/factory_cli/common.py:57-70" | Citation incomplete: add plugins/factory/factory_cli/claims.py:1-31 for the lock. Keep common.py for the root resolution: common.py:56-70 is resolve_project(), which falls back to `git rev-parse --show-toplevel`, and that per-working-tree root is what puts each lock in its own checkout. scale-10k.md:225 already cites claims.py for the lock itself. Inference: "per working tree" is partly supported by the root resolution, which is mild tension with F11 ("common.py has nothing to do with locks"); the citation is not wrong. | F11; plugins/factory/factory_cli/common.py:56-70; v2plan/research/scale-10k.md:225 |
| E3 | v2plan/research/scale-10k.md:14 (also :227, :278) | "5.7x the turns of baseline" | Defensible: the rounded inputs give 53.7 / 9.5 = 5.65; unrounded, 5.64 (N1, A4). Name the denominators (47 baseline, 45 factory trials). The same applies to :227 ("5.7x turns") and :278 ("5.7x tax on turns"). | F1 |
| E4 | v2plan/research/feature-inventory.md:224 (also :222-223, :96) | "Use 52.5 unless the source of 53.7 is found." | Settled. Use 53.7 over the 45 factory trials that recorded turns. 52.5 is the same 2,415 turns over 46 valid trials, with element-web's missing count added as 0 (summarize.py:188). :96 ("turns 9.5 vs 52.5") changes to 53.7 accordingly. | F1 (bench/swe-pro/summarize.py:188) |
| E5 | v2plan/research/implicit-slop.md:711 | "The handoff figure is used here." | Use 53.7 (45 trials), as in E4. | F1 |
| E6 | v2plan/research/showcase.md:42 | "52.5 mean turns" | 53.7 mean turns over the 45 factory trials that recorded turns (E4). | F1 |
| E7 | v2plan/research/scale-10k.md:262 | "summary.md says 52.5 on another subset" | Same error as A22. Same 2,415-turn total, different denominator (46 vs 45), not another subset. | F1 |
| E8 | v2plan/research/showcase.md:58 | "My $7.95 and 53.7 include every row with a cost." | Name each denominator; the two use different filters. $7.95 is all 47 baseline trials, including the invalid vuls trial at $0.1095. 53.7 is the 45 factory trials that recorded turns, which is not every trial with a cost. | F1; F2; recompute from bench/swe-pro/results/hard51/trials.jsonl |
| E9 | v2plan/research/claude-code-24x7.md:7 | "The "releases after 3" report is not supported by anything I read." | Settled: the 3 is the gate branch's own `max_blocks = 3`, not the platform cap. | F7 (origin/feat/factory-gate:plugins/factory/defaults.toml:39; origin/feat/factory-gate:plugins/factory/factory_cli/gate.py:120, :128-131) |
| E10 | v2plan/research/claude-code-24x7.md:8 | "Print mode waits for background subagents, workflows, Monitor watches and pending `/loop` wakeups, up to an idle ceiling" | Same error as A1. Pending /loop wakeups run past the ceiling (text prompts only). A Monitor watch ends at its 5-minute timeout or the ceiling, whichever comes first. Plugin monitors do not start under -p. | F8; F14 |
| E11 | v2plan/research/claude-code-24x7.md:33 | "Pushes made with the default `GITHUB_TOKEN` do not start CI workflows." | Add the exception: a GITHUB_TOKEN push to a PR branch raises `pull_request` synchronize, which creates runs in an approval-required state (A6). | F13 (docs.github.com/en/actions/concepts/security/github_token) |
| E12 | v2plan/research/intake-webhooks.md:612 | "`check_run`/`check_suite` (they don't fire for Actions suites)" | Same imprecision as A7: they do not trigger workflows for Actions-created suites; the docs do not say the webhooks are suppressed. :89 and :91 of the same note are already correct. | F13 |
| E13 | v2plan/research/intake-webhooks.md:46 | "the last phase reached was `done` in only 2 of 47 trials" | Apply N7's definition: the last `factory run advance … done` command issued (a classify.py regex), over the 47 factory trials that ran. It is not kernel run state. | F10 |
| E14 | v2plan/research/implicit-slop.md:58 (also :709, :56, :183-186) | "that the instance's hidden test equals upstream stable-2.11 is assumed from matching test names" | Resolved: F3 read the instance test patch directly (tasks/instance_ansible__ansible-de5858…/tests/test_patch.patch:133-135, the `cache_dir` fixture monkeypatching `C.config._base_defs`). Drop the open question at :709. Also say at :56 and :183-186 that pytest counted 10 failed while the grader lists 9 as missing; otherwise the note agrees with the evidence. | F3 (tasks/ under the git-ignored bench/swe-pro/jobs/hard51-r1/) |

Other F items with no row in scope:
- F12 says verify_run.py exists only on the phase1 branch, so any citation of it needs the `origin/cursor/phase1-lean-factory-8c8c:` prefix.
- F13's redelivery fact is used in A7.

## Verified, no change needed

- Paper 05-judgment-and-shipping.md:114-115: median input tokens per turn 26.8k vs 33.5k (+25%), and mean input tokens 305k vs 1.96M (6.4×). Both hold over the 47 baseline and 45 factory trials.
- Paper 02-kernel.md:45 and 07-evidence-and-roadmap.md:25: intent ids are max+1 and collide across branches (F11).
- Paper 07-evidence-and-roadmap.md:23: tickets.py:82-89 and :157 are `_check_cases` and `freeze`.
- Paper 07-evidence-and-roadmap.md:26: runs.py:23-37 holds the 10 phases (PHASES, :23-26) and their transitions (TRANSITIONS, :27-37).
- HANDOFF.md:12: 3.6x the cost (3.60 on totals and on per-valid-trial means, F2).
- HANDOFF.md:24: the phase counts add up to 47, and multiple result events occurred in 33/47 factory trials vs 9/47 baseline.
- HANDOFF.md:11: 17 trials flagged by the network audit (7 baseline, 10 factory).
- CONTEXT.md:5: the Stop hook cap and the gate counter (F7).
- CONTEXT.md:11: the compendium URL failed to load (v2plan/research/compendium.md).
- CONTEXT.md:33: the following figures hold:
  - 38/46 and 36/46, McNemar p = 1.0;
  - 4 factory timeouts;
  - 3.6x the cost;
  - 17 network-audit trials.

## Not re-checked (so this list does not claim to be exhaustive)

- HANDOFF.md:
  - :19-21 (tool-call counts, 43% ceremony, first-edit medians)
  - :22 (skill line references)
  - :23 (tier "low" in 35 of 47)
  - :27 (23/28 vs 13/19)
  - :36-37 (frontmatter keys, CLAUDE.md 200-line guidance)
  - :38 (bench/swe-pro/arms.py:113-118)
  - :55-63 (docs drift list)
  - :67 (pstack files read)
  - :100 (arXiv ids)
- Paper:
  - 05-judgment-and-shipping.md:101-107: the Claude Code facts (10,000-character cap, 1% listing budget, 1,536-character descriptions, 5k/25k compaction re-injection).
  - 07-evidence-and-roadmap.md:9: the "external 3000 s limit".
  - The T11 proof in §7.3.
  - The literature citations the paper already marks "recalled, unverified" (04-capture-and-human.md:121).
  - The E1 design details.
- CONTEXT.md:
  - :14 (the UNVERIFIED list is kept as it is);
  - :15 (PR #5 green, PR #6 conflicting, the rival-design details);
  - the remaining facts on :40 (listing budget, additionalContext cap, compaction, --max-budget-usd).

## F1-F14 mapping

| F | Rows |
|---|---|
| F1 turns | A4, A21, A22, A28, N1, N10, D1, E3 (scale-10k :14, :227, :278), E4 (feature-inventory :96, :222-224), E5 (implicit-slop :711), E6 (showcase :42), E7 (scale-10k :262), E8 (showcase :58) |
| F2 costs | A3, A28, N5, N10, E8 |
| F3 ansible-de5858 | A23, A24, A25, A29, B19, B25, D3, D7, E14 (implicit-slop :56-58, :183-186, :709) |
| F4 test-edit visibility | E1 only (implicit-slop :59, :173, :496) |
| F5 earlier tickets' cases | A26(a), C7, N11, D5, D6 |
| F6 JSONL merge | A17, A19, A20 |
| F7 Stop cap vs gate counter | A9, N2, N3, D10 (round-table :33), E9 (claude-code-24x7 :7) |
| F8 -p background wait | A1, A8, A30, A31, N3, N4, D8, D9, E10 (claude-code-24x7 :8) |
| F9 pstack in Claude Code | A2, A10, A11, A12 |
| F10 "done" in 2 of 47 | N6, N7, D2, E13 (intake-webhooks :46) |
| F11 ids, versions, locks | N12 (was A18), A20, A26(c), E2 |
| F12 mid-build approval | A26(b), A27, B21, C6 |
| F13 GitHub events | A6, A7, E11 (claude-code-24x7 :33), E12 (intake-webhooks :612) |
| F14 plugin components | A1 (monitors), A5, E10 |

## Sources

- Fact-check results F1-F14, in the workflow task, are authoritative. Their primary evidence includes:
  - bench/swe-pro/results/hard51/summary.md and trials.jsonl;
  - bench/swe-pro/summarize.py:170-188;
  - docs/handoff/2026-12-03-swe-pro-postmortem/analysis/classify.py and classified.json;
  - the git-ignored bench/swe-pro/jobs/hard51-r1/ (original machine only);
  - code.claude.com/docs/en/{headless, env-vars, hooks, plugins/manifest-reference, plugins/components, plugins/loading};
  - docs.github.com pages on GITHUB_TOKEN, the events that trigger workflows, and webhook redelivery;
  - cursor/plugins at main@eae858f.
- Repository reads at c730c15:
  - plugins/factory/factory_cli/runs.py:23-37, :163-172, :182-191
  - plugins/factory/factory_cli/intent.py:3, :39, :68-70, :82-84
  - plugins/factory/factory_cli/tickets.py:80-90, :157
  - plugins/factory/hooks/hooks.json
- Branch reads:
  - origin/feat/factory-gate:plugins/factory/hooks/hooks.json, defaults.toml:39, gate.py:120, :128-131
  - origin/chore/phase0-cleanup:docs/archive/research/factory-v2/POSITIONS.md
  - origin/cursor/phase1-lean-factory-8c8c:plugins/factory/hooks/hooks.json
  - git log -1 --date=short on the three unmerged branches (C1)
- Research notes: v2plan/research/paper-and-contract.md (:20, :21, :217, :227), pstack.md:15, memory-files.md:119, intake-webhooks.md (:46, :89, :91, :201, :214, :612), claude-code-24x7.md (:7, :8, :33, :150), implicit-slop.md (:56-59, :173, :183-186, :496, :709, :711), scale-10k.md (:14, :225, :227, :262, :278), feature-inventory.md (:96, :222-224), showcase.md (:42, :58).

## Checked

Corrections pass of 2026-12-04, applied to this draft.

Verified by this pass (read-only):
- CONTEXT.md is 76 lines (`wc -l`).
- Every "Current text" quote in the new or changed rows (A13b, A14, C1, C5, N1, D7, D10, E1-E14; 21 rows) matches the first line its row cites (machine-checked).
- intake-webhooks.md:214 supports the A2 /loop clause; :46, :89, :91 and :612 read as the rows quote.
- git log -1 --date=short: phase0-cleanup be5025c 2026-12-04; factory-gate 291ed0a 2026-12-03; phase1 90a9ad7 2026-12-04.
- origin/cursor/phase1-lean-factory-8c8c:plugins/factory/hooks/hooks.json has a Stop hook running `"${CLAUDE_PLUGIN_ROOT}/bin/factory" stop`.
- origin/dev, origin/main and origin/codex/factory-completion have no path containing factory_cli (`git ls-tree -r --name-only <branch> | grep -c factory_cli` returns 0 on each).
- runs.py: PHASES is :23-26 and TRANSITIONS is :27-37.
- README.md:31 is the "Cited result applied here" row (T7, T8, T10). 02-kernel.md:59 (T2) is followed directly by T3 at :61.
- origin/feat/factory-gate: defaults.toml:39 is `max_blocks = 3`; gate.py:120 reads it; :128-131 releases.
- trials.jsonl recompute:
  - baseline: 47 trials, 447 turns (9.511), $7.9495 total;
  - factory: 45 of 47 trials recorded turns, 2,415 turns (53.667), 45 recorded a cost ($28.1935);
  - all 94 trials ran claude_version 2.1.332.
- claims.py:1-31 holds the claim-lock docstring and lock paths; common.py:56-70 is resolve_project(), which falls back to `git rev-parse --show-toplevel` (E2).
- summarize.py:187-188 counts a missing cost or turn count as 0.
- 92 regrade test-stdout.txt logs exist under the git-ignored bench/swe-pro/jobs/hard51-r1/ (on this machine). The two trials without one are baseline vuls-5af1a2 and factory qutebrowser-3e21c8.
- tasks/instance_ansible__ansible-de5858…/tests/test_patch.patch:132-135 defines the `cache_dir` fixture with `monkeypatch.setitem(C.config._base_defs, 'GALAXY_CACHE_DIR', …)`.
- Correction 21 cited implicit-slop.md:710. The open question about the assumption is actually at :709; :710 is the regrade-log item. E14 cites :709.

Not verified by this pass:
- That qutebrowser-3e21c8 is one of the 23 test-editing trials. Also unchecked: the strict 13 vs 14 baseline count, and F4's new-test-file counts (2 vs 11). These rest on F4.
- The exact test.sh line ranges (:33-55, :60-74, :96-104). Spot reads match the reset logic but do not confirm the boundaries.
- Every URL-backed row (A1, A5-A7, A10-A12, E10-E12). No URL was opened, so these rest on F8, F9, F13 and F14.
- PR #5 and PR #6 status (CONTEXT.md:15).
- The items under "Not re-checked" above.
