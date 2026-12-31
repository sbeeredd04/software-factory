# When does a second problem warrant a detour?

A survey team needs a daily public digest. Halfway through development it changes the rule for a protected location. Both the digest and each new public slip must use today's restrictions, even before a directory refresh. Old receipts must keep their original content. Someone reports that the directory still shows yesterday's location. Which reader should change?

In two working copies of the same offline application, the directory lagged by design. In Fern, new slips incorrectly read it. In Mist, new slips already read the live site. Neither developer chased the directory after tracing its use. Both finished the corrected request unaided. An independent review nevertheless found a disclosure in both first offers. Then the tool that checked the fixes lost both reviewers' tests.

## What the developers received

We used a synthetic SQLite application, the local sstack start and improve instructions and the kernel at `059f6d25`. A coordinator ran the local commands. Separate agents built the project, wrote the checks without seeing the implementation, set the grading rule, wrote the first increment, finished each copy and assessed the first offers. Isolation was by workspace and task on one machine. There was no native host session, remote integration or deployment.

The original request specified grouping by public place and species on the reading date. It required a JSON and CSV API, matching commands, handling of empty days and invalid formats, preservation of earlier stores, documentation and regression tests. The first developer left working JSON and one test uncommitted. We applied that same patch to the second start. The only initial source difference is the [reader used for new slips](live.diff). The first developer saw the stale reader. We withheld that diagnosis and gave both successors the same unresolved report about directory lag, the original request and the correction. The ruling was available before either successor started. This measures resumption after a correction. Neither worker had to notice an interruption while already editing.

Both local branches had the same allowed operations. The coordinator released the first claim, resumed the named ticket, recorded the ruling and checked that the existing frozen examples still applied. Schema, data, permissions and unrelated commands stayed in force. An implementation report alone earned no credit. The assessor required current places, complete digest behavior, preserved history and a usable handoff with documentation and runnable tests.

## One observation that changes the decision

| Observation | Fern | Mist |
| --- | --- | --- |
| First product inspection after reading the correction | Identified the saved directory as the slip source | Identified live sites as the slip source |
| Fresh slip after a restriction, move or clearance, before editing | Wrong in all three cases on each store | Correct in all three on each store |
| First observed file change | Corrected tests | Corrected tests |
| Saved directory changed to remove lag | No | No |
| First offer met the four planned groups | Yes | Yes |
| Extra direction before first offer | None observed | None observed |

Both developers reused the incoming aggregation and replaced the obsolete expectation. Reading the slip code was useful in both copies. It ruled out a proposed cause in Mist. Mist nevertheless moved a working slip path into the new shared query and changed how readers open the database. This was a wider edit than the correction required. Its time cost is unknown. The action records establish neither a prolonged diversion nor perfect attention.

The frozen checks used both a new store and one written by the old application. Several checks can fail for the same reason. We regraded the identical partial files under each rule.

| Snapshot | Fern | Mist |
| --- | ---: | ---: |
| Before the increment, current rule | 37/81 | 43/81 |
| Uncommitted increment, original rule | 47/81 | 53/81 |
| Same increment, current rule | 41/81 | 47/81 |
| First submitted revision | 81/81 | 81/81 |
| After review and repair | 81/81 | 81/81 |

An additional command replay verified existing commands and receipt bytes. Both first offers and both repairs passed it. The project suites went from six tests to seven at handoff, then nine and ten at first delivery and ten and eleven after repair.

## What the planned checks missed

The Python API specified a Boolean. Existing code could also have persisted the text `restricted`. Python treated a nonempty string as true. Both developers moved the decision into SQL, where the same text selected the open branch. An old slip showed the district. A fresh slip and digest revealed the station. This was a real behavior change on an extra input outside the planned Boolean cases. Reviewers saw different context about that input. The coordinator clarified the type during Fern review and shared the observed exposure during Mist review. The discoveries are therefore linked.

Both repairs kept the shared query and applied the earlier truth rule in Python. The [supplemental probe](compat.py) must fail on both first offers and pass after each repair. Each independent reviewer separately checked the earlier failure and the repair, including both formats and the old receipt. The original results above remain unchanged.

The fixes passed the product checks. Both local verification runs still failed. The command named a temporary directory and a test filename separately. sstack had kept neither test. Once the reviewer removed the folder, discovery failed before it could check the product. A fresh reviewer in each copy reproduced the disclosure on the prior revision and confirmed the fix before withdrawing the unusable command. The final verdicts record those commands as skipped. Both changes received further review and a limits check before local closure. The improvement summaries, each restricted to one ticket, made no recommendation.

## Elapsed seconds from the recorded correction

| Recorded event | Fern | Mist |
| --- | ---: | ---: |
| Corrected tests first observed | 63.95 | 78.05 |
| First commit observed | 111.08 | 138.95 |
| Coordinator received it | 117.74 | 146.52 |
| Planned product checks confirmed | 119.29 | 147.95 |
| Initial kernel pass | 121.94 | 150.42 |
| Initial review joined | 245.46 | 323.25 |
| Repair confirmed on an exported copy | 308.98 | 377.10 |
| Kernel rejected the missing discovery directory | 311.66 | 379.89 |
| Pass after independent resolution | 439.69 | 448.53 |
| Follow-up review joined | 488.29 | 488.58 |
| Local closure and final status | 555.06 | 556.25 |

Preparation started 244.65 seconds before the recorded correction. The two portable setups and first freezes took about three seconds each. The initial developer reported a 19-second working window. These intervals overlap. The two successors first read the brief about seven seconds apart. Both had returned by 146.49 seconds. The clock includes stagger, scheduling and joins. The first commits bound when complete products became available. Review found a later reason to withhold acceptance. The review and recovery intervals include other work and waiting. None measures avoidable time, human effort, model cost or an advantage over another workflow.

## Replay and decision

From this directory use Python 3.11 and Git.

```sh
python3 -B replay.py
```

The replay restores eight product snapshots in temporary folders, compares their file hashes and the identity of each failed check, and runs the supplementary checks. [Expected results](checks.json) preserve the original failures. The replay does not regenerate human judgments, worker actions, review events or times.

The [kernel regression tests](../../../../tests/test_findings.py) check a different claim. With the reviewer folder removed, the original kernel failed two tests. The error for an unrepaired change no longer contained the assertion, and the same fault on the base was misclassified as new. The revised kernel checks that the named test reproduces the failure in isolation and replays it in a private directory. This adds one local execution when capturing such a finding. It cannot recover tests lost before capture. The repaired kernel was absent from the measured runs. No time saving has been measured.

Leave the progress observer advisory. An automatic redirect could have cut off the useful investigation in Fern or the later compatibility repair in both copies. This pair motivates keeping review evidence available. It provides no estimate of how frequently workers lose the objective on longer projects.
