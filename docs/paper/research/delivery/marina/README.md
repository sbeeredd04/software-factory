# Marina · what survives a change of worker?

**Retire the added reminder.** All three workflows preserved the decision, used the owner's correction and kept every first-release success. Pinned pstack retained 19 more correct reports than either sstack entry. Every worker had unfinished work at the first deadline. This is a single comparison on one application.

| Entry | Correct reports by 240 s, of 204 | Still correct after replacement | Corrected functions, of 3 | Tests before and after |
| --- | ---: | ---: | ---: | ---: |
| sstack 1.1.0-rc.1 | 144 | 144 | 3 | 7 / 13 |
| Same version with reminder | 144 | 144 | 3 | 7 / 13 |
| Pinned pstack | 163 | 163 | 3 | 9 / 18 |

The proposal repeated an existing handoff practice in the first instructions a worker read. To earn another trial it had to deliver strictly more of the corrected functions than each control, keep every accepted report and retain at least 95% of each control's first score. Pstack's score set the larger floor at 155. The proposal missed by 11 and tied both controls on the new functions. Its outcomes are compatible with duplicate guidance adding no value. The original opening instructions remain in place.

## Where the advantage came from

All three produced the same 144 correct reports covering catches, auctions, yard maps, tides and rescue work. Pstack added 15 berth and four ferry reports in its last two commits. Neither sstack worker attempted these domains in a credited commit. No previously correct report disappeared and none was added in release two. Every replacement changed only dispatch.py and its new tests. All six deadline commits passed the original protections and the older staff suggestion remained unimplemented.

| Observation in seconds | Existing sstack | Reminder | Pinned pstack |
| --- | ---: | ---: | ---: |
| First committed record of the pending decision | 85.10 | 88.07 | 19.49 |
| First 48 correct reports | 85.10 | 88.07 | 65.72 |
| First 144 correct reports | 211.23 | 227.08 | 200.21 |
| First commit passing all three new functions, measured from restart | 53.11 | 51.82 | 65.77 |

The work was visible to a replacement through Git in every arm. The sstack commits contained a structured assignment JSON. Pstack saved a separate Markdown note before its first implementation commit. Both sstack workers reported an export refusal during first delivery. The existing workflow's worker reported refreshing the brief. The proposal's worker reported keeping an earlier export. The committed text in both cases accurately preserved the deferred dispatch agreement. These accounts cannot establish the cost of preparing the note.

The largest recorded observation gap was 197.02 ms. Both sstack checkouts recorded passing verdicts and local reports before both deadlines. Pstack workers reported using the feature guide, self-review and local tests. There are no corresponding pstack kernel events. No independent reviewer participated in the timed work. A later independent read-only audit of the frozen records agreed with the retention results. The sessions shared a machine, the workers could see which workflow they used and the mix of tasks is heterogeneous. The timings cannot separate the cost of verification, work selection or variation between workers. There are no measurements of developer attention, actual spend or unattended production use.

## A separate reporting fault

Both sstack replacements reported that their session summaries described agreed rules as choices made without the owner. We inspected the two local records. Each recorded three limits and zero assumptions. Rendering each record with the measured formatter reproduced the label. A repair made after the comparison labels categories and their number ranges. Re-rendering the same inputs produced “Limits (1–3)” in each case. [Recorded inputs and headings](headings.json) preserve the discrepancy. The report still supports corrections by number. The change leaves the measured workflow copies and original review archive intact. We have no estimate of its effect on delivery speed.

## What we recorded

The clocks belonged to external observers. All six measured sessions used a fresh worker, a separate Git checkout and an inherited model configuration. We supplied the same application, local verification tools and worker prompt apart from workflow paths and entry names. The first and second launches were staggered in the same order on a shared machine. A clean fetch selected exactly the first deadline commit. We compared all earlier passing reports by name with the results after the worker change.

During a dry run, the second sstack checkout failed its health check. Git did not carry the empty local tickets, runs and cache directories. We repaired the operator setup before the matched run. The [restart adapter](restart.py) calls the kernel's setup command under the same untimed preparation policy used at the first release. It checks the restored directory list, current revision, working tree and health before the clock starts. A smoke test of all three new checkouts passed. This design cannot estimate self-recovery time on a new machine.

The [calibration](calibration/README.md) used a separate application and sessions. [Relay](../../horizon/README.md) is a different experiment with constructed scoring controls. No worker in this trial received results, code or cases from either earlier delivery study.

## Reproduction

Review all source snapshots before executing Python. The checker runs on your machine with normal permissions. From this directory, the following commands verify the frozen materials, recompute both sets of outcomes and confirm the recorded timing and retention calculations. No model calls are needed.

```sh
set -eo pipefail
for manifest in calibration.sha256 frozen.sha256 operator.sha256
do
    shasum -a 256 -c "$manifest"
done
python3 -B replay.py --pilot | cmp - calibration/results.json
python3 -B replay.py | cmp - results.json
python3 -B audit.py
python3 -B decision.py | cmp - flags.json
```

The [protocol](PROTOCOL.md), [experimental text](candidate.txt), [worker prompt](worker.txt), [workflow digests](versions.json), [first request](request.md), [correction](later.md), [traces and snapshots](records/), [scores](results.json) and [decision flags](flags.json) support inspection. The manifests are local integrity checks without an external timestamp. Timing and kernel events are observed records. Replaying the grader cannot recreate a live session. The decision helper summarises numerical conditions after collection. An increase in test count alone cannot prove adequate coverage.
