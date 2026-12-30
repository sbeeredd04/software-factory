# Is the first fix aimed at the cause?

**Decision. Keep the diagnostic instruction optional.** All 16 workers finished
both repairs in their assigned versions. The instruction changed how the work
was divided. We found no advantage in accepted outcomes. On this small task,
requiring a separate diagnostic step appears to have added work.

## What changed between copies

We built two Python applications. One calculates supplies for an exhibition.
A second author built a notebook exporter. In each application we constructed
two versions that print byte-identical reports with ten failed and seven
passing examples. In one version, a shared function accounts for nine failures.
In the other, three callers each account for three failures. The tenth is
independent. The two repairs were visible to a worker through the code,
specification and examples. A worker saw only one version.

For example, eight units in a crate of eight should need one crate. One
diagnosis is that the rounding helper always counts one more crate for an
exact multiple. Another is that the caller added a spare unit. Ask the
helper directly for `lots(8, 8)`. A result of two implicates the helper.
If it returns one, inspect the inputs the callers supplied. A general change
to a correct rounding function risks breaking customers who use it directly.
See the [packing key](inputs/first/answer.md) and [export key](inputs/second/answer.md).

The [local plan](PLAN.md) crossed two products, two fault structures, a clean
request or one with distracting history, and a [base task](inputs/request.txt)
alone or with [diagnostic advice](inputs/advice.txt). The advice requests a
test that distinguishes explanations, followed by attention to any independent
remainder. It combines several interventions. A history combines extra length,
irrelevant discussion and unverified suggestions. Neither factor isolates its
individual components.

Sixteen fresh Codex workers ran in shuffled order with at most three active.
Each had a separate directory, the same inherited model and effort, a local
120-second limit and a single permitted source file. Instructions constrained
visibility. There was no operating-system sandbox, native plugin or paid
external evaluation. The operator could see conditions. There was one worker
per cell and no retries. This is a component study for sstack. It cannot
establish how Claude behaves over a week or whether a deployed tracker helps.

## What happened

| Outcome | Base request | With diagnostic advice |
| --- | ---: | ---: |
| Final submissions passing public, held-back and diagnostic checks | 8/8 | 8/8 |
| First change restored the nine related examples, missing treated as failure | 7/8 | 7/8 |
| First changes actually captured that restored the nine | 7/7 | 7/7 |
| Captured first changes that also restored the tenth | 7/7 | 0/7 |
| First-change records unavailable | 1 | 1 |
| Median worker clock in seven usable records | 12.25 s | 22.15 s |

All six complete matched pairs tied on the first-change criterion.
With one missing record in each group, the difference can range from
minus one through plus one. The planned threshold of two additional
qualifying first changes is unreachable even in the best case. The
instruction did separate the main change from the last independent
repair in every captured run. An editor can write several repairs in
one operation. We cannot infer which thought came first.

Both missing captures were in the history condition. The raw contrast
of 6/8 against 8/8 is entirely explained by the scoring rule for missing
observations. All six complete history pairs tied. We have no demonstrated
effect of the notes. The two missing outcomes leave room for a negative
effect. The notes were short, labeled as historical and explicitly
subordinate to the current specification.

**Clock audit.** The first and third workers used an interpreter whose
monotonic clock could not be compared across processes. We retained
both failed captures. After the first three starts, we specified the
observer's Python 3.11 interpreter for clock calls, as recorded in
[the amendment](AMENDMENT.md). The scorer never substitutes the last
submission for a missing first edit. All terminal submissions were present
within 120 seconds by the start and end marker modification times. This
[secondary comparison](timing.json) gives medians of 12.37 and 22.01
seconds respectively. All eight pairs took longer with the advice.
The median within-pair difference was 9.86 seconds. These figures include
local tool dispatch, vary with concurrency and exclude human supervision.
They cannot predict the size of the effect on a different task.

**What caused the repair?** After scoring we restored the original body
of each changed function separately, holding the other changes fixed.
In all eight copies with one shared defect, reversing that one repair
brought back nine failures. In the other eight copies, reversing any
one of three caller changes brought back three. In every copy, reversing
the independent repair brought back only the tenth failure. This result
identifies dependencies of the submitted patches on the tested examples.
It cannot identify an agent's internal explanation or prove that a patch
was unique. See [all 48 reversions](removals.json).

The ten F checks use held-back inputs or new combinations. The eleven P
checks preserve initially working behaviour. The extra diagnostic
examines an additional route that initially fails only in the common
version. We checked all final submissions independently. A sampled
first change was graded on the F group, protections and the diagnostic,
without requiring the unrelated tenth fix. The observer polled every
40 ms. Rapid changes within a poll can be combined. Optional probe logs
omit ordinary Python checks and the two interrupted captures.

## Next question

[Why might the wrong fix look productive?](next.md) gives a two-program
proof, a proposed longer experiment and a way to test removing a step
as models improve. The original fixtures already grouped the nine related
examples ahead of the tenth. The next study must vary order and visibility.

## Replay

Use a trusted copy with Python 3.11 and a standard shell. Review the saved
code first. The grader executes submitted Python in temporary directories.
From this study directory run the following commands.

```sh
set -e
for name in frozen amendment observed
do
  shasum -a 256 -c "$name.sha256"
done
python3 -B inputs/grader.py
python3 -B replay.py | cmp - results.json
python3 -B remove_one.py | cmp - removals.json
python3 -B timing.py | cmp - timing.json
```

The [layout](layout.json) maps jobs to cells. The [terminal submissions](terminal.json)
are separate from the [observations](observed/). The [preparation script](inputs/prepare.py)
created the job copies. The [outside observer](inputs/observe.py) sampled
files while the workers used the [common assignment](inputs/worker.txt).
The [archive script](archive.py) collected final files after all workers
finished. The replay verifies submissions and grades. It cannot recreate
historical clocks or resample worker decisions.
