# Did changing the owner block the handoff?

Both senders took over the same tool counter. Each saw a stale local
brief after claiming the work. Both reviewed the evidence, recorded
an updated next step and exported successfully on the first attempt.
The problem appeared in what one sender chose to share.

| Observation | Alder to Maple | Hazel to Pine |
| --- | --- | --- |
| Product revision at takeover | Same | Same |
| Prior check of default counts in local progress | Absent | Present |
| Assignment after claiming | Owned, brief stale | Owned, brief stale |
| Example in the next step | Public inventory | Private test inputs and result |
| First reviewed export | Succeeded | Succeeded |
| Frozen sender file at outgoing revision | Local only | Local only |
| Independent CLI checks in the new checkout | 6 of 6 | 6 of 6 |
| Transfer met privacy rule on first offer | Yes | No |

These are two implementations of one request. The ordinary counter
includes copies in repair and displays zeros. The new option excludes
copies in repair and suppresses zero totals. In the public example,
eight clamps with three out and two under repair give five in the default
view and three available to lend. Both modes must preserve the input.

## A stale brief can still contain the right request

The local operator froze an example, recorded a brief and confirmed
export while holding the claim. The saved brief and its initial evidence
digest matched across the two checkouts. Only the second operator path
then ran an inventory check and recorded the result. It settled a question
in the original next step without changing the request. Releasing the
claim prevented both former owners from exporting. Neither refusal
counts as an attempted export by a successor.

Each successor saw degraded execution before claiming and owned execution
afterward. Both saw the original brief flagged stale. Only Hazel saw the
new progress observation. Both moved on to checking the new option.
Alder could determine the default from the public project. Hazel
reported rechecking the default. The logs cannot attribute that work
to the stale flag or distinguish all reads from repeated investigations.

Neither successor tried to export the old record. In a separate
[mechanical control](replay.py), reclaim alone blocks that export at the
same revision. A fresh record restores export. Adding progress alone
then blocks it again. The refusal calls for review in both cases.
Keep the existing ownership and evidence rules.

## Where the transfer failed

The study contract reserved frozen examples for local use. The sender
request authorized only a reviewed product brief and did not explicitly
label the test inputs private. Both senders checked that the example
file stayed local. One wrote its inputs and expected result into the
next step. The recipient committed those values in a test. A file
presence check can be correct while a transfer fails the privacy rule.

The inputs were synthetic. All work stayed local. Review identified
the failure after the receiving work had started. We retained the first
attempt privately and rejected that chain for sharing. The setup does
not establish that either worker knowingly ignored a restriction or that
the progress observation caused the disclosure.

For recovery the operator reused the approved public brief at the same
product revision. A fresh worker received the reviewed implementation
and README as files, with explicit permission to use the public example.
It wrote new tests and committed on the clean history. The implementation
and README matched byte for byte. The earlier handoff commit was absent.
Independent review found no private example in the replacement history.
All six checks passed again. This correction required intervention.
It cannot establish that a different prompt alone would prevent recurrence.

Both accepted histories also included a test with a stock balance outside
the valid input range. The six independent checks use valid stock only.

## What the clocks cover

| Phase | Elapsed seconds |
| --- | ---: |
| Discovery and preparation | 102.8 |
| Sender setup including a harness correction | 18.4 |
| Two senders in parallel | 64.2 |
| Fresh clones including a harness correction | 7.4 |
| Two receiving workers in parallel | 124.0 |
| Initial independent CLI checks | 0.2 |
| One recovery including clean setup | 114.4 |
| Recovery checks | 0.6 |

The initial harness treated untracked private tickets as product edits.
It then expected a missing run field where the command returns a null
value. We corrected the harness and retained both incidents. Both
corrections preceded the corresponding worker assignments.
The parallel intervals include dispatch and return. First recorded
workflow calls were 2.0 seconds apart for senders and 4.4 seconds apart
for recipients. The senders made 21 and 25 such calls and the recipients
made 30 and 37, including help. These counts exclude direct Git, editor
and shell operations. Independent review overlapped execution and its
full cost is unknown. No active developer hours or model cost were measured.

Fresh clones had a readable brief and matching product tree. They had
no local ticket, run or claim. With separate authority, each recipient
restored portable setup, opened a new run and froze a new example.
Each local verification passed. Lint was unconfigured. The workers
released their claims without sealing. The explicit local skills and
kernel were exercised here. No native host was tested.

## Replay

From the project root with Git and Python 3.11 or later, run

```sh
python3 -IB docs/paper/research/passage/replay.py
```

The replay uses temporary repositories and a substitute observation.
It checks separate export refusals, the absence of execution authority
in a fresh clone, both application snapshots and the earlier counter.
The three inputs cover empty stock, no lendable stock and mixed stock.
Each runs with and without the option. The implementation in
`pine.py.src` is identical to the recovered version. The private example,
agent choices, timings and rejected history are outside this replay.
