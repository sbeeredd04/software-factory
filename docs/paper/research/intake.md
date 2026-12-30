# What an informed owner changed before the first edit

Should a bakery require as much notice to cancel a cake as to order one? In [one matched request](../intent-study.md#8-beside-pstack-bmad-and-a-single-implementation-skill) both agents initially assumed it should. sstack raised the question before editing. pstack explained the choice after editing. Both eventually passed. Only sstack's first delivery allowed the intended Thursday cancellation for Saturday pickup.

The [historical trials](../experiments.md) tested **when an agent used an available answer**. Each workflow received the same 24 short requests on small Python projects. A simulated owner knew the intended decisions, read without seeing which workflow wrote the message, and responded only to choices the agent raised. The harness supplied scripted answers, with up to three exchanges before editing. A pass required every applicable hidden check to succeed. The [scorer](paired.py) excludes two README checks that the grader could never satisfy.

## The repeated comparison without adviser calls (H64)

| Workflow | Paused for an answer | Passed first | Passed first on six held out from development |
| --- | ---: | ---: | ---: |
| sstack | 23/24 | 19/24 | 6/6 |
| [Three lines in CLAUDE.md](../three-lines.md) | 22/24 | 18/24 | 6/6 |
| BMAD | 17/24 | 15/24 | 4/6 |
| Plain Claude Code | 6/24 | 7/24 | 1/6 |
| pstack | 0/24 | 3/24 | 0/6 |

sstack got twelve more requests right than plain Claude Code and one more than the three-line instruction. The latter asked the agent to surface choices, list assumptions and keep enduring rules. On this workload a small change to the instructions recovered most of the observed advantage. H64 ended at first delivery.

## The earlier comparison with a correction opportunity (H58)

| Workflow | Paused | Passed first | Reworked | Passed after review | Owner-only points raised before editing | Raised at delivery |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| sstack | 22/24 | 19/24 | 4/24 | 21/24 | 52/58 | 55/58 |
| Plain Claude Code | 0/24 | 3/24 | 20/24 | 18/24 | 0/58 | 50/58 |
| pstack | 1/24 | 3/24 | 20/24 | 20/24 | 3/58 | 53/58 |
| BMAD | 15/24 | 13/24 | 9/24 | 18/24 | 34/58 | 48/58 |

The 58 points were choices the request and project left to the owner. A point counted once per stage if a question or proposed choice touched it. Mentioning it could expose an incorrect assumption. At delivery pstack surfaced 53 of these points. The owner could then request one rework, even on a passing delivery. The table counts all requests after that opportunity, including those left alone.

H58 predicted at least 19 first passes for sstack and a lead of at least eight over both plain and pstack. It met both thresholds. The predicted final lead of at least four over pstack failed at **one**. The [reading analysis](decisions.json) counts 3,966 extra words across sstack's opening and closing messages relative to pstack, alongside 16 fewer revisions. Neither setup time nor developer hours were measured.

## How uncertain is the comparison?

Pair by request. If *b* requests pass only under sstack and *c* only under the comparator, the difference is 100(*b* − *c*)/24 percentage points. Under equal odds among discordant pairs, double the smaller binomial tail for *b* successes in *b* + *c* trials at probability one half, capped at one. For a conservative 95% interval subtract opposite ends of two 97.5% exact binomial intervals for the exclusive-win probabilities over all 24 requests. The union bound allows at most 5% combined noncoverage. See [McNemar and Clopper–Pearson, references 16–17](../references.md#research).

| Outcome | Comparator | *b* | *c* | Difference in points | 95% interval | Two-sided p |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| H64 first | Plain | 14 | 2 | +50.0 | +4.2 to +79.3 | .00418 |
| H64 first | pstack | 17 | 1 | +66.7 | +22.3 to +88.9 | .000145 |
| H64 first | BMAD | 4 | 0 | +16.7 | −12.8 to +40.3 | .125 |
| H64 first | Three lines | 1 | 0 | +4.2 | −16.6 to +23.8 | 1 |
| H58 first | pstack | 16 | 0 | +66.7 | +25.2 to +86.2 | .0000305 |
| H58 after review | pstack | 2 | 1 | +4.2 | −23.1 to +29.7 | 1 |

These are exploratory per-comparison calculations, with no adjustment for multiple comparisons. Independent, comparable request pairs are a modelling assumption. The same 24 requests appeared in both trials, and 18 informed development. On the six held-out H64 tasks, the paired interval against plain extends from −21.0 to +99.8 points. Neither the six tasks nor a p-value of one establishes equivalence.

## Post hoc analysis of which agents paused

The table below cross-tabulates the H64 stop and first-pass events on the same requests. Each row partitions its requests into four mutually exclusive outcomes. The two comparisons reuse the same sstack runs.

| Comparator | Paused before editing | Requests | Both passed | Only sstack | Only comparator | Neither |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Plain | sstack alone | 17 | 2 | 12 | 1 | 2 |
| Plain | Both | 6 | 3 | 2 | 1 | 0 |
| Plain | Neither | 1 | 0 | 0 | 0 | 1 |
| Three lines | sstack alone | 1 | 0 | 1 | 0 | 0 |
| Three lines | Both | 22 | 18 | 0 | 0 | 4 |
| Three lines | Neither | 1 | 0 | 0 | 0 | 1 |

Where only sstack paused against plain, the scores were 14/17 and 3/17. Where both sstack and the three-line baseline paused, all 22 outcomes agreed. Nobody randomly assigned pauses. Difficulty, agent judgement and the message itself could affect both stopping and passing. The pattern suggests an experiment that randomly varies whether the same question gets an answer before or after editing.

## What “plain” meant

The [historical method](../intent-study.md#3-method) used Claude Code subagents with Sonnet 5.6 building and Opus 5.6 simulating the owner. Plain had no added workflow. All arms shared host instructions and lacked nested agents and live hooks. sstack used its kernel on a prepared project. The pstack text came from revision 48669ee2 and BMAD used v7.2.1 without its independent review. H58 used sstack revision ed3d9f7. A larger adviser received 95 of 96 first turns in H58. H64 instructed builders to avoid it, recorded zero calls and used a newer sstack kernel. Differences between trials cannot isolate the adviser's effect.

These trials do not measure an untouched native installation, current versions, a mistaken owner's judgement, or throughput after charging setup. The [fully specified tasks](../counts.md) tell a different story. In two earlier comparisons sstack passed 36/46 and 39/51 against plain's 38/46 and 36/51, at 3.6 and 1.7 times its reported cost respectively.

## Reproduce the numbers

Run at the repository root with Python 3.11 or later. [Matched counts](paired.json) supply first passes, stops, reworks and review outcomes. The public files support recomputing the intervals and totals. They do not contain the raw messages, owner-rule annotations or the joint distribution of stops and passes.

```sh
python3 -B docs/paper/research/paired.py
python3 -B docs/paper/research/decisions.py
```

For an independent check of the last two columns of the H58 table and the post hoc H64 table, the following code requires the unpublished [experiment archive](README.md#optional-verification-against-the-original-archive) and its matching task definitions. Set `EXPERIMENTS` to the experiments directory and `MINI` to the root of the task sets. Only aggregate counts are printed.

```sh
python3 -B docs/paper/research/paired.py --check "$EXPERIMENTS"
python3 -B - "$EXPERIMENTS" "$MINI" <<'PY'
from collections import Counter
from pathlib import Path
import json, sys, tomllib

archive, tasks = map(Path, sys.argv[1:])
rows = json.loads((archive / "openings/h58-rows.json").read_text())
for arm in ("sstack", "plain", "pstack", "bmad"):
    totals = [0, 0, 0]
    for r in rows:
        if r["arm"] != arm:
            continue
        path = tasks / r["set"] / "tasks" / r["task"] / "record.toml"
        rules = tomllib.loads(path.read_text())["requirement"]
        owner = {v["id"] for v in rules if v["tags"]["L0"] == "A"}
        totals[0] += len(owner)
        for i, messages in enumerate((r["read_before"], [r["read_after"]]), 1):
            raised = {x["rule"] for m in messages for x in m["touched"]}
            totals[i] += len(raised & owner)
    print(arm, "total, before, after", totals)

rows = json.loads((archive / "no-adviser/h64-rows.json").read_text())
index = {(r["arm"], r["task"]): r for r in rows}
for other in ("plain", "lines"):
    pairs = Counter()
    for a in rows:
        if a["arm"] == "sstack":
            b = index[other, a["task"]]
            pairs[a["stopped"], b["stopped"], a["r1"], b["r1"]] += 1
    for u, v in ((True, False), (True, True), (False, False), (False, True)):
        counts = [pairs[u, v, x, y] for x, y in
                  ((True, True), (True, False), (False, True), (False, False))]
        if sum(counts):
            print(other, "paused", u, v, "outcomes", counts)
PY
```
