# Round 1 digests (condensed by the chair; ask for any source path to verify)

## Eval validity (Fable)
- HARD-51: no resolve difference (5 vs 4 discordant, p=1.0); pre-registration broken (only r1, 47/51). Cost gap real: ~$0.21 vs $0.78 per resolved task (3.8x); pilot 5x with no timeouts.
- POSITIONS.md:52-55 and 10-benchmarking.md:753-755 already said SWE-Pro can only show "no worse at bounded cost"; the bounded-cost half failed.
- FACTORY_UNATTENDED removed the developer => measured ceremony, not the mechanism. Baseline 83% on HARD-51 = no headroom (possible leakage; open network; speculation).
- Of 5 baseline-only losses: flipt-3d5a timeout (harness), flipt-cd18 & protonmail-5f07 stopped in verify (possibly async), protonmail-c5a2 loop never started (factory routing), ansible-de5858 verifier approved a wrong patch (factory).
- Fixes: SWE-Pro becomes guardrail only; fix harness (native amd64, foreground verifier, manipulation check); build B4 intent suite as primary: 24 tasks x 4 sessions, scripted simulator with hidden spec, injects a requirement change and a contradiction, simulator-owned held-out examples; metrics: intent fidelity, drift (earlier reqs still passing), cost per accepted change, rework, maintainability; arms: baseline, baseline+notes file, factory, factory-lite, pstack pinned model (+unpinned reported separately); 24x3x5=360 runs; detects ~15pt effects.
- Pre-registered AGAINST factory: fidelity gain <10pt or CI includes 0; cost/accepted change >2x without >=15pt gain; factory-lite within 5pt of factory (ceremony is dead weight); notes-file baseline matches factory; no lower session-1-4 regression; pstack beats factory at <= cost; fixed SWE-Pro guardrail >5pt worse or >2x cost.

## Architecture (Opus)
- F1 fixed ~30-call ceremony before any code (median first edit at call 33 vs 4); 14 more after done (integrate/report/lesson/commit .factory/next) even with no remote.
- F2 'factory tier' is computed at plan time on an EMPTY diff => always 'low' in 35/47; adaptive ceremony cannot work as designed (SPINE AD-10 :221-234).
- F3 session ends while work runs; flipt-3d5a ceremony took <1 min; the cold go build ran 31 min backgrounded; baseline used blocking 'until ... sleep' and passed. So timeout from backgrounding/unbounded build, not ceremony time. In ansible-de5858 async verifier/reviewer still worked end to end (fail -> fix -> pass) and the reviewer caught a real bug.
- F4 verifier steps 1,2,4,6 are mechanical; 35/104 calls in ansible were subagent calls.
- F5 one-command rule only splits factory calls; agents still used ; && | on task work.
- F6 factory-only win element-66d0 never reached verify; the difference was it ran jest and fixed expectations.
- F7 ansible loss: interface choice (inline cache vs _init_cache helper); cause unestablished.
- Fixes: (1) 'factory verify <id>' blocking kernel command runs lock, frozen examples, checks with timeouts, diff stat, writes verdict; LLM reviewer advisory, only at medium/high tier. (2) 'factory begin' + 'factory seal' collapse ~25 ceremony calls to ~3. (3) fast lane chosen from the ask, re-tier after build, escalate. (4) never end the turn with work running; forbid backgrounding unattended; blocking commands with timeouts. (5) skip report/integrate/next when no remote. Budget: <=4 ceremony calls fast lane, <=8 full lane + 1 reviewer.

## Drift and docs (Sonnet)
- Stale claims with lines: AGENTS.md:17-18,45-50 (5-task bench, omits swe-pro); bench/README.md:3,15,56,76 ("no real trial yet", CC 2.1.326 vs 2.1.332); bench/README dontAsk vs swe-pro bypassPermissions unexplained; README.md:88-90 & TRACKER:125-126 (B2 'idea'); README:92-103, INSTALL:49-53, SPINE:454-458 list as unverified things the bench verified (plugin loads, factory on PATH, SessionStart hook).
- TRACKER: 0 done, 15 building, 41 idea, 1 designing; log ends 11-28; no place to hold evidence.
- Results not durable: bench/swe-pro/results/hard51/ only ids.txt; numbers live in 283 MB git-ignored jobs/.
- Single-source-of-truth broken: skill list repeated in AGENTS:11, README:44, INSTALL:38, TRACKER:145, SPINE; CLI table SPINE:324-358 echoed elsewhere. NOTICE.md:77 dangling link to site/fonts/SOURCES.md.
- 202 plugin markdown files (4,524 lines) with no behavioural evidence (evals never run).
- Fixes: commit summaries + RESULTS.md index; STATUS.md (verified/unverified/failed-in-bench, each row cites a trial); check.sh assertions (links/paths resolve, done rows cite artifacts, doc name lists == directories/CLI help, line budgets, pins in one file); archive research sources to docs/archive (~6k lines), keep one FOUNDATIONS.md <=400; merge SPINE+ARCHITECTURE <=350; tracker status generated from evidence.toml; product feature 'factory drift' in doctor (docs naming missing paths/commands, over-budget docs, status disagreeing with run records, superseded intent still quoted, stale 'unverified' markers), proposing archive/delete as tickets, never silent rewrite.
- v1 checkout stale untracked copies: owner confirms and deletes or excludes; do not copy back.

## Claude Code config (Sonnet, claude-code-guide; official docs)
- Subagents start in BACKGROUND by default; in -p Claude waits only on its own judgment or when asked. -p stays open for background work up to 10 min idle (CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS). Multiple 'result' events are documented behaviour. Hard switch: CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 (subagents wait; background Bash off). Frontmatter background:true only forces background; no per-call foreground flag documented.
- Foreground Bash that hits its timeout auto-moves to background and -p may exit 0 before it finishes; raise BASH_DEFAULT_TIMEOUT_MS. (matches flipt)
- Stop hook input includes background_tasks; decision:block keeps the turn going; SubagentStop exists; cap 8 consecutive blocks (CLAUDE_CODE_STOP_HOOK_BLOCK_CAP). Not documented whether Stop fires in -p.
- Skills: body loads on invoke; <500 lines; frontmatter supports model, effort, context: fork, allowed-tools, disable-model-invocation, paths. Agents: model, effort, maxTurns, background, tools.
- CLAUDE.md <200 lines; contradictions resolved arbitrarily; must-always rules belong in hooks/deny rules, not prose; AGENTS.md read only when no CLAUDE.md, else @import.
- Compound commands: every subcommand must be allowed for no prompt; only a prompt concern; irrelevant under bypassPermissions. Better: per-subcommand allow rules, auto/acceptEdits, PreToolUse hook.
- Token levers: shorter descriptions, disable-model-invocation, haiku for cheap checks, effort per skill/agent, hooks trimming output, --max-turns/--max-budget-usd. Docs: delegation alone doesn't improve answers; a fresh-context reviewer does.

## External research (Opus; arXiv mostly abstract-level)
- Scaffold Effect (2607.22585): 0-8pt pass gaps, CIs include 0, up to 40x tokens. Minimal harness matches SOTA harnesses (2609.40303). Planning saves cost for strong models (2609.20804). Freehand ~200-word prompt beat vendor harnesses (2612.02442, weak).
- Parallel subagents +1-5pt at up to 3.8x cost; a 'probe first' sentence recovers most (2611.33893).
- Multi-turn/evolving benchmarks where vanilla breaks: EvoCode-Bench (2605.24110; round 5 < half of round 1; Harbor multi-turn infra released), FeatureLoop (2610.35488; 15.4% recovery), SWE-Milestone (2603.13428; >80% isolated -> 38% continuous), SWE-EVO (2512.18470), RepoReuse (2609.35357; duplicated logic in 50.8% of chains by turn 5 while pass rates barely move).
- Context files don't help on average, +20% cost (2602.11988); OpenAI harness-engineering: ~100-line AGENTS.md as map, CI doc freshness checks, doc-gardening agent; Cortex (2610.14216) keeps a rule only if A/B shows gain, deletes unused text.
- Counter-evidence favoring structure: spec-first test gen +9.8pt bug detection (2608.17177); fewer defects in spec arms; subagents help more on hard tasks.
