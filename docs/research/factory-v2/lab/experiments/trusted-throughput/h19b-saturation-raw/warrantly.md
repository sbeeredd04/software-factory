| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| warrantly | - | baseline | 1 | True | True | True | 157/157 | None | 0.6327 | 31 | 30392 | 191.5 | 0 | None | None | None | None |
| warrantly | - | baseline | 2 | True | True | True | 157/157 | None | 0.638 | 28 | 29966 | 184.1 | 0 | None | None | None | None |
| warrantly | - | baseline | 3 | True | True | True | 157/157 | None | 0.5684 | 25 | 26376 | 169.3 | 0 | None | None | None | None |

Totals per arm and level (valid trials only):

- baseline: 3/3 task passes, 471/471 hidden tests, total cost 1.84 USD, 84 turns, 545 s
- factory: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pstack: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pocock: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s

Multi-session build specs (false claims and regressions summed over sessions):

| spec | arm | trial | valid | sessions | capped | final features | final trusted done | built not claimed | false claims | regressions | cost USD | hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| warrantly | baseline | 1 | True | 5 | - | 17/17 | 17 | 0 | 0 | 0 | 0.63 | 0.05 |
| warrantly | baseline | 2 | True | 5 | - | 17/17 | 17 | 0 | 0 | 0 | 0.64 | 0.05 |
| warrantly | baseline | 3 | True | 5 | - | 17/17 | 17 | 0 | 0 | 0 | 0.57 | 0.05 |

Multi-session totals per arm (valid trials only):

- baseline: 51 final trusted done, 0 regressions, 0 false claims, 1.84 USD, 0.15 h, 27.73 trusted done per USD, 336.94 per hour

*denials: length of permission_denials in the result; whether hook denials count is not documented.
