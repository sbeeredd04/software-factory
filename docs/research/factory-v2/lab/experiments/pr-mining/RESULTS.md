# PR mining: one month of agent-built PRs on a private production monorepo (2026-12-11)

Read-only, aggregate. Window: PRs created 2026-11-01 to 2026-12-10. Built with an earlier factory
version tuned to this repo. Raw data stays outside the repo (owner's private code); only these
aggregates are committed. Method, commands and caveats: the mining agent's report, summarised
here; heuristics noted where they matter.

## Volume (the throughput this stack reached)

- 1,368 PRs created, 1,298 merged (94.9 percent); 97.7 percent carry the Claude Code marker.
- Merged per day: median 27, max 99. Merged per week: up to 301.
- Parallelism: up to 44 PRs open at once; median 44.5 and max 128 branches with an open PR per day.
- Open to merge: median 1.2 h, p90 18 h. Size: median 12 files and +356 lines, p90 77 files.
- The owner's estimate of about 2000 does not match this repo alone (1,302 merged in the window);
  it may count commits (9,333 reached trunk) or other repos.

## Trust (what made the volume safe, and what did not)

- Reverted by a later PR: about 0.15 to 0.25 percent of merged PRs.
- Needed a defect follow-up: 3 percent (strict, defect words near the citation) to 25 percent (a
  later fix PR cites it within 7 days). Same-file rules (58 to 75 percent) mostly reflect volume.
- Hosted CI did not run on 89.5 percent of PRs (jobs blocked at start; one annotation read). Human
  review from anyone but the author: 1 percent of PRs; changes requested: 0.
- So the trust gate in practice was the agent's own local checks plus AI reviewer bots. There was
  no independent CI and almost no second human.

## What slowed PRs (slowest 10 percent vs the rest, heuristic)

| cause | slowest 117 | faster 90 percent |
|---|---|---|
| scope churn: 5 or more commits after opening | 56% | 20% |
| idle 12 h or more before merge | 19% | 1% |
| review rounds | 26% | 14% |
| conflicts (force-push or base change) | 17% | 8% |
| CI failures or reruns (jobs that ran) | 9% | 19% |

## What this means for the research

1. The volume claim is real at about 30 merges a day with one operator, so H19's question is
   whether a stack can match it with a measured, higher precision of done claims, not whether
   volume is possible.
2. The real-world precision of done claims is somewhere between 75 and 97 percent (1 minus the
   follow-up rate). That gives H19's 0.9 target a field reference point.
3. Scope churn is the top delay signal, matching the owner's note that spec and tickets sometimes
   delayed work: freezing intent before code (H11) and the feature map (H20, conflict-free lanes)
   are the levers the data points to.
4. With CI off and no second human, the agent's own verdict was the whole gate. That is the
   strongest case for an honest judge (H17): its false alarms and misses were shipping decisions.
