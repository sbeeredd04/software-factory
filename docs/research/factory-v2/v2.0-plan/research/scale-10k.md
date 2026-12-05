# Shipping 10,000 agent PRs a month into one repo: research and throughput model

Date: 2026-12-04. Scope: what it takes for agents to merge about 10,000 PRs a month into one or a few repositories without a bottleneck, and what that requires of Software Factory v2. Builds on CONTEXT.md (the owner's request, HARD-51 facts, conclusions already reached); it does not re-derive them.

Legend. A claim with a repo path:line or a URL is a fact from that source. **[I]** marks my inference or my model's output. **[U]** marks a claim I could not verify (seen only in a search-result summary, a vendor's claim about a competitor, or recalled). Repo paths are on the current checkout (feat/factory-v2) unless prefixed with a branch.

## 0. Answer first

1. **The target is small for machines and large for humans.** 10,000/month is 333/day, 13.9/hour around the clock [I, arithmetic]. Published systems run the machine stages one to three orders of magnitude faster: Anthropic went from about 2,500 to over 30,000 merged changes a day (https://www.anthropic.com/engineering/redesigning-source-control; docs/research/factory-v2/sources/02-anthropic-engineering.md:205); Google TAP handles over 50,000 changes a day (https://abseil.io/resources/swe-book/html/ch23.html); Uber's SubmitQueue was evaluated at 100-500 changes an hour (https://lethain.com/static/blog/2019/eurosys19uber.pdf, Fig. 10); Cursor's agent run peaked near 1,000 commits an hour (docs/research/factory-v2/sources/04-practitioners.md:373). Build sessions, CI, merge queue and deploy are elastic: buy more. **[I]**
2. **The inelastic stage is human minutes.** One person working 8 hours has 1.44 minutes per PR at 333 PRs/day for criteria, escalations and any review combined [I]. Published agent-heavy teams sit at 3.5 PRs per engineer per day (OpenAI, https://openai.com/index/harness-engineering/) and about 5 (Anthropic Claude Code team, docs/research/factory-v2/sources/03-claude-code-team-practice.md:92). At those rates 333/day needs 67-95 engineers; at Boris's 20-30/day (03-claude-code-team-practice.md:102) it needs 11-17 [I]. Anthropic's product team and Stripe keep a human approval on every PR (03-claude-code-team-practice.md:314; https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents). OpenAI does not (agents squash-merge their own PRs) and still lands at 3.5 per engineer per day, with human QA as its bottleneck (https://openai.com/index/harness-engineering/). **The factory's throughput limit is human minutes per merged PR, spent up front on criteria, not agent turns.** This sharpens the CONTEXT.md conclusion that a ready queue of tickets with settled criteria is the limit.
3. **Bought review dwarfs generation.** Claude Code Review averages $15-25 per review (https://claude.com/blog/code-review). At 10,000 PRs that is $150k-250k a month, against $2.1k (baseline) or $7.8k (factory) a month of generation at HARD-51 cost per resolved task [I]. Review must be tiered by risk and sized to the PR, or done inside the build session.
4. **The merge queue is solved technology, but only with parameters the factory does not control today.** A serial queue with 30-minute CI caps at 48 PRs a day (https://docs.aviator.co/mergequeue/concepts/parallel-mode). Reaching 13.9/hour needs batching plus speculative parallel builds, or partitioned queues, and a post-presubmit failure rate near 1% with flakes quarantined (section 3.3) [I].
5. **Conflicts scale with arrival rate times cycle time times region overlap** (section 5) [I]. Agent PRs already conflict often: 19.8% of co-active same-agent pairs and 41.7% of cross-agent pairs conflict textually (arXiv 2607.04697). Short cycle time and region-disjoint scheduling are the levers; T6 permits both (docs/research/factory-v2/paper/02-kernel.md:67).
6. **The factory as built is single-checkout.** Claim locks are git-ignored files resolved per working tree (docs/factory-v2/SPINE.md:125; plugins/factory/factory_cli/common.py:57-70), intent ids are max+1 (plugins/factory/factory_cli/intent.py:82-84), the issue-to-merge loop E2 is an idea (docs/factory-v2/TRACKER.md:90), nothing in plugins/ integrates a merge queue, and HARD-51 showed 5.7x the turns of baseline (docs/research/factory-v2/paper/05-judgment-and-shipping.md:113). Section 10 lists what must change.

## 1. Target arithmetic

| Quantity | Value | Basis |
|---|---|---|
| Merged PRs per month | 10,000 | owner's target (CONTEXT.md:22) |
| Per day (30-day month) | 333 | [I] |
| Per hour, 24/7 | 13.9 | [I] |
| Per hour if work only lands in 8 human hours | 41.7 | [I]; the reason ready work must queue overnight |
| Human minutes per PR, 1 person, 8 h/day | 1.44 | 480/333 [I] |
| Engineers at 3.5 PRs/eng/day (OpenAI) | 95 | [I] from https://openai.com/index/harness-engineering/ |
| Engineers at 5 PRs/eng/day (Anthropic team) | 67 | [I] from 03-claude-code-team-practice.md:92 |
| Engineers at 25 PRs/eng/day (Boris) | 13 | [I] from 03-claude-code-team-practice.md:102 |

Little's law L = λW (Little 1961, recalled; also used at docs/research/factory-v2/paper/04-capture-and-human.md:105) turns every stage time into required work in progress. Section 9 does that.

## 2. What fleets at scale report

| Org / system | Volume | Review and gates | Notes | Source |
|---|---|---|---|---|
| Anthropic (source control) | ~2,500 to >30,000 merged changes/day, May to Sept 2026; ~25M CI checkouts/day | no global merge-queue lock; post-merge and pre-deploy testing; Claude resolves concurrent-merge conflicts; humans review the intent of each change, not every line | "The bottleneck, now, is all of the developer infrastructure built for human scale"; a team of 7; migration took 5 months; no breakage or revert rate published | https://www.anthropic.com/engineering/redesigning-source-control; 02-anthropic-engineering.md:202-210 |
| Anthropic Claude Code team | ~5 PRs/eng/day; 60-100 internal releases/day; Boris 20-30 PRs/day | Claude first-pass review; a human approves every PR; 3 failed repair rounds then escalate; flaky tests deleted, never retried; 10-20% of sessions thrown away | no published defect or revert rate; review depth not measured | 03-claude-code-team-practice.md:92, :102, :257, :259, :311, :314, :328 |
| OpenAI harness engineering | ~1,500 PRs with 3 to 7 engineers over 5 months; 3.5 PRs/eng/day; ~1M lines; 0 hand-written | review mostly agent-to-agent; agents squash-merge their own PRs; "minimal blocking merge gates"; flakes handled by follow-up runs | single runs 6+ hours; Friday slop cleanup (20% of the week) did not scale, replaced by golden principles plus garbage-collection agents; human QA became the bottleneck | https://openai.com/index/harness-engineering/ |
| Stripe Minions | >1,000 merged PRs/week (part 1), >1,300/week (part 2) | human-reviewed; at most 2 CI rounds per run; devbox ready in 10 s; lint under 5 s; >3M tests | ~500 MCP tools; QA environment without production access; no cost figures | https://stripe.dev/blog/minions-stripes-one-shot-end-to-end-coding-agents; ...-part-2 |
| Cursor self-driving codebase | peak ~1,000 commits/hour; ~10M tool calls in a week | judge and central integrator removed as bottlenecks; accepted a small steady error rate plus periodic cleanup | lock contention: 20 agents at the throughput of 1-3 | https://cursor.com/blog/self-driving-codebases; 04-practitioners.md:362-376 |
| Google Rosie / LSC | "thousands of changes per day"; peak >700 changes and 15,000 files/day for one LSC infra, "sometimes 10 times that" | global approvers; LSC changes go through TAP train; "recently flaky tests are now ignored when submitting via our automated tooling" | a few dozen engineers support tens of thousands; failure modes: merge conflicts, backsliding, flaky tests | https://abseil.io/resources/swe-book/html/ch22.html |
| Google TAP | >50,000 changes and >4B test cases/day; >1 change/second so changes are batched; avg submit wait ~11 min | presubmit pass gives a 95%+ chance of passing the rest; automatic culprit finding and rollback; build cop | "mid-air collisions" most days | https://abseil.io/resources/swe-book/html/ch23.html |
| Google LLM migrations [U: whole row from a search summary] | 39 migrations, 595 changes, 93,574 edits; 74.45% of changes LLM-generated | not checked | developers estimated 50% less time | arXiv 2504.09691 |
| Meta RADAR | 535K+ diffs reviewed, 331K+ landed | risk-scored auto-approval; 60.31% approve rate at the 50th-percentile risk threshold | revert rate one third, incident rate one fiftieth of non-RADAR diffs (selection: low-risk diffs); median review wall time -35%; lines per diff +105.9% YoY, >80% of growth from agentic AI | arXiv 2605.30208 |
| Meta SCARF | >100M lines deleted over >370,000 change requests | some changes auto-merged without a human | codemod service | https://engineering.fb.com/2023/10/24/data-infrastructure/automating-dead-code-cleanup/ |
| GitHub (own monorepo) | >500 engineers, 2,500 PRs/month | merge queue; tested on >30,000 PRs and 4.5M CI runs | old trains held up to 15 PRs, waits of 8+ hours; average wait fell 33%; can deploy 30+ changes at once | https://blog.github.com/engineering/engineering-principles/how-github-uses-merge-queue-to-ship-hundreds-of-changes-every-day/ |
| Devin (vendor) | "hundreds of thousands of PRs"; 67% of PRs merged vs 34% a year earlier | | struggles with ambiguous projects and mid-task changes | https://cognition.com/blog/devin-annual-performance-review-2025 |
| Factory.ai (vendor) | no PR-per-month figure published | Review Droid on 99.5% of mergeable PRs, 81% of comments resolved | [U: vendor, search summary] | |
| Copilot coding agent | one branch and one PR per task | runs in GitHub Actions, 59-minute session cap | older billing: 1 premium request per session plus Actions minutes | https://docs.github.com/en/copilot/concepts/agents/coding-agent/about-coding-agent; https://github.blog/changelog/2025-07-10-github-copilot-coding-agent-now-uses-one-premium-request-per-session/ |
| GitHub ecosystem | agents started 110M PRs in Sept 2026, >40% of all PRs; agent PRs merged within 2 weeks 90% vs ~86% non-agent | | [U: secondary coverage of Octoverse 2026; primary unreachable] | |

**[I] Pattern.** Every org above 1,000 PRs a week either keeps a human approval per PR (Anthropic product team, Stripe) and pays for it in engineer count, or removes per-PR human review and replaces it with (a) intent-level review, (b) risk-scored auto-approval, (c) post-merge testing with automatic culprit finding and rollback, and (d) an accepted small error rate plus cleanup loops (Anthropic source control, OpenAI, Cursor, Meta RADAR/SCARF, Google TAP). None publishes a defect or revert rate for agent PRs except Meta RADAR, and that comparison is confounded by risk selection.

## 3. Merge queues

### 3.1 Products (facts)

| Queue | Mechanism | Parameters and defaults | Source |
|---|---|---|---|
| GitHub merge queue | cumulative temporary branches `gh-readonly-queue/{base}`; `merge_group` webhook per group; a failing PR is removed and later groups rebuilt; jumping the queue rebuilds all in-progress groups | build concurrency 1-100; min and max group size 1-100 plus wait time; status-check timeout; "only merge non-failing PRs" option; page states no defaults | https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue |
| Mergify | batches with split-on-failure until the culprit is found; batches stacked above a failed one are cancelled and retested; parallel speculative checks; two-step CI | `batch_size` default 1 (fixed 1-128 or min/max range); `batch_max_wait_time` default 30 s; `batch_max_failure_resolution_attempts` | https://docs.mergify.com/merge-queue/batches; https://docs.mergify.com/merge-queue/performance |
| Mergify guidance | failure rate <2%: batches of 5-10; 2-5%: 3-5; >5%: 2-3 and fix flakes first; "if bisection happens more than once a day, your batch size is too large"; size for peak hours; CI usage below 100% favours batching, above favours parallel checks | worked example: batch 3, 2 parallel checks, 10-min CI merges the first 6 PRs in 10 min instead of an hour | https://mergify.com/learn/merge-queue/batching; https://docs.mergify.com/merge-queue/performance |
| Trunk | batching with logarithmic bisection; optimistic merging; pending failure depth; anti-flake protection | default batch 4, max wait 5 min; concurrency presets 5/10, 10/25, 25/50 (main/bisection); keep batch failure rate below 10%; optimistic merging "not for" suites with >5% flake; claims 3-5x throughput and 50-70% fewer CI minutes [vendor] | https://docs.trunk.io/merge-queue/concepts-and-optimizations/batching; https://docs.trunk.io/merge-queue/concepts-and-optimizations/anti-flake-protection |
| Aviator | parallel mode: cumulative draft PRs; "max bot builds in parallel"; a failure closes later drafts and restarts | default batch_size 1; states 30-min CI caps a sequential queue at 48 PRs/day | https://docs.aviator.co/mergequeue/concepts/parallel-mode |
| Graphite | stack-aware queue; CI on the stack head only; batching | [U: search summaries only; both blog posts 404]; Shopify virtual queues by zone [U: vendor customer story] | |
| bors-ng | batch, bisect on failure | archived 2024-04-04 [U: search summary]; forum simulation thread unreachable | https://github.com/bors-ng/bors-ng |
| Shopify | ~400 commits to master/day; after 4 consecutive CI failures the first failing PR is removed | [U: search summary] | https://shopify.engineering/successfully-merging-work-1000-developers |
| Uber SubmitQueue | speculation graph over pending changes; a model predicts success (about 100 features, 97% accuracy); a conflict analyzer lets changes with disjoint build targets commit in parallel | 30-60 min builds on Mac Minis; "thousands of commits per day" | https://lethain.com/static/blog/2019/eurosys19uber.pdf |

### 3.2 Throughput math (facts first)

- **Serial queue:** throughput = 1/T_ci. A thousand changes a day at 30 min each leaves the last enqueued change waiting "over 20 days" (Uber PDF). Aviator: 48/day at 30 min.
- **Uber evaluation** (Uber PDF, evaluation section): at 500 changes/hour with 500 workers, SubmitQueue's P50, P95 and P99 turnaround are within 1.2x of an oracle that knows every outcome. Under contention P50 is 2.98x the oracle and P95 rises 4x when workers are under-provisioned. Speculate-all suffers up to 15x (P50) and 24x (P99). Single-queue is worst: at 500/hour P50/P95/P99 grow 80x, 129x and more. Optimistic speculation beats speculate-all on turnaround "since a significant proportion of changes are expected to succeed"; its throughput is limited by the run of contiguous successes, and Uber's conflict analyzer gave only about 20% on a deep iOS build graph, more expected on wider graphs.
- **Semantic conflicts the presubmit cannot see:** Uber reports a 5% chance of a "real conflict" with two concurrent potentially conflicting changes and 40% with 16 (Uber PDF). This is why a queue tests the combined state and why paper fallacy "Composition" is guarded by "gate on the merged state" (docs/research/factory-v2/paper/05-judgment-and-shipping.md:34).
- **Batching:** a batch of B independent PRs, each failing the queue run with probability p, passes with (1-p)^B. Split-on-failure finds culprits (Mergify, Trunk). Mergify: bisection "adds a couple of extra CI runs"; 20 PRs/day at 30-min CI is 10 h of CI unbatched and 2.5 h in batches of 4.

### 3.3 Lane model [I]

My model, not a sourced formula. One queue lane, CI time T, per-PR post-presubmit failure probability p, per-suite-run flake probability φ = 2%. Batch success s = (1-p)^B (1-φ). On failure, a binary split runs both halves at each of ceil(log2 B) levels, so expected runs per batch R = 1 + (1-s)·2·ceil(log2 B). Lane throughput ≈ B/(T·R) PRs/hour. Speculation depth D multiplies throughput by up to D when the run of successes is longer than D (Uber's caveat above).

| T (min) | p | B | s | runs/batch | PRs/hour per lane |
|---|---|---|---|---|---|
| 10 | 1% | 1 | 0.970 | 1.00 | 5.8 |
| 10 | 1% | 4 | 0.941 | 1.23 | 19.4 |
| 10 | 1% | 8 | 0.904 | 1.57 | 30.5 |
| 10 | 5% | 4 | 0.798 | 1.81 | 13.3 |
| 10 | 5% | 8 | 0.650 | 3.10 | 15.5 |
| 30 | 1% | 1 | 0.970 | 1.00 | 1.9 |
| 30 | 1% | 4 | 0.941 | 1.23 | 6.5 |
| 30 | 1% | 8 | 0.904 | 1.57 | 10.2 |
| 30 | 5% | 4 | 0.798 | 1.81 | 4.4 |
| 30 | 5% | 8 | 0.650 | 3.10 | 5.2 |

Reading [I]:
- λ = 13.9/hour at a 70% utilisation target needs about 20/hour of queue capacity, and more at peak (Mergify says size for peak hours). With a 10-min CI and p = 1%, one lane with B = 4 and D = 2 is enough. With a 30-min CI, it needs B = 4-8 and D ≥ 3, or several region-partitioned lanes.
- p is the post-presubmit failure rate, not the raw PR failure rate. Google's 95%+ presubmit-to-postsubmit pass (ch23) anchors p ≤ 5% for a good presubmit; the factory should target p ≤ 1% by running the queue's own CI (or a T8-selected subset of it, docs/research/factory-v2/paper/02-kernel.md:78) inside the build session before enqueueing. Mergify calls this two-step CI.
- Mergify's heuristic (bisection at most once a day) at 333/day and B = 4 means 83 batches a day, so the batch failure rate must stay near 1/83: per-PR p ≈ 0.3%. At p = 5% there would be about 17 bisections a day. At φ = 2% flakes alone fail about 1.7 of the 83 batches a day, so the heuristic cannot be met at any p unless φ is below about 1.2%. Either p and φ come down, or the queue is partitioned so that each lane's batches are small and independent.
- Flake rate enters every batch run once. At φ = 5%, Trunk advises against optimistic merging. Quarantine is mandatory, not optional (docs/research/factory-v2/paper/01-model.md:66; paper/03-verification.md:81).

## 4. CI capacity and flakes

Facts:
- Google: about 1.5% of all test runs report a flaky result; almost 16% of tests have some flakiness; about 84% of pass-to-fail transitions involve a flaky test; flakiness is inserted at about the rate it is fixed (https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html).
- Google's LSC tooling ignores recently flaky tests (ch22). The Claude Code team deletes a flaky test with a reason if no root cause is found (03-claude-code-team-practice.md:257). OpenAI handles flakes with follow-up runs (harness engineering post).
- HARD-51: a cold Go build under amd64 emulation ran 31 minutes in the background and the session timed out (docs/handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md:25).

Model [I]:
- **CI runs per merged PR.** Presubmit runs per session r (Stripe caps at 2 CI rounds) divided by merge yield y, plus about 1 queue run, plus post-merge. At r = 2, y = 0.67: about 4 runs per merged PR, 1,333 runs a day.
- **CI minutes.** At 20 min per run: 26,700 min/day, 444 runner-hours/day, about 18.5 runners busy on average, more at peak. At $0.006/min for a 2-core Linux runner [U: secondary source; GitHub cut hosted-runner prices by up to 39% from 2026-01-01, https://blog.github.com/changelog/2026-01-01-reduced-pricing-for-github-hosted-runners-usage/] that is $4.8k a month, about $0.48 per merged PR; larger runners scale it linearly.
- **Per-suite flake rate.** A suite of n tests with mean per-test flake probability f flakes with probability 1-(1-f)^n: n = 1,000, f = 0.01% gives 9.5%; n = 1,000, f = 0.1% gives 63%; n = 5,000, f = 0.01% gives 39%. Google's 1.5% is per test run, so suite-level flake rates far above 1.5% are normal without quarantine.
- **False failures a day** = runs/day × φ: 13 at φ = 1%, 67 at 5%, 133 at 10%. Each one is a repair session that burns tokens on a non-bug, a batch that bisects, or a PR ejected from the queue. At 10k/month a flake rate that a human team tolerates becomes a full-time agent workload.
- **Cold builds.** The 31-minute cold build is the largest single CI cost and a timeout cause. Builds must be cached and environments pre-warmed (Stripe: devbox in 10 s).

## 5. Conflicts with many concurrent agents

Facts:
- AIDev-pop (arXiv 2607.04697; 33,596 agent PRs across 2,807 repos): 40.2% of repos have co-active agent PR pairs; 79.4% of agent PRs are co-active with another, 95.0% of those within a week. On 747 replayed pairs, 19.8% of same-agent pairs and 41.7% of cross-agent pairs conflict textually; 84.4% of conflicted files are source code; about 42% of conflicts are structural.
- Human projects: 19.32% of merges conflicted (6,979 of 36,122, 143 projects); 75.23% of those needed reasoning about program logic; code in conflicts is 2x as likely to carry a bug, 26x when manual intervention was needed (Brindescu et al., EMSE 2019, doi 10.1007/s10664-019-09735-4).
- Uber: 40% chance of a real (build-breaking) conflict among 16 concurrent potentially conflicting changes (Uber PDF).
- Cursor: lock-based coordination reduced 20 agents to the throughput of 1-3 (04-practitioners.md:368-370). Anthropic has Claude resolve concurrent-merge conflicts and removed the global merge lock (02-anthropic-engineering.md:206).
- NP-Bench: with N agents on one hot file, conflicts grow as n-1; a scheduler keeps waste at zero [U: search summary, arXiv 2610.07261].

Model [I]. The 19.8% and 41.7% are per replayed co-active pair, not per PR, and they condition on pairs that already touch the same repo in the same window. Applying them to every pair over 50 PRs in flight would give near-certain conflict, which is meaningless. Condition on overlap instead: let q be the probability two PRs touch an overlapping region and c ≈ 0.5 the chance an overlap conflicts. A PR whose life (ready to merged) is W hours sees k = λW merges land meanwhile, so P(conflict) ≈ 1-(1-cq)^k.

| Cycle time W | k merges during life | q = 0.5% | q = 2% |
|---|---|---|---|
| 1 h | 14 | 3.4% | 13.0% |
| 2 h | 28 | 6.7% | 24.4% |
| 4 h | 56 | 13.0% | 42.8% |

Levers in order: lower q (schedule tickets on disjoint F regions; paper 05:57 says this affects throughput only, by T6), lower W (small PRs, fast CI), then automatic rebase plus agent conflict resolution followed by full re-verification (pstack autopilot-full re-verifies after any change to the patch, <planning scratchpad, not committed>/pstack-dump.md:88-89). Hot shared files are the worst case: q = 1 for any file every PR touches (lockfiles, registries, changelogs, and the factory's own intent log; section 10).

## 6. Stacked PRs

- GitHub-native stacked PRs: private preview April 2026, public preview July 2026, generally available around October 2026 (changelog dated 2026-10-06); branch protection and merge queues apply; same repository only (https://github.blog/changelog/2026-10-06-stacked-pull-requests-generally-available).
- Graphite's queue is stack-aware and runs CI on the stack head only [U].
- The factory already treats stacks as core: E8 `factory:stack`, restack by merging the lower branch up, never force-push, status building (docs/factory-v2/TRACKER.md:96; docs/factory-v2/SPINE.md:306).
- [I] Stacks help throughput only when each layer is independently verifiable and the queue validates the head once. They lengthen W for the top layer (it waits for every layer below), which raises its conflict exposure in section 5. Use stacks for large work that must stay reviewable; use independent small PRs on disjoint regions for volume.

## 7. Review when humans do not review each PR

Facts:
- Claude Code Review: $15-25 per review on average, about 20 min; PRs with substantive comments rose from 16% to 54%; under 1% of findings marked incorrect; >1,000 lines: 84% get findings (7.5 issues); <50 lines: 31% (0.5) (https://claude.com/blog/code-review; 03-claude-code-team-practice.md:225-226). It never approves; that stays human.
- Meta RADAR: risk-scored auto-approval; revert rate a third and incident rate a fiftieth of non-RADAR diffs; median review wall time -35% (arXiv 2605.30208).
- Faros AI (10,000+ developers, 1,255 teams): high-AI teams merged 98% more PRs while review time rose 91% and PR size 154%; bugs per developer +9%; no company-level productivity correlation (https://www.faros.ai/blog/ai-productivity-paradox-report-2025).
- DORA 2024: +25% AI adoption goes with an estimated -1.5% delivery throughput and -7.2% delivery stability (https://cloud.google.com/blog/products/devops-sre/announcing-the-2024-dora-report; docs/research/factory-v2/sources/06-code-quality-pattern-propagation.md:348-350). DORA 2025 coverage: AI now correlates positively with throughput, but instability keeps rising (06-code-quality-pattern-propagation.md:361).
- Agent PR rejection: of 9,799 human-reviewed agent PRs, 35.7% of rejections were clear agent failures, 31.2% workflow constraints, 33.1% no visible rationale (arXiv 2605.22534, abstract); unmerged agent PRs are larger and fail CI more (arXiv 2601.15195, abstract).

Model [I]:
- Review cost as a product: 10,000 × $15-25 = $150k-250k/month, the largest line in section 11. Its 20-minute latency adds about 4.6 PRs of WIP at λ = 13.9/h.
- Review cost scales with PR size (84% vs 31% finding rate). Small PRs cut both review cost and finding count.
- The factory's proof-carrying PR (paper 05:41-51) is the right unit: review effort proportional to assumptions and intent deltas, not diff size. With no human per PR the certificate has to be checked by machine, and a human samples. Proposed tiers: low risk (region-local, all oracles pass, no intent delta) merges on its certificate; medium gets an in-session reviewer subagent (already in SPINE.md:219); high risk (irreversible, security, migrations, intent deltas) goes to the human's batched review. Humans then review intent at criteria time and audit a sample afterwards, as at Anthropic (02-anthropic-engineering.md:207).

## 8. Failure modes reported at volume

| Failure mode | Who reports it | Source |
|---|---|---|
| Infrastructure built for human scale becomes the bottleneck; each removed bottleneck raises output again | Anthropic | anthropic.com redesigning-source-control |
| Lock contention: 20 agents at the throughput of 1-3; central integrator and judge become bottlenecks | Cursor | 04-practitioners.md:368-372 |
| Risk-averse agents pick small safe tasks under flat coordination; premature completion claims | Cursor | 04-practitioners.md:369-370 |
| Slop accumulates; weekly manual cleanup did not scale; human QA becomes the bottleneck | OpenAI | openai.com/index/harness-engineering |
| Merge conflicts, backsliding, flaky tests in LSCs; mid-air collisions most days | Google | abseil.io ch22, ch23 |
| Flake insertion rate equals fix rate | Google | testing.googleblog.com 2016/05 |
| Mainline breakage from changes that pass alone; serial queues starve | Uber | EuroSys 2019 PDF |
| Review time +91%, PR size +154%, bugs/dev +9% | Faros AI | faros.ai report |
| Stability falls as AI adoption rises | DORA 2024, 2025 | 06-code-quality-pattern-propagation.md:348-350, :361 |
| Ambiguous projects and mid-task changes | Devin (vendor) | cognition.com annual review |
| Maintainers close or restrict agent PRs (tldraw, Ghostty, curl bounty) | open source | [U: search summaries] |
| Sessions end with work still running; ceremony 43% of calls; 4 timeouts | this repo (HARD-51) | HANDOFF.md:20-25 |

## 9. Throughput model

### 9.1 Stages, capacity and bottleneck

| Stage | Elastic? | What sets capacity | Required at λ = 13.9/h | Bottleneck risk |
|---|---|---|---|---|
| Intake (signal to ticket) | yes | webhooks, triage agents | 333 tickets/day plus rejects | low once E2 exists |
| Criteria ready | **no: human minutes** | human time per ticket for criteria, escalations | ≥ 333 settled tickets/day; ready stock ≥ λ × longest human gap | **primary** |
| Build | yes, bounded by rate limits and concurrency | sessions in flight, tokens/min, worktrees | 17-28 session starts/hour (section 9.2) | medium: tokens and concurrency caps |
| Verify (presubmit) | yes, costs money | CI runners, CI time, flake rate | ~1,333 suite runs/day at r = 2, y = 0.67 | medium: flakes, cold builds |
| Review | yes if machine, no if human | $/review, human minutes | 333/day | **secondary**: cost or human time |
| Merge queue | partly: needs low p and partitioning | T_ci, B, D, p, φ | ≥ 20/h at 70% utilisation | medium: configuration |
| Deploy | yes | deploy frequency, rollback | ~7 changes per deploy at one deploy per 30 min | low with auto-rollback |

[I] The ordering: criteria-setting human minutes, then review economics, then merge-queue failure rate and flakes, then build concurrency. Machine stages fail on configuration (CI time, flakes, a single serial lane), not capacity.

### 9.2 Little's law numbers [I]

Sessions started per hour = λ / y, where y is the fraction of sessions that end in a merged PR. HARD-51 "resolved" (82.6% baseline, 78.3% factory; bench/swe-pro/results/hard51/summary.md:5-6) is not "merged": Devin reports 67% merged (vendor), the Claude Code team throws away 10-20% of sessions (03-claude-code-team-practice.md:311), AIDev-derived acceptance rates range 55-86% [U]. So y = 0.5-0.8.

| Yield y | Starts/hour | In flight at 10 min | 30 min | 60 min | 6 h |
|---|---|---|---|---|---|
| 0.5 | 27.8 | 4.6 | 13.9 | 27.8 | 166.7 |
| 0.67 | 20.7 | 3.5 | 10.4 | 20.7 | 124.4 |
| 0.8 | 17.4 | 2.9 | 8.7 | 17.4 | 104.2 |

Session durations to read against: HARD-51 median 109 s baseline and 256 s factory over all 47 trials per arm (trials.jsonl, my computation), means 432 s and 562 s over valid trials (summary.md:5-6), on 1 CPU and 4 GB under amd64 emulation, so not production-representative; Copilot sessions cap at 59 min; OpenAI runs go 6+ hours. Claude Code defaults: 20 concurrent subagents, 16 concurrent workflow agents (configurable 1-256) (origin/cursor/phase1-lean-factory-8c8c:docs/archive/research/factory-v2/sources/01-claude-code-platform.md:180, :226). API rate limits per organisation are the real ceiling and were not checked [U].

Whole pipeline, ready ticket to deployed, with assumed stage times [I]:

| Stage | Assumed W | WIP = λW |
|---|---|---|
| Build + presubmit, per merged PR (y = 0.67, 30-min session) | 45 min (30/0.67) | 10.4 |
| Review (machine) | 20 min | 4.6 |
| Merge queue (wait + T_ci 20 min) | 40 min | 9.3 |
| Deploy | 30 min | 6.9 |
| **Total** | **~2.25 h** | **~31 PRs in flight** |
| Ready stock to cover a 16-hour night | | ≥ 222 settled tickets |
| Ready stock to cover a 64-hour weekend | | ≥ 889 settled tickets |
| Parked tickets (paper 04:105): escalation rate 5% [assumed] × 8 h mean human response | | 5.6 |

Tokens [I]: at y = 0.67, 10,000 merged PRs need about 14,900 sessions. At HARD-51 mean input tokens (305k baseline, 1.87M factory over 47 trials; the paper's 1.96M uses 45 trials that recorded tokens, paper 05:109-115) that is 4.5B vs 27.9B input tokens a month, about 105k vs 646k input tokens a minute around the clock. Most are cache reads, but the factory's 5.7x turn count is a 5.7x tax on any per-minute rate limit.

## 10. What must be true of the factory at each stage

Each row: requirement [I], then the current state with its citation.

**Intake and criteria (the bottleneck).**
- Criteria are set in batches per epic, not per ticket; a ticket inherits the epic's approved criteria, implicit-requirement catalogue entries and principles, so human minutes per ticket fall below ~1.5. Measure human minutes per merged PR as the headline metric.
- The ready queue holds at least λ × the longest human gap (≥ 900 before a weekend). `factory next` already picks oldest-first among frozen tickets (docs/factory-v2/SPINE.md:318); nothing measures the stock.
- Tickets declare their F region and expected files so the scheduler can keep q low. The pick order today ignores regions (SPINE.md:318); T6 allows a region-aware scheduler (paper/02-kernel.md:67).
- Events (issues, CI failures, alerts) create tickets without a human: E2 issue-to-merge loop is "idea" (docs/factory-v2/TRACKER.md:90); tracker adapters E5 and bug reporting E7 are "idea" (TRACKER.md:93, :95).
- Escalations are batched multiple choice and park one ticket, never the pipeline (paper 05:54; paper 04:105).

**Build.**
- Claims work across machines and worktrees. Today a claim is an exclusive-create `runs/<id>.lock` (SPINE.md:180-182; plugins/factory/factory_cli/claims.py:1-10) that is git-ignored (SPINE.md:125), under a project root resolved from --project, CLAUDE_PROJECT_DIR, else `git rev-parse --show-toplevel` (plugins/factory/factory_cli/common.py:57-70). [I] Each worktree resolves its own top level, so sessions in different worktrees or on different machines do not see each other's locks unless they share CLAUDE_PROJECT_DIR. A fleet needs a server-side claim: an atomic ref creation on the remote, an issue assignment, or a small lease service. Lease is 60 min by default (plugins/factory/defaults.toml:6).
- Ledger writes are collision-free under parallel branches. Intent ids are `I{max+1}` (plugins/factory/factory_cli/intent.py:82-84) in one append-only `intent/log.jsonl` (SPINE.md:121, :147); a hard run appends a lesson on its own branch (plugins/factory/skills/loop/references/report.md:28-36; skills/loop/references/ground.md:35). [I] Two concurrent hard runs allocate the same id and both append at end of file, which git reports as a conflict; with 30 PRs in flight that file has q = 1. Needed: ids that cannot collide (ticket-scoped or random), and one file per entry or a union merge driver. The paper already names this collision (docs/research/factory-v2/paper/07-evidence-and-roadmap.md:25) and makes collision-free ids roadmap item 1 for T12 (paper/07-evidence-and-roadmap.md:37; paper/02-kernel.md:89).
- Near-zero ceremony. HARD-51: 43% of factory tool calls were ceremony, first edit at median call 4 vs 33 (HANDOFF.md:20-21), 5.7x turns, 6.4x input tokens (paper 05:113-115). The handoff's own plan is `factory begin` and `factory seal` with at most 4 ceremony calls in the fast lane (HANDOFF.md:45).
- Sessions end only when their work has ended: no background verifier, no 31-min cold build left running (HANDOFF.md:25). The Stop-hook gate on origin/feat/factory-gate addresses this (origin/feat/factory-gate:docs/factory-v2/SPINE.md:230).
- One owner per PR, a bounded attempt budget, then escalate (pstack-dump.md:88-89; 03-claude-code-team-practice.md:259).

**Verify.**
- The session runs the queue's own CI (or a T8-safe subset) before enqueueing, so p into the queue is near 1% (section 3.3).
- Flakes are detected and quarantined mechanically, never retried into passing (paper/01-model.md:66; paper/03-verification.md:81; 03-claude-code-team-practice.md:257).
- p90 CI time ≤ 10-15 min with warm caches; environments as artifacts so a cold build never lands in a session.
- Every PR carries the certificate (paper 05:41-51), so later stages check evidence instead of re-deriving it.

**Review.**
- Tiered by risk, sized to the PR; the default reviewer is the in-session read-only subagent (SPINE.md:219), not a $15-25 external review on every PR.
- Humans review intent and samples, not lines (02-anthropic-engineering.md:207).

**Merge queue.**
- Uses the host's queue (GitHub merge queue or equivalent) with B = 2-4 and build concurrency ≥ 3, or region-partitioned lanes. Nothing in plugins/ integrates a merge queue today; the only merge-related rule denies `gh pr merge --admin` (plugins/factory/defaults.toml:43).
- Conflicted or rebased PRs are re-verified on the exact head (pstack-dump.md:88-89).
- Stacks enter the queue as a unit with CI on the head (E8, TRACKER.md:96).

**Deploy and after.**
- Post-merge tests with automatic culprit finding and rollback (TAP model, abseil ch23).
- Cleanup and garbage-collection agents run on a schedule (OpenAI; 03-claude-code-team-practice.md:317).
- Measured per week: merged PRs, human minutes per merged PR, yield y, p into the queue, φ, bisections per day, revert rate, escaped defects, cost per merged PR by line item.

## 11. Cost per merged PR

HARD-51 numbers (SWE-bench Pro, model claude-sonnet-5-5, Claude Code 2.1.332; bench/swe-pro/results/hard51/trials.jsonl). Denominators matter:

| Measure | Baseline | Factory | Source |
|---|---|---|---|
| Total cost | $7.84 (46 valid trials; $7.95 over all 47) | $28.19 (46 valid trials; 45 recorded a cost) | summary.md:5-6; trials.jsonl |
| Resolved | 38/46 | 36/46 | summary.md:5-6 |
| Cost per resolved task (total/resolved) | **$0.206** | **$0.783** | [I] from summary.md |
| Mean cost per trial | $0.169 (47) | $0.627 (45) | trials.jsonl |
| Median / p90 / max cost per trial | $0.135 / $0.312 / $0.493 | $0.606 / $0.923 / $1.40 | trials.jsonl |
| Mean turns | 9.5 | 53.7 (45 trials; summary.md says 52.5 on another subset, paper 05:109 explains) | paper 05:113 |
| Mean input tokens | 305k | 1.87M (47) / 1.96M (45) | trials.jsonl; paper 05:115 |

Cost per merged PR at 10,000/month. Generation is measured; every other line is assumed and labelled.

| Line item | Per merged PR | Per month | Status |
|---|---|---|---|
| Generation, baseline-style session | $0.21 (resolved) to $0.25 (mean $0.169 / y = 0.67) | $2.1k-2.5k | measured on SWE-bench Pro; a floor |
| Generation, factory as benchmarked | $0.78 to $0.94 | $7.8k-9.4k | measured; no quality gain (McNemar p = 1.0, summary.md:10) |
| Real-repo multiplier on generation | x3-x30 | $6k-280k | **assumed** [U]: feature PRs are larger than SWE-bench Pro fixes; OpenAI runs last 6+ hours |
| CI (4 runs × 20 min × $0.006/min) | ~$0.48 | ~$4.8k | assumed rate [U] |
| Review, bought per PR (Claude Code Review) | $15-25 | $150k-250k | price measured (claude.com/blog/code-review); applying it to every PR is assumed |
| Review, in-session subagent | ~ generation cost again | $2k-10k | assumed [I] |
| Rework: conflicts, flake repairs, reverts | 10-30% of generation | small | assumed [I] |
| Human time, criteria plus escalations, at 1.44 min/PR | 1.44 min | 240 h | target, not measured |

[I] Reading: model spend for generation is not the cost problem at this volume, even at the factory's 3.6x. The cost problem is bought review, then human minutes, then the unknown real-repo multiplier. The 3.6x ceremony overhead still matters because it is a 5.7x tax on turns, rate limits and session time, which all feed WIP and conflict exposure.

Published price points (per session or unit, not per merged PR):
- Copilot coding agent: one premium request per session ($0.04 overage) plus GitHub Actions minutes (https://github.blog/changelog/2025-07-10-github-copilot-coding-agent-now-uses-one-premium-request-per-session/); usage-based billing for Pro from 2026-06-01 [U: search summary].
- Cursor cloud agents: billed at API token prices with no separate VM charge [U: forum post via search summary].
- Devin: about $2.00-2.25 per ACU [U: third-party sources]; with 67% of its PRs merged (vendor), divide per-session cost by 0.67 for per merged PR [I].
- Gas Town (one developer's agent fleet): "thousands of dollars a month in API costs" for about 2,000 commits (docs/research/factory-v2/sources/04-practitioners.md:387-388), second-hand via Maggie Appleton.
- Claude Code Review: $15-25 per review (https://claude.com/blog/code-review).
- Stripe, OpenAI, Anthropic and Cursor publish no cost per PR.

## 12. Concrete numbers with sources

| Number | Value | Source |
|---|---|---|
| Target | 10,000 PRs/month = 333/day = 13.9/hour | CONTEXT.md:22; [I] |
| Anthropic merged changes/day | ~2,500 (May 2026) to >30,000 (Sept 2026) | anthropic.com/engineering/redesigning-source-control |
| Anthropic CI checkouts/day | ~25M | same |
| Google TAP | >50,000 changes/day; >4B test cases/day; ~11 min average submit wait | abseil.io ch23 |
| Google presubmit to postsubmit pass | 95%+ | abseil.io ch23 |
| Google flaky test runs | ~1.5% of runs; ~16% of tests some flakiness; ~84% of pass-to-fail transitions involve a flaky test | testing.googleblog.com 2016/05 |
| Google LSC peak | >700 changes, 15,000 files/day; "sometimes 10x" | abseil.io ch22 |
| Uber serial queue | 1,000 changes/day at 30 min means >20 days for the last change | Uber EuroSys 2019 PDF |
| Uber SubmitQueue | within 1.2x of oracle at 500 changes/h with 500 workers; P50 2.98x under contention | same |
| Uber real conflicts | 5% with 2, 40% with 16 concurrent potentially conflicting changes | same |
| Serial queue cap | 48 PRs/day at 30-min CI | docs.aviator.co parallel-mode |
| GitHub merge queue limits | build concurrency 1-100; group size 1-100 | docs.github.com managing-a-merge-queue |
| GitHub's own queue | 2,500 PRs/month, >500 engineers; wait -33% | blog.github.com how-github-uses-merge-queue |
| Mergify defaults | batch 1; max wait 30 s; batch sizes by failure rate <2%: 5-10, 2-5%: 3-5, >5%: 2-3 | docs.mergify.com batches; mergify.com learn batching |
| Trunk defaults | batch 4; wait 5 min; optimistic merging not for >5% flake | docs.trunk.io batching; anti-flake-protection |
| OpenAI harness | ~1,500 PRs; 3.5 PRs/eng/day; 3-7 engineers | openai.com/index/harness-engineering |
| Stripe Minions | >1,300 merged PRs/week; ≤2 CI rounds; devbox 10 s | stripe.dev minions part 1 and 2 |
| Cursor | ~1,000 commits/hour peak; 20 agents at the throughput of 1-3 under locks | cursor.com/blog/self-driving-codebases; 04-practitioners.md:368-373 |
| Claude Code team | ~5 PRs/eng/day; 60-100 releases/day; 10-20% sessions discarded | 03-claude-code-team-practice.md:92, :311 |
| Claude Code Review | $15-25/review; ~20 min; 16% to 54% PRs with substantive comments; <1% incorrect | claude.com/blog/code-review |
| Meta RADAR | 535K+ diffs reviewed; 60.31% auto-approve at P50 risk; revert 1/3, incidents 1/50 | arXiv 2605.30208 |
| Agent PR co-activity and conflict | 79.4% co-active; 19.8% same-agent / 41.7% cross-agent pairs conflict | arXiv 2607.04697 |
| Human merge conflicts | 19.32% of merges; bug 2x (26x with manual resolution) | Brindescu et al. EMSE 2019 |
| Faros AI | +98% PRs merged, +91% review time, +154% PR size, +9% bugs/dev | faros.ai report 2025 |
| DORA 2024 | -1.5% throughput, -7.2% stability per +25% AI adoption | 06-code-quality-pattern-propagation.md:348-350 |
| Copilot coding agent | 59-min session cap | docs.github.com about-coding-agent |
| Devin | 67% of PRs merged (vendor) | cognition.com annual review 2025 |
| HARD-51 | $0.206 vs $0.783 per resolved; 9.5 vs 53.7 turns; 82.6% vs 78.3% | summary.md:5-6; paper 05:113 |
| Factory lease | 60 min | plugins/factory/defaults.toml:6 |
| Claude Code concurrency defaults | 20 subagents; 16 workflow agents (1-256) | origin/cursor/phase1-lean-factory-8c8c:docs/archive/research/factory-v2/sources/01-claude-code-platform.md:180, :226 |
| Unverified | agents started 110M PRs in Sept 2026 (>40%); RADAR 25K+ diffs/day; Graphite 10-min CI to 45+ min for large batches; Shopify zone queues; AIDev acceptance 55-86% by agent | search summaries only [U] |

## 13. Open questions

1. Real-repo cost multiplier: what a feature PR on the owner's repo costs versus a SWE-bench Pro fix. No data.
2. Human minutes per settled ticket: the single number that decides feasibility. Nobody publishes it; the factory should measure it from the first run.
3. Merge yield y on a real repo, and the post-presubmit failure rate p the factory achieves.
4. API rate limits (tokens per minute) for the account tier that would run 20-170 sessions concurrently; not checked.
5. Whether claim locks are meant to coordinate across worktrees (CLAUDE_PROJECT_DIR shared) or only within one checkout; SPINE.md does not say.
6. Whether review can safely skip a human on low-risk tiers at this volume; only Meta RADAR publishes outcome data, and it is risk-selected.
7. Region overlap q for the target repo: needs the feature map F and the repo's change history.
8. Whether Graphite, Trunk and Aviator claims about each other's depth limits hold; vendor-sourced.

## 14. Sources not reachable

- graphite.com/blog/merge-queue-batching and graphite.com/blog/the-first-stack-aware-merge-queue (404)
- forum.bors.tech/t/batching-strategy-vs-one-at-a-time/220 (404)
- docs.github.com "about merge queues" page (404; the managing page was read)
- visualstudiomagazine Octoverse 2026 article (403) and the primary Octoverse 2026 report
- research.google TAP page (no numbers on the page)
- full text of arXiv 2507.15003 (AIDev), 2601.15195 and 2605.22534 (abstracts or summaries only)
- Faros AI 2026 follow-up
- Devin and Cursor pricing pages
