# What changed across a whole local ticket?

In the command test the native component was faster. Here a complete scripted assignment included Git, setup, writing a known correction and its test, reading the map, selecting work, verification, local completion, improvement review and an independent check of the preview and export. Each workflow ran six times. All 18 succeeded with identical selected export checks, eligible groups and verification outcomes. Every block used a different order.

| Time in seconds, median | Release | Selective Python | Selective Python with two native reads |
| --- | ---: | ---: | ---: |
| Setup | 1.584 | 0.857 | 0.860 |
| Delivery after setup | 4.231 | 3.486 | 3.452 |
| Total | 5.817 | 4.353 | 4.312 |
| Worst total | 6.100 | 4.541 | 4.452 |

Selective Python was faster in six of six blocks. Its median within-block saving was 1.507 seconds or 25.64%. Replacing the two supported Python reads with the Rust prototype was faster in four of six. Its median paired saving was 129 ms or 2.90%. We compute paired savings separately, so subtracting the two marginal medians yields a different number.

The version with Rust missed the [exploratory threshold](PLAN.md). There were just three feature records in this workload and no need to resolve an uncertain product choice. We timed already-built binaries, local Git and 21 subprocesses per run. The timing harness supplied the edit. Example-lock and lint checks were skipped across conditions. No network, actual merge, model generation, deployment, repeat use after setup, or human review was part of the measurement. Results apply to the release and speed-only prototypes. The combined candidate incorporates further changes.

Run `python3 -B replay.py` from this folder to recount [the observations](runs.jsonl). The [saved summary](results.txt) gives paired differences for setup, delivery and total.
