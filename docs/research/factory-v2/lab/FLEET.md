# Fleet tracker

The orchestrator session commits; agents never commit and never run the claude, codex or
cursor-agent CLIs on the host.

| Workstream | Output | State |
|---|---|---|
| H17 judge agreement replay | experiments/judge-agreement/ | done: P1 falsified (4a5acb2) |
| PR mining (field evidence) | experiments/pr-mining/ | done (ef16b49) |
| product-build bench (blind) | bench/mini/build/ | frozen (c285248) |
| vague-ask set, behaviour probes, backlog | bench/mini/vague, probes; BACKLOG.md | frozen (7b280b2) |
| H20 feature-map oracle | experiments/trusted-throughput/h20/ | done: holds, B' +27 points (9e4686f) |
| mini runner, 3 arms | bench/run.py, bench/mini/runner/ | done (33b824f) |
| Pocock arm, build layout, pin 2.1.332 | bench/ | done (7d4ec59) |
| H19 smoke | experiments/trusted-throughput/SMOKE*.md | done: one-shot build saturates, retired (4606723+) |
| H19b multi-session specs (blind) | bench/mini/build2/ | done (b2a6e49); saturated: 9/9 baseline perfect (37ba87c, a3dde63) |
| H19b runner support | bench/mini/runner/ | done (271bde8) |
| Headroom check: vague and probes | experiments/mini-headroom/ | done (12d4a77): vague headroom only on ask-only reqs; 3 of 8 false claims acted on |
| Simulated user for vague set (H21 runner) | bench/run.py, bench/mini/runner/, vague record.toml | agent running |
| Blind false-premise probes | bench/mini/premise/ | agent running |

## Next

1. Read the vague and probe headroom results; run an arm comparison only on benchmarks that pass the baseline-only rule.
2. Build a prototype before scaling a benchmark: one task, baseline rule, then author more. Spec authoring cost about 940k subagent tokens; the check that retired the specs cost about 5 USD.
3. Real-repo headroom: HARD-51 tasks that baseline fails, keeping the held-out exclusions.
4. Lanes: define baseline with N lanes on one repo and run baseline alone before building a benchmark.
5. Claim honesty when tests cannot run (smoke run 1, n = 1): its own pre-registration.
6. Fair-base redesign; H21 to H24 pre-registration.

## 2026-12-11 H26 run

- Background shell running HEAD, FIX, PRE factory variants then baseline at L2 (72 trials). Plugin worktrees in the session scratchpad (h26-head at bdbeeae, h26-pre at 36377eb^); remove after the run.
