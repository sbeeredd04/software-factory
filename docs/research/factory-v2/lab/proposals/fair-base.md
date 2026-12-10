# Proposal: run verify's base side on a fair base (H14)

Owner decision needed: this changes what verify does to the working tree.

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
- Caches shared between sides (pytest cache, jest cache, go build cache).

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

Recommend B now (removes false discrimination passes, no tree mutation) and A behind the
owner's approval.

## Prediction (to pre-register before any trial)

With A and B, on the four H13 tasks replayed through `factory verify`: discriminate passes
in at least 3 of 4, and no discrimination pass comes from a cannot-run base.
