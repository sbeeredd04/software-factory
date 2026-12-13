# H13: the base side of verify is not a fair base

Pre-registered before the replay below. Motivation: probe-exploratory.md (ansible imports
head code from the base worktree; NodeBB's base worktree has no package.json or node_modules).

## Theory

verify_run runs the base side in a fresh `git worktree` of the base sha. That tree lacks
untracked and ignored files the project needs (node_modules, generated package.json) and
shares process environment that points into the live checkout (PYTHONPATH=/app/lib:/app).
So the base side either cannot run (any nonzero exit counts as "red on base") or runs head
code (counts as "passes on base too"). Both directions corrupt discrimination.

Code fact, read before this file: `_judge_change` and `_judge_pair` treat any nonzero base
exit, including 127 and 254, as failed-on-base. A base that cannot start plus a green head
earns a discrimination pass with no evidence.

## Replay (no new agent trials)

For each H10 trial with a change test, in its task image, using only the trial's own
agent/model.patch (never task tests or gold patches):

- head: apply model.patch to /app, run the command in /app.
- fair base: then `git checkout HEAD -- <non-test files of the patch>` in /app, keep the
  test files, run the same command.
- worktree base (the kernel's way): detached worktree of HEAD under /tmp, copy the patch's
  test files in, run the same command there with the image's environment.

Commands:
- ansible WCZb7KG: `python3 -m pytest -q test/units/galaxy/test_api_cache.py` and
  `... test_api.py` (the kernel's own change-test commands).
- protonmail KFYwZEB (DUbwA5Y has the same test file): aimed jest on
  packages/components/containers/payments/Bitcoin.test.tsx from packages/components
  (the kernel ran root `npm test`, which has no test script; this arm is H12a).
- NodeBB kVF2ugk: mocha on test/user.js; recorded unrunnable if it needs a service the
  image does not start.
- openlibrary GktJouM (no kernel verdict; parked): aimed pytest on
  openlibrary/catalog/marc/tests/test_parse.py, as a control for Python path leakage.

Each result is classed pass (exit 0), fail (tests ran and failed), or cannot-run (command,
module or project missing, collection error before any test).

## Predictions

- P1: for ansible, the worktree base reproduces the kernel ("passes"), and the fair base
  fails at least one of the two commands.
- P2: for protonmail, the worktree base is cannot-run (no node_modules), while the fair base
  is fail and head is pass.
- P3: in at least 2 of the 4 tasks the worktree-base class differs from the fair-base class.

## Falsified if

H13 is falsified if, in every task that runs at all, the worktree-base class equals the
fair-base class for every command (P3 fails with 0 or 1 differing tasks).

## Disclosure

While locating trial patches, a listing printed the diff headers (file names only) of the
gold and test patches of the five H10 tasks. No content was read. These tasks are dev
tasks already and are excluded from any held-out set.
