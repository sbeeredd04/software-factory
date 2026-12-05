| arm | trials | regrade pass | in-place pass | patch-apply fails | median cost | median turns | median calls | test after last edit | defers check | parked |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline | 51 | 36 | 33 | 0 | 0.13 | 7 | 7 | 24 | 31 | 0 |
| factory | 51 | 39 | 25 | 18 | 0.22 | 14 | 12 | 34 | 31 | 17 |
| pstack | 51 | 38 | 39 | 0 | 0.18 | 8 | 8 | 32 | 29 | 0 |

Failure classes (regrade failures only):

- baseline: killed_137 1, untested_final_edit 6, wrong_after_test 8
- factory: killed_137 2, parked 1, untested_final_edit 5, wrong_after_test 4
- pstack: killed_137 2, untested_final_edit 4, wrong_after_test 7

Factory mechanics (trials that called the factory CLI):

- lanes: {'fast': 45}
- trials per verify check result: {'bug-repro:fail': 24, 'lint:skipped': 26, 'test:fail': 21, 'test:pass': 2, 'verify-lock:skipped': 12}
- trials escalated by tier: 5
- trials parked or reporting a park: 17, of which the regrade passed 16
