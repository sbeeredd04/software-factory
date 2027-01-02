# When should the observer suggest a change of course?

Two controls can produce the same output. Suppose disabling a cache leaves a duplicate
row, and independently disabling indexing also leaves a duplicate. Each experiment
rules out a different explanation. The original observer warned after the second
result. The revised observer lets this investigation continue.

## Design

One author labeled [25 synthetic traces](cases.json) from the [product goal](../../../PRD.md)
and [operator guidance](../../../../plugins/factory/references/progress.md) and froze the
[SHA-256 digest](cases.sha256) before reading the observer implementation or running it.
Each trace includes a rationale. The labels answer whether a warning would be useful
**at the end** of that trace. A correction can resolve an earlier loop.

- **Redirect** means a repeated attempt, diversion or failure warrants a warning.
- **Continue** includes productive investigation, refutations, a first failure,
  a return to the assignment and rechecking a changed build.
- **Unknown** means the record lacks enough context to decide.

The [driver](replay.py) gives the observer only the notes and simulated verdicts.
It collapses consecutive identical submissions as the recording protocol does.
It calls the Python summary function in a temporary plugin copy. Any final signal
counts as a warning. It scores each trace once, with no credit for warning earlier.
The [record](results.json) includes all signals, even for ambiguous traces.

## Results

| Observer | Warnings warranted and given | Missed warnings | False warnings | Correctly quiet | Unscored |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 7/8 | 1/8 | 2/14 | 12/14 | 3 |
| Revised | 7/8 | 1/8 | 1/14 | 13/14 | 3 |

Only `two-controls` changed. For two matching criterion and evidence pairs, the
revision suppresses the repetition warning when both outcomes are `refuted` and
the reported changes differ after normalization. A third match restores the warning.
Different wording can also disguise a repeated conclusion. These labels do not
measure the frequency of that risk.

Both observers warned on `changed-build` even though a new write guard had been
tested. Both missed `semantic-loop` when the same observation changed from “Two
copies appeared” to “The same row was imported twice.” Neither warned on the
ambiguous duplicate submission. Both warned on the unclear control and the
unordered combination of notes and failed verdicts. All three remain unscored.

The revision was chosen after seeing the original errors. These are development
cases with shared examples and one labeler. The exercise measures advisory signals
only. No agent acted on advice. It gives no estimate of field error rates, time
saved or completed work. A fresh test would need unseen investigations labeled
by separate reviewers, including paraphrased refutations and changed builds.

## Replay

From the repository root with Python 3.11 or newer, compare the report byte for
byte. The `current` column refers to the [observer used in the study](observer.py.txt).
The driver checks its source digest, reverses the two trial edits in a temporary
copy using [the recorded changes](baseline.json) and checks the original source
digest. It writes no project state. The [tests](../../../../tests/test_progress_observer_study.py)
also compare the live observer’s signals with each recorded decision on both
trace sets. These traces supply the notes directly. The [handoff test](../../../../tests/test_assignment.py)
checks which notes survive the local cache limit.

```sh
study=docs/paper/research/progress-observer
python3 -IB "$study/replay.py" | diff -u "$study/results.json" -
python3 -m pytest -q -p no:cacheprovider tests/test_progress_observer_study.py
```

## Did the result transfer?

After freezing the change, another agent received the PRD and the observation
format. It wrote and labeled [16 new traces](transfer.json) without seeing
the earlier cases, implementation or scores. We froze its labels before
[scoring](transfer-results.json). Both versions produced the same counts.
The first set contains notes and verdict histories. The new set has notes
only. The different mix prevents a direct estimate of a population error rate.

| Set | Version | Useful warnings given | Unnecessary warnings | Unknown |
| --- | --- | ---: | ---: | ---: |
| Development | Prior | 7/8 | 2/14 | 3 |
| Development | Revised | 7/8 | 1/14 | 3 |
| Fresh | Prior | 2/6 | 2/7 | 3 |
| Fresh | Revised | 2/6 | 2/7 | 3 |

The two useful warnings followed explicit stalls. The four misses involved
an unrelated visual change, a withdrawn decision, a duplicate launch and a
missing approval. These failures require evidence about the assignment,
jobs or authority. The observer saw only what the worker wrote. In the
opposite direction, both versions warned on repeated reliability trials
and on the third step of a productive reduction of a failing example.
One bounded exception cannot classify these cases.

Keep the signal advisory. The development improvement did not transfer.
Before changing the observer again, test whether a reference to the actual
job or active decision resolves a case that free text leaves ambiguous.
Keep labels and observed state independent. Replay from this directory with
`python3 -IB replay.py --transfer | cmp - transfer-results.json`.
