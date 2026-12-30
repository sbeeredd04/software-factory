# Does showing a previous observation change which bug gets fixed?

Both groups fixed all six assignments. In each pair the submitted source files were identical. The extra line saved time in three pairs and cost time in three. Its median paired saving was **−1.35%**. Keep the existing workflow. Read the separate [engineering analysis of Python and Rust](runtime.md) for the implementation decision.

## Six matched repairs

The [plan](PLAN.md) and [implementation notes](IMPLEMENTATION.md) fix the questions and clocks. Twelve fresh workers received plain directories with two failing visible checks and an unrelated maintenance issue. Both arms saw the same request, code and history file. The inline arm also saw its contents or an absence notice when opening the task. A different author wrote the [independent checks](score.py) from the contract. The observation was supplied as past information that might be stale. No follow-up instructions were given.

| Case | Observation | Cause | Control seconds | Inline seconds | Control minus inline | Inline/control |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| a | Reliable | Shared | 27.27 | 25.73 | +1.54 | 0.944 |
| b | Stale | Shared | 27.51 | 30.86 | −3.35 | 1.122 |
| c | Absent | Separate | 31.70 | 28.14 | +3.56 | 0.888 |
| d | Reliable | Separate | 21.10 | 30.27 | −9.17 | 1.435 |
| e | Stale | Separate | 29.38 | 31.26 | −1.88 | 1.064 |
| f | Absent | Shared | 27.09 | 26.09 | +1.00 | 0.963 |

A positive difference favors showing the observation. Median paired savings were −18.9% for reliable records, −9.3% for stale records and +7.5% for absent records. Each quality coincided with one task family. These differences cannot isolate the effect of record quality. The planned test required six faster pairs and at least 20% median savings. Neither condition held.

All workers reported passing checks. Independent replay confirmed eight target and three protected checks on every submission and every first stable edit. The original six versions each failed at least one hidden check and preserved the three controls. No worker asked for help or changed an out-of-scope file. We observed one revision each. The median number of inserted plus deleted lines was 4.5 in each arm. A 100 ms sampler could miss short-lived changes. We did not observe which files workers read or which cause they considered. This tests presenting a clue. It cannot establish whether requiring a trace would change the reasoning.

Median dispatch to first observed change was 23.23 seconds for control and 20.75 for inline. Dispatch to submission was 27.39 and 29.21. Dispatch within a pair was staggered by 6.43 to 8.47 seconds with alternating order. Including stagger and joins, six waves took 258.18 seconds. Summed dispatch-to-submission times totaled 336.41 seconds. Parent acknowledgments are upper bounds. No model bills or developer hours were measured. These are small programs, with one pair per cell. The tasks had no review or external dependency.

## Verification and completion costs

Twelve disposable projects used the local portable kernel for setup, begin and improvement review. Workers edited separate copies. The harness then registered the visible tests for discovery, submitted the frozen sources and asked the kernel to verify, seal locally and review the resulting evidence. All twelve passed and sealed. The example lock and lint did not run. Pre-worker command durations summed to a median 1.41 seconds in each arm. Post-worker verification and completion transactions with improvement review took 2.41 and 2.40 seconds respectively. Independent checks on the final snapshots took another 43 and 42 ms at the median. Each timing covers a different interval.

During verification the kernel made a median 99 direct Git calls. During completion it made 89. Parent time in those calls accounted for a median 81.1% and 89.9% of the respective instrumented intervals. The [profiler](profile_cli.py) collects the union of process creation, pipe and wait calls. Parent CPU time overlaps these intervals. Timings exclude interpreter startup and include instrumentation. This sample includes no remote or native host session.

## A concrete change

The [follow-up](report-plan.md) compared the original completion report with reuse of one branch description within each report. We used six accepted control edits, two fresh projects per edit and alternated which version ran first. Completion objects matched exactly in all six comparisons. Each removed 21 Git invocations. Median completion time went from 866 to 697 ms. Within pairs the median saving was 166 ms or 19.1%. The full scripted local transaction from project creation to improvement review saved 9.9% at the paired median. This excludes agent work. The effect on developer time is unknown. Tests also check an upstream change between reports, so reuse ends with the current report.

## Reproduce

Run these commands from this directory with Python 3.11 or later. The second executes the saved toy apps locally in temporary folders. Only run trusted copies.

```sh
python3 -B replay.py
python3 -B check_outputs.py
```

Inspect the [assignment wrapper](worker-checkout.md), [saved observations](results.json), [input hashes and process counts](profile.json), [paired report outcomes](report-cases.jsonl) and [totals](totals.json). Replaying the files does not recreate agent choices, original clocks or CPU load.
