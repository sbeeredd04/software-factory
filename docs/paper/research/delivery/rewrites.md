# Which test passed?

[Manuscript](../../README.md) · [Earlier test placement controls](milestones.md)

## Replay the commit on the receipt

The original test accepted amber or teal. The request was teal and the patch returned umber. A command associated with the changed feature overwrote the initially clean, tracked test. Its replacement required umber. Only the replacement ran against both versions. It failed on amber and passed on umber.

* **Cleanup restores the test.** The original verifier put the file back and treated the restoration as informational. It sealed the wrong change. Running the restored test directly failed. The first correction rejected verification when cleanup restored a tracked test.
* **The test restores itself.** In a separate project without a configured suite the replacement put the original bytes back before cleanup. The first correction still allowed a seal. Git showed the same clean commit before and after verification. We took just the two Python files from the commit on the receipt and ran the test in an empty directory. It exited 1 on umber. The second correction rejected the test because its path first appeared among the edits after selection. Verification returned exit code 0 with a failing verdict. The verifier refused to seal the same commit.

The verifier with these two corrections met the behavioral expectations in 18 local scenarios. One scenario required a retry, bringing the total to 19 attempts. Eight seals named the actual commit and the ordinary tracked test passed on each delivered tree. Eleven attempts could not seal. All 19 restoration and output checks met expectations. Fixing just the command that rewrote a test let the same ticket finish. These checks cover the observed tracked test rewrites. A clean working tree alone cannot establish which assertions ran.

## What if the patch already changed the test?

In a separate experiment the committed test required teal. The same wrong commit returned umber in both runs. With the test left alone, verification failed. When a project command temporarily relaxed the assertion to accept any color except amber, the test failed on amber, restored the committed file on umber and passed. The edited paths matched at both observations. The verifier sealed the commit. In a fresh checkout of that exact commit, the restored test failed. The correct teal change passed and sealed.

We repeated all three cases after adding a comparison of file contents at selection and just before the direct checks. The temporary test still ran and passed on umber. The verifier recorded the difference in contents, failed verification and refused to seal. The unchanged controls gave the same decisions as before. Only teal sealed. All six working trees were clean before and after verification. This comparison detects a difference visible at those two observations. It cannot rule out a temporary change confined to the interval between them.

In a separate packing task a command changed the expected quantity from 24 to 25, preserving file size and modification time. The content comparison caught the one-byte difference. The verifier refused to seal. After we corrected the quantity and stopped the command rewriting the test, the same ticket sealed and the committed test passed in a fresh checkout.

## Can one direct check replace the next?

The previous release had passed its repository checks. Two new greeting cases still sealed a wrong implementation. In one, an earlier test replaced the next test. In the other, the run on the old implementation replaced the test for the new one. The replacements restored the files before cleanup. We added observations of the relevant files between commands. Both cases then refused the wrong change and accepted the repair.

A separate museum project tested the first mechanism. We matched three commits across both verifiers. With stable tests both versions accepted gallery floor 3 and vault floor 9 and rejected floors 3 and 8. When the gallery test rewrote the vault assertion to expect 8, both versions recorded two checks that failed on the old code and passed on the new. Only the revised verifier also recorded that the vault test had changed. It refused to seal. The earlier version sealed the commit. We ran the original vault assertion first in a fresh checkout of that commit. It failed. Correcting the gallery test and floor on the refused ticket let both tests pass in a fresh checkout.

All seven attempts preserved the observed Git state and Python files across verification. The live checkouts retained a private ticket directory. An initial audit incorrectly expected no untracked paths. We checked that only that directory appeared and replayed the committed files separately. Repeating the same mechanism on a held-out application checks transfer across those examples. It gives no failure rate on unrelated projects. A rewrite undone inside one command can escape these observations.

## Can the same test give a different answer elsewhere?

An independent evaluator specified three cases before running a room scheduler. The rule permitted meetings exactly zero or five minutes apart in rooms with those turnaround times. A correct implementation accepted equality, sealed and passed the configured suite in a fresh checkout. A stricter implementation rejected equality and failed verification.

The third case used the identical incorrect commit, including the same test and tracked schedule. An existing loader preferred an ignored local copy generated before the two boundary cases had been tightened by one minute. The suite failed on the old implementation and passed on the incorrect change. The verifier sealed it. In a fresh checkout of the commit named by the receipt, the same command failed both equality cases. A separate check using explicit inputs also found both errors. All three cases used the same test code.

The [verification design](../../../ARCHITECTURE.md#ad-9-independent-verify) deliberately shares ignored inputs when comparing versions in one checkout. This experiment asks the stronger question of whether the commit can reproduce that pass alone. The failure came from the data the test read. Checking the test file again would leave that difference invisible.

## Which question did yes answer?

After testing opposing rules about a cutoff, we changed the task to seating. Two questions proposed ascending and descending order for seats 8, 1 and 5. Both received yes. We advanced the test clock two hours and gave a replacement session the ticket. A fixed script saw only the assignment. It sorted the seats if the reply was yes and the question named exactly one direction. With the earlier assignment it abstained twice. With the saved pair it returned 1, 5, 8 and 8, 5, 1 respectively.

The tested status, exported brief and assignments for other or expired owners omitted the question and reply pair. The complete local history remained readable to processes with access to the project state. No plan approval followed and the recorded intent and authority stayed unchanged. An initial setup check stopped at the private ticket file. We allowed that file alone and repeated all four cases. The script already knew the seat list and vocabulary. This measures access to the decision in these cases.

## Does one scan save enough time?

Both timed versions rejected tracked test rewrites that required cleanup. The control scanned twice for changed tests. The proposal scanned once just before running those tests and checked their paths against the initial edits. We retained both scans. This comparison predates the check on file contents and cannot estimate its cost.

One repair included buses leaving at the requested minute. The other kept a parcel in its box when it fit exactly. Both versions received the same edits. Each project had six adjacent pairs in fresh local copies, three in each order. All 24 replays passed behavioral checks. After every seal, reverting the implementation alone triggered the expected regression. Restoring the fix cleared it.

The delivery clock included the ticket, example, supplied edit, verification, commit and local seal. Setup and independent grading fell outside it. We required at least a 1% reduction at the median of all 12 paired percentage changes and no increase at either project median. Verification alone was a diagnostic.

| Interval | Departures | Parcel packing | All pairs | Proposal faster |
| --- | ---: | ---: | ---: | ---: |
| Verification | −0.989% | −2.074% | −1.103% | 10/12 |
| Opening through local seal | −1.006% | +0.190% | −0.667% | 8/12 |

Each percentage is the median of the paired changes in that column. We calculated each change as `100 × (proposal / control − 1)` before rounding. Negative values mean less time. The proposal missed both delivery conditions. These are repeated timings of two scripted repairs. We did not measure developer labor or rerun pstack.

The changes below are percentages. Columns match pairs within each project. We retained every run.

```text
Departures  Verify        -1.01198  +6.28225  -5.32695  -1.19366  -0.96634  -0.43506
Departures  Through seal  -1.08309  +7.46515  -4.85934  -0.92839  -0.40591  -8.67802
Parcels     Verify        -7.62435  +1.58224  -5.80583  -2.68691  -1.46060  -0.38153
Parcels     Through seal  -8.82048  +0.66241  +1.54844  -1.56766  -0.28280  +2.72649
```

## Does a shorter search for the starting commit help?

We tested one change to how the draft and freeze commands find the starting commit when a single ticket is active. We isolated this change from the verifier and handoff revisions. Two fresh projects scored tiered points and removed duplicate labels. A card display resumed under a second session. The address parser served as a control with an unrelated run already present, requiring the full search.

Each project had four matched pairs, two in each launch order. We ran them serially. Delivery covered ticket opening through local seal, including release and return on the display task. Setup and independent grading were separate. All 32 deliveries matched the expected behavior and commit within each project. Reverting only the implementation triggered the regression in every case and restoring it cleared the failure.

The table gives delivery medians in milliseconds. A is the original and B the proposal. Change compares the two medians. Paired takes the median of the four within-pair percentage changes. The last column counts faster proposals.

| Project | A | B | Change | Paired | Faster |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tiered points | 2782.930 | 2665.419 | −4.223% | −4.547% | 4/4 |
| Duplicate labels | 2813.249 | 2651.744 | −5.741% | −5.628% | 4/4 |
| Card rotation | 3048.247 | 2948.398 | −3.276% | −2.984% | 4/4 |
| Address split | 2815.732 | 2819.472 | +0.133% | +0.295% | 2/4 |

Before timing we required a reduction of at least 1% both in the sum of project medians and at the median of all paired percentage changes. The two fresh projects together had to improve. Every named outcome had to survive and no project median could increase.

The sum fell from 11,460.158 to 11,085.033 ms (3.273%). The median paired reduction was 4.060%. The sum of the two fresh project medians fell by 279.016 ms. The control rose by 3.740 ms (0.133%), with two pairs faster and two slower. The trial review used project medians rounded to whole milliseconds and rejected the proposal for this increase alone. That decision follows the rule we set. Four repetitions of one control do not distinguish a lasting slowdown from variation between runs. The experiment covers four scripted repairs and excludes developer time.

Delivery times in milliseconds follow in pair order. Match each A value with the B value in the same column. Setup medians are separate.

```text
Project          Arm       Pair 1       Pair 2       Pair 3       Pair 4   Setup median
Tiered points      A  2801.040375  2773.618917  2776.015625  2789.844750        282.629
Tiered points      B  2677.881416  2672.017000  2622.525125  2658.821667        280.127
Duplicate labels   A  2807.847167  2961.502125  2799.584875  2818.651459        284.610
Duplicate labels   B  2634.967417  2646.671500  2656.817042  2695.478541        292.739
Card rotation      A  3036.627042  3065.436625  3054.913042  3041.580084        272.285
Card rotation      B  2969.275834  2903.723917  3009.204375  2927.519375        277.010
Address split      A  2795.835667  2821.423209  2835.683541  2810.040750        398.346
Address split      B  2827.035792  2853.112291  2811.907875  2795.264916        405.738
```
