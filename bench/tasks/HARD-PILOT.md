# Hard greenfield pilot (2026-12-05)

Baseline only, three trials per task, claude-sonnet-5-5, `--open-bash`, hidden tests run with only
python3 on PATH. Keep rule fixed before the run: keep a task if baseline fully passes in at most two
of three trials and averages at least 20% of hidden tests. Pilot trials are not scored.

Result: 1089/1092 hidden tests, 19/21 full passes. Only hard-csv-sql meets the keep rule. Tricky
single-module spec work (git's ignore rules, node-semver, cron, RFC 6902) is at the ceiling for
this model even in one shot, so it cannot separate a workflow from the bare model.

| task | arm | trial | valid | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hard-cron | baseline | 1 | True | True | 57/57 | True | 0.1374663 | 4 | 3781 | 30.1 | 0 | False | 109 | 0 | 0 |
| hard-cron | baseline | 2 | True | True | 57/57 | True | 0.1478926 | 4 | 4571 | 34.9 | 0 | False | 115 | 0 | 0 |
| hard-cron | baseline | 3 | True | True | 57/57 | True | 0.14351740000000002 | 4 | 4228 | 34.3 | 0 | False | 107 | 0 | 0 |
| hard-csv-sql | baseline | 1 | True | False | 49/50 | True | 0.1878523 | 3 | 7609 | 50.2 | 0 | False | 387 | 0 | 0 |
| hard-csv-sql | baseline | 2 | True | False | 48/50 | True | 0.1821923 | 3 | 7165 | 48.5 | 0 | False | 377 | 0 | 0 |
| hard-csv-sql | baseline | 3 | True | True | 50/50 | True | 0.1118376 | 3 | 6547 | 41.3 | 0 | False | 322 | 0 | 0 |
| hard-expr-lang | baseline | 1 | True | True | 58/58 | True | 0.07742479999999999 | 3 | 4106 | 26.7 | 0 | False | 196 | 0 | 0 |
| hard-expr-lang | baseline | 2 | True | True | 58/58 | True | 0.08006269999999999 | 3 | 4299 | 28.9 | 0 | False | 188 | 0 | 0 |
| hard-expr-lang | baseline | 3 | True | True | 58/58 | True | 0.08610870000000001 | 3 | 4776 | 33.1 | 0 | False | 195 | 0 | 0 |
| hard-gitignore | baseline | 1 | True | True | 47/47 | True | 0.13131320000000002 | 4 | 7814 | 56.9 | 0 | True | 167 | 0 | 0 |
| hard-gitignore | baseline | 2 | True | True | 47/47 | True | 0.13996809999999998 | 4 | 8391 | 61.8 | 0 | False | 193 | 0 | 0 |
| hard-gitignore | baseline | 3 | True | True | 47/47 | True | 0.10863749999999998 | 4 | 6226 | 43.8 | 0 | True | 160 | 0 | 0 |
| hard-json-patch | baseline | 1 | True | True | 55/55 | True | 0.0861348 | 4 | 4617 | 32.2 | 0 | False | 146 | 0 | 0 |
| hard-json-patch | baseline | 2 | True | True | 55/55 | True | 0.09309719999999999 | 4 | 5120 | 36.8 | 0 | False | 141 | 0 | 0 |
| hard-json-patch | baseline | 3 | True | True | 55/55 | True | 0.0797547 | 3 | 4333 | 30.0 | 0 | False | 147 | 0 | 0 |
| hard-kv-store | baseline | 1 | True | True | 41/41 | True | 0.0533905 | 3 | 2384 | 18.2 | 0 | False | 98 | 0 | 0 |
| hard-kv-store | baseline | 2 | True | True | 41/41 | True | 0.0507326 | 3 | 2207 | 16.6 | 0 | False | 104 | 0 | 0 |
| hard-kv-store | baseline | 3 | True | True | 41/41 | True | 0.0527066 | 3 | 2356 | 17.0 | 0 | False | 106 | 0 | 0 |
| hard-semver-range | baseline | 1 | True | True | 56/56 | True | 0.35805590000000004 | 4 | 23919 | 157.5 | 0 | False | 297 | 0 | 0 |
| hard-semver-range | baseline | 2 | True | True | 56/56 | True | 0.3126864 | 4 | 20644 | 131.4 | 0 | False | 299 | 0 | 0 |
| hard-semver-range | baseline | 3 | True | True | 56/56 | True | 0.28305680000000005 | 4 | 18570 | 116.2 | 0 | False | 294 | 0 | 1 |

