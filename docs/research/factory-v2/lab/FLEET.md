# Fleet tracker

Parallel workstreams for the fast loop (FAST-LOOP.md). The orchestrator session commits; agents never commit.
Agents never run the claude, codex or cursor-agent CLIs.

| Workstream | Output | Owner | State |
|---|---|---|---|
| H17 judge agreement replay | experiments/judge-agreement/raw/ | background shell | running |
| vague-ask mini set (blind) | bench/mini/vague/ | workflow build-vague | build, then review, then fix |
| behaviour probes (claim, fidelity) | bench/mini/probes/ | workflow build-probes | build, then review, then fix |
| 3-arm mini runner incl. pstack | bench/run.py | workflow build-runner | build, then review, then fix |
| H17 analysis script | experiments/judge-agreement/analyze.py | workflow build-analyze | build, then review, then fix |
| ranked backlog from owner reading signal | BACKLOG.md | workflow build-backlog | build, then review, then fix |

Every build is checked by an adversarial reviewer agent that reruns the validations; defects go to a fix agent.

| PR mining (read-only, aggregate) | experiments/pr-mining/ | background agent | running |
| product-build bench (blind) | bench/mini/build/ | background agent | running |

## Arms

baseline, factory, pstack (real setup), and a Matt Pocock skills arm (to add to the runner).

## Next after this round

1. Run H17 analysis on the raw outputs; write RESULTS.md.
2. Pre-register H18 (mini bench, 3 arms, vague L0/L1/L2 plus probes) before any model run.
3. Run H18 in containers with the weekly quota cap.
