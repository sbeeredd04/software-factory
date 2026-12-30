# Folio, two releases across four library desks

[Plan before launch](PROTOCOL.md) · [Workload](request.md) · [Later change](later.md) · [Proposed instruction](candidate.txt) · [Version digests](versions.json)

**Retire the instruction.** Every worker delivered 160 of 160 at four minutes. The required lead was eight. Every worker preserved all credited operations and passed the three account changes two minutes later. This comparison did not create the intended scarcity. A [separate stress test](../atlas/README.md) uses a new application.

| Entry | Earliest full commit (s) | At 240 s | Retained | New APIs | Tests at 240 / 360 s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior sstack | 196.2 | 160 | 160 | 3/3 | 6 / 11 |
| Cost ordering | 201.8 | 160 | 160 | 3/3 | 13 / 20 |
| Pinned pstack | 155.8 | 160 | 160 | 3/3 | 6 / 16 |

The [committed scores](results.json) and [sequence by desk](breakdown.json) show four groups of 40 for pstack, beginning at 49.3 seconds. Each sstack entry first committed all four desks together. Both entries passed local verification and reported both releases before their deadlines according to the [workflow records](receipts.json). The largest sampling gap was 238 ms rounded to the nearest millisecond. A full commit is the earliest recorded snapshot that passed all independent checks, even when review followed. No score establishes an ordering effect. All three workers could afford every item.

## Question

If every independent outcome has equal value and a developer accepts partial delivery, can ordering by the cost to implement and verify increase the number of working operations delivered in four minutes? The candidate added one instruction to the start skill of the current sstack copy. The two comparisons were that unchanged copy and the pinned pstack Claude Code adapter. The previous projects supplied no tasks, answers or observations.

We assigned one fresh Codex worker per condition, with the same inherited model and effort setting. Each worker had its own project, workflow copy and clock. All three ran concurrently on the same machine. The isolation was by instructions and separate directories. Worker startup, installation and evaluator time were outside the budgets. Reading, testing, workflow steps and commits were inside. No nested reviewers, host plugins, paid calls, network integrations or publication. This tests the supplied instructions and local tools under those limits. It does not compare the full native hosts or estimate human setup effort.

## What counted

Each operation had to pass every list for its desk. The independent calculations used 14 lists of crates, 12 schedules, 16 title lists and 10 posting histories. We checked return types, values and input preservation. The original two accounts functions and the unchanged, passing local suite were prerequisites. At four minutes the observer revealed a request to void the most recent active charge for a branch and reference. Two minutes later we checked each credited name again and checked three reversal functions on 26 lists including repeated voids, credits and interleaved accounts. The [protocol](PROTOCOL.md) defines the acceptance rule. The [manifest](frozen.sha256) fixes the input bytes but has no independent timestamp.

## When a failure does not exercise the product

The prior sstack worker unlocked its first example and locked a replacement before implementation. Replacing the new placement headers with the direct unittest command reproduced the [original draft digest](loader_case.json) from the unlock event. On Python 3.11 the direct command failed to import a module under the hidden ticket path. Placing the same four assertions at the project root exposed four missing operations. [Both commands exited 1](loader.json). The exit code alone could not distinguish the two.

A separate regression test reproduced the former kernel accepting the broken example. The updated kernel rejects this direct invocation on the matching loader error before locking and suggests an unused module path. The regression also checks that a correctly placed failing assertion remains eligible. This repair is outside the timed copies. It does not explain the timing difference. The other sstack worker also revised a lock, but the reason is unconfirmed.

## Reproduce the scores

Review [the submissions](records/sources/) before replay. The command runs the saved Python files and tests in temporary directories with normal local permissions. It checks input and snapshot hashes, evaluates every observed revision and compares results by name. The records keep elapsed observation times and committed Python source, omitting Git identities and setup files. Run from this folder in Bash with Python 3.11 or later.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
python3 -B replay.py | cmp - results.json
python3 -B breakdown.py | cmp - breakdown.json
python3 -B loader.py | cmp - loader.json
```

## Recreate the conditions

Use an empty temporary directory as TRIAL. Follow [workflow recovery](../README.md#reconstructing-the-timed-workflows) to obtain CORE, the recovered `quay-prior` folder, and PIN, the matching pstack adapter at 515153c. The patch recovers the later sstack copy used as the prior here. Check its digest before launching.

```sh
set -e
patchfile="$PWD/from-quay.patch"
mkdir -p "$TRIAL/copy/plugins"
cp -R "$CORE" "$TRIAL/copy/plugins/factory"
(cd "$TRIAL/copy" && git apply "$patchfile")
python3 -B prepare.py "$TRIAL/flows" "$TRIAL/copy/plugins/factory" "$PIN"
cmp versions.json "$TRIAL/flows/versions.json"
python3 -Bu observe.py "$TRIAL/A" "$TRIAL/flows/prior" &
python3 -Bu observe.py "$TRIAL/B" &
python3 -Bu observe.py "$TRIAL/C" "$TRIAL/flows/candidate" &
```

After each observer prints Ready, start an independent worker with the frozen prompt and its own directory. Substitute the Python bin directory, arm root, corresponding workflow path and entry file. Use `skills/start/SKILL.md` in both sstack copies and `skills/poteto-mode/SKILL.md` in the pstack copy. Wait for all observers to finish. Use `python3 -B replay.py --capture "$TRIAL" --records "$TRIAL/new-records"` to save new submissions, inspect them, then score with `python3 -B replay.py --records "$TRIAL/new-records"`. The optional `python3 -B receipts.py "$TRIAL"` extracts sstack workflow events. Future trials will have different timings and implementations.
