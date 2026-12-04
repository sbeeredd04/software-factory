# Evidence pack: Software Factory v2 benchmark post-mortem (2026-12-03)

Repo: <repo> (branch feat/factory-v2). Read-only for all panelists. Never run claude/codex/cursor-agent CLIs, harbor, docker, or any benchmark. Do not put project names, owner names or emails into web queries.

## Bench setup
- SWE-bench Pro V2 via Harbor, Claude Code 2.1.332, claude-sonnet-5-5 both arms, bypassPermissions, web tools off, FACTORY_UNATTENDED=1, 3000 s agent timeout, 1 CPU / 4 GB, amd64 under emulation on Apple Silicon.
- Arms: baseline = task instruction; factory = factory + factory-design plugins, "factory setup", prompt prefixed with "/factory:start ".
- Protocol: bench/swe-pro/README.md. Harness: bench/swe-pro/{arms.py,run_swe_pro.py,regrade.py,summarize.py}.
- Trial artifacts: bench/swe-pro/jobs/hard51-r1/<arm>__<task>/<trial>/agent/claude-code.txt (stream-json transcript), agent/model.patch, regrade/test-stdout.txt, regrade/reward.txt.
- Per-trial derived data: analysis/classified.json and analysis/per_trial.json.

## Results
- Toy bench (5 tasks): baseline 5/5 $0.17; factory 5/5 $2.35.
- Pilot (10 tasks): baseline 9/10 $0.85 6.7 turns; factory 9/10 $4.29 42.9 turns.
- HARD-51 pass 1 (incomplete; 47 of 51 tasks run, 46 graded per arm): baseline 38/46 (82.6%) $7.84, mean 9.5 turns; factory 36/46 (78.3%) $28.19, mean 52.5 turns. Discordant pairs: baseline-only 5, factory-only 4, both fail 4. Pass r2/r3 never run.

## Forensics (HARD-51 pass 1)
- Tool calls: baseline 391 total (median 6 per trial, ~all Bash, dense multi-command calls); factory 2962 (median 64).
- 43% of factory tool calls are ceremony (kernel CLI, Skill calls, reading plugin references, writing .factory/). Kernel CLI calls: run 326, intent 166, config 144, verify-lock 75, tier 51, doctor 47, status 43, freeze 41.
- First code edit: median tool call #4 baseline vs #33 factory.
- Skills/agents: factory:intake 45, factory:loop 42; factory:verifier 33, factory:reviewer 29.
- Every skill and the verifier say "Run one command per Bash call, with no ;, && or |" (plugins/factory/skills/*/SKILL.md, agents/verifier.md:19). Baseline packs 5-8 commands per Bash call.
- Verifier and reviewer subagents were launched ASYNC ("Async agent launched successfully ... working in the background") in the transcripts, so the main agent continued/ended before the verdict arrived. Factory sessions had multiple 'result' events (session ended, then resumed by a notification) in 33/47 trials vs 9/47 baseline.
- Last loop phase reached: verify 29, build 5, none 5 (loop never started), report 4, parked 2, done 2. The loop almost never reaches its own 'done' headless.
- Resolve rate when verifier ran 23/28 vs not 13/19 (confounded).
- Factory failures where baseline won: ansible-de5858 (reached done, verifier+reviewer launched; hidden tests named test_clear_cache, test_world_writable_cache etc. were 'missing' => interface/naming mismatch with hidden tests), flipt-3d5a345f (timeout; cold Go build under emulation, session ended with 'build still compiling in background, nothing verified'), flipt-cd18 (verify phase, background), protonmail-c5a2089 (loop never started; quick fix, untested), protonmail-5f0745dd (verify phase).
- Factory timeouts: 4 (AgentTimeoutError), baseline 0. 
- Frozen 'examples' are written by the same agent from the same reading of the task; in flipt the accept and reject examples run the identical go test command.
- Unattended mode skips principles approval, the place where developer intent enters.

## Thesis vs eval mismatch (hypothesis to test, not a conclusion)
- Factory's stated thesis (docs/archive/research/factory-v2/POSITIONS.md, docs/factory-v2/PRINCIPLES.md, SPINE.md): intent fidelity, drift control, long-horizon multi-session work, quality/slop, human in the loop.
- SWE-Pro measures single-shot, fully specified, hidden-test pass rate with no human. Baseline is at ~83%: little headroom.
- Tracker B3 (SlopCodeBench), B4 (multi-turn intent suite), B5 (stack comparison incl. pstack) are all 'idea'.

## Drift already found
- AGENTS.md and bench/README.md describe a 5-task bench with "no real trial yet"; SWE-Pro harness exists and ran.
- docs/factory-v2/TRACKER.md lists B2 SWE-Pro as 'idea' though pilot and HARD-51 ran; B1 says "no real trial yet" though toy results exist.
- Plugin evals (plugins/*/evals) written, never run.
- ~/github/software-factory (v1 checkout) holds untracked, stale Nov-27 copies of docs/factory-v2 and docs/research/factory-v2.
- Markdown: 13.5k lines tracked; research sources ~6.4k lines; SPINE 458, ARCHITECTURE 335, TRACKER 215, SKILL-STANDARD 169, AGENTS 126.
- 225 commits since 2026-11-27 rebuild.

## pstack (from docs/archive/research/factory-v2/sources/04-practitioners.md #1 and 10-benchmarking.md #35)
One /poteto-mode router, 22 playbooks, ~35 skills, 24 one-rule principles; "the best spec is code"; verification is the spine (interrogate: adversaries on other models must prove findings with a run); small commits; /correct turns corrections into checks; routes code work to Opus at xhigh. Not yet benchmarked here.
