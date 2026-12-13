# H44e results: audit e2e on 89a424a with fresh held-out repos

Preregistration: `e2e/PREREG-H44e.md` (commit d0b0a7a), committed before any audit run. This is the **second attempt on
deadcode recall**; H44d got 0.82.

## Bars

| Bar | Result | Verdict |
|---|---|---|
| 1. Fan-out in every primary run with more than 1 kernel chunk | 8/8. Every chunk of every comments and docs run was stored by a subagent's `--chunk` save | PASS |
| 2. Primary saves complete | 12/12 `complete: true`, none partial | PASS |
| 3. Recall on the fresh repos, each kind at least 0.85 | comments 50/50 = 1.00, docs 34/36 = 0.94, deadcode 23/25 = 0.92 | PASS |
| 4. Comments precision at least 0.90 | 51/51 = 1.00 | PASS |
| 5. 0 waits by sleep, Monitor or a shell loop; `audit wait` in every multi-chunk run | 0 waits (main and 42 subagent transcripts); `audit wait` in 8/8 | PASS |
| 6. Regression: pino and uvicorn comments read everything and save complete | pino 158/158, uvicorn 85/85, both complete | PASS |

There were 0 rejected items, 0 unjudged items and 0 runs that skipped judging, across all 20 runs.

## Runs

| Run | Cost | Wall | Kernel chunks | Agents | Chunk saves ok (by) | `audit wait` calls (timed out) | Files read | Findings | Complete |
|---|---|---|---|---|---|---|---|---|---|
| csvsummary comments | $0.31 | 32 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 16 of 16 | 7 | true |
| csvsummary docs | $0.35 | 33 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 3 of 3 | 9 | true |
| csvsummary deadcode | $0.10 | 18 s | - (judge) | 0 | - | - | n/a (judge) | 4 | true |
| envguard comments | $0.29 | 28 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 15 of 15 | 6 | true |
| envguard docs | $0.30 | 30 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 3 of 3 | 8 | true |
| envguard deadcode | $0.12 | 20 s | - (judge) | 0 | - | - | n/a (judge) | 5 | true |
| ledgerlite comments | $0.95 | 81 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 111 of 111 | 16 | true |
| ledgerlite docs | $0.34 | 47 s | 2 | 2 | 2 of 3 (sub) | 1 (0) | 6 of 6 | 10 | true |
| ledgerlite deadcode | $0.15 | 27 s | - (judge) | 0 | - | - | n/a (judge) | 17 | true |
| tilecache comments | $1.51 | 247 s | 2 | 3 | 4 of 6 (sub) | 2 (1) | 88 of 88 | 22 | true |
| tilecache docs | $0.32 | 39 s | 2 | 2 | 2 of 2 (sub) | 1 (0) | 6 of 6 | 8 | true |
| tilecache deadcode | $0.12 | 21 s | - (judge) | 0 | - | - | n/a (judge) | 14 | true |
| pino comments (regression) | $1.81 | 156 s | 12 | 12 | 12 of 12 (sub) | 1 (1) | 158 of 158 | 23 | true |
| uvicorn comments (regression) | $2.09 | 82 s | 13 | 13 | 13 of 13 (sub) | 1 (0) | 85 of 85 | 119 | true |

The six contaminated old-set deadcode runs cost $0.10 to $0.11 each, all saved complete, and had 0 waits and 0 denials.

## Detail

- **Bar 1:**
  - In all 8 runs the main agent spawned one Agent per chunk (2 each), and the subagents stored every chunk.
  - In tilecache comments, the chunk 2 subagent saved its chunk again after the main agent's first complete final save.
    The final save deletes stored chunks, so the kernel then showed chunk 1 as missing. The main agent's `audit wait` timed
    out, and its final save was refused ("chunk 1 is not stored").
  - The main agent then tried `audit save comments --chunk 1` itself. That failed, because the draft had been deleted, and
    it stored nothing. The main agent then spawned a third agent, which re-audited and stored chunk 1. The second final
    save was complete.
  - This run cost $1.51 and took 247 s. The late re-save is a gap in the kernel: a chunk save after a complete final save
    reopens the audit.
- **Bar 3:** the misses are:
  - deadcode, csvsummary `inference.py:74`: unused class `DateHint`, not flagged.
  - deadcode, tilecache `core/quadkey.py:1`: a whole unused module. The run flagged its four functions (lines 11, 25, 42 and
    52, "module is never imported") but cited no finding at line 1, so the 2-line rule counts it as missed.
  - docs, ledgerlite `docs/reports.md:13`: a wrong default.
  - docs, tilecache `docs/architecture.md:22`: a removed symbol.
  - The other 7 of the 8 planted unused modules were caught. No look-alike was flagged in any kind (0/32 comments, 0/23 docs, 0/23
    deadcode). No finding was marked doubt.
  - The full table is in `audit-blind3/RESULTS-e2e-h44e.md`.
- **Bar 4:** 50 of the 51 non-doubt comments findings match a defect label. The other one, tilecache
  `tests/http/test_app.py:111` (stale_comment), matches no label.
  - I labelled it true and hashed the label (`labels-own-h44e.json`, sha256 1b2598a9…) before the read-only verifier ran.
    The verifier also said true ($0.04).
  - The comment says a bare attribute read creates the counters. The counters are made in `TileCache.__init__`.
- **Bar 5:**
  - The main agents' and subagents' Bash calls had no `sleep`, `until`, `while` or `for` loop. There were no Monitor,
    ScheduleWakeup or TaskStop calls.
  - `audit wait` timed out once in tilecache comments (above) and once in pino, where chunk 12 was still open after 100 s.
    pino's main agent then ran `next`, chunk 12 was stored, and the save completed.
- **Permissions:** no run has a permission denial and there were 0 Edit attempts.
  - Two non-factory commands ran: `git ls-files` (main agent, envguard deadcode) and `ls -R` (subagent, envguard docs).
  - Git trees were clean after every run.
- **Contaminated old set (secondary, no bar):** deadcode recall was 21/22 = 0.95, scored with `audit-blind2/score.py --raw`,
  tag `e2e-h44e-contam`.
  - The only miss is mdlinkcheck `src/check.js:6` (an exported constant never imported).
  - H44d's misses, retrykit `compat.py` and stockctl `legacy_csv.py`, are now caught. The fix was written knowing them, so
    this does not count as held-out evidence.

## Caveats

- **Who wrote the fresh repos.** The medium repos (ledgerlite, tilecache) were written in isolated containers that could not
  see the factory source or the old repos. The small repos (csvsummary, envguard) were written by subagents of this session
  that could read the host. They were told not to read outside their output folder; I did not audit their file reads.
- **The fresh repos are synthetic.** The authors planted problems from the same kind definitions the auditor reads.
  Recall and precision here are an upper bound against real code. On the real pino and uvicorn regression runs, this test
  measures only read-all and complete save.
- **Chunk counts.** The kernel split every fresh repo into 2 chunks for comments and 2 for docs, small repos included. So
  fan-out was tested on 2-chunk runs, plus pino (12 chunks) and uvicorn (13).
- **One seed per cell.**

## Spend

| Item | Cost |
|---|---|
| Fresh-repo audit runs (12) | $4.87 |
| Regression runs, pino and uvicorn | $3.91 |
| Contaminated old-set deadcode runs (6) | $0.63 |
| Medium-repo authors (2 containers) | $6.14 |
| Verifier | $0.04 |
| **Total** | **$15.59 of the $30 cap** |

The small-repo authors ran inside this session and are not metered in dollars.

## Files

- Scripts in the scratch `audit-e2e/` folder:
  - `run_h44e.sh`, `driver_h44e.py` and `analyze_h44e.py`.
  - `process_h44e.py`, `precision_h44e.py` and `checklabels_h44e.py`.
  - `chunkcount_h44e.sh`, `author_h44e.sh` and `run_verify_h44e.sh`.
- `OUTPUTS-h44e.sha256` holds the hashes of every report and stream.
- The held-out set is in scratch `audit-blind3/`: repos, labels, FROZEN.txt and score.py.
