# When should a second worker start?

The next decision is whether to spend a second worker's time. A useful recommendation has to survive two questions. Can both assignments start now? Will the recipient get an integrated change sooner once both branches have been checked?

## A reproducible scheduling gap

A and B need the same file. A is waiting for P. C is independent. D is ready by its ticket but would touch a file already owned by a fifth feature. The [preflight](preflight.py) builds a temporary local project through the factory CLI, checks each ticket with `next --ticket`, then verifies and seals P locally and reads the map again. The [record](preflight.json) contains both observations.

| State of P | File grouping from the CLI | Drop blocked tickets from that group | Check readiness before grouping |
| --- | --- | --- | --- |
| In progress | A, C | C | B, C |
| Locally done | A, C | A, C | A, C |

The map answers a file and data conflict question. The ticket picker knows that A needs P. If a planner drops A from an already selected group, B has already been set aside. Reconsidering all free candidates in the same order recovers B. Both approaches keep D out. Neither group is a dispatch authorization. Check scope, available capacity and claims again at dispatch. This example assumes one linked ticket per feature and a stable snapshot between queries. It measures possible assignments. The extra queries and later integration could still make the team slower.

The two filtering orders are research calculations on real CLI output. The shipping selector is unchanged. The prerequisite was verified and sealed locally, with no integration. Reproduce with Git and Python 3.11 from the repository root.

```sh
set -eo pipefail
d=docs/paper/research/staffing
python3 -B "$d/preflight.py" . | cmp - "$d/preflight.json"
```

## Completed comparison

[Ferry](ferry/README.md) tested one paired history across four releases. Both implementations retained 68 of 68 checks and passed 14 additional checks on one recovery trace. The split release took 127.4 seconds against 116.6 for solo. The delegated work arrived after the target time. Keep delegation discretionary. The [locked study](ferry/PLAN.md) tested permission to split during the independent release. The choice of whether to staff a blocked assignment remains open.

## Recovery after a worker stops

[Bridge](bridge/README.md) tested two jobs per ticket after a local process stopped. Both groups handled the fixed inputs correctly. One saved suite then passed an obsolete answer and failed its correction when a late success arrived.

## Original design

The initial design follows. Freeze cases, assignments, worker and review budgets, the smallest useful gain, clocks, stop rules and independent tests before dispatch. Preserve failed runs.

[River](../river/README.md) gave the lead an independent branch in advance. Solo had the first passing product. The pair recorded its local seal first. [Seed exchange](../orchard/README.md) found that a correct commit can sit for nearly a minute before another person can try it. The next comparison makes the choice of whether to split part of the work.

Use the [restart example](../../../hosts/README.md) to build a fresh local simulator. A repeated callback changes a ledger, a staff view and an export. The same payment can also have two legitimate partial refunds. Verify the effect with a separate simulated provider journal. Use no real accounts or transactions. Carry the original cases through later releases.

1. Give both leads the same symptoms, tests, ticket links, file declarations and access to an owner who can resolve the same ambiguity. Preserve the time and content of questions and answers. Name the worker responsible for the shared rule.
2. Introduce an archive reconciliation task with its own files and independent tests. In a matched variant, the apparent second branch needs the same unresolved decision. Allow a team lead to stay solo. Record the reason before the outcome.
3. Change the export format after work begins. Include a late branch based on the old format and evidence of file overlap. Charge for resolving conflicts, retesting and work discarded. Score both old and new data.
4. Interrupt after a simulated external effect and before the receipt is saved. Resume from a stale handoff. Deliver the callback twice. Check provider effects, durable records, the original receipt and each downstream result. Leave an unrelated cosmetic issue visible and outside scope.

Use equivalent independent copies and fresh workers. Counterbalance order and keep the same model, instructions, review access, elapsed time cap and aggregate worker budget. The only difference is permission to delegate to a second worker. Charge every active allocation from dispatch through return, including waiting. One second of overlap costs two worker-seconds. Apply identical review budgets and charge review to elapsed delivery time. Give the solo worker the same inspection and integration tools.

## What would count as an improvement?

Start before each condition's first dispatch. Stop at the later of the recipient's successful offer and the last required verification or review receipt on the same final integrated revision. A changed revision needs new receipts. Confirm the original suite, submitted tests, named protections, independent end-to-end checks and later retention. Neither an unmerged branch nor the union of branch reports earns credit. A missed deadline is a failed delivery. Missing evidence stays unknown.

Report the first correct commit, first usable offer, integrated delivery, local seal and any actual release separately. Show the launch gap, duplicate investigation, worker occupancy, failed joins, repair and extra intervention. Keep setup and developer time separate. Do not infer active developer hours from elapsed seconds.

Require a meaningful gain on the independent branch with no lost obligation, duplicate effect, added rescue or missed delivery where solo succeeded. A tie on the independent work or a loss under conflict argues against expanding delegation. Run the full comparison on unfamiliar work before proposing a default. Keep the existing controls and discard experimental copies after archiving the evidence.
