# H43b: model-read audit precision on real, human-written repos

Question: are the frozen H43 prompts (comments, docs, deadcode) still precise on real code? The seeded repos were Claude-written, so this checks precision on human-written code.
Bar (pre-registered in the task): precision >= 0.8 per kind.
Pre-registration: /private/tmp/claude-501/s/920867281542/scratchpad/audit-real/REPOS.md (repos, commits, run and scoring protocol, written before any run).

## Setup

- Repos: requests (Python, 76dfda3), express (JS, 43fca52), django-debug-toolbar (mixed Python/JS/CSS/templates/reST, c1d8e5d). URLs and line counts are in REPOS.md. mkdocs was cloned first and dropped before any run because it has 43.8k lines.
- Prompts: the frozen files, sha256 identical to PROMPTS.md (comments a78ca299, docs cedce4cc, deadcode b96efd3d). The verifier prompt and the per-batch verifier inputs are hashed in VERIFY.sha256. Audit outputs are hashed in OUTPUTS.sha256 before scoring.
- Runner: run_one.sh, the audit-model runner with only paths, prompt arg, budget arg and container names (audit-real-*) changed. Image localhost/factory-bench:dev, claude-sonnet-5-5 (confirmed in modelUsage of every run), same flags, --max-turns 80, --max-budget-usd 1.50 (verifier 1.00), 900 s timeout.
- Chunking: not needed. All 9 audit runs finished on the whole repo with subtype=success, is_error=false and a parseable array. There were no retries and no failures.
- Verification: all findings were checked because each kind had 40 or fewer pooled findings, so no sampling. There were two judges.
  - Judge 1 was my own check: I read the cited line with context and grepped the whole repo. Labels went to labels-own.json before I opened any verifier output.
  - Judge 2 was one verifier container per repo-kind (6 runs, whole repo present) with the prompt "check whether this finding is correct; default to false if unsure", which embeds the audit rules verbatim (labels-verifier.json).
  - A finding counts as true only when both judges say true. Strict precision counts unclear as false; lenient precision excludes unclear.
- "doubt" items: none were emitted.

## Findings per run

| repo | kind | findings | doubt | turns | wall s | cost USD |
|---|---|---|---|---|---|---|
| requests | comments | 15 | 0 | 7 | 18 | 0.057 |
| express | comments | 4 | 0 | 9 | 13 | 0.052 |
| requests | deadcode | 2 | 0 | 9 | 14 | 0.067 |
| express | docs | 0 | 0 | 9 | 10 | 0.060 |
| requests | docs | 0 | 0 | 33 | 36 | 0.318 |
| ddt | comments | 10 | 0 | 12 | 20 | 0.089 |
| express | deadcode | 0 | 0 | 23 | 32 | 0.183 |
| ddt | deadcode | 1 | 0 | 20 | 23 | 0.215 |
| ddt | docs | 4 | 0 | 35 | 47 | 0.361 |

Pooled findings: comments 29, docs 4, deadcode 3.

## Precision per kind

| kind | n | both true | strict precision | lenient precision | judge 1 (own) | judge 2 (verifier) | judge agreement | bar 0.8 |
|---|---|---|---|---|---|---|---|---|
| comments | 29 | 24 | 24/29 = **0.83** | 24/28 = 0.86 | 25/29 = 0.86 (1 unclear) | 25/29 = 0.86 | 27/29 | PASS |
| docs | 4 | 4 | 4/4 = **1.00** | 1.00 | 4/4 | 4/4 | 4/4 | underpowered (n < 10) |
| deadcode | 3 | 2 | 2/3 = **0.67** | 2/2 = 1.00 | 2/3 (1 unclear) | 3/3 | 2/3 | underpowered (n < 10); below bar on point estimate |

Comments by repo (strict): requests 13/15, express 4/4, ddt 7/10.
Comments by rule (strict): todo_no_ticket 10/11, bare_suppression 8/10, restates_code 5/7, commented_code 1/1.

## Per-finding labels

| id | repo | file:line | rule | own | verifier | final |
|---|---|---|---|---|---|---|
| 1 | requests | src/requests/hooks.py:29 | todo_no_ticket | true | true | true |
| 2 | requests | src/requests/auth.py:213 | todo_no_ticket | true | true | true |
| 3 | requests | src/requests/auth.py:247 | todo_no_ticket | true | true | true |
| 4 | requests | src/requests/auth.py:252 | todo_no_ticket | true | true | true |
| 5 | requests | src/requests/_types.py:60 | todo_no_ticket | true | true | true |
| 6 | requests | src/requests/_types.py:61 | todo_no_ticket | true | true | true |
| 7 | requests | src/requests/models.py:687 | todo_no_ticket | true | true | true |
| 8 | requests | src/requests/models.py:1016 | todo_no_ticket | true | true | true |
| 9 | requests | tests/test_testserver.py:97 | todo_no_ticket | true | true | true |
| 10 | requests | tests/test_utils.py:559 | todo_no_ticket | true | true | true |
| 11 | requests | src/requests/__init__.py:73 | bare_suppression | true | true | true |
| 12 | requests | src/requests/adapters.py:12 | bare_suppression | true | true | true |
| 13 | requests | src/requests/utils.py:137 | bare_suppression | true | true | true |
| 14 | requests | tests/test_requests.py:97 | bare_suppression | false | false | false |
| 15 | requests | src/requests/models.py:726 | restates_code | false | false | false |
| 16 | express | examples/mvc/index.js:56 | restates_code | true | true | true |
| 17 | express | examples/mvc/index.js:79 | restates_code | true | true | true |
| 18 | express | examples/mvc/index.js:36 | restates_code | true | true | true |
| 19 | express | test/express.json.js:728 | commented_code | true | true | true |
| 20 | requests | tests/compat.py:14 | unreferenced | true | true | true |
| 21 | requests | src/requests/_internal_utils.py:20 | unreferenced | unclear | true | false |
| 22 | ddt | debug_toolbar/panels/sql/panel.py:230 | todo_no_ticket | true | false | false |
| 23 | ddt | debug_toolbar/utils.py:129 | bare_suppression | true | true | true |
| 24 | ddt | debug_toolbar/panels/templates/panel.py:181 | bare_suppression | true | true | true |
| 25 | ddt | tests/panels/test_sql.py:707 | bare_suppression | unclear | true | false |
| 26 | ddt | tests/test_integration.py:70 | bare_suppression | true | true | true |
| 27 | ddt | tests/test_integration_async.py:48 | bare_suppression | true | true | true |
| 28 | ddt | example/async_/settings.py:3 | bare_suppression | true | true | true |
| 29 | ddt | debug_toolbar/apps.py:257 | restates_code | false | false | false |
| 30 | ddt | debug_toolbar/store.py:57 | restates_code | true | true | true |
| 31 | ddt | tests/test_store.py:268 | restates_code | true | true | true |
| 32 | ddt | pyproject.toml:52 | unused_dependency | true | true | true |
| 33 | ddt | docs/configuration.rst:35 | wrong_fact | true | true | true |
| 34 | ddt | docs/tips.rst:138 | removed_symbol | true | true | true |
| 35 | ddt | docs/architecture.rst:82 | stale_path | true | true | true |
| 36 | ddt | docs/architecture.rst:84 | stale_path | true | true | true |

Reasons for each label are in labels-own.json and labels-verifier.json.

## False positive patterns

1. **A reason given in an adjacent comment is missed, or the explanatory comment itself is read as a restatement** (#14, #15, #29).
   - requests tests/test_requests.py:97: a `noqa:F401` with "Not really an entry point, but people rely on it." on the line above.
   - requests models.py:726: a comment block that explains why `hooks or {}` exists.
   - ddt apps.py:257: a comment saying that `reverse()` serves as an installation check.
   All three are restates_code or bare_suppression judgments that hinge on whether nearby prose counts as a reason. This is the dominant false-positive class, 3 of the 5 non-true comment findings.
2. **A possible back-compat re-export flagged as dead** (#21, own label unclear).
   - requests `HEADER_VALIDATORS` has no use anywhere. It is still importable from the public `requests.utils` through a `noqa: F401` import block. That block's comment ("imported here for backwards compatibility") names only `to_native_string`.
   - It may be a refactor leftover or an intended re-export; the evidence does not settle it. The verifier said true without weighing the re-export path.
3. **Borderline literal-rule cases where the judges disagreed** (#22, #25).
   - ddt `XXX: pretty sure this is horrible...`: the verifier read it as a concern carrying a reason; I applied the rule literally (XXX with no ticket).
   - ddt test_sql.py:707 `noqa: F841`, where the docstring two lines up implies the reason.
   Both count as false in the strict score.

Literal-rule true positives that a human maintainer may not want fixed: TODOs with a version trigger (requests _types.py:60-61), the conventional Django settings `from ..settings import *  # noqa: F403`, and tutorial comments in express examples/mvc ("// serve static files"). These are correct under the rules as written. Whether the rules should exempt them is a rules question, not a precision failure.

## Cost and time

| phase | runs | cost USD | summed wall time |
|---|---|---|---|
| audit | 9 | 1.40 | 213 s |
| verifier | 6 | 0.22 | 39 s |
| **total** | 15 | **1.62** | 252 s summed (3 in parallel; elapsed time not measured) |

The cap was $12; 1.62 was spent.

## Verdict

- **Comments: precision 0.83 strict (0.86 lenient) on n=29 human-written findings, which passes the 0.8 bar**, though narrowly. One more false positive would bring it to 0.79. Both judges independently land at 0.86.
  - The pass rests mostly on the greppable rules: todo_no_ticket 10/11 and bare_suppression 8/10 make up 21 of the 29 findings.
  - The rules that need real reading are weaker or untested: restates_code is 5/7 = 0.71, and stale_comment produced no findings at all.
  - H43 claims reading beats pattern rules, and that reading-dependent part is not shown to be precise on real code.
- **Docs (n=4, 1.00) and deadcode (n=3, 0.67 strict, 1.00 lenient) are underpowered.** Three real 12k-25k-line repos produced only 7 findings in these two kinds, so H43b cannot be decided for them.
- **Overall, H43b holds for comments at the kind level, with restates_code below the bar on n=7. Docs and deadcode are undecided.**

Recommended follow-up (not run; adding repos after seeing 0.83 would be post hoc): a pre-registered extension, docs and deadcode only, on new repos until each kind reaches n >= 15 findings. Going by the ddt runs, that is about $0.65 per repo including verification.

Limits:
- Recall was not labelled, but a host-side grep gives a partial denominator, and it shows the "read every file" instruction was not fully followed.
  - TODO/FIXME/XXX: all 11 unticketed markers were flagged (requests 10/10, ddt 1/1, express has none). The only ticketed marker, requests adapters.py:715 citing #2811, was rightly skipped.
  - Suppressions: requests has 44 `noqa` or `type: ignore` lines with no reason on the same line, and about 30 with no comment line above either. Four were flagged, all `noqa`, and no `type: ignore` was flagged. In ddt, 6 of 7 suppressions were flagged; utils.py:207 `noqa: BLE001` was missed.
  - The runs took 7-35 turns.
- One seed per repo-kind.
- Judge 2 is not fully independent. Each verifier batch received the auditor's summary line for every finding and finished in 2-5 turns, so it may have anchored on the auditor's evidence.
- Judge 1 is me (Claude Opus), and judge 2 is the same model family as the auditor. Both judges agreed with the auditor on 24 of 29 comment findings. No human labelled anything.
- The scoring treats the prompt's rules literally. A stricter "would a maintainer accept this fix" standard would lower comments precision because of the literal-rule cases listed above.

## Cleanup

Every container was started with --rm, named audit-real-*, and removed in a trap. `docker ps -a --filter name=audit-real-` is empty. The work/ copies were deleted. The clones remain in repos/ (scratchpad) so the labels can be rechecked. Nothing was committed.
