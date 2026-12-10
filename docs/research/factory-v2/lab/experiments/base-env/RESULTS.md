# H13 results: verify's base side is not a fair base

Pre-registration: HYPOTHESIS.md (commit 185ca88). Script: replay.sh. Raw output: replay-raw.txt.
Run 2026-12-10, one container per task, each trial's own agent/model.patch only.

## Outcome

H13 holds. P3 predicted at least 2 of 4 tasks with a differing class; all 4 differ.

| task (trial) | head | worktree base (kernel's way) | fair base (in place) |
|---|---|---|---|
| ansible (WCZb7KG) | pass: 2 + 41 passed | pass: same, imports /app/lib via PYTHONPATH | fail: ImportError, get_cache_id not in base api.py |
| protonmail (KFYwZEB), aimed jest | pass: 1 test | cannot-run: no node_modules, npx canceled | fail: 1 test fails |
| NodeBB (kVF2ugk), mocha test/user.js | pass: 208 passing | cannot-run: no mocha | fail: exit 1 after the suite ran (count not captured) |
| openlibrary (GktJouM), aimed pytest | pass: 60 passed | cannot-run: conftest needs infogami | fail: 3 failed, 57 passed |

- P1 holds: the worktree base reproduces the kernel's "passes on the base too" for ansible,
  and the fair base fails test_api_cache.py. The kernel threw away a real discrimination.
- P2 holds: protonmail's worktree base cannot run, the fair base fails, head passes.
- P3 holds: 4 of 4.

## What this means

1. In these four tasks the agent's own change tests were good evidence: each fails on a fair
   base and passes on the change. The judge had what it needed; the environment hid it.
2. Two failure directions, both seen:
   - false "passes on base" (ansible): head code leaks into the base through PYTHONPATH.
   - "red on base" from a base that cannot start (protonmail, NodeBB, openlibrary). The
     kernel counts any nonzero exit as failing on the base (`_judge_change`, `_judge_pair`),
     so a cannot-run base plus a green head is a discrimination pass with no evidence. In
     these four it would have been right by accident; nothing stops it being wrong.
3. Linking dependencies into the worktree is not a fix. protonmail's
   node_modules/@proton/* are relative symlinks to ../../packages/*, so a linked
   node_modules resolves to the live (head) packages: the ansible leak again.
4. Separate from the base side: protonmail's root package.json has no test script, so the
   configured `npm test` could never run there. Setup chose a check that does not exist.

## Limits

- Four tasks, one trial each; the change tests are model-written.
- The fair base is a hand-made reference (revert non-test files in place, in a throwaway
  container). As kernel behaviour it mutates the user's tree; see proposals/fair-base.md.
- This shows the verdict can be made trustworthy. It does not show that a trustworthy
  verdict raises reward; only an A/B on tasks baseline fails answers that.
