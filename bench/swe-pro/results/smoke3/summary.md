# SWE-bench Pro run `smoke3`

| arm | trials | valid | resolved | rate | 95% CI | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 1 | 1 | 0 | 0.0% | 0.0%-79.3% | 1/1 | 0.07 | 5.0 | 22 |
| factory | 1 | 1 | 1 | 100.0% | 20.7%-100.0% | 1/1 | 0.68 | 71.0 | 163 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 1/1 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 1/1 resolved.

Paired (task, attempt) trials where both arms are valid: 1. Baseline only: 0. Factory only: 1. Exact McNemar p = 1.000.

Network audit: 1 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
