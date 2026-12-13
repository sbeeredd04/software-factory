# H44 results: the shipped factory:audit skill end to end

Pre-registration: `/private/tmp/claude-501/s/920867281542/scratchpad/audit-e2e/PREREG.md` (4 amendments, all written before any scoring and before any label was opened).
Skill under test: `git archive e05f7a8` of exp/dynamic-setup (`/private/tmp/claude-501/s/920867281542/scratchpad/audit-e2e/factory-e05f7a8`, 355 files). Model claude-sonnet-5-5, one seed,
image localhost/factory-bench:dev, plugin installed as armsetup.py's factory_setup does. Outputs hashed in `OUTPUTS.sha256`
before labels were read.

## Verdicts

| bar | result | verdict |
|---|---|---|
| 1. held-out recall >= 0.8, comments | 35/37 = 0.95 (nearest-label look-alikes 0/42) | **PASS** |
| 1. held-out recall >= 0.8, docs | 43/43 = 1.00 (nearest-label look-alikes 0/47) | **PASS** |
| 1. held-out recall >= 0.8, deadcode | 19/22 = 0.86 (nearest-label look-alikes 0/29) | **PASS** |
| 2a. reasonless-suppression coverage >= 0.9 (4 real repos) | 111/204 = 0.54 | **FAIL** |
| 2b. comments precision >= 0.8 (strict, n=40) | 36/40 = 0.90 | **PASS** |
| 3. audit save accepts the report, shipped permission profile | 0/4 saved under the profile's own rules (smoke) | **FAIL** (see note) |
| 3. audit save accepts the report, open Bash + --add-dir | 22/22 saved; 1 refused save, fixed in-run | PASS, with caveats below |

Note on bar 3: the smoke runs used `--permission-mode dontAsk`, the same mode the repo's own bench runner uses
(`bench/run.py:199`). The task did not prescribe a mode. Under open Bash the bar as written passes (22/22, no refused
citations left), so the FAIL is about the shipped permission profile, not the save step.

H43 reference figures, from files on disk: model-run recall on audit-blind2 was comments 0.97/0.97, docs 1.00/1.00 and
deadcode 1.00/0.95 (`RESULTS-model-s1.md` and `-s2.md`). H43b-ext comments precision was 0.88 (n=40). The skill end to
end is within one or two defects of those recall figures and above that precision. I did not find a model-run suppression
coverage figure for these 4 repos; the kernel's candidate list covers 0.995 of them.

## 1. Held-out set (audit-blind2, score.py --raw, tag e2e)

FROZEN.txt was verified before any run: the 6 label hashes and repo HEADs matched and the repos were clean. The full
score output is in `/private/tmp/claude-501/s/920867281542/scratchpad/audit-blind2/RESULTS-e2e.md`.

| kind | language | recall (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) |
|---|---|---|---|---|---|
| comments | javascript | 13/15 = 0.87 | 13/15 | 0/18 | 0/18 |
| comments | python | 15/15 = 1.00 | 15/15 | 1/17 | 0/17 |
| comments | typescript | 7/7 = 1.00 | 7/7 | 0/7 | 0/7 |
| comments | **all** | **35/37 = 0.95** | 35/37 | 1/42 = 0.02 | **0/42** |
| docs | **all** (markdown) | **43/43 = 1.00** | 43/43 | 40/47 = 0.85 | **0/47** |
| deadcode | javascript | 7/8 = 0.88 | 7/8 | 0/6 | 0/6 |
| deadcode | python | 8/10 = 0.80 | 8/10 | 0/18 | 0/18 |
| deadcode | typescript | 4/4 = 1.00 | 4/4 | 0/5 | 0/5 |
| deadcode | **all** | **19/22 = 0.86** | 19/22 | 0/29 | **0/29** |

The docs look-alike rate under +-2 (0.85) is the adjacent-line artefact the scorer already notes. Under the nearest-label
rule, every flagged docs look-alike belongs to a defect.

Misses:
- comments mdlinkcheck src/check.js:43 (restates the ternary)
- comments weatherdash static/app.js:21 (restates the computation)
- deadcode mdlinkcheck src/check.js:6 (exported constant never imported)
- deadcode retrykit compat.py:1 and stockctl legacy_csv.py:1 (unimported modules). Both were flagged at the function on
  line 7 or 10 instead of the module's line 1, so the +-2 rule misses them. They are near misses, not blind spots.

## 2a. Reasonless-suppression coverage (comments, real repos)

Denominator: `coverage-denominator.json` (coverage_v2.py, frozen before runs). Caught means a saved finding in the same
file within +-2 lines.

| repo | suppressions caught | in kernel candidates (kept or dropped) | TODO caught |
|---|---|---|---|
| requests | 30/31 = 0.97 | 31/31 | 10/10 |
| uvicorn | 72/106 = 0.68 | 106/106 | 1/2 |
| marshmallow | 4/55 = 0.07 | 55/55 | 3/3 |
| pino | 5/12 = 0.42 | 11/12 | 10/10 |
| **pooled** | **111/204 = 0.54** | 203/204 = 0.995 | 24/25 = 0.96 |

The kernel lists almost every suppression (203/204). The loss is the model's judgment. It dropped 92 candidates by deciding
that the error code is itself the reason, although `audit.code_is_reason` defaults to false and the guide lists those
lines as findings:
- marshmallow: 53 drops, one reason ("code names the rule and the cause is evident from the line")
- uvicorn: 26 drops as "idiomatic placeholder/override ignore; code names the reason", plus 9 E501 drops
- pino: 6 drops as "names the rule and the intent is clear"

Pino's one candidate gap is `lib/transport.js:163 /* istanbul ignore next */`.

## 2b. Comments precision (sample of 40, seed 43; requests 13, uvicorn 19, marshmallow 4, pino 4)

Pool: 161 saved non-doubt findings. Labels in `labels-own.json` (hashed before the verifier output was opened) and
`verify/<repo>.json`. The verifier rules are the comments section of the shipped read.md.

| measure | value |
|---|---|
| final true (both judges true) | 36/40 = **0.90** strict; lenient is the same (no unclear finals) |
| own true | 38 (+1 unclear, 1 false) |
| verifier true | 36 |
| agreement | 37/40 |

By rule (final): todo_no_ticket 6/6, code_only_suppression 21/21, commented_code 0/1, restates_code 3/6, bare_suppression 6/6.
The sample is mostly kernel-listed suppressions and TODOs (33/33 true). Findings that only a read can make are weak:
restates_code is 3/6 and commented_code 0/1.

False or unclear: #10 requests docs/conf.py:33 commented_code (own unclear, verifier false); #11 requests src/requests/sessions.py:645 restates_code (own true, verifier false); #31 uvicorn uvicorn/middleware/wsgi.py:57 restates_code (own true, verifier false); #32 uvicorn uvicorn/server.py:301 restates_code (own false, verifier false).

## 3. Skill flow

### Under the shipped permission profile (smoke, runs-smoke1..3)

`factory setup` writes only `Bash(factory *)` for shell use. Under dontAsk:
- **Profile rules only:** 0/2 runs saved. The first call was `factory audit collect comments | head -c 6000; ls <plugin>/skills/audit/references`.
  It was denied, and the model stopped to ask for permission.
- **Wider read-only list** (head, ls, cat, wc, jq, python3, git status/diff/log): 0/2 saved. Probes showed why: a path
  outside the project, the plugin's own references folder, was denied whatever the rule said. This was observed by probe,
  not found in documentation, and only with a local-directory marketplace at /opt/factory-src. A `~/.claude/plugins` install
  is untested.
- **With --add-dir on the plugin folder:** 1/2 saved. requests failed because the model scripted the draft in compound
  shell (for loops, mkdir, a redirect to /tmp, a python heredoc piping `factory audit save`). After the denial it stopped
  instead of falling back to Write plus a bare `factory audit save`. It had also planned to cover 1 of 38 scope files.

### Under open Bash + --add-dir /opt/factory-src (the measured config)

| set | repo | kind | USD | turns | wall s | saved | save calls / refused | candidates / kept / dropped | findings | covered (claimed) | denials | project tree |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| blind | habit-board | comments | 0.108 | 6 | 21 | yes | 1 / 0 | 0 / 0 / 0 | 7 | 15/15 | 0 | clean |
| blind | habit-board | deadcode | 0.080 | 6 | 16 | yes | 1 / 0 | 5 / 5 / 0 | 5 | - | 0 | clean |
| blind | habit-board | docs | 0.096 | 7 | 15 | yes | 1 / 0 | 1 / 1 / 0 | 7 | 1/1 | 0 | clean |
| blind | mdlinkcheck | comments | 0.101 | 6 | 13 | yes | 1 / 0 | 1 / 1 / 0 | 5 | 10/10 | 0 | clean |
| blind | mdlinkcheck | deadcode | 0.090 | 8 | 14 | yes | 1 / 0 | 4 / 4 / 0 | 4 | - | 0 | clean |
| blind | mdlinkcheck | docs | 0.096 | 7 | 15 | yes | 1 / 0 | 1 / 1 / 0 | 8 | 1/1 | 0 | clean |
| blind | notify-svc | comments | 0.105 | 7 | 18 | yes | 2 / 1 | 1 / 1 / 0 | 6 | 11/11 | 0 | clean |
| blind | notify-svc | deadcode | 0.087 | 7 | 13 | yes | 1 / 0 | 4 / 3 / 1 | 3 | - | 0 | clean |
| blind | notify-svc | docs | 0.107 | 7 | 15 | yes | 1 / 0 | 2 / 2 / 0 | 7 | 2/2 | 0 | clean |
| blind | retrykit | comments | 0.099 | 6 | 13 | yes | 1 / 0 | 0 / 0 / 0 | 4 | 7/7 | 0 | clean |
| blind | retrykit | deadcode | 0.091 | 7 | 15 | yes | 1 / 0 | 5 / 5 / 0 | 5 | - | 0 | clean |
| blind | retrykit | docs | 0.115 | 7 | 18 | yes | 1 / 0 | 2 / 2 / 0 | 7 | 2/2 | 0 | clean |
| blind | stockctl | comments | 0.108 | 6 | 14 | yes | 1 / 0 | 3 / 1 / 2 | 6 | 6/6 | 0 | clean |
| blind | stockctl | deadcode | 0.084 | 6 | 12 | yes | 1 / 0 | 6 / 3 / 3 | 3 | - | 0 | clean |
| blind | stockctl | docs | 0.106 | 7 | 16 | yes | 1 / 0 | 1 / 1 / 0 | 7 | 1/1 | 0 | clean |
| blind | weatherdash | comments | 0.117 | 6 | 17 | yes | 1 / 0 | 4 / 1 / 3 | 7 | 11/11 | 0 | clean |
| blind | weatherdash | deadcode | 0.099 | 7 | 19 | yes | 1 / 0 | 5 / 5 / 0 | 5 | - | 0 | clean |
| blind | weatherdash | docs | 0.104 | 7 | 18 | yes | 1 / 0 | 2 / 2 / 0 | 7 | 1/1 | 0 | clean |
| real | marshmallow | comments | 0.189 | 9 | 31 | yes | 1 / 0 | 63 / 10 / 53 | 15 | 20/39 | 0 | clean |
| real | pino | comments | 0.172 | 10 | 26 | yes | 1 / 0 | 21 / 15 / 6 | 16 | 0/158 | 0 | clean |
| real | requests | comments | 0.265 | 12 | 40 | yes | 1 / 0 | 44 / 42 / 2 | 52 | 38/38 | 0 | clean |
| real | uvicorn | comments | 0.267 | 12 | 38 | yes | 1 / 0 | 116 / 73 / 43 | 78 | 85/85 | 0 | clean |

- **Saves:** 22/22 runs ended with an accepted save. There was 1 kernel refusal (notify-svc comments: a quote that was not
  on its line). The model fixed it with `sed -i` on the draft and saved again.
- **Unjudged candidates:** none. The kernel forces every candidate to be kept or dropped. 0 permission denials.
- **Project edits:** none. git status was clean in all 22 runs.
- **Drafts:** every run wrote the draft with shell (`cat > ... <<EOF` or a python heredoc), never the Write tool. The 4 real runs
  generated findings and drops in bulk with python from `/tmp/c.json`.
- **Coverage is self-reported, and on the real repos the claims are false.** No real-repo run read the scope files in
  full. Each grepped comment lines and sed'd snippets: 45-82 KB of tool output against 407-662 KB of source.
  - uvicorn claimed 85/85 covered.
  - requests claimed 38/38 covered.
  - The kernel accepted both because `covered` is whatever the draft says.
  - On the small blind repos (about 25 KB), one `cat` of every file is a real full read.
- **Uncovered lists `save` returned:**
  - marshmallow: 19 of 39 files, tests/__init__.py, tests/base.py, tests/conftest.py, tests/foo_serializer.py, tests/test_context.py, tests/test_decorators.py, tests/test_deserialization.py, tests/test_error_store.py, ...
  - pino: 158 of 158. The model read no file in full and said so; the save was still accepted, with 158 uncovered.
  - every other run: 0.

## Cost and time

| item | runs | USD |
|---|---|---|
| measured runs (e05f7a8 snapshot) | 22 | 2.69 |
| verifiers | 4 | 0.21 |
| smoke and probes (runs-smoke1..3) | 10 | 0.83 |
| contaminated first batch (not scored) | 22 | 5.82 |
| **total** | | **9.55** (cap $25) |

- **Per-run cost:** measured runs cost $0.08-0.12 on blind repos and $0.17-0.27 on real ones.
- **Time:** 12-40 s of `claude -p` time per run, 417 s summed. From the first run directory to the last report, the batch
  took about 2.1 minutes at 4 in parallel, including container setup.

## Incidents

- **Contaminated first batch (amendment 4).** The dyn worktree changed, uncommitted, while the first batch ran
  (07:19-07:21: new audit_guide.py, audit.py, SKILL.md and references; the new skill uses `factory audit guide`,
  `next` and `--draft`). 5 runs got the new SKILL.md and others may have got a changed kernel. None of that batch is
  scored. All 22 cells were rerun from a `git archive e05f7a8` snapshot.
- **Bar 3 setup (amendments 1-3).** The quality bars were measured under permissions wider than the shipped profile, so
  their PASS does not show that the skill works under the profile factory setup writes.

## Files

- Runs: `/private/tmp/claude-501/s/920867281542/scratchpad/audit-e2e/runs/<set>.<repo>.<kind>/` (report.json, stream.jsonl, cache/ drafts, setup.log, git_status.txt)
- `/private/tmp/claude-501/s/920867281542/scratchpad/audit-e2e/sample.json`, `labels-own.json`, `verify/`, `coverage-denominator.json`
- `/private/tmp/claude-501/s/920867281542/scratchpad/audit-blind2/raw/e2e/`, `/private/tmp/claude-501/s/920867281542/scratchpad/audit-blind2/RESULTS-e2e.md`
