# SWE-bench Pro run `smoke4`

| arm | trials | valid | resolved | rate | 95% CI | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 2 | 2 | 100.0% | 34.2%-100.0% | 2/2 | 0.16 | 6.5 | 208 |
| factory | 3 | 3 | 3 | 100.0% | 43.8%-100.0% | 2/3 | 1.32 | 49.7 | 196 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 3/3 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 3/3 resolved.

Paired (task, attempt) trials where both arms are valid: 2. Baseline only: 0. Factory only: 0. Exact McNemar p = 1.000.

Network audit: 0 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
