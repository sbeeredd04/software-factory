# SWE-bench Pro `lab1-smoke` (runs `lab1-smoke`)

| arm | trials | valid | resolved | rate | 95% CI | clean resolved | in-place agrees | cost USD | mean turns | mean s |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 3 | 3 | 100.0% | 43.8%-100.0% | 3 | 3/3 | 0.31 | 6.7 | 126 |
| factory | 3 | 3 | 2 | 66.7% | 20.8%-93.9% | 2 | 3/3 | 0.45 | 8.3 | 407 |
| pstack | 3 | 3 | 2 | 66.7% | 20.8%-93.9% | 2 | 3/3 | 0.41 | 7.0 | 181 |

Primary analysis is intention-to-treat: every valid trial counts. The factory loop ran in 1/3 valid factory trials (the plugin loaded but the agent never called the kernel or the intake/loop skills in the rest). Per-protocol (loop ran only, secondary, biased): 1/1 resolved.

pstack's entry command was expanded in 3/3 valid pstack trials; its skill took effect (a pstack file was read) in 0/3 valid pstack trials.

**baseline vs factory**
- resolved: 3 pairs, baseline only 1, factory only 0, McNemar p = 1.000; tasks factory higher 0, baseline higher 1, sign test p = 1.000.
- clean resolved: 3 pairs, baseline only 1, factory only 0, McNemar p = 1.000; tasks factory higher 0, baseline higher 1, sign test p = 1.000.

**baseline vs pstack**
- resolved: 3 pairs, baseline only 1, pstack only 0, McNemar p = 1.000; tasks pstack higher 0, baseline higher 1, sign test p = 1.000.
- clean resolved: 3 pairs, baseline only 1, pstack only 0, McNemar p = 1.000; tasks pstack higher 0, baseline higher 1, sign test p = 1.000.

**factory vs pstack**
- resolved: 3 pairs, factory only 0, pstack only 0, McNemar p = 1.000; tasks pstack higher 0, factory higher 0, sign test p = 1.000.
- clean resolved: 3 pairs, factory only 0, pstack only 0, McNemar p = 1.000; tasks pstack higher 0, factory higher 0, sign test p = 1.000.

Patch quality over resolved valid trials (medians; counts are trials with any):

| arm | resolved | median lines | median size vs gold | bloated (over 3x gold) | outside gold files | comment ratio | debug | TODO |
|---|---|---|---|---|---|---|---|---|
| baseline | 3 | 132 | 0.5 | 0 | 2 | 0.009 | 0 | 0 |
| factory | 2 | 99.5 | 0.445 | 0 | 1 | 0.041 | 0 | 0 |
| pstack | 2 | 98.5 | 0.45 | 0 | 1 | 0.041 | 0 | 0 |

Reliability: tasks by how many of their 1 valid trials resolved (tasks with fewer than 1 valid trials for the arm are left out):

| arm | tasks | all resolved | some | none | all clean resolved |
|---|---|---|---|---|---|
| baseline | 3 | 3 | 0 | 0 | 3 |
| factory | 3 | 2 | 0 | 1 | 2 |
| pstack | 3 | 2 | 0 | 1 | 2 |

Harness commits seen: 1 (9c22b918d8cb).

Harness env (Stop hook log present; a command moved to the background means the Bash settings did not apply): baseline 3/3 proven, 0 with a command moved to the background; factory 3/3 proven, 0 with a command moved to the background; pstack 3/3 proven, 0 with a command moved to the background.

Verify reads: 1 calls in 3 valid factory trials; 0 cut through head, tail or sed; 0 with no edit or commit since the previous verify; 0 refused with wrong_phase; 0 trials with a cut or a re-read.

Network audit: 3 trials made calls matching the audit patterns (see trials.jsonl `audit`; a match needs a human read, it is not proof of leakage).
