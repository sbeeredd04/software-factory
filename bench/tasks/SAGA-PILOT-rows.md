| task | arm | trial | valid | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| saga-inventory | baseline | 1 | True | True (5/5 steps) | 98/98 | True | 0.367 | 15 | 15616 | 112.3 | 0 | False | 305 | 0 | 0 |
| saga-inventory | baseline | 2 | True | True (5/5 steps) | 98/98 | True | 0.3909 | 18 | 18412 | 130.6 | 0 | False | 306 | 0 | 0 |
| saga-inventory | baseline | 3 | True | True (5/5 steps) | 98/98 | True | 0.3215 | 15 | 15839 | 115.5 | 0 | False | 316 | 0 | 0 |
| saga-inventory | factory | 1 | True | True (5/5 steps) | 98/98 | True | 0.9773 | 63 | 31204 | 289.0 | 0 | False | 314 | 0 | 0 |
| saga-inventory | factory | 2 | True | True (5/5 steps) | 98/98 | True | 0.9372 | 61 | 28262 | 270.5 | 0 | False | 289 | 0 | 0 |
| saga-inventory | factory | 3 | True | True (5/5 steps) | 98/98 | True | 1.0281 | 64 | 34339 | 319.1 | 0 | False | 309 | 0 | 0 |
| saga-inventory | pstack | 1 | True | True (5/5 steps) | 98/98 | True | 0.6411 | 26 | 22775 | 172.9 | 0 | False | 235 | 0 | 0 |
| saga-inventory | pstack | 2 | True | True (5/5 steps) | 98/98 | True | 0.5934 | 25 | 20899 | 162.3 | 0 | False | 253 | 0 | 0 |
| saga-inventory | pstack | 3 | True | True (5/5 steps) | 98/98 | True | 0.5556 | 23 | 18633 | 142.6 | 0 | False | 291 | 0 | 0 |
| saga-ledger | baseline | 1 | True | True (5/5 steps) | 107/107 | True | 0.4056 | 15 | 17297 | 128.2 | 0 | False | 399 | 0 | 0 |
| saga-ledger | baseline | 2 | True | True (5/5 steps) | 107/107 | True | 0.404 | 20 | 16232 | 134.2 | 0 | False | 392 | 0 | 0 |
| saga-ledger | baseline | 3 | True | True (5/5 steps) | 107/107 | True | 0.4752 | 25 | 21208 | 146.2 | 1 | False | 416 | 0 | 0 |
| saga-ledger | factory | 1 | True | False (2/5 steps) | 105/107 | True | 0.8888 | 60 | 28456 | 278.2 | 0 | False | 334 | 0 | 0 |
| saga-ledger | factory | 2 | True | False (2/5 steps) | 105/107 | True | 0.9412 | 68 | 29445 | 321.2 | 0 | False | 387 | 0 | 0 |
| saga-ledger | factory | 3 | True | True (5/5 steps) | 107/107 | True | 0.8538 | 62 | 28550 | 251.3 | 0 | False | 356 | 0 | 0 |
| saga-ledger | pstack | 1 | True | True (5/5 steps) | 107/107 | True | 0.5878 | 29 | 19880 | 153.0 | 1 | False | 303 | 0 | 0 |
| saga-ledger | pstack | 2 | True | False (2/5 steps) | 105/107 | True | 0.7495 | 31 | 27853 | 195.6 | 0 | False | 364 | 0 | 0 |
| saga-ledger | pstack | 3 | True | True (5/5 steps) | 107/107 | True | 0.5496 | 21 | 18690 | 134.2 | 0 | False | 352 | 0 | 0 |

Totals per arm (valid trials only):

- baseline: 6/6 hidden passes, 615/615 hidden tests, total cost 2.36 USD
- factory: 4/6 hidden passes, 611/615 hidden tests, total cost 5.63 USD
- pstack: 5/6 hidden passes, 613/615 hidden tests, total cost 3.68 USD

*denials: length of permission_denials in the result; whether hook denials count is not documented.
