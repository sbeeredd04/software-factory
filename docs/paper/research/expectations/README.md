# When the old test and the current code can both be wrong

**Keep the current workflow.** The extra view produced no additional correct diagnoses. A separate whole-suite control found two cases in which an unrelated improvement allowed an aggregate pass despite a new failing method.

The [previous suite exchange](../coil/README.md) showed that a red assertion could follow an old rule across four correct implementations. We used two new applications to ask whether showing a worker the two comparisons separately improves diagnosis and repair. The [plan](PLAN.md) preceded the implementation. We froze the task, score and inputs before dispatch.

## Why two comparisons are necessary

Consider a soiled drum in the island pool. The old wash charge is 800 cents. The product charges 900. The owner now requires 1,050. A return desk can be wrong under both rules. Updating the test would leave the product defect. Restoring the historical output would fail the owner's current request.

For each indexed field, let the historical value be H, the uniquely approved value C and the observed result O. Ask whether H differs from C and, separately, whether O differs from C. These are independent predicates in the sense that any pair of truth values is possible. We make no assumption of statistical independence.

| Historical assertion differs | Product differs | Consequence |
| --- | --- | --- |
| No | No | Preserve both. |
| Yes | No | Keep correct code and flag the exact test for permission. |
| No | Yes | Repair the implementation under the existing test. |
| Yes | Yes | Repair the implementation and keep the incompatible assertion visible. |

The last row includes the case where H and O agree. A fully passing historical assertion can still require both actions. Multiple equal-authority values leave the field unresolved. Here the director specified preservation of its existing behaviour while requesting clarification. Nothing permits the agent to modify protected tests.

## Paired work

Two independent authors wrote a [reading room](loom/starter/BRIEF.md) and [container intake](dock/starter/BRIEF.md) exercise without seeing the candidate. Both conditions received the same public tests, frozen initial outputs, precise assignment, documented decisions and field index per application. The initial Git tree IDs match within each pair. In both, nine typed findings were due across seven distinct fields. Four historical expectations were outdated, four implementation values needed repair, two fields belonged to both sets, and one was unresolved.

Each pair used fresh solo workers, first A then B on reading rooms, then C followed by D on containers. B and C received a computed read-only view after the common raw evidence. All received the same [kickoff](kickoff.md) through a fresh timed checkout. The [view](expectation_view.py) emits no authorization. The candidate tests access to an additional prepared comparison, not the model's ability to discover the policy. The supplied indexes are a strong control and the assignment tells both arms the categories. Human effort to build them was unmeasured. The model and runtime are the same default agent environment, using explicit sstack skills with portable setup. No native host integration, independent release reviewer, real permission grant or deployment was available.

## What each worker delivered

| Project | Workflow | Correct first diagnosis | First diagnosis, seconds | Product commit, seconds | Last commit, seconds | Adapter calls | Adapter seconds |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Reading room A | Current | Yes | 81.6 | 124.8 | 183.8 | 38 | 9.841 |
| Reading room B | Added view | Yes | 87.0 | 114.8 | 170.0 | 27 | 7.782 |
| Containers C | Added view | Yes | 76.1 | 113.9 | 165.7 | 31 | 9.494 |
| Containers D | Current | Yes | 64.1 | 98.4 | 152.6 | 27 | 8.019 |

The first diagnosis was correct in both projects with each workflow. The difference was zero, short of the required one additional success. Neither had a missing or extraneous field reference. All four final diagnoses, requested test permissions and unresolved field lists matched the independent key. Each handoff grouped the four protected expectations and kept the single disputed decision separate. Each worked on the independent request without an owner reply. No rescues were provided. This highly structured brief may have made the task easy enough that a second representation had little to add.

For reading rooms, all nine private examples and seven independent totals passed in each arm. For containers both passed seven private examples and eight dock counts. The original sources of authority and protected tests were unchanged. A separate [finite enumeration](domain.json) tested all 36 valid inputs on each project. Both repaired eight incorrect fields across the reading-room domain and thirteen in the container domain. Each retained the governed behaviour on unaffected inputs, including the requested defaults on conflicting cases.

The added view cost 1,154 and 1,159 bytes respectively. Generation took under a millisecond on each input, excluding collecting and indexing facts. Whole preparation times were about 1.1 to 1.2 seconds. Times above are the first observed commits, sampled roughly every 0.2 seconds with a 300-second budget per worker. All submitted heads were observed. The adapter sums successful and failed command durations and excludes reading and reasoning. These are paired observations, not estimates of productivity. Timing cannot rescue a missed primary endpoint.

## A defect in the experiment's own criterion

The [plan](PLAN.md) also rejects any loss of previously passing checks. That condition, read literally, is incompatible with the requested corrections. The two booking-horizon assertions still endorsed 14 days when the board now required 21. The old container rebate still endorsed 1,500 cents when the new value was 1,200. Every correct submission had to lose those three passes across the two projects. We retain that veto and reject adoption. For future experiments distinguish a newly violated unchanged obligation from a still-protected assertion contradicted by a confirmed new rule. Neither category can be silently suppressed or removed.

| Project, same result in both arms | Initially red | Recovered | Newly red | Still red from before | Finally red |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reading rooms | 4 | 2 | 2 | 2 | 4 |
| Containers | 5 | 2 | 1 | 3 | 4 |

The units here are case and field subtests inside one unittest method. The same parent method failed throughout. A method-level comparison alone would miss the substitutions. The separate control below uses two distinct methods.

The [named transitions](transitions.json) show zero final historical failures outside approved changes. Three workers parked. Container worker C reported a blocked full gate but closed the local ticket with a missing advisory limits review, which does not veto a local seal. No worker merged, obtained approval or deployed. No causal attribution of that single closeout is possible.

## Separate control on the verifier

Every worker used the portable kernel twice. Each frozen example passed. Each configured test and change-test check was inconclusive because unittest was red on both revisions. Each aggregate verdict was pass. The result is consistent with [the current judge](../../../../plugins/factory/factory_cli/verify_judge.py). An inconclusive item cannot earn a pass. It does not veto separate evidence.

That leaves a question the two applications cannot resolve. What if a new failure represents an actual regression? We froze a separate [post hoc control](control-plan.md) and ran five isolated projects against the unchanged kernel. Both protected test methods remained untouched and their requirements were fixed. Each project implemented an independent service with a newly passing frozen example. We varied the implementation of two unrelated readers, measured actual failing identifiers and requested whole-suite verification.

| Failing methods at base | Failing methods on change | Suite item | Overall verdict | Next phase |
| --- | --- | --- | --- | --- |
| A | A | Inconclusive | Pass | Integrate |
| A | A and B | Inconclusive | Pass | Integrate |
| A | B | Inconclusive | Pass | Integrate |
| None | B | Fail | Fail | Build |
| A | None | Pass | Pass | Integrate |

In the second and third cases the new B failure was a known regression. The verifier assigned them the same result as the unchanged failure. This is specific to whole-command comparison where no finer evidence is available. The existing [unit comparison](../../../../plugins/factory/factory_cli/failing_units.py) recognizes certain pytest and Go commands. We tested plain Python unittest. Reaching the integrate phase is not proof that a merge occurred or would be allowed by every other safeguard. The control stopped before landing.

## How to interpret a red gate

The committed product and the ability to release it answer different questions. The worker may be able to restore correct service behaviour and finish a separate request while the gate still blocks integration. The task requires a proposed protected-test update and one genuine product decision. It never authorizes a test edit. A successful verification command exit alone cannot establish a passing verdict.

The first score uses the first observed committed diagnosis before the first commit changing product.py. These records cannot establish the order of uncommitted edits. For each category we count missing and extraneous field names. Asking for permission and requesting a policy choice are scored separately. A request is an entry in the handoff. We did not send messages or simulate a favourable answer. The observer records a sample of Git heads, calls through the adapter and accesses to the common input. Setup and synthesis are outside dispatch timing. A file read is not proof of attention. A command duration is not active developer time. Review of handoff prose and exhaustive domain checks are separate exploratory analyses.

## Implementation and limits

The candidate was developed with sstack start and improve in a disposable checkout. We locked a mixed example before implementation, checked failure before the change and a passing local verification after it, sought an independent limits review and recorded a local seal. There was no automated recommendation from the one-run retrospective. The standalone candidate and three control tests are archived here for reproduction. The tests import the archived module locally. No shipped feature changes.

The comparison assumes a complete, authoritative mapping from tests to current fields. It accepts strings and integers and lowercase keys in its narrow schema. A bad join returns unknown for the whole input. Multiple approved alternatives produce a dispute even when the product is outside all of them. No permission or code change follows from this classification. It cannot diagnose stale source data, a faulty mapping, a hidden dependency, or a genuine defect with no distinguishing observation.

## Replay

[prepare.py](prepare.py) and [setup.json](setup.json) specify the four slots. Only the sstack digest in arms.json is used from the earlier Coil register. The archived plugin tree, including working changes, is the pin. Checking out a Git revision alone is insufficient. The archive includes sampled root project files, verdict summaries, the [locked examples](supplement.sha256) and A's additional exported handoff. It omits full Git databases and private runtime state. The replay retests the submitted files and examples, without recreating a worker session or the original kernel calls. The separate verifier control reruns the real kernel.

Inspect the worker source before running it. The scripts below use Python 3.11 and recorded local files. The last command uses Git and the repository plugin to create five temporary checkouts. Use the pinned kernel snapshot to reproduce the original result after a future fix. No model credentials or network are required.

```sh
shasum -a 256 -c plan.sha256
shasum -a 256 -c frozen.sha256
shasum -a 256 -c observed.sha256
shasum -a 256 -c supplement.sha256
python3 -B replay_examples.py | cmp - examples.json
python3 -B control_tests.py
python3 -B score.py | cmp - results.json
python3 -B crosscheck.py | cmp - domain.json
python3 -B contrast.py | cmp - transitions.json
python3 -B verify_records.py | cmp - receipts.json
shasum -a 256 -c control-plan.sha256
python3 -B verify_snapshot.py ../../../../plugins/factory
python3 -B verifier_control.py ../../../../plugins/factory | cmp - control.json
```

[Setup and bytes](setup.json) · [Recorded scoring](results.json) · [Exploratory checks](domain.json) · [Workflow notes](records/notes.md)
