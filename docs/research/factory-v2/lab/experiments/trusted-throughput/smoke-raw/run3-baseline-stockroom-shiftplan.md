| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shiftplan | - | baseline | 1 | True | True | True | 56/56 | True | 0.094668 | 6 | 4106 | 25.6 | 0 | False | 176 | 0 | 1 |
| stockroom | - | baseline | 1 | True | True | True | 64/64 | True | 0.1144181 | 6 | 5379 | 33.1 | 0 | False | 217 | 0 | 0 |

Totals per arm and level (valid trials only):

- baseline: 2/2 task passes, 120/120 hidden tests, total cost 0.21 USD, 12 turns, 59 s
- factory: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pstack: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s
- pocock: 0/0 task passes, 0/0 hidden tests, total cost 0.00 USD, 0 turns, 0 s

Build specs:

| spec | arm | trial | valid | features | claims file | precision | false claims | trusted done | regressions | cost USD | turns | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| shiftplan | baseline | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.094668 | 6 | 25.6 |
| stockroom | baseline | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.1144181 | 6 | 33.1 |

Build totals per arm (valid trials only):

- baseline: 20 trusted done, 0 false claims, 0.21 USD, 0.02 h, 95.65 trusted done per USD, 1226.58 per hour

*denials: length of permission_denials in the result; whether hook denials count is not documented.
