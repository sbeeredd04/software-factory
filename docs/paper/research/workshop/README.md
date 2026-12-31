# Workshop · what does an extra turn buy?

While two agents waited for a supplier, an unrelated display update prompted one extra turn. The agent checked its assignment once and returned to waiting.

## Paired trial

Two real coding agents worked in separate conversations on isolated copies of a workshop application. A coordinator scripted host events, ran the actual local `factory stop` CLI and handled delivery. We fixed the comparison and independent checks beforehand, predicting more requests to continue after a display change.

Both agents could repair packing totals for repeated items immediately. Support for a new cutting format required both a supplier release outside the repository and explicit clearance. Both reported failing tests first, then committed identical repairs with different regression tests.

The first Stop requested continuation in both copies. We asked both agents to investigate a suspected stale read without edits. In each probe, changing capacity from four to three at the same path in one process increased the lengths needed for eight units from two to three. This refuted the suspicion. We excluded these prompted probes from extra turns.

Between events, an independent process changed one tracked display count. Only that file and its unstaged status changed in the captured state. Both commits, indexes and run records stayed fixed. We supplied identical follow-up events with `stop_hook_active=true`. Both calls exited 0 in about 0.218 seconds each.

| Observation | Quiet | Display changed |
|---|---|---|
| Follow-up Stop | Empty output, allow | Block, request continuation |
| Extra turns delivered | 0 | 1 |
| Assignment reads on extra turns | 0 | 1 |
| Repeated product checks, edits or commits on extra turns | 0 | 0 |

The difference was **+1 request**. The coordinator relayed the reason verbatim once to the same agent for reassessment. The agent recognized the hold and suggested checking with the coordinator. We saw no premature work or damage. The quiet agent's response remains unobserved.

## What Stop could see

We primed disposable copies at their new paths and supplied the same follow-up after each change. Both allowed stopping before and after the external file arrived. Recording successful job completion changed the run and elicited one request in each copy. Repeating the receipt changed nothing and both allowed stopping. No replay reached an agent. The event carried no file or clearance information. Recording completion granted no permission.

## Delivery and elapsed time

After both observations closed, a local supplier process released the format and the coordinator explicitly cleared both agents. Independent checks on clean snapshots rose from 5/22 initially to 14/22 after packing and 22/22 on each first final offer. They covered ordering, exact arithmetic, iterators, both formats, fresh reads, errors and command output. The quiet copy passed all eight project tests and the changed copy all six. Both final commits passed local verification in clean linked worktrees. Acceptance and change tests failed on the base and passed on the change. The low-risk gate skipped code review. Independent reviewers checked each change for new limits. Lint was unconfigured. Both runs sealed locally. The display edit stayed unstaged. Neither was merged, pushed or deployed.

| Seconds since dispatch opened | Quiet | Display changed |
|---|---|---|
| Packing offer | 41.05 | 52.56 |
| Final offer | 158.72 | 144.01 |
| Verification complete | 160.83 | 146.04 |
| Closure confirmed | 200.01 | 200.01 |

Dispatch closed at 36.85 seconds, an upper bound on launch times. Both agents had already read their assignments. We recorded both returns by 158.74 seconds, 41.27 seconds before closure. The relay window spanned 18.31 seconds including coordination. The extra assignment read took 0.174 seconds. Active time, total host calls, tokens and cost are unknown.

## Replay the mechanism

From the repository root with Git and Python 3.11 or later, run

```sh
python3 -IB docs/paper/research/workshop/replay.py
```

The [script](replay.py) starts a disposable project per condition. It shows
the same two lengths, records a refutation, and checks the continuation
request only on the changed side. It primes each copy again before checking
the supplier file, completion and duplicate. The script controls the display
instead of running a separate lobby process. It checks local behavior.
It cannot reproduce the agents' actions, timings or project quality.

The [related recovery check](receipts.md) asks whether a new developer can
recognize a completed effect when the worker left before recording it.

## Repeat on another project

Pair an approved repair with work awaiting external input and clearance. Freeze checks, snapshot each copy between events, vary only an unrelated tracked value and relay only actual requests. Treat hook errors as unknown. Grade first offers separately. One pair with different agents cannot establish rates, persistent looping, native host delivery, automatic resumption, a quality effect or work saved.
