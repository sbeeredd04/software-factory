# SWE-bench Pro `hard51` (runs `hard51-r1`)

| arm | trials | valid | resolved | rate | 95% CI | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 47 | 46 | 38 | 82.6% | 69.3%-90.9% | 46/46 | 7.84 | 9.5 | 432 |
| factory | 47 | 46 | 36 | 78.3% | 64.4%-87.7% | 28/46 | 28.19 | 52.5 | 562 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 46/46 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 36/46 resolved.

Paired (task, attempt) trials where both arms are valid: 45. Baseline only: 5. Factory only: 4. Exact McNemar p = 1.000.

Task level: per-task resolve rate over all valid trials. Factory higher on 4 tasks, baseline higher on 5. Exact sign test p = 1.000.

Harness commits seen: 1 (f97465df5aca).

Network audit: 17 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
