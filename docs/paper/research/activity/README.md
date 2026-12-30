# What should keep an autonomous worker running?

## What the current implementation did

An attended session held one synthetic stock-counting task. In four separate temporary projects we exercised the local sstack stop hook. In each project we sent the first stop event, then simulated repeated stop attempts with the continuation flag active. Between attempts we changed an unrelated file five times, then advanced only its modification timestamp five times. Control calls left the checkout untouched. The unrelated file was already present and untracked by the start of the timestamp probes.

| Phase | Initial stop blocked | Unrelated edits that blocked stopping | Timestamp changes that blocked stopping | Unchanged follow-ups that blocked stopping |
| --- | ---: | ---: | ---: | ---: |
| Plan | No | 0/5 | 0/5 | 0/3 |
| Build | Yes | 5/5 | 5/5 | 0/3 |
| Verify | Yes | 5/5 | 5/5 | 0/3 |
| Parked | No | 0/5 | 0/5 | 0/3 |

The requested source remained unchanged. So did the phase, attempt count and history length within each sequence. A block means the hook asks the host to continue. These are deterministic hook outputs under a scripted event sequence. No host model, live session, token cost or duration was measured. An actual host can cap repeated blocks. The probe establishes a mechanism for unnecessary continuations. It cannot attribute earlier agent behaviour to this mechanism.

The current guard in plugins/factory/factory_cli/continuation.py compares worktree and metadata changes, including sizes and modification times, across stops. The check detects activity. A local file changing cannot establish whether the task advanced. For example, a developer may need to read a failing test to select the next action. That can be valuable even without a patch.

## Observation without intervention

The [paired study](shadow/README.md) exercised a separate evidence reader
on the same hook decisions. It distinguished a changed source from all
20 unrelated edits and timestamp changes. Both trials missed an edit to a
real dependency outside the watch list. Do not infer that work has stalled
from that signal alone.

## Before changing the hook

1. Keep the current eligibility, ownership, permission and review checks. Keep the activity signal for diagnostics. Add a separate record of what changed for the requested outcome. Begin in observation mode, with no change to stop decisions.
2. Count a new relevant failure reproduction, a resolved prerequisite, a distinct experiment eliminating a candidate explanation, a changed acceptance verdict, a corrected ruling, or an observed external result as evidence. Bind each result to the affected outcome and revision. A repeated unchanged result does not earn more attempts. Unknown relevance requires investigation, especially on incomplete feature maps.
3. When consecutive attempts consume budget without new evidence, identify the unresolved acceptance criterion and the cheapest discriminating check. Allow a bounded attempt using a different approach. If the only blocker is external, identify the event that permits a retry. If the owner must choose, group the unresolved choices and ask once.
4. Capture the remaining contract, verification state and pending decisions with the first shareable increment. Check recovery from an empty clone. Keep raw responses, private records and active claims local. Treat a saved plan as a claim to verify against the current revision.
5. Run the same workload with the current workflow, the candidate workflow and a minimal control containing the same durable brief and tests. Include long investigations, reverted hypotheses, delayed results, policy reversals, competing workers and unrelated churn. Compare retained accepted work per active developer hour, hours spent waiting unnecessarily, rescue interventions, compute, premature stops and lost behaviour. Reject a candidate that saves calls by abandoning legitimate work or skipping verification.

## Reproduce

Run with Python 3.11 or later from an unpacked sstack checkout or provide its executable path. The helper creates disposable local Git repositories and calls only Git and the factory kernel. The phase named verify denotes entry to that phase. No verification success was asserted.

```sh
python3 probe.py /path/to/plugins/factory/bin/factory | cmp - results.json
```

The result is tied to the local development version. The included source manifest lists selected implementation digests.
