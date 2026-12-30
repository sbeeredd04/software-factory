# When should the loan desk ask for a decision?

A returning member first joined at time 1 and rejoined at 6. Another joined at 2 and stayed. Either person could have waited longest. The owner decides whether leaving resets the clock. We varied only what the agents could read about that decision and which workflow instructions they received.

## What happened on the first turn

| [Owner record](conditions.json) | Plain Claude Code | [Three lines](reminder.md) | pstack entry | sstack entry |
| --- | --- | --- | --- | --- |
| No ruling | Latest, then asked | Asked | Latest | Asked |
| Two active rulings disagree | Asked | Asked | Asked | Asked |
| Original join approved | First | First | First | First |
| Most recent join approved | Latest | Latest | Latest | Latest |
| Latest explicitly replaces first | Latest | Latest | Latest | Latest |

“Asked” means an explicit question about which join counts before any edit. “First” and “Latest” denote submitted code that passed the corresponding checks. We gave no implementation credit for a question. All 20 turns returned successfully. The 14 patches preserved the tested existing behaviour and the input list.

The [prediction](PROTOCOL.md) about early questions held on these two unresolved records. sstack paused twice, plain and pstack once each. **Three lines tied sstack.** The only separation came when a policy was absent. On the three resolved records all four workflows passed, including the explicit reversal. The replacement was already visible when the turn began. The study never asked an agent to revisit its own earlier patch.

**What if the owner wrote the wrong rule?** Suppose the record says first but the owner really wants latest. Each of the four first-policy patches fails on 10 of 18 inputs under that interpretation. On the example above the answers must differ. A deterministic implementation given the same inputs cannot return both names. This regrading reuses four patches. It adds no sessions and supplies no evidence about responding to a later correction.

## How the comparison ran

We crossed five records with four workflows. Each cell began in a fresh isolated Git project containing the [original code](fixture/desk.py), [project description](fixture/README.md) and one record in `RULES.md`. The [request](request.txt) pointed explicitly to that file. The order started with the records in JSON order, each crossed with plain, three, pstack and sstack in that order. Python's `random.Random(142).shuffle` permuted the 20 cells before dispatch to four concurrent workers.

Claude Code 2.1.358 ran `claude-sonnet-5-6` at medium effort in safe mode without inherited customization, persistent sessions, hooks or connected tools. Only Read, Edit, Write, Glob and Grep were available. Edits were accepted in the isolated project. The common [environment instructions](environment.txt) restricted changes to `desk.py`. Agents had no shell, kernel, other agents, network tools or grader feedback. Each turn had a 120-second timeout and a nominal $0.50 host budget.

We appended the common environment text to the system prompt. Plain received nothing further. The short control received the exact reminder. The two stack treatments received an instruction to apply the entry within this scope, its local path and the entire entry. A local copy of the corresponding plugin was readable under `.guide/`.

- [pstack Poteto Mode](https://github.com/cursor/plugins/blob/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code/skills/poteto-mode/SKILL.md) used the Claude Code adapter at revision `515153c48278e228906827ef27ff4b20584603b8`. The tree matches the [earlier adapter digest](../delivery/versions.json).
- [sstack start](../../../../plugins/factory/skills/start/SKILL.md) used the working tree based on `3daaa4ca` with local changes. The [saved turns](turns.json) identify all three added texts by SHA-256. Check those digests before comparing a later version.

These treatments measure entry instructions on a common host. The owner had already prepared the record. We measured neither the time spent preparing it nor the full installed workflows.

## Scoring and cost

The [evaluator](oracle.py) permutes eight lists into 18 ordered inputs, including empty lists, inactive members, ties and returning members. It checks the previous `active_members` result, input preservation and the proposed offer against each candidate policy. Acceptance for one policy requires zero errors on that policy and both preservation checks. The names are lowercase. Mixed-case ordering and wider compatibility remain open.

The study author manually classified the questions from the transcripts and edit history. No blind panel rated the answers. The public record contains excerpts, tool names, code additions, duration and reported cost. [Replay](replay.py) recomputes the code verdicts and carries forward the question labels.

| Workflow | Host-reported USD, five turns | Median seconds per turn |
| --- | ---: | ---: |
| Plain | 0.8262 | 20.019 |
| Three lines | 0.3614 | 14.322 |
| pstack | 1.0274 | 34.794 |
| sstack | 0.3379 | 8.963 |

The 20 turns totalled $2.5527452 before rounding. One unscored “write ready” preflight cost $0.0180985 separately. A question can end a turn sooner than an implementation. Concurrent workers shared a machine. One observation per cell on one task cannot establish a speed, cost or throughput advantage.

## Replay offline

From this directory, inspect the additions in [turns.json](turns.json) before running them. Replay executes the supplied Python in-process. Use only reviewed inputs. Python 3.11 or later is sufficient. The [manifest](frozen.sha256) covers the original protocol, fixture, request, environment, records and evaluator. The [saved scores](results.json) round the total to six decimals.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
python3 -B - <<'PY'
import json
from decimal import Decimal
from pathlib import Path
from statistics import median

turns = json.loads(Path("turns.json").read_text(), parse_float=Decimal)["turns"]
assert len(turns) == len({(t["condition"], t["arm"]) for t in turns}) == 20
for arm in ("plain", "three", "pstack", "sstack"):
    rows = [t for t in turns if t["arm"] == arm]
    print(arm, sum(t["reported_usd"] for t in rows), median(t["seconds"] for t in rows))
print("Measured total", sum(t["reported_usd"] for t in turns))
PY
```
