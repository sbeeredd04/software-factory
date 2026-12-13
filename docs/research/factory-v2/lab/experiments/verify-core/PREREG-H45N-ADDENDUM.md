# H45n addendum: primary arm on the fixed verify-core commit

Status: committed 2026-12-13, after [PREREG-H45N.md](PREREG-H45N.md) and before any H45n
container ran. No rule outcome on any H45n scenario has been seen. This addendum changes the code
under test and the mutant generator. Everything not named here stands as pre-registered.

## Arms

- **Primary arm: exp/verify-core 9295496.** This commit fixes the H45a defects:
  - mutants only on executable code (code_rows.py);
  - collection and import crashes, and any pytest exit but 1, are invalid rather than kills;
  - no mutants in config, example, docs or benchmark files;
  - the mocha count regex;
  - planting in the real checkout through the fair-base journal.

  The bar in PREREG-H45N.md applies to this arm only.
- **Secondary arm: 839823a, no bar.** Its mutants and kill rule are exactly as in PREREG-H45N.md.
  It costs no image pulls: both arms run in the same container on the local image, sharing the
  head, label-check and fair-base runs. Its crash-as-invalid sensitivity analysis stays as
  pre-registered.

## Mutant generator for the primary arm

839823a's generator was called one added line at a time, so the code-only filter could not see a
multi-line docstring or string around the line. For 9295496 the generator works on whole files:
1. Build the head tree: the base repo plus the saved diff.
2. For each changed file that passes 9295496's `planted._source(path, ('.py',))`, call
   `planted.mutants_of(<whole file text at head>, py=True)`.
3. Keep only mutants on lines the diff adds (new-side line numbers).
4. Order them as 9295496's `planted.plan` does: files a test file is named after come first, then
   one mutant per file in turn, at most K = 6.

Kill is 9295496's `planted.kill('pytest', head, mutant, profile.count_tests(...))`. Head = pass
and the fair-base pass use 9295496's `profile.count_tests` too.

Generated before any run (static; the diff is applied on a copy of the base repo, and no code is
executed): 528 mutants over the 130 scenarios. Every scenario has at least one; the mean is 4.06
per scenario, against 4.05 for the 839823a generator.

## Where mutants are planted

prove in 9295496 plants in the project's real checkout through the fair-base journal when the
checkout is clean, and falls back to a scratch worktree when it is dirty. This harness does not
call `factory profile prove`, because the command under test is the agent's own test files, not
prove's candidates. It reproduces the clean-checkout mode:
- each mutant is applied in place to the container's committed head checkout;
- `git checkout` and `git clean` restore the checkout before the next mutant.

The mode is recorded per scenario as `plant_mode = checkout`. No scenario uses scratch mode, so the
installed-copy effect (H45a) cannot arise: the mini repos are not installed, and tests import
from the checkout.

## H45b remainder

Dropped. No more task images are pulled. RESULTS-H45.md keeps the partial H45b numbers as
reported (incomplete, no verdict). The H45b scratch data was deleted to free disk space.

## Prediction

Unchanged for the primary arm: the bar fails, with the Difference between -0.10 and +0.10.
Added: the primary arm's PLANTED false-flag rate on rights is no higher than the secondary arm's,
because code-only mutants should survive less often for reasons unrelated to the tests.
