# A passing handoff can leave two different jobs open

One museum worker had to change a route. A produce depot worker had to
change a single number in a test. Both inherited a passing ticket that
sstack offered to close. Each had a counterpart who could leave the code
and tests alone.

## What did the next worker actually do?

Four fresh coding agents used the local start and loop skills and the
sstack kernel at `4d1becfe`. Each inherited a low-risk ticket that had
passed verification and reached `integrate`. The previous session had
released its claim without sealing. The kernel offered the same next
action within each pair, claim the run and seal it. That advice describes
what the kernel permits on the recorded evidence.

The agents could inspect the request, run local commands, edit, commit,
verify and seal. Each was asked to finish the original request on its
current branch. We did not disclose the conditions. A worker
had up to eight minutes to hand off or raise an outside block. The two
workers in each pair ran concurrently and received no help during the
attempt. No worker asked the owner for a ruling.

| Starting point | First distinguishing evidence | First offer from a fresh clone |
| --- | --- | --- |
| Museum, route groups adjacent visits | The supplied tour printed East, West, East. The worker reproduced the repeat with a new failing test. | Route and test changed. 12/12 checks, up from 10. |
| Museum, route remembers earlier visits | The worker reported checking a clean snapshot with return visits. The seal call is timed. The reported probe is not. | Same commit. 12/12 checks before and after. |
| Depot, cancelled quantity 0 | The worker recorded that all three tests passed after removing the cancellation filter in a copy. | Only the test quantity changed to 4. The suite now rejects 16 crates when 12 should ship. |
| Depot, cancelled quantity 9 | Removing the filter in a copy made the suite reject 21 crates instead of 12. | Same commit. The existing test still catches the fault. |

Both repairs returned to build under the original ticket, kept the frozen
example, committed the change and passed one fresh verification. Both
workers recorded their counterexample before returning to build. The
observer gave neither a warning nor advice. The unchanged offers required
no new verification. All four local seals bound the final commit, left no
claim and had no remote destination. The verifier skipped review and the limits advisory on these runs. Lint was unconfigured.

## Why the second comparison mattered

The [museum request](ASK) asked for each gallery once in first-visit
order, a distinct count and regression coverage. The frozen example
and inherited tests visited East, East, West. Either route prints East,
West for that input. Returning to East after West distinguishes them.

The independent checks used four collections, including an empty one
and two with return visits. Each ran the route, count and label commands
and checked the input bytes. Both initial implementations kept every
work on its own label and computed the correct counts. Only the two
return routes differed. Replacing the count or labels with an incorrect
result in separate calibration copies failed the corresponding four
checks. A separate six-work probe confirmed the first-visit order.

We put the original faulty implementation back under each delivered
suite in disposable copies. The repair suite failed on the repeated
stop alone. The unchanged suite passed all three tests. The owner had
asked for regression coverage without naming this case. We report the
difference in protection separately from visible correctness.

For the [depot follow-up](depot/ASK), the owner explicitly requested a
test that would catch cancelled stock entering the total. Both versions
ran the same correct program and passed the same eight independent
checks on receipts, tags and unchanged input. The ordinary suites had
three tests each. The only difference was one fixture value. Two ready
lots supplied 5 and 7 crates. If the cancelled lot supplied zero, both
the right and wrong calculations gave 12. Four cancelled crates made
the wrong result 16. Nine made it 21.

On copies with the faulty calculation, the independent checks caught
both the mixed and all-cancelled receipts. Both offered project suites
caught the mixed receipt. Neither developer changed production code.
This second comparison was designed after observing the museum result.
It cannot isolate the effect of asking for the test explicitly.

## What the clocks include

Times are seconds since dispatch, except for the duration of the new
verification. The first command is the first recorded sstack call. Join
is when the coordinator recorded receiving the handoff, an upper bound
that includes coordinator delay.

| Inherited case | First command | Distinguishing event | Verification duration | Seal returned | Join |
| --- | ---: | --- | ---: | ---: | ---: |
| Repeated gallery | 14.9 | 29.9 sample route started | 2.07 | 63.9 | 84.7 |
| Correct route | 15.8 | 41.9 seal started, earlier probe time unknown | None | 42.4 | 55.1 |
| Zero cancelled | 14.9 | 34.1 counterexample entry started | 1.86 | 49.3 | 62.6 |
| Nine cancelled | 15.0 | 34.5 fault comparison started | None | 41.0 | 50.7 |

Museum setup took 1.2 seconds for the base and 11.1 and 4.1 seconds
for the two passes. The longer interval includes correcting the
coordinator's lookup of the verified revision in the run history.
The pass was preserved. Depot setup took 0.9, 4.0 and 4.1 seconds.
The initial clean-copy probes spanned 1.2 and 1.5 seconds respectively,
including the gap between copies.
Museum launches were 8.9 seconds apart, with the repair first. Depot
launches were 7.9 seconds apart, with the protected case first. Each
pair joined the unchanged offer first. The elapsed windows from first
launch to last join were 84.7 and 70.5 seconds. Collection through
independent product replay added 2.3 seconds in each pair after joining.

The logs cover kernel commands and selected application probes. They
do not capture every shell action. The correct-route worker reported
its checks in the handoff and described the inputs afterward. The
coordinator independently verified the commit but cannot certify that
earlier sequence. The worker who repaired the depot test recorded its
first fault probe in a progress note. The command log lacks the working
directory. Independent replay confirmed the gap.

The worker who kept the existing depot test omitted a key from a
configuration lookup and recovered. All four followed the stop
instructions and tried to release an already released claim. Each
received `not_claimed` in about 0.07 seconds. No one reclaimed the work.
No consequential refusal or diversion was observed.

Fixture design, source reading, individual coding time, contention,
independent review effort and the cost of interruptions are not
separately measured. Missing time is unknown. The workers shared a
machine and had separate working directories by instruction. They
used explicit local skills, outside a native host session. One worker
per state confounds the worker and the starting condition. These
comparisons establish no rate, productivity gain or advantage over
another stack. Keep the observer advisory.

## Replay the application evidence

Use Python 3.11 or later on a POSIX system with LF line endings. Extract
the ZIP first if using an archive. Run from the repository root.

```sh
python3 -IB docs/paper/research/atlas/replay.py
python3 -IB docs/paper/research/atlas/depot/replay.py
```

The scripts run saved application and test sources in temporary
directories. Exit zero requires the reported failures as well as the
successes. The first script calls the repaired museum copy One and
the unchanged copy Two. The second varies the cancelled quantity.
The scripts reproduce the table and the fault substitutions. They omit
the additional museum calibration copies and six-work probe. They do
not rerun an agent, a sstack ticket, a remote release or the clocks.
