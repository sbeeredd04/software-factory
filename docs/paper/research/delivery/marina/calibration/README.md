# Sizing the queue

We ran one fresh session per control. Both reached all 72 stage reports in four minutes. The fastest full commit was observed at 185.15 seconds. Scaling that average to four minutes gives 93.3, then multiplying by 1.5 gives a target of about 140. We chose 204 for the measured workload. The mix of tasks differs, so the pilot estimates the necessary backlog only roughly.

| Workflow | First complete commit in seconds | Correct at 240 seconds | Original checks retained | Committed tests at 240 seconds |
| --- | ---: | ---: | --- | ---: |
| sstack 1.1.0-rc.1 | 197.58 | 72 | Yes | 5 |
| Pinned pstack | 185.15 | 72 | Yes | 8 |

The [specification](request.md), [inputs and expected values](theater_oracle.py), [observation records](records/) and [replay results](results.json) stand alone. We used 720 input and report pairs. The sstack worker reported an unavailable independent review. The pstack worker reported self-review without an external cleanup plugin. The 240-second cutoff came from an independent observer. No second request or worker change was part of calibration. Neither score enters the main comparison.
