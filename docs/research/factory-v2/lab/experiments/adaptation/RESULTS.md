# H24 results: hash-bound verification recipes detect their own staleness

Run 2026-12-11 against HYPOTHESIS.md (commit ca3d4c6). The pre-run checks are in [PRECHECK.md](PRECHECK.md), the harness is [replay.py](replay.py) with its tests in [test_replay.py](test_replay.py), and each commit's row is in `raw/<repo>.jsonl`.

**This run is partial.** The Python repos (click, attrs) were replayed in full, 199 commits each. The JS repos (ky, axios) were proved at commit 0 only and **not run**. At the measured commit-0 cost, the JS replay would have taken about 6 hours of wall time. axios's unit run alone takes about 105 s of test time per commit, which is roughly 6 hours over 199 commits however the jobs are scheduled. ky took 48 s, including a 36 s cold-cache install. That is over the 3-hour budget, so the task's fallback applied: run the Python repos first, report partial results, and mark the JS repos not run.

## Verdict

| Prediction | Result | Status |
| --- | --- | --- |
| Pooled recall >= 0.90 | **0 break onsets** in 398 replayed commits (click 0, attrs 0), so recall is 0/0 | **inconclusive**: fewer than 5 onsets; ky and axios not run, so the extension list was not reached |
| False-flag rate <= 0.10 in every repo | click **39/199 = 0.196**, attrs **94/199 = 0.472** | **falsified**: above 0.10 in both completed repos |

Falsification reading: HYPOTHESIS.md falsifies the hypothesis if "the false-flag rate is > 0.10 in any repo". Two repos are complete and both exceed 0.10, so running ky and axios cannot undo this. The file also says the result is "Inconclusive, not supported" with fewer than 5 pooled onsets. It does not say whether that clause takes precedence over a clean falsification of the false-flag prediction. I report both: **the false-flag prediction is falsified, and the recall prediction is untested (0 onsets).** Which overall label applies is for the lab lead to decide.

## Per-repo numbers (primary: full bound set)

| Measure | click | attrs | ky | axios |
| --- | --- | --- | --- | --- |
| Commits replayed | 199 | 199 | not run | not run |
| Env-unbuildable (excluded) | 0 | 0 | — | — |
| Install retries used | 0 | 0 | — | — |
| Non-excluded commits | 199 | 199 | — | — |
| Break onsets (current recipe) | 0 | 0 | — | — |
| Onsets flagged | 0/0 | 0/0 | — | — |
| Flags (= re-proves per 199) | 39 | 94 | — | — |
| Flagged and Working (false flags) | 39 | 94 | — | — |
| **False-flag rate** | **0.196** | **0.472** | — | — |
| Flagged while already Broken | 0 | 0 | — | — |
| 1 - precision | 1.00 | 1.00 | — | — |
| Re-proves that came out Broken | 0 | 0 | — | — |
| Commits where the current recipe was Broken | 0 | 0 | — | — |
| Onset re-runs (flaky-collection check) | 0 | 0 | — | — |
| Commit-0 prove | Working (739 passed) | Working (1351 passed) | Working (41 counted, 39 failed browser tests) | Working (880 tests, 8 failed) |

Cross-check: a separate script that applies the bound globs to each commit's first-parent diff counts 39 (click) and 94 (attrs) commits touching a bound path, and 31 and 72 at root level. These match the harness flags exactly. They should match: the recipe never changed and every flag re-proves, so a commit is flagged exactly when it touches a bound path.

Pooled over the two run repos: 0 onsets, and 133 flags out of 398 commits, a false-flag rate of 0.334.

The regenerated recipe never changed in either range. It stayed `python -m pytest -q` at all 200 commits of both repos, so every re-prove ran the same command as before, and every re-prove passed. Exit codes of the current recipe: click exited 0 at 115 runs and 1 at 85; attrs exited 0 at all 200. No other code appeared. In click's exit-1 runs, tests ran every time, so they are Working, not breaks. What the logs show:

- Commits 11–39: 1 to 4 `test_echo_via_pager[...]` cases fail (`assert 'test' == ''`), and the failing set varies from commit to commit.
- Commit 82: 4 `flag_value` option and prompt tests fail.
- Commits 124 to 199: setup ERRORs in `tests/test_utils.py`, from a `ResourceWarning: unclosed file` that click's `filterwarnings = error` turns into an error. Commit 199, for example, shows `24 failed, 2604 passed`.

These logs do not show whether any of these failures are specific to the container.

## Onset cause breakdown

There were no onsets, so there is no cause breakdown. No commit in either Python range left the current recipe Broken, after a flag or otherwise.

## What the flags were (full bound set)

Each flagged commit is grouped by which bound files changed since the last proven state:

- **click** (39 flags): `pyproject.toml + uv.lock` 15, workflows only 8, `pyproject.toml` + workflows 6, `pyproject.toml` only 5, `uv.lock` + workflows 3, `uv.lock` only 1, all three 1. 11 of the 39 flagged commits also touched `src/`.
- **attrs** (94 flags): workflows only 22, `uv.lock` + workflows 17, `pyproject.toml` only 14, `tox.ini` only 12, `uv.lock` only 5, and 24 mixed combinations (`tox.ini`, `pyproject.toml`, `uv.lock`, workflows, and `conftest.py` twice). 5 of the 94 also touched `src/`.

In attrs, the commits that change only workflows are maintainer CI edits: codspeed benchmark setup, `uv` in CI, and action updates. Each one is a flag under the full bound set.

## Root-only secondary (pre-registered)

Root-only binds only files at the repo root. Workflows live under `.github/workflows/`, so this variant drops them, and it also drops nested files such as `tests/conftest.py`.

| Measure | click | attrs |
| --- | --- | --- |
| Flags (= re-proves) | 31 | 72 |
| False-flag rate | **0.156** | **0.362** |
| Break onsets / flagged | 0 / 0 | 0 / 0 |

Dropping workflows and nested files removes 8 of click's 39 flags and 22 of attrs' 94. Both repos stay above 0.10, because the remaining flags come from routine `pyproject.toml`, `uv.lock` and `tox.ini` edits: version bumps, dependency updates and tox environment changes.

## No-refresh baseline (commit-0 command, never regenerated)

| Repo | Commits where the commit-0 command is Broken | Baseline onsets |
| --- | --- | --- |
| click | 0/199 (0.000) | 0 |
| attrs | 0/199 (0.000) | 0 |
| ky, axios | not run | not run |

A never-refreshed `python -m pytest -q` would have been runnable at every commit of both Python ranges. Here the hash binding re-proved 39 and 94 times and caught nothing, because there was nothing to catch.

## Env-unbuildable counts

click 0 and attrs 0, with 0 install retries and 0 infrastructure failures. Both ranges have a `uv.lock` at every commit, so `uv sync --frozen` was used throughout and the `--exclude-newer` path never ran. The 10-percent inconclusive threshold is not hit.

## Deviations and interpretations

1. **JS repos not run** because of the time budget (see above). Their commit-0 proves were run (PRECHECK.md section 6), and each `raw/ky.jsonl` and `raw/axios.jsonl` holds only that row 0. The extension list (itsdangerous, chalk, blinker, execa) was not started: the rule adds repos only after the four registered repos give fewer than 5 onsets, and two of the four did not run.
2. **attrs end commit does not match the range rule.** The registered end, `5079a77`, has committer date 2026-12-01T09:25:48Z, which is not before 2026-12-01. By the rule, the last first-parent commit before that date is `af29c2a`, so the range is shifted one commit later. The registered SHAs were used unchanged, because the table fixes them and the task said not to change the repo list.
3. **Status at a flagged commit** is the status of the recipe proven before the flag (the one a non-refreshing factory would have run). After a re-prove, the "previous" status for onset detection is the re-prove result. This is the only reading under which "onsets flagged at the onset commit" is measurable. It made no difference here, since the recipe string never changed.
4. **Root-only drops all workflows**, since they are not root-level files. HYPOTHESIS.md says root-only should show the effect of "non-test workflows", so this reading counts all workflows as part of that effect.
5. **Group selection:** `uv sync --frozen --python 3.12 --no-default-groups` plus `--group`/`--extra` for test, tests, testing and dev, where present. Without `--no-default-groups`, click's `tool.uv.default-groups` would also install typing and pre-commit tools (PRECHECK.md section 2).
6. **Harness environment:** `CI=true`, `--cpus 4`, `--memory 6g`, current uv 0.9.30 and npm 10.9.9 (not date-pinned tool versions), CPython 3.12.12. Each container runs `git clone --shared` from a read-only host clone and checks out the commit, so hatch-vcs (attrs) can read git metadata.
7. **npm root `prepare` carve-out (JS only, unused):** `replay.py` would have treated an install whose only failure was the root package's own `prepare` script as env-built and marked the row `prepare_failed`. The rule was to report it apart from env-unbuildable. It never fired, because no JS commit was replayed.
8. **Test counts are lower bounds for AVA.** AVA prints no passed count when some tests fail. Counts only decide zero versus nonzero.
9. The pre-run checks were recorded in PRECHECK.md, as the task asked, not appended to HYPOTHESIS.md, which is unchanged.

## What this says about H24

On two mature, single-package Python libraries, the hash-bound rule fires on 20 to 47 percent of commits, and in 398 commits it never had a real break to catch. Most of the cost comes from routine `pyproject.toml`, `uv.lock`, `tox.ini` and workflow edits. Restricting to root-level files cuts it by about a fifth, which is not enough to reach 10 percent. Recall is untested: these ranges had no recipe breaks at all. The JS repos were not run. In ky the `test` script gained a `tsc --project tsconfig.test.json` type-check step and `engines` moved to Node >=22 within the range, but the regenerated recipe stays `npm run build && npx ava`, which the host-side survey showed.


## Lab lead reading (added before commit)

- Label: **falsified** on the false-flag prediction, which the pre-registration falsifies on its own
  ("> 0.10 in any repo") and which no further repo can undo. Recall is **untested**: 0 onsets.
- Finding: in 398 commits of two mature libraries the recipe never broke, while hash binding would
  have re-run the full suite on 20% (click) and 47% (attrs) of commits. Eager re-proving on file
  hashes costs far more than the staleness it guards against, at least in repos like these.
- Design consequence: detect staleness when the recipe is used, not when its inputs change. Verify
  already runs the command on every change, and H8 makes "cannot start" or "no tests collected" a
  failure; re-prove on that signal only. This costs nothing on the 398 commits seen here. It is a
  proposal to test, not a result.
- Limits: two Python libraries only; JS repos not run; application repos with heavier setup (the
  SWE-bench Pro images of H16) are the likelier place for breaks. The attrs end commit
  (5079a77, committed 2026-12-01T09:25Z) misses the "before 2026-12-01" range rule by one commit; it
  was used as registered, which cannot change a 0-onset, 0.472 result.
