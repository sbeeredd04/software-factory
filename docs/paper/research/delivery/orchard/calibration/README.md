# Independent sizing run

We gave fresh single-worker sessions a municipal library product with 70 named reports. A release had four minutes, with a passing committed suite and unchanged existing availability behavior. The [specification](request.md) and the [checker](library_oracle.py) used lending, print jobs and room bookings. The 910 input and report pairs include empty and populated examples. This is a workload-sizing exercise. No developer test or later correction was part of the pilot.

| Workflow | First commit passing 24 | First passing 47 | First passing all 70 | Correct at 240 s |
| --- | ---: | ---: | ---: | ---: |
| Current sstack | 69.37 s | 114.22 s | 156.70 s | 70 |
| Pinned pstack | 70.79 s | 125.28 s | 178.05 s | 70 |

We used the faster rate to choose a target of at least 161 reports for the separate trial. Both controls reached the ceiling here. No outcome from these workers enters the matched scores. The [protocol](PROTOCOL.md), [external observations](records/), [scores](results.json) and [replay instructions](../README.md) describe the calculation.
