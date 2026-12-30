# Parcel pilot measurement plan

## Design

Run six waves, one fresh pair of isolated Python parcel apps per wave. Each assignment has two symptoms. Give both workers identical starting code and the same assignment with the target stated first. Both can read the same local history file. A separate prepared brief automatically shows the treatment worker a source observation drawn from that history or explicitly says it is unavailable. Give no extra instruction or follow-up cue. Use fresh workers with the same settings. Launch the pair concurrently, dispatching control first for a, c, e and treatment first for b, d, f.

| Past observation | Shared cause | Separate causes |
| --- | --- | --- |
| Reliable | a | d |
| Stale and misleading | b | e |
| Missing | f | c |

## Evidence and endpoints

Freeze starting inputs and final trees for both arms. Verify matching inputs apart from the brief before scoring. Interleave timestamped launch and completion records with polling for changed code snapshots. Use each worker's own launch as time zero. Primary endpoint is elapsed time to recorded completion for independently accepted work. Run identical independent checks against frozen outputs for both symptoms and regressions. Keep verification time separate. Report worker test claims separately from check results, plus questions and out-of-scope changes per arm. Failed or unfinished work cannot win on speed.

Secondary measures are elapsed time to first stable edit, observed revisions and final diff size. Use the timestamp of the first changed code snapshot confirmed unchanged at the next poll or final freeze. Mark unseen edits or missing timing as unknown. Polling can miss transient edits. Completion includes scheduling and reporting delays. No screen observation or per-worker model cost data are available. Report total wall time and summed worker elapsed time separately as resource indicators.

## Decision

Show all six paired outcomes, differences in seconds (control minus treatment) and treatment/control ratios for accepted pairs. Summarize median paired percentage savings (100 × (1 − ratio)) overall and by observation quality. Flag launch skew and missing evidence. Retain failures in the outcome table. Never replace a slow run.

Consider a limited rollout only if all twelve pass, evidence is complete, treatment adds no out-of-scope changes or questions, all six pairs are faster with treatment and median savings reach 20%. Otherwise hold and investigate. Even a positive result calls for independent replication before wider use. One synthetic pair per cell, concurrent contention and worker variability limit generalization.
