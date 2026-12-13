# H13 results: verify's base side is not a fair base

Pre-registration: HYPOTHESIS.md (commit 185ca88). Script: replay.sh. Raw output: replay-raw.txt.
Run 2026-12-10, one container per task, each trial's own agent/model.patch only.

## Outcome

H13 holds. P3 predicted at least 2 of 4 tasks with a differing class; all 4 differ.

| task (trial) | head | worktree base (kernel's way) | fair base (in place) |
|---|---|---|---|
| ansible (WCZb7KG) test_api_cache.py | pass: 2 passed | pass: imports /app/lib via PYTHONPATH | cannot-run (see note): ImportError at collection, get_cache_id not in base api.py |
| ansible (WCZb7KG) test_api.py | pass: 41 passed | pass | pass: 41 passed (kernel verdict correct) |
| protonmail (KFYwZEB), aimed jest | pass: 1 test | cannot-run: no node_modules, npx canceled | fail: 1 test fails (TypeError reading APP_NAME); rerun keeping the patch's packages/testing helper, same result |
| NodeBB (kVF2ugk), mocha test/user.js | pass: 208 passing | cannot-run: no mocha | fail: fresh-container rerun, 77 passing, 1 failing (User.getLocalCoverPath is not a function) |
| openlibrary (GktJouM), aimed pytest | pass: 60 passed | cannot-run: conftest needs infogami | fail: 3 failed, 57 passed |

- P1 holds only after a reclassification, disclosed here. The worktree base reproduces the
  kernel's "passes on the base too". On the fair base test_api_cache.py stops at collection with
  an ImportError. The pre-registered classes call that cannot-run, not fail. In substance the
  missing name is one the change adds, so the base lacking it is the discrimination. But
  output alone cannot tell this apart from a broken environment (openlibrary's worktree also
  stops on an ImportError). Under the strict classes P1 fails and the class still differs
  (pass vs cannot-run), so P3 is unaffected.
- P2 holds: protonmail's worktree base cannot run, the fair base fails, head passes.
- P3 holds: 4 of 4.

## What this means

1. In three tasks (protonmail, NodeBB, openlibrary) the agent's change tests ran and failed on a
   fair base and passed on the change; in ansible the fair base failed at import of the new
   name. The judge had usable evidence; the environment hid it. All four patches scored
   reward 1, so this shows the judge can pass right patches, not that it fails wrong ones.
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

- The NodeBB first run was "exit 1, count not captured" after head and worktree had used the
  same redis and uploads dir; the fresh-container rerun above replaces it.
- The worktree arm used `npx --no-install`; the kernel runs the configured command as is, which
  may try a network install instead of failing fast.
- openlibrary's infogami is a git submodule (uninitialised by git, content present in /app);
  a worktree gets no submodule content. Another constraint for any fix.
- Which changed files count as "test" on the base side was hand-picked (openlibrary's JSON
  fixtures and protonmail's test helper kept); `_TEST_FILE` matches neither.

- Four tasks, one trial each; the change tests are model-written.
- The fair base is a hand-made reference (revert non-test files in place, in a throwaway
  container). As kernel behaviour it mutates the user's tree; see proposals/fair-base.md.
- This shows the verdict can be made trustworthy. It does not show that a trustworthy
  verdict raises reward; only an A/B on tasks baseline fails answers that.
