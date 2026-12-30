# How much can a missing declaration hide?

One missing read hid all 15 downstream checks in a ring with one route per stage. With two routes, every single deletion preserved all 15. The location of a second omission mattered. Of 2,016 pairs, 60 lost checks. Among the 16 pairs that removed both inputs to the relays at one stage, 15 lost checks.

The [earlier study](graphs.py) held the declarations complete. Here the intended connections stay fixed while the map loses information. The [selector](../../../plugins/factory/factory_cli/feature_select.py) agreed with an independent model of the remaining map in all 2,610 cases, including the two intact controls. The losses below compare its output with the intact map.

## What the traversal guarantees

**Proposition 1.** Fix a finite map and a change. Assume the lookup index returns exactly the pairs that the declared overlap rule accepts. Let the starting data be the outputs of features whose files changed, plus any data names matched directly by changed paths. Begin with the file-matched features. Repeatedly add readers of the starting data and of outputs from features already reached. Stop when this set stops growing. The [AD-17](../../ARCHITECTURE.md#ad-17-feature-map) traversal returns exactly this set plus the writers of starting data, split between runnable and skipped features. All references to reading or writing a name here include overlap under that rule.

**Proof.** The queue starts with the starting data. Every subsequent enqueue is an output of a reader reached by an earlier queue item. By induction every such reader belongs to the stated closure. Each name enters the queue at most once, so the queue empties even on a cycle. At that point every output of a file match or reached reader has been processed, and every reader of those outputs and the starting data has been reached. Thus the result contains the whole closure. The selector adds other writers of starting data separately. A writer contributes further outputs only if it was also reached as a reader or file match. Status and test availability enter only after traversal.

The overlap assumption matters. Two glob patterns can have a common concrete match even if the matcher rejects the pair. Here every output is literal and each route leg has a distinct directory.

## Two cyclic maps

Sixteen checkpoints form a ring. The edit always touches only `checkpoint-0.py`. Stage `i` leads from checkpoint `i` to its successor, wrapping from 15 to 0. The 64-feature map has one route per stage. The 80-feature map has two. Each route has two reads.

```text
checkpoint i  →  relay i  →  next checkpoint
```

Each relay is either verified with no tests or pending, in progress or blocked with a command. All are skipped. The declarations mix literal files, directory prefixes and globs. Each stage also has another writer of the first route's input. Its private output feeds a side feature. Checkpoints, other writers and side features each have one eligible check.

On either intact map the selector returns 17 commands. These cover the edited checkpoint, the 15 downstream checkpoints and the other writer at stage 0. No side feature or later co-writer runs. The selector skips 16 or 32 relays. A traversal that stopped at skipped readers would miss all 15 downstream checks.

## Remove one or two reads

The [driver](reach.py) removes each ring read in turn and then every unordered pair. It leaves files, writes, eligibility and side declarations alone. A reference calculation uses the coordinates of the missing legs, without invoking any matching or traversal code. It predicts the last reachable checkpoint and every relay with an intact input from a reachable checkpoint. The driver checks the sorted run list, commands, skip records and reason kinds. It also checks the distribution of losses against the counts proved below.

| Routes per stage | Missing reads | Maps losing any downstream check | Lost checks / opportunities | Largest loss |
| ---: | --- | ---: | ---: | ---: |
| 1 | One | 30 / 32 | 240 / 480 | 15 |
| 1 | Two | 495 / 496 | 5,080 / 7,440 | 15 |
| 2 | One | 0 / 64 | 0 / 960 | 0 |
| 2 | Two | 60 / 2,016 | 480 / 30,240 | 15 |
| 2 | Both relay inputs at one stage | 15 / 16 | 120 / 240 | 15 |

The last row is a subset of the preceding row. Each map offers 15 downstream checks. The edited feature and direct co-writer stay outside that denominator.

**Proposition 2.** For a ring of `n ≥ 2` checkpoints, checkpoint `j` with `1 ≤ j < n` is lost exactly when at least one of the first `j` stages loses a read on every route.

**Proof.** A reachable checkpoint reaches its successor if and only if some route retains both legs. A skipped relay still passes on its output by Proposition 1. No other writer can start a route, and there is no way to enter a later checkpoint from outside its preceding stage. Induction along the ring gives the claim. Breaking only the return to the edited checkpoint costs no downstream check.

Let `C(a,b)` count unordered choices of `b` items from `a`. With one route, `C(2n,k) − C(2(n−j),k)` deletion sets of size `k` lose checkpoint `j`. Subtract the choices that avoid its first `2j` reads. With two routes a single deletion cannot break a stage. A pair breaks one precisely when it removes one leg from each route there. Each of the first `j` stages contributes four such pairs, giving `4j`. Restricting deletion to both relay inputs gives just `j`. At `j = n−1` these counts give the number of maps losing any checks. Summing over `j` gives lost checks.

The [counts](reach.json) give equal weight to deletion sets of a given size in a fixed map. The second route is a genuine extra dependency in the fixture. Inventing extra declarations could select unrelated checks. The study estimates neither how often omissions occur together nor whether any lost check would have failed. It runs no mapped commands.

## Reproduce

From the repository root with Python 3.11 or newer, compare fresh output with the saved result.

```sh
python3 -B docs/paper/research/reach.py | diff -u docs/paper/research/reach.json -
```
