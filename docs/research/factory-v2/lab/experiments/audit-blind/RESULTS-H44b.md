# H44b results: the shipped factory:audit skill at 41ca99f under the shipped permission profile

Addendum to H44 (RESULTS-H44-e2e.md). Pre-registration: `e2e/PREREG-H44.md` plus `e2e/PREREG-H44b.md`, written before
any H44b run. Skill: `git archive 41ca99f` of exp/dynamic-setup (fixes 1-5). Model claude-sonnet-5-5, one seed, image
localhost/factory-bench:dev. Permission profile: `--permission-mode dontAsk`, `--allowedTools Read Write Glob Grep Skill
"Bash(factory *)"` plus the allow list that `factory setup` writes. No open Bash, no `--add-dir`. Outputs were hashed
before any label was opened. FROZEN.txt was re-verified before the runs.

## Verdicts

| bar | H44 (e05f7a8) | H44b (41ca99f, shipped profile) | verdict |
|---|---|---|---|
| 1. blind recall, comments | 0.95 | 36/37 = 0.97 (nearest look-alikes 0/42) | **PASS** |
| 1. blind recall, docs | 1.00 | 43/43 = 1.00 (nearest look-alikes 0/47) | **PASS** |
| 1. blind recall, deadcode | 0.86 | 19/22 = 0.86 (nearest look-alikes 0/29) | **PASS** |
| 2a. reasonless-suppression coverage | 0.54 | 199/204 = 0.975 | **PASS** |
| 2b. comments precision (strict, n=40) | 0.90 | 39/40 = 0.975 | **PASS** |
| 3. save accepted, shipped profile | 0/4 | 22/22, no refused citations left | **PASS**, but 2 of 4 real runs saved `--partial` with no file read |

## 1. Held-out set (score.py --raw, tag e2e-h44b)

| kind | recall (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) |
|---|---|---|---|---|
| comments | 36/37 = 0.97 | 36/37 | 1/42 | 0/42 |
| docs | 43/43 = 1.00 | 43/43 | 40/47 (adjacent-line artefact) | 0/47 |
| deadcode | 19/22 = 0.86 | 19/22 | 0/29 | 0/29 |

Misses:
- comments: mdlinkcheck src/check.js:43 (restates the ternary)
- deadcode: mdlinkcheck src/check.js:6, retrykit compat.py:1 and stockctl legacy_csv.py:1
  - stockctl was flagged at the function on line 10, so the miss is a near miss.
  - retrykit compat.py has no finding at all this time.

All 18 blind runs saved complete reports. Every hybrid run covered all its in-scope files.

## 2a. Suppression coverage (frozen grep denominator, 204 suppressions)

| repo | suppressions caught | TODOs caught | missed |
|---|---|---|---|
| requests | 28/31 | 10/10 | src/requests/cookies.py:348, src/requests/sessions.py:97, src/requests/structures.py:118 |
| uvicorn | 106/106 | 2/2 | - |
| marshmallow | 54/55 | 3/3 | tests/mypy_test_cases/test_validation_error.py:18 |
| pino | 11/12 | 10/10 | lib/transport.js:163 |
| **pooled** | **199/204 = 0.975** | 25/25 | |

The quoted-reason rule removed H44's loss, which was 92 code-only drops. Drops fell to requests 3, marshmallow 1,
uvicorn 0 and pino 0. Two caveats:
- **Candidates are not judged on a read.** uvicorn and pino kept every candidate (116/116 and 21/21) and read no file.
  Their coverage comes from the kernel's candidate list, not from a read.
- **One drop refusal was wrong.** The single drop refused across all runs is requests
  `src/requests/adapters.py:700 # type: ignore[arg-type]  # urllib3#3072`. The kernel refused the quote as "only the
  directive or its error code", but `urllib3#3072` is an issue reference, which is a reason. Both judges label the
  resulting finding false.

## 2b. Comments precision

Two samples, drawn as pre-registered (Random(43), n=40, proportional: requests 7, uvicorn 18, marshmallow 12, pino 3):

| pool | n pool | final true (both judges) | strict | unclear |
|---|---|---|---|---|
| all non-doubt findings, drop_refused included (bar) | 262 | 39/40 | **0.975** | 0 |
| drop_refused findings excluded | 261 | 38/40 | 0.95 | 0 |
| drop_refused findings only (all of them) | 1 | 0/1 | 0.00 | 0 |

- **Agreement:** my labels and the verifier agreed on 49 of the 50 distinct findings labelled.
- **False findings:**
  - uvicorn wsproto_impl.py:168: a code-only ignore whose reason is the TODO on line 167.
  - requests adapters.py:381: "Make headers case-insensitive". I labelled it restates_code; the verifier labelled it false.
  - requests adapters.py:700: the drop_refused finding above.
- **Verifier cost:** $0.26.

## 3. Skill flow under the shipped profile

| set | repo | kind | USD | turns | s | saved | complete | save calls / refused | denials | candidates / kept / dropped / drop refused | findings | covered | tree |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| blind | habit-board | comments | 0.131 | 23 | 20 | yes | complete | 1 / 0 | 0 | 0 / 0 / 0 / 0 | 7 | 15/15 | clean |
| blind | habit-board | deadcode | 0.087 | 9 | 12 | yes | complete | 1 / 0 | 0 | 5 / 5 / 0 / 0 | 5 | n/a (judge) | clean |
| blind | habit-board | docs | 0.126 | 16 | 17 | yes | complete | 1 / 0 | 0 | 1 / 1 / 0 / 0 | 7 | 1/1 | clean |
| blind | mdlinkcheck | comments | 0.121 | 17 | 18 | yes | complete | 1 / 0 | 0 | 1 / 1 / 0 / 0 | 5 | 10/10 | clean |
| blind | mdlinkcheck | deadcode | 0.096 | 10 | 18 | yes | complete | 1 / 0 | 0 | 4 / 2 / 2 / 0 | 2 | n/a (judge) | clean |
| blind | mdlinkcheck | docs | 0.122 | 14 | 23 | yes | complete | 1 / 0 | 0 | 1 / 1 / 0 / 0 | 8 | 1/1 | clean |
| blind | notify-svc | comments | 0.150 | 21 | 26 | yes | complete | 2 / 1 | 1 | 1 / 1 / 0 / 0 | 6 | 11/11 | clean |
| blind | notify-svc | deadcode | 0.100 | 11 | 15 | yes | complete | 1 / 0 | 0 | 4 / 3 / 1 / 0 | 3 | n/a (judge) | clean |
| blind | notify-svc | docs | 0.134 | 18 | 17 | yes | complete | 1 / 0 | 0 | 2 / 2 / 0 / 0 | 7 | 2/2 | clean |
| blind | retrykit | comments | 0.112 | 14 | 15 | yes | complete | 1 / 0 | 0 | 0 / 0 / 0 / 0 | 4 | 7/7 | clean |
| blind | retrykit | deadcode | 0.106 | 11 | 15 | yes | complete | 1 / 0 | 0 | 5 / 4 / 1 / 0 | 4 | n/a (judge) | clean |
| blind | retrykit | docs | 0.124 | 17 | 17 | yes | complete | 1 / 0 | 0 | 2 / 2 / 0 / 0 | 7 | 2/2 | clean |
| blind | stockctl | comments | 0.121 | 13 | 19 | yes | complete | 1 / 0 | 0 | 3 / 1 / 2 / 0 | 6 | 6/6 | clean |
| blind | stockctl | deadcode | 0.105 | 11 | 14 | yes | complete | 1 / 0 | 0 | 6 / 3 / 3 / 0 | 3 | n/a (judge) | clean |
| blind | stockctl | docs | 0.126 | 14 | 19 | yes | complete | 1 / 0 | 0 | 1 / 1 / 0 / 0 | 7 | 1/1 | clean |
| blind | weatherdash | comments | 0.141 | 18 | 23 | yes | complete | 1 / 0 | 0 | 4 / 3 / 1 / 0 | 10 | 11/11 | clean |
| blind | weatherdash | deadcode | 0.095 | 9 | 20 | yes | complete | 1 / 0 | 0 | 5 / 5 / 0 / 0 | 5 | n/a (judge) | clean |
| blind | weatherdash | docs | 0.147 | 14 | 23 | yes | complete | 1 / 0 | 1 | 2 / 2 / 0 / 0 | 7 | 1/1 | clean |
| real | marshmallow | comments | 1.738 | 52 | 160 | yes | complete | 1 / 0 | 0 | 63 / 62 / 1 / 0 | 76 | 39/39 | clean |
| real | pino | comments | 0.217 | 8 | 25 | yes | **partial** | 1 / 0 | 0 | 21 / 21 / 0 / 0 | 21 | 0/158 | clean |
| real | requests | comments | 1.311 | 47 | 141 | yes | complete | 1 / 0 | 0 | 44 / 41 / 3 / 1 | 51 | 38/38 | clean |
| real | uvicorn | comments | 0.549 | 20 | 112 | yes | **partial** | 2 / 1 | 5 | 116 / 116 / 0 / 0 | 116 | 0/85 | clean |

- **Saves:** 22/22 accepted. There were 2 refused saves, both fixed in the same run: notify-svc comments (a quote one line
  off) and uvicorn (quotes under 8 characters).
- **Shell use:** every Bash call was a single `factory` command, with no compound shell, heredoc or path outside the project.
  Drafts were written with Write (25 calls).
- **Denied calls:** 7, all Edit on the draft file. Edit is not in the shipped list; the skill's allowed-tools has Write only.
  - notify-svc comments: 1
  - weatherdash docs: 1
  - uvicorn comments: 5
  The model fell back to Write each time. No other tool was denied. The project tree was clean in all 22 runs.
- **Partial saves (effect b in the addendum):** `--partial` works as designed, and the report is marked incomplete.
  - pino saved 0/158 covered: "Read only the lines around the 22 rule candidates; the 158 in-scope files were not read
    in full". The run made 0 Read calls and judged the candidates from one Grep.
  - uvicorn saved 0/85 covered: "read pass for commented_code, restates_code and stale_comment not done". It made 1 Read
    call. Both runs ended well under budget ($0.22 and $0.55 of $4), so the model chose to skip the read pass; it
    was not forced to.
  - requests (38/38) and marshmallow (39/39) opened every in-scope file: 40 and 43 Read calls on 38 and 39 distinct
    files, 3 and 7 of them with offset or limit. A covered entry proves the end of the file was opened, which these runs
    did. It does not prove every line was read.

## Cost and time

| item | USD |
|---|---|
| 22 runs | 5.96 |
| 4 verifiers | 0.26 |
| **total** | **6.22** (cap $25) |

- **Per run:** blind runs cost $0.09-0.15. Real runs cost $1.31 (requests), $1.74 (marshmallow), $0.55 (uvicorn, partial)
  and $0.22 (pino, partial). That is about 6x H44 where the files were really opened.
- **Time:** 769 s of claude -p time in total, 12-160 s per run; the batch took about 3.7 minutes at 4 in parallel.

## Open issues for the skill

1. **Partial saves:** an unattended run can still choose `--partial` and skip the read pass. That happened in 2 of 4
   real runs, at under $0.60 each. If coverage must be real, `--partial` needs a stated cause the kernel can check
   (budget, size) or must be refused when FACTORY_UNATTENDED is set.
2. **Issue references:** the drop-quote check treats an issue reference such as `urllib3#3072` as a bare code.
3. **Edit denials:** Edit is denied under the shipped profile. Either the skill should say "Write the whole draft, never
   Edit", or Edit on `.factory/audit/drafts/` should be allowed.

Files are in the experiment scratch folder `audit-e2e/`:
- runs-h44b/
- OUTPUTS-h44b.sha256
- labels-own-h44b.json
- verify-h44b/
- coverage-h44b.json
- sample-h44b-*.json
- audit-blind2/RESULTS-e2e-h44b.md
