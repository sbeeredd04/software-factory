# H15 results: own tests on a fair base, wrong vs right patches

Pre-registration: HYPOTHESIS.md (commit 31559b3). Script: h15.sh. Raw output: raw.txt.

| trial | reward | head | fair base | strict | broad | r1 kernel verdicts, final phase |
|---|---|---|---|---|---|---|
| flipt-cd18e54 gz5M545 | 0 | pass | cannot-run: undefined DefaultConfig, DecodeHooks (both added by the patch) | no | yes | environment, parked |
| flipt-3d5a345 w5GzfZj | 0 | pass | pass | no | no | none, build |
| vuls-5af1a22 T8qKR3J | 0 | **fail**: TestParseInstalledPackagesLinesRedhat in redhatbase_test.go, an existing test the patch does not touch; it passes on untouched HEAD | cannot-run | no | no | none, none (intake started, no run phase recorded) |
| protonmail-5f0745d Dq2jKc4 | 0 | pass: 2 tests | fail: flushPromises is not a function (helper the patch adds outside a test dir) | yes | yes | none, verify |
| flipt-524f277 BNbWRH4 | 1 | pass | cannot-run: undefined SegmentKey etc. (added by the patch) | no | yes | none, verify |
| flipt-c188284 jgtCuk9 | 1 | pass | cannot-run: undefined oci.AuthenticationType* (added by the patch) | no | yes | none, build |
| vuls-ef2be3d LNUBvTK | 1 | fail: missing go.sum entries (environment) | cannot-run | no | no | environment, parked |
| protonmail-715dbd4 BiQW5jP | 1 | pass: components test (4 passed); the shared spec was run with the wrong runner, see note | fail: 3 of 4 failed | yes | yes | environment, parked |

Broad discrimination: reward 0, 2 of 4; reward 1, 3 of 4. Strict: 1 of 4 and 1 of 4.

Correction after the first write-up: BiQW5jP's packages/shared runs its tests with karma
(`NODE_ENV=test karma start test/karma.conf.js`); the replay ran that spec under jest,
which failed to parse it. That was a replay error, not the environment. Counting only the
components test, the row discriminates.

## Against the predictions

- P1 (reward 0 broad at least 3 of 4): **falsified**, 2 of 4.
- P2 (rates within 1): holds, 2 vs 3.
- Falsified-if (reward 0 at most 1 and reward 1 at least 3): not met. H15 is neither
  confirmed nor refuted. At this sample the discrimination rate does not separate right
  from wrong patches.

## What the table shows that the hypothesis did not ask

1. Two of the four losses carried a signal a judge could use, and in both the loop never ran
   verify:
   - T8qKR3J breaks an existing test (TestParseInstalledPackagesLinesRedhat passes on
     untouched HEAD and fails with the patch). The configured test check alone would have
     refused it. Intake started, but no run phase was ever recorded.
   - w5GzfZj's change test passes on the fair base, so it does not discriminate. The run had
     frozen examples (freeze at step 49, first edit at 95) that were never judged; whether
     they would have discriminated is not known.
   This is H10's finding again, now on losses: the judge was not reached.
2. The other two losses (gz5M545, Dq2jKc4) discriminate like right patches do. Their own
   tests agree with a wrong change, and a fair base cannot catch that. Dq2jKc4 froze its
   examples before its first edit and they discriminate on the fair base, yet it scored 0:
   an agent-written example is not an independent reading of the task. So H11 (freeze
   before editing) is not the fix for these two either. What would be is open.
3. Even with a fair base, one of four right patches fails at head for environment reasons
   (LNUBvTK: go.sum entries missing offline; the agent recorded the same). A judge that
   blocks on that costs a right answer. Environment verdicts must not count as failure of
   the change.
4. "Broad" discrimination needs the base-side error to name something the patch adds. In
   Go that is `undefined: X` with X on a + line; this was checked for the three Go rows.

## Limits

- 4 vs 4, one trial each; the r1 trials ran an older kernel.
- The partition rule kept test files and test-data dirs; protonmail's packages/testing helper
  was reverted, so Dq2jKc4's base failure is partly that helper missing.
- The Dq2jKc4 first run failed on an image pull (proxy timeout); raw.txt keeps both runs.
