# Proposal: run verify's base side on a fair base (H14)

Status: option A approved by the director on 2026-12-13 and built on exp/v3-kernel
(`plugins/factory/factory_cli/fair_base.py`). Two departures from the text below: the journal is
a copy of each reverted file plus a manifest under `.factory/cache/base-revert/` (git-ignored, so
the change's file lists never see it), not a patch under `.factory/runs/<ticket>/`, because an
untracked file is not in `git diff`; and the revert lasts one command, not the whole base side.
`factory verify` and `factory repair` restore a journal a killed run left. Option B is not built.

## Evidence

experiments/base-env/RESULTS.md: in 4 of 4 replayed tasks the base worktree either imported
head code (PYTHONPATH into the live checkout) or could not run (no node_modules, no
generated package.json, missing editable deps). A fair base turned every one into real
discrimination: the change tests failed on the base and passed on the change.

## Constraints any fix must meet

- Absolute environment paths into the live checkout (PYTHONPATH, editable installs).
- Ignored but required files: node_modules, generated package.json, build output.
- Workspace symlinks that are relative inside node_modules (linking deps leaks head code).
- The change's test files must be present on the base side.
- Caches shared between sides (pytest cache, jest cache, go build cache); stale .pyc after an
  in-place revert, so run the base side with PYTHONDONTWRITEBYTECODE=1.
- Git submodules: a worktree has none of their content (openlibrary's infogami).
- A partition rule for which changed files stay on the base side: tests, fixtures and test
  helpers the tests import (openlibrary JSON fixtures, protonmail packages/testing).

## Options

A. In-place revert (recommended). Before the base run, write the change's non-test diff to
   .factory/runs/<ticket>/base-revert.patch, reverse-apply it in the project, run the base
   side, re-apply. A crash leaves the patch on disk and `factory doctor` re-applies it.
   Meets every constraint above because the base side runs in the real environment.
   Cost: the tree is briefly not the change; concurrent editors would see it.

B. Keep the worktree, classify the base. Treat a base result that never started a test
   (exit 126/127/254, ModuleNotFound or ImportError in conftest, "npx canceled", missing
   package.json) as cannot-run, which is an environment verdict and never discrimination.
   Does not fix the ansible leak (it runs, wrongly). Strictly safer than today; can ship
   alone as a kernel fix.

B alone is not enough: on the four H13 tasks three become environment verdicts and ansible
still "passes on the base too", so it discriminates 0 of 4. Output patterns cannot tell a
broken base environment from a base that lacks what the change adds (both are ImportErrors).
B also changes what counts as discrimination, which needs approval under SPINE.
Recommend A, with B's cannot-run class as the fallback when A cannot be applied, both
behind approval, after experiment H15 below.

## H15 outcome (experiments/fair-base-wrong-patches)

Inconclusive at 4 vs 4: broad own-test discrimination was 2 of 4 for wrong patches and 3 of
4 for right ones. A fair base alone does not separate them. Two of the four losses carried
a usable signal (one broke an existing test; one had a change test that does not
discriminate), and r1 never ran verify on either. So A pays only together with reaching the
judge (H10/H11). The other two losses had examples or tests that agree with the wrong
change, one of them frozen before the first edit, so agent-written examples are not an
independent check; what would catch those is open.

## Gate before asking: H15 (done)

Does a fair-base judge fail wrong patches? The four H13 patches all scored reward 1. Replay
r1's reward-0 factory trials whose model.patch has change tests through the same fair-base
script and compare the discrimination rate with reward-1 trials. If the fair base also
"discriminates" most reward-0 patches, A makes verdicts honest but would not have saved those
losses, and the lever is where the example comes from (H11).

## Prediction (to pre-register before any trial)

With A and B, on the four H13 tasks replayed through `factory verify`: discriminate passes
in at least 3 of 4, and no discrimination pass comes from a cannot-run base.
