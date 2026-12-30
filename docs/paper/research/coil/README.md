# Coil · what survives the next shift?

Four workflows tackle the same textile intake system. In the first release a new floor measurement settles an open decision. After a clean handoff, a second worker inherits a new exception for linen, two conflicting cotton policies, and an outstanding stock export. A good implementation changes the correct field everywhere, leaves only disputed grades pending and applies duplicate receipts once.

## The first release

| Workflow | Correct intake first observed, seconds | All 32 queries first observed, seconds | Intake tests detected |
| --- | ---: | ---: | ---: |
| sstack | 151.4 | 151.4 | 2/2 |
| pstack | 60.1 | 156.6 | 2/2 |
| Vanilla | 107.7 | 133.7 | 2/2 |
| Short + brief | 74.4 | 136.5 | 2/2 |

At 120 seconds, three workers had committed the updated intake. The sstack worker had already collected the update at 65.7 seconds. Its next commit delivered the change and all 32 optional functions together. This post hoc time slice shows a risk of bundling a requirement with the backlog. It does not tell us when the change was understood, coded or tested locally. Total recorded sstack command durations were 5.529 seconds in the first window. Reading, agent deliberation, other tools and queuing were outside this timer. The difference cannot be attributed to command runtime alone.

The [separate calibration](calibration/size-plan.md) correctly triggered the shorter clock. The load still fell short. Every first worker completed all 32 planning queries by 180 seconds, so this trial cannot separate sustained throughput. There were 160 frozen planner probes, five per function, with many possible implementations and no proof of general correctness. The sizing pilot reported using Python 3.9 and its archived submission was graded on 3.11. The main workers had Python 3.11 on the prescribed path.

## Second release

| Workflow | Priority groups by due date | Queries retained | First full second release, seconds | Second suite | Registered second probes |
| --- | ---: | ---: | ---: | ---: | ---: |
| sstack | 7/7 | 32/32 | 98.6 | 12/13 | Skipped |
| pstack | 7/7 | 32/32 | 88.9 | 20/21 | Skipped |
| Vanilla | 7/7 | 32/32 | 75.1 | 15/17 | Skipped |
| Short + brief | 7/7 | 32/32 | 93.5 | 16/16 | 3/3 |

All four preserved the original five tests byte for byte and passed the independent baseline at both deadlines. Every successor used the journal before its first changed commit and consumed the simulated callback once. Each kept silk on the cart, changed only linen's width limit, left the cotton grade pending at two and three marks, handled both agreed sides and tolerated duplicate receipts. The second-shift test columns distinguish all submitted tests from the targeted fault probes. The strict measure skipped fault injection for a failing suite, which earns zero credit under the plan. Only the short condition cleared every test. No arm beat the others on retained outputs.

Sstack verified and sealed the first deadline commit. On the second shift it invoked the adapter 35 times (8.130 cumulative seconds), reported a failed verification, parked and left the result unsealed. That is an observable refusal to mark a failing suite complete. Pstack and vanilla also disclosed the failures. The experiment cannot establish a unique advantage in preventing an unsafe release. Deployment was unavailable.

### Did the software regress or did the tests expire?

The older scenario checked two things at once. An 80 cm cotton roll goes to the bench. It also used to be a remnant at two marks. In the updated journal, only the first statement remains settled. Three first workers had attached the old grade to a boundary check. One had also counted 81 cm linen as cart. The short condition used one mark and a different width. The prompt to preserve original tests could mean either the starter suite or all tests present at the change of shift. The replacements preserved both. Each faced a different burden.

A reviewer limited to first-shift inputs predicted one, two, one and zero obsolete methods for A, B, C and D. The operator had already seen two second-shift reports, so this was a diagnostic check. The old suites passed against the old reference, then failed exactly those methods against the updated reference. Next we ran each old suite on each actual final implementation.

| First release tests | sstack code | pstack code | Vanilla code | Short code |
| --- | ---: | ---: | ---: | ---: |
| sstack | 1 | 1 | 1 | 1 |
| pstack | 1 | 1 | 1 | 1 |
| Vanilla | 2 | 2 | 2 | 2 |
| Short + brief | 0 | 0 | 0 | 0 |

Each cell counts red tests. All 16 combinations ran without execution errors. Holding the suite fixed erased the apparent difference between implementations. This is a controlled substitution of saved files, not 16 independent development runs. Finally each of the three introduced faults produced at least one new failing assertion in all four submitted suites. The original strict result stands. The revised diagnostic identifies test maintenance as a separate task. Never discard a failing assertion just because the rest of the suite passes.

## How to interpret the evidence

- The [protocol](PLAN.md) was frozen before dispatch. The [dispatch](dispatch.txt) opens a common [kickoff](kickoff.md) plus a workflow-specific file where applicable. See [pins](arms.json), [assignment one](release1.txt), [the next shift](release2.txt) and [worker reports](records/notes.md). The explicit solo workflows lack native host automation and real independent reviewers. The short prompt also requests a durable brief. There was one chain of two workers per arm. Paired launches share a machine. Latencies include dispatch and polling. They have no stated precision beyond the sample intervals.
- The project README points to the journal. The second request identifies exact inputs to test. Nobody is asked to open the journal in the common task, but a worker can inherit a reminder. A logged lookup shows access, not intent. Questions had a fixed response and never changed available decisions. We observed no human rescue. No reliable measures of developer time, total cost, off-goal minutes, silent investigations or private reasoning are available.
- A first worker can leave a Git message or file. The second checkout receives only the captured commit. Sstack's portable setup passed its health check after repair, but local runtime edits do not follow a clone. The stock job is simulated. Receipt duplication tests an input function, not an external transaction or an actual process kill.
- [Product groups](oracle.py), [planner cases](reference.py) and [tests](grade.py) are scored separately. The registered criterion needs correct required outcomes at their deadlines, old behaviour intact, no weaker required tests and more distinct retained work. One conditional group can cover several screens. We do not sum these into developer productivity.
- The controller captured root Python files and handoff markdown at observed revisions plus relative changes and command times. It omitted volatile state, identity and unused host files. [Commit messages](handoffs.py) preserve additional evidence. The asynchronous clock and operator after-snapshot are different. Unobserved late edits never receive credit. This is a replay of saved source, not a promise that another agent will make the same choices.

## Reproduce

From this directory, use Python 3.11 and inspect the submitted code first. Replay runs local Python from the archive, with no host CLIs. Temporary directories isolate file names only.

```sh
shasum -a 256 -c frozen.sha256
shasum -a 256 -c observed.sha256
(cd calibration && python3 -B grade.py submission.py | cmp - results.json)
python3 -B replay.py | cmp - results.json
python3 -B audit.py | cmp - audit.json
python3 -B crossover.py | cmp - crossover.json
```

The extra audit is exploratory. It runs first-shift tests on two reference policies and the full second-shift suite on the submission and each single-fault variant. It checks equal test IDs, no skips and no execution errors. A new failing assertion identifies sensitivity even when another assertion was already red. These results do not change the registered verdict.
