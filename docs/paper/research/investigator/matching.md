# Can a passing ticket answer the wrong question?

Two inventory tickets fail under a check called `test`. The first passing ticket
in identifier order tested payments. The only ticket that passed the inventory
command is farther down the list. Which ticket would the investigator open?

The [earlier investigation](README.md) supplied one passing comparison under each
relevant label. The nine distractors used other labels. Those histories could not
detect a comparison chosen solely by identifier order.

## A controlled counterexample

Hold two inventory failures fixed. Give sixteen passing tickets the same label.
One used the inventory command. Each of the fifteen others ran a different
command. Place the inventory pass at each possible position in turn. In a
separate case, remove the match by replacing its command with an unrelated one.
Score the suggested ticket against the known position, or require no suggestion
in the final case.

| Choice | Correct ticket when available | Abstained when absent |
| --- | ---: | ---: |
| First passing ticket by identifier | 1/16 | 0/1 |
| Match recorded commands | 16/16 | 1/1 |

The [driver](matching.py) reconstructs the previous rule using the first
eligible identifier. We checked it against a saved copy of the pre-edit
implementation in all seventeen cases. It calls the [current investigator](../../../../plugins/factory/factory_cli/improve.py)
with each synthetic history in memory. The three original briefs also match
their stored JSON values. Their historical model results stand unchanged.

## What the fix establishes

The investigator now looks for a passing ticket covering every command that
failed across the two displayed examples. It prefers the fewest extra commands,
then the first identifier. A passing label alone still counts toward the
label-level `pass_only` total. A missing match leaves `comparison` null. A pair
with no recorded commands can match another commandless check by label only.
Malformed commands and ambiguous duplicate records cannot establish a match.
The brief never emits the commands.

These are placements of one constructed example. The results measure retrieval
under exact command equality. Equivalent commands spelled differently can be
missed, and identical command lines may exercise different code or environments.
Nothing here measures whether a person or agent diagnoses the fault or saves
time.

To replay the [results](matching.json) from the repository root, run the following.

```sh
set -eo pipefail
d=docs/paper/research/investigator
python3 -B "$d/matching.py" | cmp - "$d/matching.json"
```
