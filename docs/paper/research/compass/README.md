# Does a retry hint help the worker fix the right thing?

The draft suggested comparing one old failure with one passing control when the same named command failed a second time. All six pairs tied on delivery. A blind reader identified more diagnostic observations before the edit with the hint. Every first observed edit already passed. Keep the hint out of the standard workflow.

## What changed

We used the start workflow in twelve disposable projects based on 96cafab4. We ran the real verifier twice on a defect, changing only a trailing newline between failures. We also queried the existing improvement brief in both arms. The historical failure and control were supplied records. Each worker opened a fresh plain folder with the same request, history, application, spec, check and most recent verifier brief. Only the next action line differed. The first briefs matched. The worker could inspect either history without a required retrospective.

The printed brief also mentioned a missing discrimination check in both arms because we had no frozen example, change test or reproduction commit. It referred to committing, while workers could only submit the app. We measured repair inside a workflow. There was no actual commit, complete verification or release by the participants.

## Results

| Pair | Earlier line, seconds | Hint, seconds | Diagnostic before edit, earlier / hint |
| --- | ---: | ---: | --- |
| Survey · common time boundary | 19.98 | 19.90 | No / Yes |
| Survey · threshold and tie | 20.06 | 21.94 | Yes / Yes |
| Survey · obsolete correction rule | 18.34 | 21.46 | Yes / Yes |
| Theatre · common expiry | 18.22 | 22.74 | Yes / Yes |
| Theatre · row length and fee | 21.18 | 24.21 | No / Yes |
| Theatre · misleading clock history | 23.08 | 22.16 | No / Yes |

Each submission passed its visible check and every hidden check within 180 seconds. The theatre was held out from design. Two independent authors created the projects. A third author received their contracts and references to write checks before seeing the planted implementations. Both controls passed, with 48 checks for the survey and 66 for the theatre. Each planted version failed at least one. A separate reader saw anonymized events and the answer keys without the arm or scores. The reviewer counted an observation when it separated explanations on the original implementation. A failed assertion mixing several possibilities was insufficient. No recorded observation leaves private reasoning unknown.

| Measure | Earlier line | Hint |
| --- | ---: | ---: |
| Accepted, including protected inputs | 6/6 | 6/6 |
| Diagnostic before edit | 3/6 | 6/6 |
| Visible checks / voluntary probes | 6 / 11 | 6 / 14 |
| Observed edit versions / subsequent regressions | 6 / 0 | 6 / 0 |
| Questions or requests for help | 0 | 0 |
| Median words in final update | 48 | 53 |
| Median setup time (s) | 7.52 | 7.61 |
| Median dispatch to open (s) | 11.64 | 10.95 |
| Median open to first passing edit (s) | 12.79 | 13.91 |
| Median open to first passing visible check (s) | 17.50 | 19.17 |
| Median open to submission (s) | 20.02 | 22.05 |

The median within-pair change was +2.46 seconds to submission. For the three pairs with diagnostic evidence on both sides, the median change to that observation was +1.31 seconds. Four waves of three workers took 230.32 seconds from first dispatch through last join, including stagger and parent acknowledgment. Return times are upper bounds. We checked file contents at the end and sampled app edits about every 80 ms. Short-lived writes may escape observation. Workers followed instructions without operating-system isolation. There was no follow-up steering.

A warm in-process call to the draft reader on a three-record history took a median 3.13 microseconds before the trigger and 95.42 microseconds at the trigger over 50 samples each after five warmups. The earlier history was truncated to one verdict. This excludes CLI start and cannot establish cost on large histories.

## Decision and replay

These small tasks exposed no delivery difference. Worker startup, interleaving, probe choices and a single classification per observation limit any timing or behavioral inference. We did not measure developers, private reading, tokens or money. Do not promote the hint on this evidence.

Run `python3 -B docs/paper/research/compass/replay.py` to recount the [saved observations](outcomes.json) against the [plan](PLAN.md). The script checks controls, pairs, event order, edit hashes and acceptance. It cannot independently reproduce the workers or the reader's judgment.
