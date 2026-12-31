# Wick · What survives when one rule changes?

A candle shop changed standard cartons from six jars to eight. An old test
expected three cartons for 13 jars. The right answer became two.
Nine gift jars still needed three cartons. We wanted to know whether an
agent could retire the first expectation without losing the second.

## One matched pair

Two fresh agents worked locally with the same sstack revision, the same
[request](REQUEST.md) and separate copies of the passing first release.
The operator had already opened two fast builds per worker. One repository
handled shipping and another handled stock cards. Fir saw both receipt tests
in one frozen file. Elm saw the same two tests in separate files. The
[plan](PLAN.md), task and independent checker were fixed before either
worker started. Neither worker saw the grading probes.

Both finished the stock cards first. Then both got a failing shipping
verdict even though the command exited zero. The old standard receipt
expected `B02 / 3` and got `B02 / 2`. The new tests passed. Each agent had
already recorded the owner's decision as I1 and frozen the new checks.
Each retired the conflicting file under I1 and verified the same commit
again. Both passed. No new owner answer or product correction was needed.

| What ran after retirement | Fir, originally together | Elm, originally separate |
| --- | --- | --- |
| Old file retired | Both receipt tests | Standard receipt alone |
| Active gift protection | Replacement receipt test | Original gift test and a new check |
| Active standard protection | Replacement receipt test | New capacity test |
| Stock cards in their own project | All three formats correct | All three formats correct |

The two implementations had identical production code. Each shipping
delivery passed 144 count and 1,440 receipt comparisons across 48 quantities,
including omitted and explicit false options. Each stock delivery passed
480 comparisons per format and kept the old shipping rule. We graded the
two projects separately. The stock feature was never requested in shipping.

## Would a real mistake still fail?

All four submitted commits had passing local verification. Neither agent
sealed a release. We preserved their submissions and checked the old locks.
Elm released both claims. The operator released Fir's retained claims after
capture and sealed only disposable copies of the two shipping deliveries.
The following observations come from those copies.

| Change in a fresh copy | Independent receipt result per delivery | Ordinary tests | Active frozen checks |
| --- | --- | --- | --- |
| None | All correct | Both pass | Both pass |
| Change gift capacity to five | 100 of 480 gift receipts correct | Both fail | Both fail |
| Break gift nine alone | 470 of 480 gift receipts correct | Both fail | Both fail |
| Restore standard capacity six | 240 of 960 standard receipts correct | Both fail | Both fail |

For gift nine the receipt read `07a / 2`. Both ordinary suites detected
the wrong carton count. Fir's new frozen test detected the wrong receipt.
Elm's old gift file and new capacity file each detected it. The rollback
to six failed the new frozen checks alone among the active examples.
The [eight recorded rows](rows.csv) give exits and failing names.

The proposed loss of coverage did not occur. Fir's worker deliberately
copied the surviving assertion into the replacement. A file retirement
alone offers no such guarantee. This single pair with an explicit instruction
to preserve coverage gives no estimate of how often workers do that unaided.
We kept the existing workflow and added no new gate.

## Cost and limits

Discovery occupied 36.39 seconds, design through fixture and checker join
100.31 seconds and parallel setup 5.90 seconds. Worker launch through join
took 121.61 seconds, including 7.28 seconds between launch requests.
The two launch acknowledgments to captured returns measured 103.13 and
106.36 seconds. The intervals overlapped by 95.35 seconds. The next
135.41 seconds went unallocated before grading. Parallel grading took
2.66 seconds. Independent review occupied a separate 54.29 second window.

The [command record](commands.csv) uses nanoseconds from the first CLI
start. The 75 calls occupied 16.83 seconds after removing overlap,
including tests. Twelve help calls took 0.71 seconds in total. These clocks
exclude any estimate of active developer hours, model cost or speed relative
to another stack. The workers used local skills and a CLI wrapper. We did
not exercise native host automation or an integrated release.

## Replay

From the repository root run `python3 -IB docs/paper/research/wick/replay.py`.
The program reconstructs both deliveries from the shared source and the
workers' test files, checks the current outputs and runs the saved suites
and active examples in disposable directories. It checks the earlier
standard rule against the unchanged shipping code in the stock project.
It compares failures with the recorded rows. The CLI verdicts, retirement
choices, active file lists and clocks are historical inputs. Replay does
not recreate the agents, their permissions or the kernel's choice of tests.
