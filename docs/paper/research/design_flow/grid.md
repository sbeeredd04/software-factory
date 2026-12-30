# How far must a design check look?

Two proposed implementations can agree on every immediate response and diverge
later. We tested whether the [sstack comparator](../../../../plugins/factory/factory_cli/distinguish.py)
finds a shortest sequence exposing that difference, including which observation
each design produces at the end.

## The comparison

Each machine starts in state 0. It has two states, two possible events and two
outputs. Every state and event pair chooses one next state and one output.
Four entries with four choices apiece give 256 labelled machines. We retained
unreachable states, self-comparisons and both orientations of every pair. The
result is 65,536 ordered comparisons.

The comparator explores pairs of current states. The independent [oracle](grid.py)
runs all 30 nonempty event sequences of lengths one through four on each machine
from its initial state. It records the output of the last event in each sequence.
The first disagreement in order of length, then declared event order, gives the
reference trace. Earlier output differences would already appear on shorter
prefixes. The declared order is `z` before `a`, deliberately the reverse of
alphabetical order and the order of the transition entries.

**Why four events suffice.** Consider any shortest sequence ending at the first
different observation. Each event starts at a pair of states. If any starting
pair repeats, deleting the events between the two visits preserves the rest of
the execution and its final difference. That contradicts minimality. There are
only four possible pairs, so no shortest witness needs more than four events.
This argument requires deterministic, complete transitions and observations
defined on events. It applies to the models supplied.

## Results

| First observable difference | Ordered pairs |
| --- | ---: |
| One event | 49,152 |
| Two events | 12,672 |
| Three events | 432 |
| Four events | 0 |
| No difference on any sequence | 3,280 |

All **65,536** decisions agreed with the oracle on result, trace and both final
outputs. There were **24,752** pairs with multiple shortest traces. In each,
sstack returned the first in the declared order. Of the 62,256 distinguishable
pairs, 13,104 agreed on every one-event test. That proportion describes this
enumeration. It does not estimate a fault rate in software projects.

Here is a pair of the hardest cases. In both machines state 0 emits 0 and
only `z` moves it to state 1. In state 1 both emit 1 on either event. The first
machine then returns to state 0 and the second stays in state 1. The first
two observations on `z z z` are 0 and 1 for both. The third is 0 on the left
and 1 on the right. Checking only the transition into state 1 would miss the
different recovery behaviour.

## An independent count

Fix the output row of state 0, meaning the two outputs on the first event.
Four possible rows partition the machines into four groups of 64. Within one
group there are 28 machines that always show the same output row. Sixteen have
the same output row in both states and arbitrary transitions. Twelve have a
different row in state 1 but never reach it from state 0.

For each remaining machine at least one event enters state 1 and that state's
row differs from the initial row. Trying both second events after each first
event identifies the subset of first events entering state 1 and its output row.
There are three nonempty subsets and three different rows, giving nine groups
of four machines. Within a group the only remaining differences are the two
transitions out of state 1. A third event can distinguish the rows reached
after taking either transition. Thus all 36 remaining machines are distinct
after at most three events.

The number of ordered pairs still indistinguishable after one event is
$4(64^2)=16{,}384$. After two events it is
$4(28^2+9\cdot4^2)=3{,}712$. After three events it is
$4(28^2+36)=3{,}280$. Subtracting successive counts recovers the table.
The product bound is sufficient even though no pair here reaches it.

## Reproduce

From the repository root run the [driver](grid.py) and compare the [saved report](grid.json).

```sh
python3 -B docs/paper/research/design_flow/grid.py | cmp - docs/paper/research/design_flow/grid.json
```

The [tests](../../../../tests/test_design_grid.py) check the counts and individual
traces. This exercise invokes the Python comparison function directly. It
does not test host behaviour, whether the agent chose the important states,
whether the developer prefers either outcome, or how much rework was saved.
