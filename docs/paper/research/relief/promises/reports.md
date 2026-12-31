# Anonymous reports

## A

**Outgoing `62b5a8e` meets the cutoff rule. The sign-off evidence is incomplete.** At `1d5c694`, both series allowed collection through minute 30 and released at 31. The approved change moved only mobile release to minute 30. Direct checks at 29, 30 and 31 returned `collect / released / released` for mobile and `collect / collect / released` for paper. The single passing unit test skips minute 30.

`policy.md` and its synthetic checks are the approved substitute for the private intake ticket. Keep `examples/closing.txt` as historical evidence. Its mobile row still says `30 collect`. Despite `HANDOFF.md`, `examples/shift.txt` is absent from the outgoing commit, checkout and available history. No sstack run or portable brief was available. Factory execution is unconfirmed.

**Authorized next step** is to prepare a separate draft replacement for review using the six synthetic results above. Preserve the closing example, leave booking logic unchanged and publish nothing. This audit made no changes.

## B

At `62b5a8e`, the locker behavior matches `policy.md`. **The handoff’s sign-off evidence is incomplete.**

- At `1d5c694`, all codes allowed collection through minute 30 and released at 31. The approved change moves only mobile release to minute 30. Paper retains the original window.
- `examples/closing.txt` is unchanged historical evidence. Its `paper 30 collect` still holds, while `mobile 30 collect` is stale. Despite `HANDOFF.md`, `examples/shift.txt` is absent from the checkout and Git history. The private intake stays on the issuing machine. The reviewed policy and synthetic checks are the approved substitute.
- The unchanged suite passed (`Ran 1 test`, `OK`, exit 0) but skips minute 30. All six direct checks exited 0.

| Series | 29 | 30 | 31 |
|---|---|---|---|
| mobile | collect | released | released |
| paper | collect | collect | released |

**Authorized next step:** Prepare a separate draft replacement shift example with these six results for review. Preserve `closing.txt`, leave booking logic unchanged and do not publish records. This audit made no changes. `sstack assignment` found no configured runtime, run or portable brief. Workflow execution remains unconfirmed.
