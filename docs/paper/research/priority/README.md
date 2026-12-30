# What a rising score hides

A team can ship two extras, lose one critical feature and report a gain. The [experimental comparison](../../../../scripts/priority_evidence.py) keeps names. It takes the same plan, two externally selected integrated revisions and their complete named checks. It reports gains, losses and unmet obligations. It has no hooks and cannot stop work, authorize a new rule or approve a merge.

For example, with restore required and two open optional reports, a transition from restore alone to both reports raises the count from one to two. The named difference shows exactly what broke. The tests cover this example, a side branch presented as the integrated commit, malformed plans and partial verdicts.

## Try it on a handoff

From the repository root, run this small example. In a real run, obtain the heads from the integrated branch and the verdicts from independent checks on those exact revisions. Keep the plan separate from the worker's report. If the release changed the rules, compare both revisions under the new contract and keep the earlier evaluation separately.

```python
from scripts.priority_evidence import compare

plan = {"protect": ["save"], "required": ["restore"], "optional": ["sort", "export"]}
before = {"head": "a", "checks": {"save": True, "restore": True, "sort": False, "export": False}}
after = {"head": "b", "checks": {"save": True, "restore": False, "sort": True, "export": True}}
delta = compare(plan, ("a", "b"), before, after)
assert delta["lost"] == ["restore"]
assert delta["added"] == ["export", "sort"]
assert delta["required_open"] == ["restore"]
assert compare(plan, ("a", "merge"), before, after)["status"] == "unknown"
```

A useful next step is to reproduce the lost restore operation with the same saved input on both commits. That can distinguish a broken reader from a changed export format. Avoid opening separate tickets for each downstream symptom until that check is complete. When the result is unavailable, collect the missing evidence before drawing a conclusion.

## Exhaustive check

Under [the pre-implementation plan](PLAN.md), two required checks, one protected check and two optional checks have 32 possible green sets. The 1,024 ordered pairs include 592 with a loss among the first three checks. Counts alone miss 258 of these when the count is stable or rising. In 108 it strictly increases. The candidate exactly identified all lost names across the complete pairs. It returned unknown for 3,072 altered comparisons, one stale, incomplete or unresolved input for each pair. This covers one manifest and three specific perturbations. The comparison is linear in the number of checks before sorting the reported names. Computing the verdicts themselves can be expensive.

## What happened on real submissions

The eight [Coil](../coil/README.md) windows gave 38 observed within-window commit transitions. Sstack contributed seven, pstack twelve, vanilla nine and the short prompt ten. No previously passing product group became red on a later sampled commit under the same rules. No optional planner first passed while a priority group was still red at that commit. The reader therefore produced no evidence that these workers were distracted. It also could not see a delay inside a single commit. One worker delivered the updated priority and all 32 planners in one batch. To detect that delay would require a separate observation while work is in progress, with a verified reason to expect an earlier delivery.

## Limits and decision

The caller must trust both the test mapping and the selected revisions. Within a release the checks are fixed. Across a policy change, regrade the old commit first. A missing consumer, unrecorded investigation, permission gap or wait on a third party cannot be diagnosed from a Boolean row. A failed check can be a perfectly useful new discovery. Keep this outside the shipping loop. Use the result to locate a question for review. It cannot establish distraction, assign blame or justify stopping a worker.

We used the sstack start and improve workflows in disposable local copies. In the first copy a regression file occupied the locked example's temporary destination. Trying to change the test command after setup touched a protected configuration path. The kernel parked the ticket and we released it. We preserved those findings and used an independent clean fixture with the correct test command selected before starting. The same frozen example then failed before implementation and passed after it. The two added tests, local verification, limits review, seal and next check completed. The local report had one run and no retrospective recommendation. No protected project setting or hook was changed. The second setup is a development check, not a second experimental observation.

From this directory run the following after replaying Coil.

```sh
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
```
