# SWE-bench Pro `lab2-brief` (runs `lab2-brief`)

| arm | trials | valid | resolved | rate | 95% CI | clean resolved | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|---|
| factory | 10 | 10 | 6 | 60.0% | 31.3%-83.2% | 6 | 5/10 | 2.49 | 15.3 | 688 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 7/10 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 5/7 resolved.

Patch quality over resolved valid trials (medians; counts are trials with any):

| arm | resolved | median lines | median size vs gold | bloated (over 3x gold) | outside gold files | comment ratio | debug | TODO |
|---|---|---|---|---|---|---|---|---|
| factory | 6 | 308.5 | 0.81 | 0 | 1 | 0.01 | 0 | 0 |

Reliability: tasks by how many of their 1 valid trials resolved (tasks with fewer than 1 valid trials for the arm are left out):

| arm | tasks | all resolved | some | none | all clean resolved |
|---|---|---|---|---|---|
| factory | 10 | 6 | 0 | 4 | 6 |

Harness commits seen: 1 (7a945e46bb55).

Harness env (Stop hook log present; a command moved to the background means the Bash settings did not apply): factory 10/10 proven, 0 with a command moved to the background.

Verify reads: 8 calls in 10 valid factory trials; 2 cut through head, tail or sed; 0 with no edit or commit since the previous verify; 0 refused with wrong_phase; 2 trials with a cut or a re-read.

Network audit: 2 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
