# SWE-bench Pro `quality3-r1` (runs `quality3-r1`)

| arm | trials | valid | resolved | rate | 95% CI | clean resolved | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 51 | 51 | 36 | 70.6% | 57.0%-81.3% | 35 | 48/51 | 8.16 | 8.8 | 355 |
| factory | 51 | 51 | 39 | 76.5% | 63.2%-86.0% | 37 | 37/51 | 13.45 | 17.9 | 713 |
| pstack | 51 | 51 | 38 | 74.5% | 61.1%-84.5% | 37 | 48/51 | 11.16 | 10.8 | 426 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 45/51 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 33/45 resolved.

pstack's entry command was expanded in 51/51 valid pstack trials; its skill took effect (a pstack file was read) in 5/51 valid pstack trials.

**baseline vs factory**
- resolved: 51 pairs, baseline only 6, factory only 9, McNemar p = 0.607; tasks factory higher 9, baseline higher 6, sign test p = 0.607.
- clean resolved: 51 pairs, baseline only 6, factory only 8, McNemar p = 0.791; tasks factory higher 8, baseline higher 6, sign test p = 0.791.

**baseline vs pstack**
- resolved: 51 pairs, baseline only 4, pstack only 6, McNemar p = 0.754; tasks pstack higher 6, baseline higher 4, sign test p = 0.754.
- clean resolved: 51 pairs, baseline only 4, pstack only 6, McNemar p = 0.754; tasks pstack higher 6, baseline higher 4, sign test p = 0.754.

**factory vs pstack**
- resolved: 51 pairs, factory only 5, pstack only 4, McNemar p = 1.000; tasks pstack higher 4, factory higher 5, sign test p = 1.000.
- clean resolved: 51 pairs, factory only 4, pstack only 4, McNemar p = 1.000; tasks pstack higher 4, factory higher 4, sign test p = 1.000.

Patch quality over resolved valid trials (medians; counts are trials with any):

| arm | resolved | median lines | median size vs gold | bloated (over 3x gold) | outside gold files | comment ratio | debug | TODO |
|---|---|---|---|---|---|---|---|---|
| baseline | 36 | 123.5 | 0.665 | 0 | 5 | 0.02 | 0 | 1 |
| factory | 39 | 140 | 0.69 | 0 | 4 | 0.011 | 0 | 2 |
| pstack | 38 | 150.5 | 0.66 | 0 | 7 | 0.021 | 0 | 1 |

Reliability: tasks by how many of their 1 valid trials resolved (tasks with fewer than 1 valid trials for the arm are left out):

| arm | tasks | all resolved | some | none | all clean resolved |
|---|---|---|---|---|---|
| baseline | 51 | 36 | 0 | 15 | 35 |
| factory | 51 | 39 | 0 | 12 | 37 |
| pstack | 51 | 38 | 0 | 13 | 37 |

Harness commits seen: 1 (1bafad30369d).

Network audit: 21 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
