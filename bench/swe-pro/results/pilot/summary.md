# SWE-bench Pro `pilot` (runs `pilot`)

| arm | trials | valid | resolved | rate | 95% CI | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 10 | 10 | 9 | 90.0% | 59.6%-98.2% | 10/10 | 0.85 | 6.7 | 220 |
| factory | 10 | 10 | 9 | 90.0% | 59.6%-98.2% | 7/10 | 4.29 | 42.9 | 400 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 9/10 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 8/9 resolved.

Paired (task, attempt) trials where both arms are valid: 10. Baseline only: 0. Factory only: 0. Exact McNemar p = 1.000.

Network audit: 0 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
