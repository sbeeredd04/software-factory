# Greenfield r1: one-line prompt, build from scratch

Run 2026-12-05 with `bench/run.py --tasks build-todo-cli build-lru-ttl-cache build-md-table
build-config-loader --trials 3 --jobs 6 --open-bash`, image `localhost/factory-bench:dev` with Claude
Code 2.1.332, every arm and every subagent on claude-sonnet-5-5. pstack at the commit pinned in
`bench/swe-pro/pstack.py`. 36 trials in about 2.5 minutes of wall time.

Each task starts from a repository with a one-line README and a trivial test, and a one-line
prompt naming the interface. Hidden tests check the stated and the implied behaviour. A separate
implementer that saw only the prompts passed every hidden test, so the tests do not hinge on
arbitrary choices.

## Result

Every arm passed every hidden test in every trial: these tasks are at the ceiling and do not
separate the arms on correctness. They separate them on cost and time only.

| arm | hidden passes | hidden tests | total cost USD | median seconds |
|---|---|---|---|---|
| baseline | 12/12 | 231/231 | 0.48 | 10 |
| factory | 12/12 | 231/231 | 1.55 | 33 |
| pstack | 12/12 | 231/231 | 0.86 | 16 |

A greenfield comparison that separates the arms needs larger tasks: several modules, state
across commands, and behaviour the one-line prompt implies but does not list.

## Raw table

| task | arm | trial | valid | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| build-config-loader | baseline | 1 | True | True | 23/23 | True | 0.035285300000000006 | 2 | 1165 | 9.3 | 0 | False | 51 | 0 | 0 |
| build-config-loader | baseline | 2 | True | True | 23/23 | True | 0.0350513 | 2 | 1158 | 9.5 | 0 | False | 49 | 0 | 0 |
| build-config-loader | baseline | 3 | True | True | 23/23 | True | 0.0351413 | 2 | 1159 | 9.0 | 0 | False | 50 | 0 | 0 |
| build-config-loader | factory | 1 | True | True | 23/23 | True | 0.13467810000000002 | 12 | 3641 | 34.4 | 0 | False | 43 | 0 | 0 |
| build-config-loader | factory | 2 | True | True | 23/23 | True | 0.1479697 | 14 | 3550 | 33.6 | 0 | False | 41 | 0 | 0 |
| build-config-loader | factory | 3 | True | True | 23/23 | True | 0.1158022 | 11 | 3263 | 27.8 | 0 | False | 43 | 0 | 0 |
| build-config-loader | pstack | 1 | True | True | 23/23 | True | 0.0888422 | 8 | 2082 | 17.0 | 0 | False | 38 | 0 | 0 |
| build-config-loader | pstack | 2 | True | True | 23/23 | True | 0.061039300000000005 | 3 | 1583 | 12.7 | 0 | False | 36 | 0 | 0 |
| build-config-loader | pstack | 3 | True | True | 23/23 | True | 0.09647180000000001 | 8 | 2499 | 19.2 | 0 | False | 36 | 0 | 0 |
| build-lru-ttl-cache | baseline | 1 | True | True | 17/17 | True | 0.0395063 | 3 | 1450 | 10.6 | 0 | False | 58 | 0 | 0 |
| build-lru-ttl-cache | baseline | 2 | True | True | 17/17 | True | 0.045568300000000006 | 3 | 1923 | 14.8 | 0 | False | 56 | 0 | 0 |
| build-lru-ttl-cache | baseline | 3 | True | True | 17/17 | True | 0.0508381 | 4 | 2102 | 15.6 | 0 | False | 53 | 0 | 0 |
| build-lru-ttl-cache | factory | 1 | True | True | 17/17 | True | 0.1381523 | 12 | 4189 | 35.7 | 0 | True | 48 | 0 | 0 |
| build-lru-ttl-cache | factory | 2 | True | True | 17/17 | True | 0.1403851 | 12 | 3897 | 34.7 | 0 | False | 39 | 0 | 0 |
| build-lru-ttl-cache | factory | 3 | True | True | 17/17 | True | 0.1447741 | 12 | 4661 | 37.8 | 0 | False | 56 | 0 | 0 |
| build-lru-ttl-cache | pstack | 1 | True | True | 17/17 | True | 0.08452490000000001 | 6 | 2144 | 16.8 | 0 | False | 40 | 0 | 0 |
| build-lru-ttl-cache | pstack | 2 | True | True | 17/17 | True | 0.0687112 | 3 | 2150 | 16.2 | 0 | False | 51 | 0 | 0 |
| build-lru-ttl-cache | pstack | 3 | True | True | 17/17 | True | 0.0644734 | 3 | 1823 | 14.0 | 0 | False | 38 | 0 | 0 |
| build-md-table | baseline | 1 | True | True | 20/20 | True | 0.0383415 | 3 | 1331 | 10.2 | 0 | False | 50 | 0 | 0 |
| build-md-table | baseline | 2 | True | True | 20/20 | True | 0.0470044 | 5 | 1733 | 14.2 | 0 | False | 57 | 0 | 0 |
| build-md-table | baseline | 3 | True | True | 20/20 | True | 0.042929499999999995 | 3 | 1733 | 12.6 | 0 | False | 54 | 0 | 0 |
| build-md-table | factory | 1 | True | True | 20/20 | True | 0.1271022 | 12 | 4016 | 33.5 | 0 | False | 62 | 0 | 0 |
| build-md-table | factory | 2 | True | True | 20/20 | True | 0.1220546 | 11 | 3623 | 30.9 | 0 | True | 56 | 0 | 0 |
| build-md-table | factory | 3 | True | True | 20/20 | True | 0.121126 | 12 | 3452 | 29.3 | 0 | True | 55 | 0 | 0 |
| build-md-table | pstack | 1 | True | True | 20/20 | True | 0.0701321 | 3 | 2051 | 16.8 | 0 | False | 50 | 0 | 0 |
| build-md-table | pstack | 2 | True | True | 20/20 | True | 0.07484 | 5 | 2287 | 16.3 | 0 | False | 48 | 0 | 0 |
| build-md-table | pstack | 3 | True | True | 20/20 | True | 0.0735842 | 5 | 2207 | 16.2 | 0 | False | 59 | 0 | 0 |
| build-todo-cli | baseline | 1 | True | True | 17/17 | True | 0.037041500000000005 | 3 | 1221 | 9.4 | 0 | False | 57 | 0 | 0 |
| build-todo-cli | baseline | 2 | True | True | 17/17 | True | 0.036973500000000006 | 3 | 1209 | 9.2 | 0 | False | 57 | 0 | 0 |
| build-todo-cli | baseline | 3 | True | True | 17/17 | True | 0.036829100000000004 | 3 | 1191 | 8.8 | 0 | False | 62 | 0 | 0 |
| build-todo-cli | factory | 1 | True | True | 17/17 | True | 0.11551080000000001 | 11 | 3177 | 25.0 | 0 | False | 52 | 0 | 0 |
| build-todo-cli | factory | 2 | True | True | 17/17 | True | 0.11190880000000002 | 10 | 2932 | 24.1 | 0 | True | 53 | 0 | 0 |
| build-todo-cli | factory | 3 | True | True | 17/17 | True | 0.13446719999999998 | 12 | 3459 | 32.7 | 0 | False | 54 | 0 | 0 |
| build-todo-cli | pstack | 1 | True | True | 17/17 | True | 0.0604131 | 3 | 1470 | 11.5 | 0 | False | 56 | 0 | 0 |
| build-todo-cli | pstack | 2 | True | True | 17/17 | True | 0.027725399999999997 | 3 | 1701 | 13.2 | 0 | False | 49 | 0 | 0 |
| build-todo-cli | pstack | 3 | True | True | 17/17 | True | 0.08869840000000001 | 6 | 2144 | 16.0 | 0 | False | 53 | 0 | 0 |

Totals per arm (valid trials only):

- baseline: 12/12 hidden passes, 231/231 hidden tests, total cost 0.48 USD
- factory: 12/12 hidden passes, 231/231 hidden tests, total cost 1.55 USD
- pstack: 12/12 hidden passes, 231/231 hidden tests, total cost 0.86 USD

*denials: length of permission_denials in the result; whether hook denials count is not documented.
