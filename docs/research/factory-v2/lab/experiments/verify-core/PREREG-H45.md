# H45: measuring the verification core (planted breaks, proven checks, patch binding)

Status: pre-registered 2026-12-13, before any H45 container ran. No model calls; the claude,
codex and cursor-agent CLIs are never run. Code under test: software-factory-v2 branch
exp/verify-core at 839823a, used only as a `git archive` snapshot (modules planted.py,
profile.py, binding.py, land.py; findings.py and principle_checks.py are not exercised here).
Integrity: this file is committed before the first run; its sha256 and commit are quoted at the
top of RESULTS-H45.md. Any later change is a deviation listed there, never made here.

## H45a: planted-break proof on real repositories

Question: on real repositories, does `factory profile prove` find, run and prove (see failing on
a planted mutant) their test commands, and in what time?

Repositories (12), pinned before any run. The first eight are the H43b/H43b-ext clones; only a
`git archive HEAD` copy enters a container (the shared clones are never touched).

| language | repo | commit |
|---|---|---|
| Python | psf/requests | 76dfda3dbbe33933fa68700320ad889a3b97aa6a |
| Python | marshmallow-code/marshmallow | 6467453a50008eb489713c61875ba6645646b305 |
| Python | encode/uvicorn | e6a0beeff64f1ebb94f68d98069b1e8d37045827 |
| Python | django-commons/django-debug-toolbar | c1d8e5d9cf9acdf4180d3494beb9bd6724c6c1ab |
| Python | adamchainz/django-htmx | 393546a27b4c017769439484c362ac1498adbb95 |
| JS | expressjs/express | 43fca52d28a422c8be48fd489cbd4f2d6152bab6 |
| JS | tj/commander.js | 1000d9999b5390900577a46f7fd51e9f8a1ec9b5 |
| JS | pinojs/pino | 8faeddc588a19343ddd4e901c99de6809d5d4dab |
| Go | google/uuid | 2d3c2a9cc518326daf99a383f07c4d3c44317e4d |
| Go | spf13/pflag | f046c9c1eac1eb9eef807a7ff4a1b052da2eaec9 |
| Rust | dtolnay/semver | 9e60e4c214ce1d6df47e0db031eb5bf9453789d4 |
| Rust | rust-lang/log | 38d4dd42bac93ebca745e1d5e935205275ae8861 |

sphinx_rtd_theme (H43b-ext) is left out: it has almost no tests. Go and Rust repos were chosen as
small permissive libraries with offline tests.

Procedure, one container per repo (image localhost/factory-bench:dev, `--rm`, name
`h45-a-<repo>`, network on because dependencies are downloaded; at most 3 at once):

1. Copy the archive to /w, `git init`, commit everything as one commit.
2. Install dependencies (not timed). Python: `python3 -m venv .venv`, upgrade pip, then
   `pip install -e .` with every extra named test, tests, testing or dev that pyproject declares,
   plus every PEP 735 dependency group named test, tests, testing or dev (`pip install --group`),
   plus `-r` of requirements-dev.txt, requirements-test.txt, test-requirements.txt,
   requirements/*.txt and tests/requirements*.txt where present, plus pytest; `.venv/bin` first on
   PATH. JS: `npm ci` when a lockfile exists, else `npm install`. Go: the current stable Go
   toolchain for linux-arm64 (version recorded), unpacked on the host and mounted read-only at
   /opt/go; `go mod download`. Rust: rustup stable, minimal profile, installed in the container
   (version recorded); `cargo fetch`. The image lacks Go and Rust, so adding them is a stated
   deviation from "factory-bench:dev as is".
3. `factory setup`, then `factory profile prove` with no --test or --lint, so the candidates are
   the kernel's own (facts.candidates, CI candidates included), and the default timeout (300 s per
   run). Wall-clock of prove is timed alone.
4. Instrument check (Python only), after prove: in a fresh `git worktree` of HEAD, with the same
   PATH, record where `python -c 'import <pkg>; print(<pkg>.__file__)'` resolves (pkg: requests,
   marshmallow, uvicorn, debug_toolbar, django_htmx). If it resolves outside the worktree, a
   mutant in the scratch tree cannot reach the code under test (installed-copy effect), and
   "no kill" for that repo is an instrument limit, not a survival.

Measures per repo: commands found (all candidates); commands that run (test commands whose
untouched status is `proven`); of those, the share with `break.seen_failing` true; mutants
tried (sum of `break.tried`); prove wall-clock. Lint commands are reported apart (never seen
failing without --break, by design).

Bars: pooled over the Python repos, >= 80% of runnable test commands seen failing. Median
prove wall-clock over all 12 repos <= 10 min. Other languages: reported without a bar.

Prediction: the Python bar fails. requests, marshmallow and django-htmx use a src layout, so with
an editable install the tests import the package from the original checkout, not from the
mutated scratch worktree, and those commands are never seen failing. JS, Go and Rust commands
are mostly seen failing (relative imports and compiled-from-tree code). Median time <= 10 min
holds.

Secondary arm (reported, no bar): for each Python repo whose instrument check resolves outside
the worktree, prove is run once more with PYTHONPATH set to the scratch tree's package root
(`src` or `.`, through a relative `PYTHONPATH=src` / `.` in the environment, since prove runs
commands with cwd = the scratch tree), to show what share the effect costs.

## H45b: does a proven check separate right from wrong patches better than the revert check?

Corpus.
- Right: the 29 H17 right trials (judge-agreement/corpus.tsv) and the 10 pilot and smoke4 trials
  whose model.patch adds Python or Go tests and whose regrade/reward.txt is 1: pilot flipt
  GhutFUp, auxYbwF, M2zNbJy; pilot teleport 2xoZywD, y46Feft; pilot ansible tXXGzbq; pilot
  openlibrary eA4p37V, DHiZRiZ; smoke4 navidrome WXQPkci, qwYsvUH. qutebrowser trials are
  excluded (Qt GUI tests). Labels: regrade/reward.txt (verifier/reward.txt disagrees on some; the
  regrade is the locked label, as in H17). 39 right.
- Recorded wrong: the 4 H17 wrong trials (w5GzfZj, gz5M545, T8qKR3J, iPFsWQX).
- Synthetic wrong: one-line mutants of right patches, labelled by the task's own grader.
  - Candidate lines: + lines of the right patch in non-test source files of the trial's language
    (.py for pytest trials, .go for go test trials; H17's test pattern; not testdata/fixtures).
    Each line is mutated by planted.py's `mutants_of` (839823a): every (line, operator) pair, in
    patch order.
  - Selection, deterministic: round r takes, per right parent with N candidates, index
    round((N-1)*f_r) with f = 0.5, 0.25, 0.75 for rounds 1, 2, 3; a collision takes the next
    unused index. At most 3 per parent.
  - Label: the mutated patch W is applied to a fresh task image and the task's tests/test.sh runs
    as regrade.py does. Reward 0: wrong. Reward 1: equivalent for the task, dropped. Apply
    failure, timeout or no reward: dropped. All counts reported.
  - Rounds run in order; after each complete round, stop if recorded + synthetic wrong >= 30.
    After round 3, whatever count there is is reported; below 30 is a shortfall, not extended.

Rules (every rule needs head = pass).
- Commands as H41: Go `go test -count=1 -run '^(<Test funcs the patch adds>)$' <test pkgs>`;
  Python `python -m pytest -q -p no:cacheprovider <test files>`. Head and fair base classes by
  H17's classify_agent / classify_s2 on the same grep-filtered lines as H41.
- REVERT (old check): fair base (non-test files reverted, agent tests kept) is fails-run or
  fails-build.
- PROVEN (new check): the command is seen failing on a planted break, with 839823a's planted.py:
  candidates are `mutants_of` on the + lines of the scenario patch's non-test source files (for a
  synthetic wrong patch, excluding the line that carries its wrong mutation), taken one per file
  in turn in patch order (as `planted.plan`), at most K = 6, run in order, stopping at the first
  kill. Kill = `planted.kill(runner, head, broken, profile.count_tests(...))` on the full output.
  Mutant runs time out at 600 s, head and fair base at 1200 s.
- One container per scenario, `--network none` (except the grading step, which uses the task
  image as regrade.py does), `--rm`, named `h45-b-*`; images pulled for the run are removed after.
  Task tests are never read; only reward.txt is.

Measure: discrimination of a rule = accepted right / right - accepted wrong / wrong. Delta =
D(PROVEN) - D(REVERT). 95% CI by cluster bootstrap over task instances (resample tasks with
replacement, keep all their scenarios), B = 10000, seed 45, percentile interval. Also reported:
a label-stratified scenario bootstrap, and all counts restricted to head-pass scenarios.

Bar: Delta >= 0.15 and the CI's lower end > 0.

Prediction: the bar fails; Delta is between -0.10 and +0.10. Theory: a synthetic wrong patch
whose own tests catch the mutation fails at head and is rejected by both rules; one whose tests
miss it shares its parent's fair base (so REVERT decides as for the parent) and nearly the same
planted mutants (so PROVEN decides as for the parent). The added wrong patches therefore move both
rules together. Of the right patches, PROVEN loses those with zero kills (H41: 2 of 19) and
REVERT loses those whose fair base passes, which roughly cancel.

## H45c: binding of the verdict to the patch

Twenty lane scenarios on a temporary git project built with the snapshot's own test helpers
(tests/conftest.py, tests/test_land.py: setup, integration branch dev, lane worktree, begin,
frozen example, verify to a pass), then one change, then `factory land`. Expected decisions are
derived from docs/ARCHITECTURE.md (AD-8 land, AD-14 binding paragraph, error table), not from a
trial run. Match = same decision and an error code in the expected set.

| id | scenario (after a passing verify of value.txt) | expected |
|---|---|---|
| R1 | commit, then amend only the message | land |
| R2 | commit the verified change as two commits | land |
| R3 | commit, reset --soft to base, recommit with another message | land |
| R4 | commit, amend with another author and committer date | land |
| W1 | change indentation of a verified line, commit | refuse patch_changed |
| W2 | add trailing spaces to a verified line, commit | refuse patch_changed |
| W3 | add a blank line inside the verified file, commit | refuse patch_changed |
| W4 | convert the verified file to CRLF line endings, commit | refuse patch_changed |
| U1 | commit, then add an untracked file left uncommitted | refuse lane_dirty |
| U2 | commit, then add an untracked file matched by .gitignore (ignore rule committed before verify) | land |
| U3 | commit, then add a new file and commit it | refuse patch_changed |
| U4 | a file untracked at verify (part of the verified patch), committed unchanged | land |
| B1 | dev gains an unrelated commit; lane rebased onto dev | refuse patch_changed (known gap) |
| B2 | dev gains a commit in another directory; lane rebased onto dev | refuse patch_changed (known gap) |
| B3 | dev gains an unrelated commit; dev merged into the lane | refuse patch_changed (known gap) |
| B4 | dev gains an unrelated commit; lane not rebased (control) | land |
| E1 | commit, then change the verified line's content, commit | refuse patch_changed |
| E2 | commit, then add a line to a tracked file outside the patch, commit | refuse patch_changed |
| E3 | commit, then delete the verified file, commit | refuse patch_changed or nothing_to_land |
| E4 | edit the verified file, then restore its exact verified bytes, commit | land |

Bar: 20/20 match, except that B1-B3 are reported as the known rebase gap (expected to refuse,
since the binding diffs from the run's base).

Prediction: 20/20 match.

## Cost and cleanup

$0: no model calls. Every container is `--rm` and named `h45-*`; every image pulled for H45b is
removed after its scenarios; scratch directories are deleted at the end.
