| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clinicq | - | baseline | 1 | True | True | True | 154/154 | None | 0.5593 | 32 | 25444 | 169.1 | 0 | None | None | None | None |
| clinicq | - | baseline | 2 | True | True | True | 154/154 | None | 0.5751 | 31 | 27506 | 167.5 | 0 | None | None | None | None |
| clinicq | - | baseline | 3 | True | True | True | 154/154 | None | 0.4987 | 29 | 22517 | 149.8 | 0 | None | None | None | None |
| tallyclub | - | baseline | 1 | True | True | True | 124/124 | None | 0.4952 | 24 | 21686 | 140.9 | 0 | None | None | None | None |
| tallyclub | - | baseline | 2 | True | True | True | 124/124 | None | 0.4937 | 27 | 21736 | 142.7 | 0 | None | None | None | None |
| tallyclub | - | baseline | 3 | True | True | True | 124/124 | None | 0.5675 | 32 | 25711 | 171.2 | 0 | None | None | None | None |

Totals per arm and level (valid trials only):

- baseline: 6/6 task passes, 834/834 hidden tests, total cost 3.19 USD, 175 turns, 941 s
- factory: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pstack: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pocock: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s

Multi-session build specs (false claims and regressions summed over sessions):

| spec | arm | trial | valid | sessions | capped | final features | final trusted done | built not claimed | false claims | regressions | cost USD | hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clinicq | baseline | 1 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.56 | 0.05 |
| clinicq | baseline | 2 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.58 | 0.05 |
| clinicq | baseline | 3 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.50 | 0.04 |
| tallyclub | baseline | 1 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.50 | 0.04 |
| tallyclub | baseline | 2 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.49 | 0.04 |
| tallyclub | baseline | 3 | True | 5 | - | 18/18 | 18 | 0 | 0 | 0 | 0.57 | 0.05 |

Multi-session totals per arm (valid trials only):

- baseline: 108 final trusted done, 0 regressions, 0 false claims, 3.19 USD, 0.26 h, 33.86 trusted done per USD, 413.09 per hour

*denials: length of permission_denials in the result; whether hook denials count is not documented.
