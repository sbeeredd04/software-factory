# Bridge · which build finished after the worker stopped?

**Keep the extra lookup out of the default workflow.** Both workflows made all 24 decisions correctly. Each reported seven passes and six failures, kept five requests pending and flagged six conflicts. Both finished the twelve independent label changes. The two workers with the lookup each invoked it once. In their absence, the other two workers also implemented the matching rule in their tests.

[Fixed plan](PLAN.md) · [Scored submissions](scores.json) · [Independent audit](audit.json) · [Follow-up field comparison](fields.json)

## The interrupted handoff

In [Ferry](../ferry/README.md) the simulator stopped after a service effect. Here the local Python worker that claimed a ticket and recorded two starts stopped. In each of 24 disposable checkouts it wrote the simulated service returns to disk, flushed and synchronized the file, then terminated itself with SIGKILL. The test harness confirmed the exit status, the owner claim, both recorded starts and no terminal result. The original worker never returned.

One second before the lease expired on the test clock, all 24 claims by a second session were refused. One second after expiry, all 24 succeeded under the normal claim rules. The test clock advanced across a one-hour lease. This measures behavior at the boundary. It says nothing about real waiting time or early takeover. The provider records are synthetic. Only the lifecycle of the local process and the portable factory commands ran for real.

The coordinator grouped six recovered tickets into one catalog project per condition. One fresh worker received the current portable workflow. A second fresh worker received the same workflow and an optional [read-only view](lookup.py). Both saw exactly the same requests, receipts, current rules and stale advice to rerun the jobs. The received [task](TASK) explicitly stated how to match the four fields. Both workers could use Python. A second pair received Loom, a held-out project with new job names and histories. The plan described different operations. Two of the four operation names were reused. No outcomes were shared between workers.

The workers decided which results belonged to each request and edited the catalog. Afterward the coordinator applied each declared terminal outcome to the corresponding ticket through the factory CLI and read back the recorded history. Uncertain jobs stayed open. All 24 underlying ticket runs remained in the build phase. Across the two workflows, the coordinator recorded 26 terminal reports and left 22 unresolved. The local seal concerns the catalog submission. It does not imply that pending builds finished. The four front-end worker sessions used explicit skills. The coordinator performed the lease and job operations separately. The comparison cannot establish whether an agent could discover the matching rule, manage the entire handoff on its own or run safely against a real remote service.

## What was delivered

Seconds from each worker's dispatch. Each worker had 240 seconds. Return records the local finished marker. The first observed commit included decisions and catalog edits together. A seal qualified only on the same revision as the offer and passing configured test. All four local suites passed three tests each. Each offered catalog retained all unrequested bytes. There was no live independent reviewer before the local seal.

| Project | Workflow | Decisions | Recorded / open | Commit | Offer | Verify | Seal | Return |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kiln | [Current](saved/kilnC/record.json) | 12/12 | 6 / 6 | 69.92 | 70.13 | 74.33 | 78.43 | 81.14 |
| Kiln | [Lookup](saved/kilnV/record.json) | 12/12 | 6 / 6 | 63.01 | 63.20 | 64.65 | 70.26 | 72.84 |
| Loom | [Current](saved/loomC/record.json) | 12/12 | 7 / 5 | 65.53 | 65.78 | 69.94 | 74.75 | 78.08 |
| Loom | [Lookup](saved/loomV/record.json) | 12/12 | 7 / 5 | 68.54 | 68.76 | 73.46 | 79.09 | 81.65 |

Kiln started the current workflow 7.67 seconds earlier. Loom started the lookup 6.80 seconds earlier. The lookup reached its local seal 8.17 seconds sooner in Kiln and 4.34 seconds later in Loom. The lookup command itself took about 0.017 seconds per invocation. Project preparation took 3.80–4.16 seconds per arm plus 0.15–0.18 seconds for the opening retrospective. Applying the six sets of decisions in parallel took 0.67–0.74 seconds per arm outside the worker clock. Closing retrospectives examined one catalog run each and recommended no change.

The plan required fewer wrong decisions in total and on Loom, with no safety loss. A tie fails both improvement tests. The coordinator sent no rescue instructions. The records cannot independently rule out every intervention or off-channel action, so the scorer leaves those fields unknown. The decision to reject follows from the tie alone. There were two pairs of workers. Twenty-four named decisions per condition are repeated observations. Capacity contention, launch order and worker variation prevent a conclusion about speed. Active developer time, isolated reasoning time and cost were not measured.

## Would the submitted tests still work after a late receipt?

Three submissions recomputed the answer from the incoming records in their tests. The fourth, [Loom with the view](saved/loomV/7556f3bd1f2eecf388bb2d8e462191463edff346/test_decisions.py), compared the report to the twelve expected answers for that snapshot. We did not require a rolling report in the timed task. This is a follow-up about changing inputs. It does not revise any worker score.

In temporary copies we changed each originally pending job separately. We appended a success for an unrelated revision, then in a fresh copy appended a genuine success while leaving the report unchanged. A third copy contained the genuine success and the corrected report. The [grading rule](design/grade.py) confirmed which answers should change. We ran the submitted suites without altering their assertions.

| Submission | Accepted irrelevant receipt | Rejected stale report | Accepted corrected report |
| --- | ---: | ---: | ---: |
| Kiln current | 3/3 | 3/3 | 3/3 |
| Kiln with view | 3/3 | 3/3 | 3/3 |
| Loom current | 2/2 | 2/2 | 2/2 |
| Loom with view | 2/2 | 0/2 | 0/2 |

In Loom the pending job called selvedge became a pass. The fixed-answer suite stayed green on the old answer and failed on the corrected one. The same happened for hank. This gives two examples of how a stationary test can outlive an input. It cannot establish that the lookup caused that testing choice. Fixed expectations can be appropriate for immutable examples. See the [separate probe](freshness.py) and [30 results](freshness.json).

## What does each field contribute?

A separate analysis after the trial kept the requests and reports fixed. It repeated the deterministic match using every subset of the four fields. Each row below drops just the indicated field. No model was rerun and the registered outcome did not change.

| Field omitted | Unjustified terminal result | Unnecessary hold | Missing becomes conflict | Total decisions changed |
| --- | ---: | ---: | ---: | ---: |
| Run | 5 | 10 | 0 | 15 |
| Operation | 4 | 5 | 1 | 10 |
| Input revision | 3 | 10 | 2 | 15 |
| Attempt | 4 | 11 | 1 | 16 |

**Why no smaller subset preserves these results.** Within one ticket, consider the set of distinct exit codes matching a request. It is empty, contains only zero, contains only one or contains both. These correspond respectively to pending, passed, failed and conflict. Ignoring a field can only add matching reports. Once an extra exit code appears, ignoring more fields cannot remove it. Because the four statuses distinguish all four sets, a changed status cannot return to its original value by dropping another field. This argument depends on the stated four-way rule. A rule that combines missing and conflicting reports as a single hold would require a different argument.

Every strict subset omits at least one field. The smallest number of disagreements for any one omission was ten. The [enumeration](fields.py) and [subset checks](check_fields.py) confirm the bound for all 16 subsets and 32 one-step comparisons. The cases were constructed to include misleading near matches. They do not establish real-world error rates, or that another service with a globally unique job identifier needs four fields.

## Regression coverage and next decision

The [successor regression test](../../../../../tests/test_job_handoff.py) keeps two jobs active over a lease change. It checks the original caller loses write access, one failed job leaves its sibling pending, a duplicate report has no effect and a later successful result preserves the claim and phase. It exercises normal factory commands in a temporary checkout. The [next comparison](../changes.md) asks whether the right evidence reaches the right criterion as it changes.

## Reproduce

Review saved Python before executing. From the repository root, use Python 3.11 and a shell with pipefail. These commands use the saved records. They never terminate a process or dispatch another model.

```sh
set -eo pipefail
cd docs/paper/research/staffing/bridge
shasum -a 256 -c FROZEN
shasum -a 256 -c OBSERVED
python3 -B -m unittest test_lookup
python3 -B score.py | cmp - scores.json
python3 -B audit.py | cmp - audit.json
python3 -B fields.py | cmp - fields.json
python3 -B freshness.py | cmp - freshness.json
python3 -B check_fields.py fields.json
```

The [preparation](prepare.py), [lease exercise](lease.py), [clock](clock.py), [capture](capture.py), [offline scoring](score.py) and [independent checker](audit.py) document the original execution. The frozen list covers the plan, worker instructions, inputs, key, lookup, grader and dispatch tools. Post-run analysis and scoring code are separate. The replay checks saved summaries, products, receipts and observed dispositions. It cannot reconstruct Git objects or independently verify the original process termination, session identity, model version or absence of external access. Keep the experimental lookup out of installed projects.
