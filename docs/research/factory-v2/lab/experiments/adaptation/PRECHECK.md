# H24 pre-run checks

Done 2026-12-11, before any commit after commit 0 was replayed. Docs were read through Context7 (current docs); every behaviour the label rule relies on was also run on commit 0 in a throwaway container (`docker run --rm`, shared cache volume `h24-cache`). Nothing in HYPOTHESIS.md was changed.

Toolchain used: image `ghcr.io/astral-sh/uv:python3.12-bookworm` (uv 0.9.30, CPython 3.12.12, git 2.39.5) and `node:22-bookworm` (Node 22.24.0, npm 10.9.9). These are the current releases, not tools pinned to each commit's date.

## 1. pytest exit codes

Source: https://docs.pytest.org/en/stable/reference/exit-codes.html and `pytest.ExitCode` (https://docs.pytest.org/en/stable/_modules/_pytest/config.html). The codes are 0 (all passed), 1 (some tests failed), 2 (interrupted), 3 (internal error), 4 (usage error, including a conftest.py that fails to import), 5 (no tests collected) and 6 (too many warnings, `--max-warnings`).

The docs describe 2 as "interrupted by the user". They do not say that a collection error gives 2, so it was tested on pallets/click commit 0 (`python -m pytest -q`, pytest 8.3.5):

| Case | Exit | Last line |
| --- | --- | --- |
| normal run | 0 | `739 passed, 21 skipped, 1 xfailed in 0.54s` |
| path that does not exist | 4 | `no tests ran in 0.00s` |
| `-k` matches nothing | 5 | `761 deselected in 0.05s` |
| test module with a failing import | 2 | `Interrupted: 1 error during collection` / `1 error in 0.07s` |
| conftest.py with a failing import | 4 | the ModuleNotFoundError traceback |
| `tests/` moved away (testpaths finds nothing) | 1 | PytestConfigWarning raised as an error by click's `filterwarnings = error`; no tests ran |

So exit codes 2, 4 and 5 do cover the collection-error cases. The last row shows why the "zero tests run" clause is needed as well: a break can exit 1 with no tests run. The harness counts tests from the final pytest summary line (passed + failed + xfailed + xpassed). A run counting 0 is Broken whatever its exit code.

## 2. `uv sync --frozen` with group selection

Source: https://docs.astral.sh/uv/concepts/projects/sync/, https://docs.astral.sh/uv/concepts/projects/dependencies/ and https://docs.astral.sh/uv/reference/cli/. `dev` is a default group, and `tool.uv.default-groups` changes the defaults. `--no-default-groups` turns the defaults off, and specific groups can still be added with `--group <name>`. `--extra <name>` selects optional-dependency extras.

Click sets `default-groups = ["dev", "pre-commit", "tests", "typing"]`. A plain `uv sync` would therefore also install mypy, pyright and pre-commit, which the hypothesis does not name. The harness runs `uv sync --frozen --python 3.12 --no-default-groups`, then adds `--group X` or `--extra X` for each X in test, tests, testing and dev that the commit's pyproject.toml defines. On click commit 0 this gave `--group tests --group dev` and installed pytest 8.3.5, ruff, tox and click from `file:///w`, and no mypy, pyright or pre-commit. It gave the same flags on attrs commit 0, where 13 packages were installed, including attrs from `file:///w` and pytest 8.4.1. Every one of the 200 commits in both ranges has a `uv.lock`, so the `--exclude-newer` path is never used for click or attrs.

## 3. Date-pin flags

- uv: `--exclude-newer <date>` limits candidates to distributions uploaded before the date. It accepts RFC 3339 timestamps or local dates (https://docs.astral.sh/uv/reference/cli/, https://docs.astral.sh/uv/concepts/resolution/). Tested: `uv pip compile --exclude-newer 2024-01-01T00:00:00Z` on `pytest` resolved to pytest 7.4.4. This ran under click's venv `uv` 0.7.3 (see section 7), not the image's 0.9.30. The flag is in the current 0.9.x docs cited above.
- npm: `--before=<date>` makes `npm install` rebuild the tree using only versions available on or before the date. It errors if no version fits, and a dist-tag falls back to the newest version at or before the date. Source: the `before` definition in npm/cli `workspaces/config/lib/definitions/definitions.js`, which is listed in `npm install`'s params. Tested: `npm install --before=2024-01-01 typescript` installed typescript 5.3.3. ky has no lockfile and its `.npmrc` has `package-lock=false`. Its commit-0 env, built with `npm install --before=2025-10-13T14:43:50+09:00`, added 671 packages. `--before` is not used with `npm ci`, because `npm ci` installs the lockfile exactly.

## 4. AVA output and exit code with no test files

The Context7 AVA docs (https://github.com/avajs/ava/blob/main/docs/05-command-line.md and docs/06-configuration.md) give the default file globs, but **the docs do not say what happens when no files are found**. It was tested on ky commit 0 (ava 5.x via `npm run build && npx ava`):

| Case | Exit | Output |
| --- | --- | --- |
| normal run | 1 | `39 tests failed`, `2 known failures`. 149 tests passed (`✔` lines); the failures are the playwright browser tests, which have no installed browsers. When some tests fail, AVA prints no passed count. |
| `test/` moved away | 1 | `✘ Couldn’t find any files to test` |
| the only file has a failing import | 1 | `✘ test/zz-h24.ts exited with a non-zero exit code: 1`, `1 uncaught exception`, no test counts |
| file filter matches nothing | 1 | lists the unmatched pattern, no test counts |

AVA exits 1 both for test failures and for "nothing ran", so the exit code alone cannot tell a failing suite from a break. The harness counts `N test(s) passed`, `N test(s) failed` and `N known failure(s)` from the AVA summary. A run counting 0 is Broken. Commit 0 counts 41 (39 failed + 2 known failures), which makes it Working under the H16 rule (nonzero exit, at least one test run).

## 5. Vitest output and exit code with no test files

Source: Vitest `packages/vitest/src/node/test-run.ts` and `cli/cli-api.ts` (via Context7). When no test modules are found, `hasFailed` returns `!passWithNoTests` (default false), so the exit code is 1. `--project <name>` filters projects and accepts wildcards (https://github.com/vitest-dev/vitest/blob/main/docs/guide/cli-generated.md). Tested on axios commit 0 (vitest 4.1.8):

| Case | Exit | Output |
| --- | --- | --- |
| `--project unit tests/unit/utils` | 0 | `Test Files 11 passed (11)`, `Tests 71 passed (71)` |
| `tests/unit` moved away | 1 | the "no test files" report with the unit project's include and exclude globs |
| the only file has a failing import | 1 | `Error: Cannot find module ...`, `Test Files 1 failed (1)`, `Tests no tests` |
| unknown project name | 1 | — |

The harness reads only the `Tests` summary line for vitest, because `Test Files 1 failed` would otherwise look like a run test. `Tests no tests` counts 0 and is Broken.

## 6. Commit-0 proves (H16 rule)

| Repo | Recipe (regenerated by the harness, equal to the registered one) | Result | Time |
| --- | --- | --- | --- |
| click | `python -m pytest -q` | exit 0, `739 passed, 21 skipped, 1 xfailed` | 3 s |
| attrs | `python -m pytest -q` | exit 0, `1351 passed, 7 skipped, 1 xfailed` | 7 s |
| ky | `npm run build && npx ava` | exit 1, 39 failed (browser tests, no browsers) + 2 known failures, 149 passed | 48 s |
| axios | `npx vitest run --project unit` | exit 1, `Tests 8 failed / 872 passed (880)` (network tests) | 110 s |

All four proves pass, so no reserve is used.

## 7. Notes for the run

- Each commit's container runs `git clone --shared` from the read-only host clone into `/w` and checks out the commit. A full git checkout is needed because attrs builds its version with hatch-vcs.
- Containers run with `CI=true`, `--cpus 4` and `--memory 6g`, and at most 2 at a time.
- On click and attrs, the dev group puts its own `uv` (0.7.3) into `.venv/bin`. This does not affect the install, which runs before `.venv/bin` is put on PATH.
