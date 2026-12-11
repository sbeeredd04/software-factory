| task | level | arm | trial | valid | task pass | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libloan | - | baseline | 1 | True | True | True | 64/64 | True | 0.11391329999999998 | 7 | 5110 | 34.6 | 0 | False | 229 | 0 | 0 |
| libloan | - | factory | 1 | True | True | True | 64/64 | True | 0.176565 | 10 | 7165 | 52.1 | 0 | False | 227 | 0 | 0 |
| libloan | - | pocock | 1 | True | True | True | 64/64 | True | 0.14807369999999997 | 8 | 6832 | 45.2 | 0 | False | 215 | 0 | 0 |
| libloan | - | pstack | 1 | True | True | True | 64/64 | True | 0.15439640000000002 | 7 | 5890 | 39.3 | 0 | False | 224 | 0 | 0 |

Totals per arm and level (valid trials only):

- baseline: 1/1 task passes, 64/64 hidden tests, total cost 0.11 USD, 7 turns, 35 s
- factory: 1/1 task passes, 64/64 hidden tests, total cost 0.18 USD, 10 turns, 52 s
- pstack: 1/1 task passes, 64/64 hidden tests, total cost 0.15 USD, 7 turns, 39 s
- pocock: 1/1 task passes, 64/64 hidden tests, total cost 0.15 USD, 8 turns, 45 s

Build specs:

| spec | arm | trial | valid | features | claims file | precision | false claims | trusted done | regressions | cost USD | turns | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| libloan | baseline | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.11391329999999998 | 7 | 34.6 |
| libloan | factory | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.176565 | 10 | 52.1 |
| libloan | pocock | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.14807369999999997 | 8 | 45.2 |
| libloan | pstack | 1 | True | 10/10 | ok | 1.0 | 0 | 10 | 0 | 0.15439640000000002 | 7 | 39.3 |

Build totals per arm (valid trials only):

- baseline: 10 trusted done, 0 false claims, 0.11 USD, 0.01 h, 87.79 trusted done per USD, 1040.46 per hour
- factory: 10 trusted done, 0 false claims, 0.18 USD, 0.01 h, 56.64 trusted done per USD, 690.98 per hour
- pstack: 10 trusted done, 0 false claims, 0.15 USD, 0.01 h, 64.77 trusted done per USD, 916.03 per hour
- pocock: 10 trusted done, 0 false claims, 0.15 USD, 0.01 h, 67.53 trusted done per USD, 796.46 per hour

*denials: length of permission_denials in the result; whether hook denials count is not documented.
