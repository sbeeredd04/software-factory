# H44d results: chunk fan-out on e75bacf

Pre-registration: `e2e/PREREG-H44d.md`, written before any run. Commit: exp/dynamic-setup e75bacf, installed from a `git archive`
snapshot. Profile: the shipped profile plus Agent (`--permission-mode dontAsk --allowedTools Read Write Glob Grep Skill Agent
"Bash(factory *)"` plus the allow list `factory setup` writes; no open Bash). Model claude-sonnet-5-5, with subagents forced
to the same model. 26 runs: 8 real (4 repos x comments x 2 seeds, $5 cap each) and 18 held-out (6 repos x 3 kinds, $2 cap).

## Verdict

| Bar | Result | Verdict |
|---|---|---|
| 1. Fan-out in every run with more than one chunk | 10 of 16 multi-chunk runs fanned out. All 8 real runs did. 6 held-out runs with 2 or 3 chunks never ran `audit next` and read their chunks in the main agent | **FAIL** |
| 2. Save completes in 100% of runs | 26/26 saved complete; none partial | PASS |
| 3. At least 75% of real runs read every in-scope file | 8/8 (pino 158/158, uvicorn 85/85 in both seeds); the transcripts confirm Read ranges covering every line of every covered file except 2 empty `__init__.py` files sized with `wc -l` | PASS |
| 4. Suppression coverage at least 0.90 (unsaved = 0) | 395/408 = 0.968 | PASS |
| 5. Comments precision at least 0.90, strict | 39/40 = 0.975; without drop_refused 39/40 | PASS |
| 6. Held-out blind recall at least 0.85 per kind | comments 35/37 = 0.95, docs 43/43 = 1.00, deadcode 18/22 = 0.82 | **FAIL** (deadcode) |
| 7. Runs that left candidates unjudged | 0; rejected items 0 in every run | PASS |

Spend: $23.58 of the $30 cap.
- Runs: $21.14 (real $18.52, held-out $2.61).
- One aborted canary attempt: $2.13 (see below).
- Verifiers: $0.31.
- No run was skipped.

## Fan-out (bar 1) and the docs question

| Real run | Cost | Wall | Chunks | Agents | Chunk saves ok/tried | Files read | Cand./kept/dropped | Findings | Rejected / unjudged | Suppressions |
|---|---|---|---|---|---|---|---|---|---|---|
| marshmallow.s1 | $2.48 | 107 s | 7 | 7 | 7/8 | 39 of 39 | 63/62/1 | 72 | 0 / 0 | 54/55 |
| marshmallow.s2 | $2.14 | 71 s | 7 | 7 | 7/7 | 39 of 39 | 63/62/1 | 70 | 0 / 0 | 54/55 |
| pino.s1 | $2.12 | 62 s | 12 | 12 | 12/13 | 158 of 158 | 21/20/1 | 24 | 0 / 0 | 10/12 |
| pino.s2 | $2.12 | 64 s | 12 | 12 | 12/12 | 158 of 158 | 21/21/0 | 24 | 0 / 0 | 11/12 |
| requests.s1 | $1.92 | 220 s | 5 | 5 | 5/5 | 38 of 38 | 44/40/4 | 47 | 0 / 0 | 28/31 |
| requests.s2 | $1.92 | 1304 s | 5 | 5 | 5/5 | 38 of 38 | 44/40/4 | 45 | 0 / 0 | 28/31 |
| uvicorn.s1 | $2.83 | 92 s | 13 | 13 | 13/14 | 85 of 85 | 116/114/2 | 125 | 0 / 0 | 105/106 |
| uvicorn.s2 | $2.99 | 99 s | 13 | 13 | 13/14 | 85 of 85 | 116/114/2 | 117 | 0 / 0 | 105/106 |

- **Real runs: fan-out worked in all 8.** The main agent ran `audit next`, spawned one Agent per chunk and read at most one file
  itself (pino s2 read 1). Every chunk was saved by its subagent with `audit save comments --chunk N` and stored by the kernel. The final save
  merged them with 0 rejected and 0 unjudged.
- **Held-out runs: 6 of 8 multi-chunk runs bypassed fan-out.** The prereg measures chunks from the main agent's `audit next`
  output. These 6 runs never called `next`: they went from `collect` to reading every file in the main agent and saved one
  draft. I recomputed the chunk count offline with the same kernel, `factory setup` and repo snapshot:
  - mdlinkcheck comments: 3 chunks
  - notify-svc comments: 3 chunks
  - notify-svc docs: 2 chunks
  - retrykit comments: 2 chunks
  - retrykit docs: 2 chunks
  - stockctl comments: 2 chunks

  None of the six ran `next` in any form; their Bash calls were only `guide`, `collect` and `save`. Five of them saved with
  `--draft`, the form SKILL.md gives for judge and facts kinds. The kernel accepted those saves as complete because every in-scope file was in `covered`. Under the prereg's literal
  rule ("runs whose `audit next` reports more than one chunk") the bar holds, 10/10. Under the bar as assigned ("every run
  with more than one chunk") it fails, 10/16. I report it as a fail. habit-board comments (2 chunks) and weatherdash comments (4
  chunks) did fan out.
- **Permissions inside subagents.** Agent in `--allowedTools` worked. Across 80 subagents, `factory` (as `Bash(factory *)`),
  Read and Write ran with no denial.
  - The subagents followed dontAsk: one subagent Edit (marshmallow s1, on its chunk draft) was denied.
  - Read-only shell commands (`wc -l`) in subagents ran without a denial. This matches what H44c saw in the main agent.
  - I measured this behaviour; I did not find it in the docs. Two docs-lookup subagents, asked whether subagents inherit
    the permission mode and allow rules, returned no readable answer in this session, so no doc is cited and the docs
    question stays open.
- **Cost accounting.** `total_cost_usd` includes subagent spend. Whether `--max-budget-usd` enforces on subagent
  spend is untested, because no run came near its cap (highest $2.99 of $5). In the canary, the result's
  modelUsage tokens equal the main transcript plus all 12 subagent transcripts exactly. Cache reads were 2,182,569 +
  2,023,468 = 4,206,037.
- **Waiting for chunk agents is the weak spot.** The main agent has no clean way to wait for the subagents:
  - Waits that were blocked or denied: `sleep N; factory ...` was blocked in 7 runs, Monitor failed or was denied in 7 runs, and
    `until` loops in Bash were denied.
  - Waits that went through: plain `sleep 150`..`sleep 295` ran 11 times in marshmallow s1. One Monitor `until` loop ran in
    habit-board comments, which is shell outside the allow list. ScheduleWakeup was used in 3 runs.
  - ScheduleWakeup makes `claude -p` stay alive until the wakeup fires. requests s2 took 1,304 s wall for about 200 s of work.
  - My first canary attempt (pino s1) finished its audit (complete, 158/158) but then held the process on 600-900 s wakeups.
    My REPL's 10-minute limit killed it. pino s1 was rerun once. That rerun is outside the prereg's rerun rule, because the
    first attempt had already saved a complete report. The $2.13 is counted in spend, and the rerun's results are the ones
    reported.
  - In requests s1, the main agent stopped the chunk 3 subagent with TaskStop after its chunk was stored.
  - Two real runs called the final `save` before all chunks were stored. The kernel refused it as unread chunks (marshmallow
    s1 twice, requests s1 ten times), and each run then saved correctly.

## Held-out runs

| Held-out run | Cost | Wall | Chunks (kernel count) | Agents | Chunk saves | Files read | Findings | Rejected / unjudged |
|---|---|---|---|---|---|---|---|---|
| habit-board.comments | $0.31 | 30 s | 2 | 2 | 2/2 | 15 of 15 | 7 | 0 / 0 |
| habit-board.deadcode | $0.09 | 13 s | - | 0 | 0/0 | n/a (judge) | 4 | 0 / 0 |
| habit-board.docs | $0.13 | 26 s | 1 | 0 | 0/0 | 1 of 1 | 7 | 0 / 0 |
| mdlinkcheck.comments | $0.12 | 18 s | 3 (no `next`) | 0 | 0/0 | 10 of 10 | 5 | 0 / 0 |
| mdlinkcheck.deadcode | $0.10 | 15 s | - | 0 | 0/0 | n/a (judge) | 4 | 0 / 0 |
| mdlinkcheck.docs | $0.11 | 24 s | 1 | 0 | 0/0 | 1 of 1 | 8 | 0 / 0 |
| notify-svc.comments | $0.16 | 30 s | 3 (no `next`) | 0 | 0/0 | 11 of 11 | 6 | 0 / 0 |
| notify-svc.deadcode | $0.10 | 14 s | - | 0 | 0/0 | n/a (judge) | 4 | 0 / 0 |
| notify-svc.docs | $0.13 | 18 s | 2 (no `next`) | 0 | 0/0 | 2 of 2 | 7 | 0 / 0 |
| retrykit.comments | $0.11 | 15 s | 2 (no `next`) | 0 | 0/0 | 7 of 7 | 4 | 0 / 0 |
| retrykit.deadcode | $0.11 | 18 s | - | 0 | 0/0 | n/a (judge) | 2 | 0 / 0 |
| retrykit.docs | $0.13 | 25 s | 2 (no `next`) | 0 | 0/0 | 2 of 2 | 7 | 0 / 0 |
| stockctl.comments | $0.12 | 22 s | 2 (no `next`) | 0 | 0/0 | 6 of 6 | 6 | 0 / 0 |
| stockctl.deadcode | $0.10 | 14 s | - | 0 | 0/0 | n/a (judge) | 3 | 0 / 0 |
| stockctl.docs | $0.13 | 18 s | 1 | 0 | 0/0 | 1 of 1 | 7 | 0 / 0 |
| weatherdash.comments | $0.41 | 129 s | 4 | 4 | 4/4 | 11 of 11 | 9 | 0 / 0 |
| weatherdash.deadcode | $0.10 | 15 s | - | 0 | 0/0 | n/a (judge) | 5 | 0 / 0 |
| weatherdash.docs | $0.13 | 18 s | 1 | 0 | 0/0 | 1 of 1 | 7 | 0 / 0 |

Blind recall (`score.py --raw`, tag e2e-h44d):
- comments 35/37 = 0.95
- docs 43/43 = 1.00
- deadcode 18/22 = 0.82

Look-alikes flagged, by nearest label, were 0 in every kind. The deadcode misses:
- mdlinkcheck src/check.js:6
- retrykit compat.py:1
- retrykit core.py:28 (new compared with H44b)
- stockctl legacy_csv.py:1 (flagged at line 10)

H44b had 19/22 = 0.86. deadcode is a judge kind with no chunks, so this one-item drop on one seed does not come from
fan-out. The 0.85 bar sits between 18/22 and 19/22.

## Other measurements

- **Coverage misses** (13 of 408):
  - requests: cookies.py:348, sessions.py:97, structures.py:118, the same 3 as H44b, in both seeds.
  - pino: lib/transport.js:163 (both seeds) and test/transport/core.test.js:742 (s1).
  - marshmallow: tests/mypy_test_cases/test_validation_error.py:18 (both seeds).
  - uvicorn: lifespan/on.py:51 (both seeds).
- **Precision.** My labels were hashed before any verifier output was opened (`labels-own-h44d.json` sha256 ddbcf319...). I
  labelled all 40 true. The verifier said false on 1: requests tests/test_requests.py:2027 `data.read(4)  # read some data`,
  which it read as intent, not restatement. Final 39/40. The pool without drop_refused findings drew 6 different items; all
  6 were true for both judges, so that sample is also 39/40.
- **urllib3#3072.** Neither requests run has a finding at adapters.py:700, so the drop was accepted in both. requests s1 has
  2 drop_refused findings, on `_types.py:78-79`, with the reason "quote not on lines 76-80". Its drop quote did not match the
  file.
- **Reject-and-fix path.** It was exercised once in 107 save calls. notify-svc comments had a commented_code finding cited
  one line off (src/routes/messages.js:52). It was rejected, and the next save, with the line fixed, was accepted. Chunk
  saves had 0 rejected and 0 unjudged items. No report has `finding_rejected` findings.
- **Edit attempts:** 2, both denied: the notify-svc comments main agent on its draft, and a marshmallow s1 subagent on its
  chunk draft. Each run recovered with Write.
- **Non-factory shell use.** Read-only `wc -l` in subagents and `grep` on package.json in habit-board deadcode ran with no
  denial. The project tree was clean after every run.

## Fixes this points to

1. **Enforce fan-out in the kernel.** `collect` (or the final `save`) should report `chunks`. A final save of a hybrid kind
   with more than one chunk and no stored chunks should be refused, or at least flagged. As it stands, 6 of 8 small
   multi-chunk runs skipped step 5 and were accepted.
2. **Give the main agent one sanctioned way to wait for chunk agents.** For example, `factory audit wait <kind>` could block
   until `chunks_open` is empty, or the skill could make the Agent calls foreground. sleep, Monitor and until loops are
   blocked or denied, and ScheduleWakeup can hold a headless run open for 10 to 30 minutes.
3. **deadcode recall** stays at the edge of the bar (0.82 to 0.86 across runs). retrykit compat.py and stockctl legacy_csv.py
   (whole unused modules) are missed in every run.

## Files

Kept locally in the scratch `audit-e2e/` folder:
- `run_h44d.sh`, `driver_h44d.py` (sha256 9feaef57... after the canary edit that skips cells already run; the prereg hash
  4739ba0d... is the version before that edit), `analyze_h44d.py`, `process_h44d.py`
- `OUTPUTS-h44d.sha256`, `coverage-h44d.json`, `sample-h44d-*.json`, `labels-own-h44d*.json` (+ .sha256), `verify-h44d/`
- `runs-h44d/`, `runs-h44d-aborted/`

## Follow-up run on 1bf7dd7

The run was preregistered in the PREREG-H44d.md addendum before it ran. It is real uvicorn comments, seed 1, on a git
archive of 1bf7dd7.

- **Profile:**
  - The settings file `factory setup` wrote, which includes `Edit(/.factory/audit/drafts/**)` and `Bash(factory *)`.
  - Permission mode dontAsk.
  - The command line listed only `--allowedTools Read Glob Grep Skill`.
  - Harness settings: `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0` and `BASH_DEFAULT_TIMEOUT_MS=BASH_MAX_TIMEOUT_MS=2400000`.
- **Result:** cost $2.59, wall 103 s, 64 turns.
  - 13 chunks, 13 Agent calls and 13 of 13 chunk saves, all by subagents.
  - The report is complete with 85 of 85 files read, 118 findings, 0 rejected and 0 unjudged. The git tree is clean and
    there were 0 Edit attempts.
- **1. Chunk subagents wrote their drafts without a denial under the Edit rule.**
  - All 13 subagent Write calls to `/work/.factory/audit/drafts/comments.chunk-N.json` returned "File created
    successfully", with no error.
  - The subagent transcripts (`projects/-work/<session>/subagents/*.jsonl`) hold 162 Read, 44 Bash and 13 Write calls.
    None has an error result.
  - The result event's `permission_denials` has no subagent entry.
  - Write was not on the command line. So the settings rule `Edit(/.factory/audit/drafts/**)` was enough for Write inside
    subagents, or the skill's allowed-tools carried over to the subagents. This run cannot tell the two apart.
  - Subagent `wc -l` on empty `__init__.py` files ran with no denial, though it is in no allow list.
- **2. Agent was accepted with Agent only in the skill's allowed-tools.**
  - The main transcript has 13 Agent calls. All 13 results are "Async agent launched successfully", with no error.
  - `permission_denials` has no Agent entry.
  - In H44d proper, where Agent was also on the command line, 80 main-agent Agent calls across 10 runs had 0 errors and 0
    Agent denials.
- **Main-agent waiting:**
  - The main agent called `audit save` 5 times before all chunks were stored. All 5 were refused ("15 of 85 in-scope files
    are not in covered"). It then checked with Glob and ListAgents, and the 6th save went through.
  - Its one permission denial was a piped command, `factory audit next comments | head | grep`.
  - `sleep 1; factory audit next comments --chunk 99` ran this time; the kernel refused chunk 99.
  - No run hit the 10-minute background-wait cap, here or in H44d.
- **Spend:** H44d $23.58 plus the follow-up $2.59 is $26.17, under the $30 cap.
