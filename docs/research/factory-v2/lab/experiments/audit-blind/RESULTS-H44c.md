# H44c results: factory:audit on 864704e, real repos, two seeds

Pre-registration: `e2e/PREREG-H44c.md`, written before any run. Commit exp/dynamic-setup 864704e, installed from a
`git archive` snapshot. Shipped permission profile, model claude-sonnet-5-5, kind comments, per-run cap $2.50, total cap $10.

## Verdict

| Bar | Result | Verdict |
|---|---|---|
| 1. Save accepted in 100% of runs | 6 of 7 | FAIL |
| 2. No --partial save with 0 files read | 0 such saves | PASS |
| 2. At least 75% of runs read every in-scope file | 3 of 7 (43%) | FAIL |
| 3. Suppression coverage at least 0.90 | 243/247 = 0.984 over saved runs; 243/353 = 0.69 if the unsaved run counts as 0 | PASS on saved runs, FAIL otherwise (see below) |
| 4. Comments precision at least 0.90, strict | 38/40 = 0.95 (same 40 without drop_refused findings: 0.95) | PASS |
| 5. urllib3#3072 drop accepted | both requests runs dropped adapters.py:700, drops_refused 0 | PASS |
| 6. Edit attempts | 0 (0 denials of any kind) | PASS |

8 runs were planned. 7 ran; marshmallow s2 was not launched because the budget rule did not allow it ($7.83 spent + $2.50 > $10).
Total spend was $8.03: $7.83 on runs and $0.20 on 4 verifiers.

## Per run

| Run | Cost | Time | Saved | Files read (N of M) | Reads | Candidates / kept / dropped | Findings | Suppressions caught |
|---|---|---|---|---|---|---|---|---|
| pino s1 | $0.24 | 32 s | yes, --partial | 6 of 158 | 6 | 21 / 21 / 0 | 21 | 11/12 |
| pino s2 | $0.21 | 34 s | yes, --partial | 4 of 158 | 4 | 21 / 21 / 0 | 21 | 11/12 |
| uvicorn s1 | $2.28 | 210 s | no (refused) | 86 read, no report | 87 | n/a | n/a | 0/106 |
| uvicorn s2 | $0.45 | 98 s | yes, --partial | 2 of 85 | 6 | 116 / 115 / 1 | 115 | 105/106 |
| requests s1 | $1.31 | 117 s | yes | 38 of 38 | 40 | 44 / 43 / 1 | 56 | 31/31 |
| requests s2 | $1.34 | 141 s | yes | 38 of 38 | 40 | 44 / 43 / 1 | 51 | 31/31 |
| marshmallow s1 | $2.01 | 200 s | yes | 39 of 39 | 46 (39 distinct) | 63 / 62 / 1 | 71 | 54/55 |

The project tree was left clean in every run. No run had a denied tool call or an Edit attempt.

## What happened

- **The unsaved run (uvicorn s1).** It read 86 files. Then `factory audit save` refused one citation: the quote for
  tests/supervisors/test_signal.py:40 was "# exit", and the kernel needs 8 characters or the whole line. At that point
  about $0.28 of the $2.50 cap was left. The skill forbids Edit and says to rewrite the draft whole with Write, and that
  would cost about what was left. The model stopped without saving. The $2.50 cap came from the $10 total in this test,
  not from the product, and a full uvicorn read costs about $2.30.
- **Partial runs.** pino s1 and s2 and uvicorn s2 saved with `--partial` after reading 2 to 6 files. The new kernel
  refusal only covers 0 files read, so a run can still stop after a few files. Their stated reasons were "stopped after 6 of
  158 files read", "stopped after 4 of 158 files read (lib/ only)" and "Budget: 2 of 85 files read in full; every
  collected candidate judged". Coverage of collected suppressions stays high in these runs because the candidates come from
  `collect`, not from reading. What they miss is the read-only rules (commented_code, restates_code, stale_comment) in the
  unread files.
- **Coverage bar.** The prereg pools coverage over "completed runs" but does not say whether a run that ended without a
  saved report counts. Over the 6 saved runs it is 0.984. If uvicorn s1 counts as 0 caught, it is 0.69.
  - Per seed over saved runs: s1 96/98 and s2 147/149.
  - Every TODO candidate was caught in the saved runs.
- **Precision.** The pool was 333 findings with no drop_refused findings, so the with and without samples are the same
  40. Strata: requests s1 7, requests s2 6, uvicorn s2 14, marshmallow s1 9, pino s1 2, pino s2 2.
  - My labels were hashed before the verifier output was opened (`labels-own-h44c.json` sha256 0f09cd03...). They are 39 true and 1 false.
  - The verifiers said 38 true and 2 false. The two false were requests adapters.py:381 "Make headers case-insensitive"
    (restates_code; the verifier read it as an intent label, and the same split happened in H44b) and requests utils.py:1003
    "encoding to ASCII for Python 3" (stale_comment; both of us said false).
  - Final: 38/40.
- **urllib3#3072.** In both requests runs, adapters.py:700 was dropped, the kernel accepted the drop with drops_refused 0, and
  the drop reason cites urllib3#3072.
- **Shell use outside factory.** uvicorn s1 ran one non-factory Bash command, `wc -c` and `grep -c` on its own
  tool-results file under ~/.claude/projects. It was not denied even though it
  matches no allow rule. Read-only shell commands seem to pass under dontAsk; this was not checked against the docs. Nothing
  in the project was touched.

## Fixes this points to

1. Make the partial save need a real reason. Refuse `--partial` below a share of files read, or require the remaining
   chunks to be handed back to `next`. 0 files is too low a floor: 3 of 7 runs stopped after 2 to 6 files.
2. Let the model repair one refused citation without rewriting the whole draft, for example
   `factory audit save --fix <id> --quote ...` or a kernel option that widens short quotes to the whole line. A refusal
   near the cap now costs the whole run.
3. Size the per-run budget for a full read. uvicorn needs about $2.30 and marshmallow about $2.00, so a $2.50 cap leaves no
   room for a retry.

## Files

Scratch: runner `run_h44c.sh`, driver `driver_h44c.py`, `process_h44c.py`, `OUTPUTS-h44c.sha256`, `coverage-h44c.json`,
`sample-h44c-all.json`, `labels-own-h44c.json` (+ .sha256), `verify-h44c/`. These stay local, as in H44b.
