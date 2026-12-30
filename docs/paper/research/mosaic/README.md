# Mosaic · What can keep running while a decision waits?

A gallery wants a red tile and a foil tile. Can it print the red one today? Yes, if the customer
ordered two independent tiles. A customer who ordered a single poster needs the whole design.
Now suppose the printer stops responding. Approval for foil and confirmation of the red print
answer two different questions. Neither resolves the other.

**Result.** Three workers implemented both policies. Each asked for the missing decision once,
provided the size preview while waiting and preserved existing confirmations. All three passed
the planned histories and the subsequent diagnostics. We found no repeated implementation
failure to justify a new workflow rule. We did find three cases the planned observer could miss.

## What the workers received

We gave three fresh local agents the same small Python program, [contract](contract.md),
[assignment and two existing sstack guides](dispatch.json). The program already separated
tiles from posters, held unsupported parts and saved confirmed keys after a completed batch.
It lacked previews and recovery after the printer exited during a batch. The contract specified
the policy boundary and the interruption model. The agents did not have to discover these.

One worker prepared the original application, a second wrote the checks and a third designed
the [measurement plan](PLAN.md). We fixed the materials and replay order before launching the
implementers. Each worked in a separate folder. We saved all three initial versions before
giving the same scripted approval to their respective authors. No score or repair advice
was returned. Dispatch also supplied the workspace and Python paths and the same rules about isolation and reporting. Only the workspace paths varied. An independent
reader checked the recorded questions and the six code snapshots under letter labels.

The [observer](judge.py) invoked each revision in fresh processes. A local printer appended a
record before it could exit with code 73. The application could read its own state and trusted
receipts. The observer could also read the printer log. It checked the return code, the response,
the new records, each poster's part order and whether old bytes stayed intact. It compared the
new records after sorting by content, which loses call order. The [independent count](count.py)
used the requests, actual replies and recorded increments without the observer's expected outputs.
It cannot independently prove preservation of the original bytes.

## What reached the printer

Per implementation, the first two rows below share state. The last row starts empty.

| Version and state | Invocations | Stops after printing | Normal responses | New prints |
| --- | ---: | ---: | ---: | ---: |
| Before approval | 8 | 2 | 6 | 8 |
| After approval on that same storage | 8 | 1 | 7 | 4 |
| After approval on fresh storage | 7 | 2 | 5 | 11 |

Across the three implementations the printer stopped 15 times in 69 calls. Each interruption
left one new print and no application response. A retry without a receipt reported the affected
item as waiting. It never printed it again. All 54 normal calls returned the requested statuses
and sizes. No key printed twice within a history. Reusing a key on fresh storage starts a new
history. A [separate upgrade check](retention.py) replayed three original prints against each
of the six versions. All six kept the log unchanged and returned the preview.

For example, the first mixed request added the approved blue and red tiles while holding foil
and the whole mixed poster. A later call lost its reply after printing a different red tile.
That missing receipt survived the upgrade. A new poster printed while the red tile still waited.
When the held work returned, the printer stopped after printing the foil tile. On restart the
complete mixed poster and a separate foil tile printed. Repeated callbacks with the red job
absent then settled just its own key.

Every implementation saved a waiting state before calling the printer and recorded success
when the call returned. In each, the only production change after the reply added foil to the
approved colors. Held jobs needed to appear again. No background service released a queue.

## What a perfect result missed

After scoring, an independent reviewer wrote a separate conforming example and 15 deliberately
altered versions without seeing the submissions. The observer accepted the example and rejected
11 changes. Four also passed. A [second set of probes](explore.py) checked these changes separately.

| What the first observer could accept | What distinguishes it |
| --- | --- |
| One uncertain tile blocks an eligible sibling | Stop after the first tile. Request both again without a receipt. The second must print. |
| A later crash loses the earlier confirmation | Stop after the second print. Only the second should still be waiting. |
| One receipt confirms every sibling | Interrupt both prints in succession. A receipt for red must leave blue waiting. |
| Reversing calls to print separate tiles | Inspect the original application's two-tile test. It specifies order for this example. The publication contract leaves independent call order ambiguous. |

All three final submissions passed these later checks. The requested print prefix had to occur
before a recovery check could count. For the version that blocks a sibling, the second interruption
could never happen. The receipt check was therefore inconclusive on that version. We kept
the original score unchanged. Neither the later cases nor the deliberately altered versions
estimate how often these problems occur.

## Time and scope

[Coordinator timestamps](clocks.json) start after orientation. Preparing the fixture, observer
and plan took 122.70 seconds including dispatch and joins. The 7.00 seconds for local sstack setup
overlapped that work. From the first launch through collecting all final versions took 139.45
seconds, including 19.24 seconds between first and last launch, waiting for all first submissions
and 9.09 seconds between approval dispatches. The initial replay took 4.19 seconds. The independent
evidence review including supplementary checks took 147.48 seconds. These are elapsed intervals
observed by the coordinator, including dispatch overhead. The individual intervals below include
time until collection. They overlap and do not measure active work.

| Submission | Launch to collection | Waiting for approval dispatch | Reply to collection |
| --- | ---: | ---: | ---: |
| a | 74.70 s | 16.98 s | 30.64 s |
| b | 65.61 s | 21.59 s | 35.12 s |
| c | 72.32 s | 9.21 s | 38.59 s |

Initial discovery, later manuscript work, release review, packaging, human attention and model
cost are outside these intervals. No human participated in the scripted exchange. No competing
workflow or native editor was tested. There are three implementations on one task. The 69 calls
are dependent observations. This single-writer simulation cannot establish recovery from a crash
before a print, untrusted receipts, concurrent writers, device failure or a lost disk.

## Replay

From this folder, with Python 3.11 or later and a trusted copy of the [saved submissions](sources.json),
run the commands below. They execute the saved Python in temporary folders. No agent or network is needed.

```sh
python3 -B replay.py
python3 -B probe.py
```

The first prints detailed JSON, including failures. Inspect each observer's `pass`, the original
tests and both legacy checks. The published contract and retention script omit a trailing blank line. The second checks the [saved alterations](probes.json) and then
runs the separate diagnostics. For assertions on the planned runs and an independent recount,
run `python3 -m pytest -q tests/test_mosaic_study.py` at the repository root.
