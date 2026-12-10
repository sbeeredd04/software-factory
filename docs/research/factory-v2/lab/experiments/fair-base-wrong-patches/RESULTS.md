# H15 results: own tests on a fair base, wrong vs right patches

Pre-registration: HYPOTHESIS.md (commit 31559b3). Script: h15.sh. Raw output: raw.txt.

| trial | reward | head | fair base | strict | broad | r1 kernel verdicts, final phase |
|---|---|---|---|---|---|---|
| flipt-cd18e54 gz5M545 | 0 | pass | cannot-run: undefined DefaultConfig, DecodeHooks (both added by the patch) | no | yes | environment, parked |
| flipt-3d5a345 w5GzfZj | 0 | pass | pass | no | no | none, build |
| vuls-5af1a22 T8qKR3J | 0 | **fail**: its own TestParseInstalledPackagesLinesRedhat | cannot-run | no | no | none, none |
| protonmail-5f0745d Dq2jKc4 | 0 | pass: 2 tests | fail: flushPromises is not a function (helper the patch adds outside a test dir) | yes | yes | none, verify |
| flipt-524f277 BNbWRH4 | 1 | pass | cannot-run: undefined SegmentKey etc. (added by the patch) | no | yes | none, verify |
| flipt-c188284 jgtCuk9 | 1 | pass | cannot-run: undefined oci.AuthenticationType* (added by the patch) | no | yes | none, build |
| vuls-ef2be3d LNUBvTK | 1 | fail: missing go.sum entries (environment) | cannot-run | no | no | environment, parked |
| protonmail-715dbd4 BiQW5jP | 1 | fail: shared spec suite failed to run (babel parse); the components test passed | fail: 3 of 4 failed | no | no | environment, parked |

Broad discrimination: reward 0, 2 of 4; reward 1, 2 of 4. Strict: 1 of 4 and 0 of 4.

## Against the predictions

- P1 (reward 0 broad at least 3 of 4): **falsified**, 2 of 4.
- P2 (rates within 1): holds, 2 vs 2.
- Falsified-if (reward 0 at most 1 and reward 1 at least 3): not met. H15 is neither
  confirmed nor refuted. At this sample the discrimination rate does not separate right
  from wrong patches.

## What the table shows that the hypothesis did not ask

1. Two of the four losses carried a signal the agent's own tests could give: T8qKR3J's own
   test fails on its own change, and w5GzfZj's tests pass on the fair base (no
   discrimination). A judge that ran would have refused both. In r1 neither run ever got a
   verdict: verify never ran. That is H10's finding again, now on losses: the judge was not
   reached, and in these two cases reaching it would have mattered.
2. The other two losses (gz5M545, Dq2jKc4) discriminate like right patches do. Their own
   tests agree with a wrong change. A fair base cannot catch those; only an example that
   does not come from the same reading of the task can (H11).
3. Even with a fair base, two of four right patches fail at head for environment reasons
   (go.sum entries missing offline, a babel parse error in another package). A judge that
   blocks on those costs right answers. Environment verdicts must not count as failure of
   the change.
4. "Broad" discrimination needs the base-side error to name something the patch adds. In
   Go that is `undefined: X` with X on a + line; this was checked for the three Go rows.

## Limits

- 4 vs 4, one trial each; the r1 trials ran an older kernel.
- The partition rule kept test files and test-data dirs; protonmail's packages/testing helper
  was reverted, so Dq2jKc4's base failure is partly that helper missing.
- The Dq2jKc4 first run failed on an image pull (proxy timeout); raw.txt keeps both runs.
