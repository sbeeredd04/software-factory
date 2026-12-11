# H24: hash-bound verification recipes detect their own staleness

Status: pre-registered 2026-12-11, before any replay. No old commit has been checked out or tested.
Drafted by a subagent; ground truth re-based by the lab lead before commit (see Re-prove).

## Theory

A verification recipe proven once (H16) is only proven for the commit it ran on. The recipe can only stop working when something it depends on changes: the runner config, the declared dependencies, the toolchain pins, or the test layout. If the recipe is bound to sha256 hashes of those files, a hash change is a cheap signal to re-prove. Prediction: the signal catches nearly all recipe breaks, and costs few wasted re-proves.

## Scope

Tier 0, model-free, detection only. It tests the hash-binding rule for the verification recipe, not the feature map, principles digest or permission profile, and not whether a regenerated recipe is any good.

## Repos and ranges (fixed now, chosen by criteria only)

Criteria: public, active (200 first-parent commits within roughly 18 months), CI workflows in `.github/workflows/`, a pure-Python or pure-JS build with no compiled extensions, one plain test runner. Excluded on those criteria after a look at the layout: node-fs-extra (200 commits reach back to 2017), ofetch (200 commits reach back to 2023).

| Repo | Branch | Commit 0 (oldest) | End commit | Commit-0 recipe |
| --- | --- | --- | --- | --- |
| pallets/click | main | 505e48531d5db8332550a371c598a6edc753ebce (2025-05-26) | 08b803cf32ceb2ae6a772c62d5da42757a897d44 (2026-11-16) | `python -m pytest -q` |
| python-attrs/attrs | main | 874aaf8e826a6cfd541210603f26deb69a3d5e73 (2025-07-29) | 5079a77d5e4a6ba394611f54aee3be649ef41837 (2026-12-01) | `python -m pytest -q` |
| sindresorhus/ky | main | 5fc5bfb859b9d2c87ce5c8bcb398f7be39761ccb (2025-10-13) | 3541888878c4d303a8bc2ad61815f4e048f55a5d (2026-10-09) | `npm run build && npx ava` |
| axios/axios | v1.x | e64bcf9c5af231d6f37d8389b1e57ded314fff86 (2026-06-17) | 7c281d8f7a054a5a1527a50cbe444e217599274a (2026-11-30) | `npx vitest run --project unit` |

- End = the last first-parent commit of the default branch with a committer date before 2026-12-01, as of 2026-12-11. Range = `git rev-list --first-parent -n 200 <end>`, checked to be contiguous: its oldest entry is commit 0. Commit 0 is the prove point; commits 1 to 199 are replayed, so the denominator is 199 per repo and 796 pooled.
- What was inspected to choose: top-level layout, first-parent counts, runner config at commit 0, and the package.json scripts of ky and axios at both ends. Nothing else.
- Recipe rule: the repo's own test runner from its runner config or `test` script at commit 0, with lint, format and type-check steps stripped (ky's `xo` would otherwise make a lint failure look like a collection failure), keeping build steps the tests need. For axios the `unit` project is used because the other projects need a browser download; that choice is fixed here.
- If the commit-0 prove fails (H16 rule: exit 0, or nonzero with at least one test run), the repo is replaced by the reserve of the same language, in order: pallets/itsdangerous (Python), chalk/chalk (JS). Reserves were not inspected; their range uses the same rule.

## Bound-file rule

The bound set is re-evaluated at every commit from these globs, at any depth, excluding `node_modules/`, `docs/` and `examples/`:

- Python: `pyproject.toml`, `setup.py`, `setup.cfg`, `tox.ini`, `noxfile.py`, `pytest.ini`, `conftest.py`, `requirements*.txt`, `requirements/**`, `uv.lock`, `poetry.lock`, `Pipfile`, `Pipfile.lock`, `.python-version`.
- JS: `package.json`, `package-lock.json`, `npm-shrinkwrap.json`, `yarn.lock`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `.npmrc`, `.nvmrc`, `.node-version`, `tsconfig*.json`, `vitest.config.*`, `vitest.workspace.*`, `jest.config.*`, `ava.config.*`, `.mocharc*`, `babel.config.*`, `.babelrc*`.
- Both: every file under `.github/workflows/` (all workflows, not only the test one).
- Any path named literally in the recipe command.

The binding is one sha256 over the sorted list of (path, file sha256). A matching file added, deleted or renamed counts as a change.

Secondary, also pre-registered: the same analysis with root-level files only, to measure how many false flags the nested lockfiles (axios has five) and non-test workflows cause.

## Environment rule

- At every commit, build a clean env from that commit's own declared deps, so the env is never stale and only the commit-0 command is.
- Python: CPython 3.12 for both repos (inside both repos' `requires-python` at commit 0). Install the project plus the dependency groups or extras named `test`, `tests`, `testing` or `dev`. Use the lockfile with uv when present (`uv sync --frozen`); otherwise pin resolution to the commit's committer date (`uv --exclude-newer`).
- JS: Node 22 LTS unless `.nvmrc` or `engines` at that commit excludes it, then the lowest allowed LTS. `npm ci` when a lockfile exists; otherwise `npm install --before=<committer date>` (ky has no lockfile).
- Verify before the run: the pytest exit-code meanings, `uv sync --frozen` with group selection, the uv and npm date-pin flags, and the ava and vitest output and exit code when no test file is found. Each is checked against current docs and on commit 0 only; record the result here before replay.
- Fresh container per commit, one shared package cache, a 15-minute cap on install and on the command.

## Labels

- **Env-unbuildable**: the install fails (network, yanked package, resolver error). Excluded from all rates and counted. Retried once.
- **Broken**: env built, and the commit-0 command exits 126 or 127, hits a missing script, has pytest exit code 2, 3, 4 or 5 (interrupted, internal error, usage error, no tests collected), reports zero tests run, reports an import or collection error before any test runs, or hits the 15-minute cap before any test has run. A slow suite that is already running tests is Working. Test failures with at least one test run are not breaks, so flaky tests cannot create one.
- **Working**: otherwise.
- **Break onset**: commit i is Broken and the last non-excluded commit before it was Working. Persistent broken stretches count once, at onset.
- **Flagged**: the bound-set hash at commit i differs from the hash at the last proven state. A flag that falls on an env-unbuildable commit carries to the next buildable commit, with no state reset.

Re-prove: on a flag, the recipe is regenerated mechanically by the recipe rule above from commit i's own runner config and scripts, then run, and the proven state (recipe and hashes) is reset to commit i whether the run passes or fails. Ground truth at every commit is the currently proven recipe: the one a factory that follows this policy would run there. A break onset is a commit where that recipe is Broken and was Working at the previous non-excluded commit. This is the question that matters in use: would the factory have run a stale recipe without knowing it.

Secondary, also pre-registered: the commit-0 command, never regenerated, labelled at every commit. It caps at about one onset per repo, so it is reported for the no-refresh baseline only.

A break whose cause is outside the bound set (for example, tests moved to a new directory, or a source import error) is a real miss and is counted. Each onset is tagged with the commit's changed paths for a cause breakdown.

## Measures

- **Recall** = onsets flagged at the onset commit / all onsets, pooled across repos, plus per repo.
- **False-flag rate (primary)** = commits flagged and Working / all non-excluded replayed commits, per repo.
- Secondary: flagged-while-already-Broken commits (reported apart, not counted as false), 1 - precision (flagged and Working / flagged), and re-proves per 199 commits per repo.
- **No-refresh baseline**: the fraction of non-excluded commits where the commit-0 recipe is Broken, which is how often a never-refreshed recipe would give an unrunnable verdict.
- Counts of env-unbuildable commits per repo.

## Prediction

- Recall >= 0.90 pooled.
- False-flag rate <= 0.10 per repo (at most about 20 wasted re-proves per 199 commits).

## Falsified if

- Pooled recall < 0.90; or
- the false-flag rate is > 0.10 in any repo.

Inconclusive, not supported, if:

- fewer than 5 break onsets pooled after extension. If the four repos give fewer than 5, add repos by the same criteria and the same range rule, alternating Python and JS, in this fixed order, until 5 onsets or 8 repos: pallets/itsdangerous, chalk/chalk, pallets/blinker, sindresorhus/execa. Reserves used for a failed prove are skipped in this list; or
- more than 10 percent of commits in any repo are env-unbuildable; or
- a repo cannot be replaced after a failed commit-0 prove.

## Known threats

- **Environment drift**: date-pinned installs still drift where the registry or index changed after the commit date (yanked versions, deleted packages). Lockfile repos are less exposed than ky.
- **Network**: install failures are labelled env-unbuildable, not broken. Playwright and browser downloads (ky, axios browser projects) are a further network dependency.
- **Flaky tests**: excluded by the break definition. A flaky collection, such as a network fixture at import time, would still look like a break; such onsets are re-run once and dropped if they do not reproduce.
- **Toolchain pin**: a fixed Python 3.12 or Node 22 can break a commit that the repo's own CI runs on another version. This is reported, not hidden.
- **Selection**: four mature libraries with clean configs may change test infra less than application repos. The result does not generalize to monorepos.
- **Workflows bound broadly**: this inflates false flags by design; the root-only secondary shows the size of the effect.
