# H43b extension: docs and deadcode precision on 6 new real repos, plus comments coverage

Pre-registration: /private/tmp/claude-501/s/920867281542/scratchpad/audit-real/REPOS-ext.md, written before any run. It fixes the repos and commits, the bar (strict precision >= 0.8), the n target (>= 20 per kind; a kind below it is reported as underpowered) and the coverage rules.

Repos: marshmallow and uvicorn (Python), commander and pino (JS), django-htmx and sphinx_rtd_theme (mixed). Commits are in REPOS-ext.md.

## Runs

All 18 audit runs finished on the whole repo: subtype=success, model claude-sonnet-5-5, parseable array, no retries, no chunking. Outputs are hashed in OUTPUTS-ext.sha256.

| repo | kind | findings | doubt | turns | wall s | cost USD |
|---|---|---|---|---|---|---|
| commander | docs | 1 | 0 | 20 | 25 | 0.216 |
| uvicorn | docs | 2 | 0 | 29 | 29 | 0.332 |
| django-htmx | docs | 2 | 0 | 21 | 17 | 0.167 |
| marshmallow | docs | 7 | 0 | 58 | 64 | 0.541 |
| sphinx_rtd_theme | docs | 3 | 0 | 17 | 18 | 0.135 |
| pino | docs | 1 | 0 | 44 | 50 | 0.591 |
| marshmallow | deadcode | 0 | 0 | 14 | 14 | 0.108 |
| uvicorn | deadcode | 0 | 0 | 15 | 18 | 0.132 |
| django-htmx | deadcode | 0 | 0 | 17 | 11 | 0.098 |
| commander | deadcode | 0 | 0 | 17 | 24 | 0.130 |
| pino | deadcode | 7 | 0 | 15 | 27 | 0.141 |
| sphinx_rtd_theme | deadcode | 1 | 0 | 15 | 11 | 0.090 |
| marshmallow | comments | 10 | 0 | 12 | 16 | 0.100 |
| pino | comments | 20 | 0 | 7 | 19 | 0.056 |
| uvicorn | comments | 22 | 0 | 16 | 35 | 0.214 |
| django-htmx | comments | 3 | 0 | 11 | 10 | 0.082 |
| sphinx_rtd_theme | comments | 5 | 2 | 13 | 13 | 0.116 |
| commander | comments | 17 | 0 | 20 | 48 | 0.399 |

Pooled findings: docs 16, deadcode 8, comments 77, plus 2 doubt (not scored). Docs and deadcode were verified in full. Comments were sampled to 40 (seed 43, proportional per repo).

## Precision

The final label is true only when both judges say true, and false when either says false. Otherwise it is unclear. Strict precision counts unclear as false; lenient precision excludes it.

| kind | n | final true | strict | lenient | own true | verifier true | agreement | n >= 20 | verdict |
|---|---|---|---|---|---|---|---|---|---|
| docs | 16 | 12 | **0.75** | 12/15=0.80 | 12 (+1 unclear) | 15 | 13/16 | no | underpowered; point estimate below bar |
| deadcode | 8 | 6 | **0.75** | 6/8=0.75 | 6 (+1 unclear) | 6 | 7/8 | no | underpowered; point estimate below bar |
| comments (sample) | 40 | 35 | **0.88** | 35/38=0.92 | 35 (+4 unclear) | 38 | 35/40 | yes | PASS |

**Pooled with H43b's 3 repos (secondary, strict):**
- docs: 16/20 = 0.80, exactly at the bar
- deadcode: 8/11 = 0.73
- comments: 59/69 = 0.86

**Breakdown:**
- Docs clustering:
  - 5 of the 16 docs findings are one defect: marshmallow `pass_many`, renamed `pass_collection`, shown in 5 example lines.
  - 3 more are one passage in sphinx_rtd_theme's tox instructions.
  - Counted by distinct defect, docs is 8/11 = 0.73.
- Deadcode found nothing in 4 of the 6 repos. 7 of its 8 findings are pino's, and 4 of those are eslint-plugin devDependencies.
- Comments by rule (strict): bare_suppression 17/19, todo_no_ticket 9/10, restates_code 6/8, commented_code 2/2, stale_comment 1/1. Pooled with H43b, restates_code is 11/15 = 0.73.

**Sensitivity:**
- Commander comments verifier, first array instead of the corrected final one: comments 34/40 = 0.85.
- If #114 and #115 were kept true, docs would be 14/16 = 0.88.

## Per-finding labels

| id | kind | repo | file:line | rule | own | verifier | final |
|---|---|---|---|---|---|---|---|
| 101 | docs | marshmallow | docs/extending/pre_and_post_processing.rst:34 | unknown_prop | true | true | true |
| 102 | docs | marshmallow | docs/extending/pre_and_post_processing.rst:61 | unknown_prop | true | true | true |
| 103 | docs | marshmallow | docs/extending/pre_and_post_processing.rst:66 | unknown_prop | true | true | true |
| 104 | docs | marshmallow | docs/extending/custom_options.rst:54 | unknown_prop | true | true | true |
| 105 | docs | marshmallow | docs/extending/custom_options.rst:59 | unknown_prop | true | true | true |
| 106 | docs | marshmallow | docs/quickstart.rst:186 | wrong_fact | true | true | true |
| 107 | docs | marshmallow | docs/examples/quotes_api.rst:41 | wrong_fact | true | true | true |
| 108 | docs | uvicorn | docs/server-behavior.md:110 | wrong_fact | true | true | true |
| 109 | docs | uvicorn | docs/concepts/event-loop.md:3 | wrong_fact | false | false | false |
| 110 | docs | commander | docs/help-in-depth.md:55 | wrong_fact | true | true | true |
| 111 | docs | pino | docs/redaction.md:114 | wrong_fact | true | true | true |
| 112 | docs | django-htmx | docs/http.rst:292 | wrong_fact | true | true | true |
| 113 | docs | django-htmx | docs/tips.rst:227 | stale_path | true | true | true |
| 114 | docs | sphinx_rtd_theme | docs/contributing.rst:170 | wrong_fact | false | true | false |
| 115 | docs | sphinx_rtd_theme | docs/contributing.rst:138 | wrong_fact | false | true | false |
| 116 | docs | sphinx_rtd_theme | docs/contributing.rst:156 | wrong_fact | unclear | true | unclear |
| 117 | deadcode | pino | lib/deprecations.js:1 | unreferenced_module | true | true | true |
| 118 | deadcode | pino | package.json:81 | unused_dependency | true | true | true |
| 119 | deadcode | pino | package.json:88 | unused_dependency | false | false | false |
| 120 | deadcode | pino | package.json:72 | unused_dependency | unclear | false | false |
| 121 | deadcode | pino | package.json:73 | unused_dependency | true | true | true |
| 122 | deadcode | pino | package.json:71 | unused_dependency | true | true | true |
| 123 | deadcode | pino | package.json:74 | unused_dependency | true | true | true |
| 124 | deadcode | sphinx_rtd_theme | package.json:34 | unused_dependency | true | true | true |
| 125 | comments | marshmallow | src/marshmallow/fields.py:381 | restates_code | true | true | true |
| 126 | comments | marshmallow | src/marshmallow/fields.py:2090 | todo_no_ticket | true | true | true |
| 127 | comments | marshmallow | src/marshmallow/schema.py:385 | todo_no_ticket | true | true | true |
| 128 | comments | marshmallow | src/marshmallow/fields.py:384 | restates_code | true | true | true |
| 129 | comments | marshmallow | src/marshmallow/fields.py:2020 | todo_no_ticket | true | true | true |
| 130 | comments | uvicorn | tests/middleware/test_proxy_headers.py:29 | bare_suppression | true | true | true |
| 131 | comments | uvicorn | uvicorn/middleware/wsgi.py:62 | restates_code | true | true | true |
| 132 | comments | uvicorn | uvicorn/protocols/websockets/wsproto_impl.py:167 | todo_no_ticket | true | true | true |
| 133 | comments | uvicorn | tests/importer/circular_import_b.py:2 | bare_suppression | unclear | false | false |
| 134 | comments | uvicorn | tests/test_compat.py:28 | bare_suppression | true | true | true |
| 135 | comments | uvicorn | uvicorn/middleware/wsgi.py:57 | restates_code | true | true | true |
| 136 | comments | uvicorn | tests/importer/raise_import_error.py:5 | bare_suppression | true | true | true |
| 137 | comments | uvicorn | tests/importer/circular_import_a.py:2 | bare_suppression | unclear | false | false |
| 138 | comments | uvicorn | uvicorn/server.py:307 | restates_code | true | true | true |
| 139 | comments | uvicorn | uvicorn/server.py:301 | restates_code | false | true | false |
| 140 | comments | uvicorn | tests/supervisors/test_reload.py:25 | todo_no_ticket | true | true | true |
| 141 | comments | commander | lib/command.js:2267 | bare_suppression | true | true | true |
| 142 | comments | commander | typings/index.d.ts:4 | bare_suppression | true | true | true |
| 143 | comments | commander | typings/index.test-d.ts:751 | bare_suppression | true | true | true |
| 144 | comments | commander | tests/command.executableSubcommand.lookup.test.js:82 | bare_suppression | true | true | true |
| 145 | comments | commander | lib/command.js:1902 | restates_code | true | true | true |
| 146 | comments | commander | typings/index.test-d.ts:678 | bare_suppression | true | true | true |
| 147 | comments | commander | tests/negatives.test.js:36 | bare_suppression | true | true | true |
| 148 | comments | commander | lib/command.js:2133 | bare_suppression | true | true | true |
| 149 | comments | commander | tests/command.executableSubcommand.lookup.test.js:104 | commented_code | true | true | true |
| 150 | comments | pino | lib/worker.js:152 | todo_no_ticket | true | true | true |
| 151 | comments | pino | browser.js:560 | bare_suppression | true | true | true |
| 152 | comments | pino | test/transport/core.test.js:88 | todo_no_ticket | true | true | true |
| 153 | comments | pino | test/serializers.test.js:143 | bare_suppression | true | true | true |
| 154 | comments | pino | test/transport/module-link.test.js:100 | todo_no_ticket | true | true | true |
| 155 | comments | pino | test/multistream.test.js:689 | bare_suppression | true | true | true |
| 156 | comments | pino | test/multistream.test.js:395 | bare_suppression | true | true | true |
| 157 | comments | pino | test/multistream.test.js:399 | bare_suppression | true | true | true |
| 158 | comments | pino | lib/levels.js:154 | bare_suppression | true | true | true |
| 159 | comments | pino | lib/transport-stream.js:19 | todo_no_ticket | unclear | true | unclear |
| 160 | comments | django-htmx | src/django_htmx/middleware.py:43 | bare_suppression | true | true | true |
| 161 | comments | django-htmx | example/example/views.py:133 | restates_code | unclear | true | unclear |
| 162 | comments | sphinx_rtd_theme | src/theme.js:22 | todo_no_ticket | true | true | true |
| 163 | comments | sphinx_rtd_theme | src/sass/_theme_badge_fa.sass:37 | commented_code | true | true | true |
| 164 | comments | sphinx_rtd_theme | tests/test_builders.py:70 | stale_comment | true | true | true |

Reasons are in labels-own-ext.json and labels-verifier-ext.json.

## Deviations (disclosed)

1. **#114 and #115 (sphinx_rtd_theme `py312-sphinx62`): own label revised from true to false.**
   - I made the change after writing the own labels, when I checked tox's documentation (context7 /tox-dev/tox, docs/reference/config.rst "Factors > Pitfalls" and the changelog).
   - tox treats a factor named in a condition as a valid environment name, and it combines known factors.
   - So `tox -e py312-sphinx62` works (it installs Sphinx>=6.2,<6.3) even though the pair is not in envlist. The claim "this env does not exist" is wrong.
   - The verifier also said true for both. Neither model judge caught this.
2. **#120 (pino eslint-plugin-n): own label revised from true to unclear.**
   - I changed it after reading the verifier's evidence: `eslint.config.js:33` configures `n/handle-callback-err`.
   - neostandard 0.13.0 ships eslint-plugin-n and eslint-plugin-promise as its own dependencies (npm registry), not as peers. So pino's own declarations of `-promise`, `-import` and `-node` (#121-#123) are not needed, and those three stay true.
3. **Commander comments verifier output contained two arrays** (the first, then a "Correction" and a full second array).
   - I used the corrected final array; the only change is #147, false to true.
   - Under the pre-registered failure rule this run should have been retried. The sensitivity figure is given above.
4. **Coverage script bug.** In the pre-registered `coverage.py`, a lazy regex read eslint rule names as a reason, so commander counted 0 suppressions. `coverage_v2.py` changes only that pattern. Figures below are v2; v1 gave 19/167 non-vendored.

## False positive patterns

**Docs:**
- #114 and #115: the model assumed tox env names must appear in envlist; tox builds factor combinations on demand.
- #109: `auto` counted as a 4th event loop implementation; it is only a selector.
- #116 (unclear): a tox env inside a worked example that first checks out an old release tag.

**Deadcode:**
- #119: the `semver` CLI is invoked in `inc-version.sh:26`, and the prompt counts scripts as uses.
- #120: the eslint config uses the plugin's rule namespace.

**Comments:**
- #139: "Stop accepting new connections" over `server.close()` explains what close means, so it is not a restatement.
- #133 and #137: noqa on intentional circular-import fixtures under a "Used by test_importer.py" comment.
- #159: a TODO carrying a project link.
- #161: "Standard Django pagination" in a demo view.

Docs and deadcode false positives come from claims about how tooling behaves (tox env resolution, a CLI called from a shell script, eslint plugin loading), not from misreading the code.

## Coverage of the comments run (grep denominator, v2)

| repo | reasonless suppressions caught (non-vendored) | vendored | TODO without ticket caught (non-vendored) | vendored |
|---|---|---|---|---|
| marshmallow | 0/55 | - | 3/3 | - |
| uvicorn | 14/106 | - | 2/2 | - |
| commander | 11/11 | - | 0/0 | - |
| pino | 9/12 | - | 10/10 | - |
| django-htmx | 0/0 | 0/7 | 0/0 | 0/2 |
| sphinx_rtd_theme | 0/0 | - | 3/3 | - |
| **total** | **34/184 = 0.18** | 0/7 | **18/18 = 1.00** | 0/2 |

**Overall:** TODO without ticket 18/18 (1.00). Reasonless suppressions 34/184 (0.18): JS 20/23 (0.87), Python 14/161 (0.09).

**Why the Python suppressions are missed:** two causes, both measured.

| suppression class | caught, in files where the model reported something | caught, in files with no finding |
|---|---|---|
| Python, coded (`# noqa: A002`, `# type: ignore[arg-type]`) | 4/37 | 0/97 |
| Python, bare (`# noqa`, `# type: ignore`) | 10/18 | 0/9 |
| JS, coded (`eslint-disable-next-line rule`) | 15/16 | 0/1 |
| JS, bare | 5/5 | 0/1 |

1. **Rule reading.** In files the model demonstrably read, it caught 4/37 coded Python suppressions but 10/18 bare ones, and 15/16 coded eslint directives.
   - It treats a Python error code as if it were the reason.
   - Example: marshmallow fields.py has findings at 381, 384, 2020 and 2090, yet every `noqa: A002` / `FBT001` in that file was missed.
   - Fix: prompt wording, saying "an error code alone is not a reason".
2. **Unread files.** Suppressions in files with no finding were caught 0/108.
   - Unique context written per comments run (cache_creation tokens) was: marshmallow 15.6k for 15.7k source lines, uvicorn 36k for 17.6k, pino 6.7k for 19.4k, django-htmx 15k for 18.5k.
   - A full read of these repos would need well over 100k tokens each, so most source files were never opened, despite "read every file in full".
   - In marshmallow only 3 of the 18 files that hold suppressions had any finding; in uvicorn 14 of 34.
   - Fix: chunking or file-list-driven runs.

Vendored htmx (django-htmx static): 0/7 suppressions and 0/2 TODOs. The prompt does not exempt vendored files.

**Coverage limits:**
- A suppression counts as reasoned in the denominator whenever the previous non-blank line is any comment, which flatters the model.
- The +-2 window lets one finding cover adjacent suppression lines.
- The grep denominator was not hand-labelled.
- 7 model suppression and TODO findings fall outside the denominator.

## Cost and time

| phase | runs | cost USD | summed wall s |
|---|---|---|---|
| audit | 18 | 3.65 | 449 |
| verifier | 14 | 0.50 | 91 |
| **total** | 32 | **4.14** | 540 |

The cap was $10, and the extension spent $4.14. H43b plus the extension cost $5.76 in total. The tox docs check and the npm registry lookup cost nothing.

## Verdict

- **Docs: underpowered (n=16 < 20); point estimate 0.75 strict, below the bar.**
  - Pooled with H43b it sits exactly at 0.80 (16/20). By distinct defect it is 0.73.
  - Not shown to be precise. The false positives are mostly wrong beliefs about tool behaviour, which neither model judge caught.
- **Deadcode: underpowered (n=8); point estimate 0.75, pooled 0.73 (n=11).**
  - Not shown to be precise. Yield on real repos is very low (4 of 6 repos had no findings).
- **Comments: passes at 0.88 (n=40 sample), 0.86 pooled (n=69). Precision holds; recall does not.**
  - Unticketed TODOs: 18/18 caught.
  - Reasonless suppressions: 34/184 caught (Python 9%), because files go unread and error codes are read as reasons.
- **Overall:** H43b's precision bar holds only for comments. Docs and deadcode stay undecided, with point estimates below 0.8. Ranked by fix value, the actionable findings are:
  1. the comments prompt does not get the model to read every file;
  2. Python error codes are treated as reasons;
  3. docs and deadcode findings need a tool-behaviour check that the model-on-model verifier does not provide.

## Limits

- One seed per repo-kind.
- The verifier saw the auditor's summary line, which can anchor it. It said true on 59 of 64. It missed both tox false positives (#114, #115) and caught #119 (the semver CLI). The two judges agreed on 55/64.
- Judge 1 is Claude Opus (me). No human labels.
- Three own labels were revised after the verifier or an extra docs check, all disclosed above. In each case the revision lowered or kept precision.

## Cleanup

All containers (audit-real-ext-*) were started with --rm and removed in a trap. `docker ps -a --filter name=audit-real-` is empty. The work copies are deleted. The clones in repos-ext/ are kept so the labels can be rechecked; 11 rejected candidate clones were deleted. Nothing was committed.
