# Atlas, measuring delivery with unfinished work

[Decision rule](PROTOCOL.md) · [Workload](request.md) · [Release change](later.md) · [Frozen inputs](frozen.sha256) · [Workflow digests](versions.json)

**Keep the scheduling proposal retired.** It trailed prior sstack by four correct operations and pstack by five. Every entry preserved its credited behavior and implemented all three withdrawal functions. Both sstack entries recorded passing local verdicts and reports before both deadlines. The external recorder's largest gap was 293 ms rounded to the nearest millisecond.

| Entry | 60 s | 120 s | 240 s | Retained | Withdrawals | Local tests at 240 / 360 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior sstack | 0 | 0 | 249 | 249 | 3/3 | 7 / 12 |
| Cost ordering | 0 | 0 | 245 | 245 | 3/3 | 7 / 12 |
| Pinned pstack | 50 | 150 | 250 | 250 | 3/3 | 11 / 18 |

The candidate's first commit at 180.9 seconds passed 200 operations. It later added 45 of the 50 terrain requests. The missing functions were `grid_basins`, `grid_climb`, `grid_runoff`, `grid_sight` and `grid_switchbacks`. Its first commit spanned four domains, which is compatible with several strategies. We did not observe its internal cost estimates. The pstack worker committed by domain and reached 250 at 212.4 seconds. The prior sstack worker committed 250 implementations together at 204.4 seconds. One failed.

**The missed detour.** In the [submitted prior code](records/prior.json), `route_mandatory` selected nodes on every trip. The detour function then filtered those nodes to require a trip avoiding them. The conjunction is impossible. In one [frozen network](route_oracle.py) the trip via node 2 costs four, the one via node 3 costs five, and the direct trip costs eleven. Removing node 2 raises the cheapest fare while leaving an alternative. The correct answer is `[2]`. The implementation returned `[]`. Three of the 19 networks exposed this defect. They count as one missing operation.

**Insufficient headroom.** Some work remained unfinished in two conditions, but the leading worker completed everything. With even one control above 237, a lead of 13 became impossible. This rules out the required improvement here. It gives no estimate of the maximum throughput of the leading workflow. Calibrate the next backlog on a separate application before starting a new comparison.

## Why a second project?

Every entry finished all 160 requested operations in [Folio](../folio/README.md). The eight-operation target was missed and the proposal was retired. We kept that result and asked whether the same instruction would change the mix of work under a larger queue. The stress test uses new logistics data and a different application. The workflows kept the same bytes as in Folio, including the earlier kernel. The only experimental difference between the two sstack copies is [one instruction](candidate.txt) about selection under an explicit time limit. No previous worker, submitted code, input, score or solution was given to any new worker.

We started a fresh Codex worker on each copy with the same model and effort settings. Each worked alone with local tools, no integrations, native host plugins or external reviewers. We staggered the starts in reverse order from Folio on one shared machine. Processes on the machine could compete for resources. A worker's first clock request started its own observer. Prompt reading after that, navigating the skill, editing, testing and committing counted against the clock. Installation and evaluator time did not. Isolation was by instructions and separate temporary directories. This design measures working local commits under those conditions.

## What the grader can tell us

Each domain has 50 operations. Terrain used 18 input grids, routes 19 networks, scheduling 18 job sets, load changes 16 sequences and addresses 15 lists. Credit requires passing every input for that function, returning the specified types and leaving the argument unchanged. A failing local suite, changed original test file or broken original API disqualifies the revision. Compare the last commit seen by 240 seconds with the last seen by 360 seconds. Keep only the names passing at both deadlines for retention. Passing more operations later cannot make up a miss at four minutes.

At four minutes each worker received a stock withdrawal rule. Inventory and ticket lists had to follow the earliest still-active lot with the matching depot and ticket. The new function must preserve order and return a fresh list. The grader sums stock with a floor of zero after every row. It then assigns the remaining stock to the newest lots first. A separate test checks this against consuming the oldest lots in order. Both methods agree on 820 histories of length zero through three over nine postings and four longer histories. The 40 positive-only histories also check the original two APIs.

The registered margin was at least 13 operations over each alternative, rounded up from five per cent of the backlog, with all credited behavior retained, three correct withdrawal functions, added tests and the workflow checks. A lead would also require evidence of changed work selection before attributing it to the proposed instruction. A stress test cannot supersede the earlier decision. These are heterogeneous operations, grouped within a single project, with different opportunities to reuse code. Neither 250 operations nor 824 input histories are independent worker replications.

## Reproduce

Read the [archived submissions](records/sources/) before executing them. Scripts run Python files and tests locally with normal permissions inside temporary directories. The [score](results.json) includes every observed revision, with identical Python snapshots stored once. The [breakdown](breakdown.json) lists the number passing per domain and the observation times. The [sstack event summary](receipts.json) uses workflow timestamps with one-second precision. Those events cannot determine the external deadline scores.

From this folder use Bash and Python 3.11 or newer.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
python3 -B breakdown.py | cmp - breakdown.json
```

For fresh runs, [recover the Folio prior and the pinned pstack adapter](../folio/README.md#recreate-the-conditions). Set CORE to the recovered Folio prior, PIN to the adapter and TRIAL to an empty temporary directory. Work outside any live project.

```sh
set -e
python3 -B prepare.py "$TRIAL" "$CORE" "$PIN"
cmp versions.json "$TRIAL/versions.json"
python3 -Bu observe.py "$TRIAL/A" "$TRIAL/prior" &
python3 -Bu observe.py "$TRIAL/B" &
python3 -Bu observe.py "$TRIAL/C" "$TRIAL/candidate" &
```

Wait for Ready, then start a new worker in each arm using the [frozen prompt](PROTOCOL.md), with the same path substitutions as in Folio. After all recorders finish, capture to a new directory with `python3 -B replay.py --capture "$TRIAL" --records "$TRIAL/new-records"`. Review those sources before scoring via `python3 -B replay.py --records "$TRIAL/new-records"`. To obtain the workflow events run `python3 -B receipts.py "$TRIAL"`. Only the prior and candidate emit those events.
