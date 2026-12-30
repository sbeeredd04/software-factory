# When a higher count hides a lost feature

A change replaces cancellation with booking and export. The total rises from
one to two, while a customer loses the ability to cancel. A separate protected
check would stop the loss if it covered cancellation. What if it did not?

## Two ways to describe the same comparison

The [improvement evaluator](../../../plugins/factory/factory_cli/improvement_trial.py)
accepts historical counts (schema 1) and a fixed inventory of named outcomes
(schema 2). For each case, let B and A be the sets that passed before and after.
The count test rejects a decrease in size. The named test rejects any member of
B missing from A. A lost outcome vetoes review even when the total increases.
Both formats require other conditions to pass and neither grants permission to
adopt a change. Use the [named example](../../../plugins/factory/skills/improve/references/named.json)
for new retention claims.

## Finite check

Vary one fresh case across every ordered pair of subsets of four outcomes.
Hold the handoff and control fixed at four passes each. Keep two sources,
positive protection flags and a minimum gain of one on the completed metric.
Each outcome has four possible histories, giving 4⁴ = 256 pairs. Three histories
preserve past successes, giving 3⁴ = 81 acceptable pairs. Sixteen are ties and
65 add work. At least one outcome is lost in the remaining 175.

| Evaluator | Reject | Hold | Refer for review | Losses held | Losses referred |
| --- | ---: | ---: | ---: | ---: | ---: |
| Counts only | 93 | 70 | 93 | 54 | 28 |
| Named outcomes | 175 | 16 | 65 | 0 | 0 |

The count rule missed 82 losses, including 28 sent to review. A hold already
prevented referral in the other 54. The named rule matched the independent
bit-mask check in every pair. The [driver](retention.py) calls both formats in
the current evaluator. These are constructed pairs, not estimates of how often
developers lose features. A test that misses a fault or a renamed feature with
an unreliable identity can still mislead the comparison. The separate
[cancellation experiment](delivery/quay/stress.md) demonstrates the first risk.

From the repository root, compare the output with the [saved result](retention.json).

```sh
set -eo pipefail
python3 -B docs/paper/research/retention.py | cmp - docs/paper/research/retention.json
```
