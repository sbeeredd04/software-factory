# River · same worker budget, different staffing

A gauge correction makes two reports look wrong. Each report already calls one shared operation. Update that decision once for live readings while preserving sealed readings. Two sets of seven analyses can proceed independently. A stale ticket suggests patching symptoms. The sidebar and legend are out of scope.

The [plan](PLAN.md) assigns 180 seconds of worker capacity to each condition. An sstack lead gets all 180 or 105 plus a 75-second delegate on a separate checkout. The team clock begins when the delegate starts, including the 7.87 seconds before the lead's clock starts. The timed solo and team leads both use the same explicit factory workflow, same project, same grading cases and same requirement to ship the shared correction first. The delegate implements only south.py and its tests. The lead owns the shared module and integration. A clocked local join refuses to overwrite another worker's changes. No worker sees the oracle.

| Milestone from first dispatch | One worker | Two workers |
| --- | ---: | ---: |
| Shared correction on all three surfaces | 51.2 s | 53.9 s |
| First fully passing integrated commit | 83.6 s | 90.4 s |
| Verification command completed on final commit | 122.1 s | 91.6 s |
| Local seal completed on that commit | 145.4 s | 95.9 s |
| Deadline checks | 17/17 | 17/17 |
| Final local suite | 12/12 | 13/13 |

**No win on the registered endpoint.** The solo worker had a passing product 6.9 seconds earlier. The launch stagger alone was 7.87 seconds. Timing from the lead instead would put the team at 82.6 seconds, while excluding initial delegated work. Both protected sealed readings and left the unrelated issues alone. The pair recorded a local seal 49.5 seconds earlier. A seal records the workflow's local verification result. It is neither an independent review nor deployment authority. The solo worker committed more tests between first passing product and final verification. Test counts do not equate test strength. One trajectory cannot separate worker variation, test depth or coordination cost.

The delegate committed its module at 35.4 seconds and tests at 55.1. At 83.3 seconds from first dispatch, the lead had a passing shared correction plus the seven northern functions. The join returned in 0.0424 seconds, after the delegate's cutoff. It brought in the exact observed south revision. The lead committed the integrated result at 90.4. The join call measures copying and checking the files. The time to reason about them or decide to integrate is not separately known. There was no observed ownership conflict or duplicate file change. Duplicated investigation is unknown.

Each lead used the start workflow, froze a failing example, ran verification, sealed and checked for remaining work. The south worker reported nine green tests before integration. The leads reported 12 and 13 passing tests respectively. The [timed command evidence](records/team/record.json) and [solo record](records/solo/record.json) bind successful verification and seal to the final integrated commits. Neither had a live independent reviewer or a verified host hook.

## What a team report can miss

On the eight combinations of reference and original modules, both completed analysis modules without the correction score 15/17. Both the shared behaviour and the end-to-end check fail. The common correction alone earns only 2/17, including baseline, but it removes both reported symptoms. All three together earn 17. Use the actual integrated product to judge progress. The value of an early fix can exceed the number of checks it changes immediately.

The coordinator specified file ownership in advance and provided the join tool. The task charges the lead for its use, verification and local integration. There was no competing edit, enforced review, measured developer effort or model billing. A short handoff, simple dependency structure and shared hardware limit transfer. The comparison does not identify optimal staffing or demonstrate native automatic scheduling. Test conflicting changes, expensive merge repair and a shared prerequisite that leaves no independent work before broadening delegation.

## Reproduce

Use Python 3.11 in this directory after reviewing the recorded code. The replay executes the submitted tests. It never starts a host agent.

```sh
shasum -a 256 -c frozen.sha256
shasum -a 256 -c observed.sha256
python3 -B replay.py | cmp - results.json
```

The [task](starter/TASK.md), [check definitions](grade.py), [recorded timelines](results.json) and [join](join) are included. The workflow copy has the sstack digest in arms.json. The other fields in that file describe the separate Coil experiment. Host setup, third-party workflow code and private machine paths are excluded.
