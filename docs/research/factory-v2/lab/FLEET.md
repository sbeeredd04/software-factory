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
| H19b multi-session specs (blind) | bench/mini/build2/ | workflow running |
| H19b runner support | bench/mini/runner/ | agent running |

## Next

1. When H19b specs and runner land: verify, commit, baseline-only saturation check (rule: baseline mean at most 7/10 final features over 3 trials), then pre-register H19b.
2. Redesign the fair-base proposal: split build failure from behaviour failure (H17 finding 1).
3. Pre-register H21 to H24 probes before their runs.
