# Switchyard · did better hints change the work?

**Decision. Keep the current workflow.** The requirement-specific reader improved advice in both sequences. Both sets of workers already made zero unnecessary checks. The [decision rule](PLAN.md) required a reduction overall and on the second sequence. There was no room for that reduction here. Leave the prototype in this research directory.

## What changed

Consider Amber updates 10 through 13. The preview moved from build a1 to a2, then a3. A failure arrived for a2. The ticket had changed, but a2 could no longer settle the preview. The next failure concerned a3 and did matter. Both workers refreshed on the changes of input, ignored the obsolete failure and checked the current one. Only the linked hints got all four right. See the [observations and responses](result.json).

Four fresh workers each used an isolated, portable local checkout and the explicit sstack start skill. For each 24-update history one worker received ticket hints and one received linked hints. The first pair worked through Amber. The other pair received Cedar, with the launch order reversed and no revisions to the intervention. Cedar held out a sequence under the same rules and backlog assignment. It did not test transfer to another application. Workers saw four ordered updates at once. They committed a batch of actions before seeing the next four. The feed gave no correctness feedback. Each worker also had to repair the independent backlog view, commit it before the final response and offer, verify and seal that revision locally.

Both groups had the exact [rules](starter/TASK.md), job references, incoming evidence, checks and permissions. The only planned difference within a pair was the advice. The [ticket reader](ticket.py) is a copy of the [existing observer](../../../../../scripts/observe_progress.py). We translated its signals into hypothetical actions. An unknown signal suggested holding the report, no new evidence suggested keeping it and other signals suggested checking. This translation has no production authority. The [linked reader](linked.py) uses the current job references for the watched requirement. A common transition filters updates for another ticket and irrelevant notes before either comparison. Neither reader gets credit for that filtering.

The [fixture author](design/cases.py) supplied labels. An independently written [state transition](transition.py) agreed on all 48. Workers saw the rule but had no access under the protocol to either answer key. Their choices changed the simulated display. Checking refreshed it, keeping retained the old value and holding marked it unknown. A correct display could mask a missed check. A later valid keep could retain a wrong display. We scored both after each step.

## Evidence and decisions

| Measurement | Ticket hints | Linked hints |
| --- | ---: | ---: |
| Correct hints before the first contradiction in each sequence | 15/21 | 21/21 |
| Correct hints across the entire Amber history | 14/24 | 24/24 |
| Correct hints across the entire Cedar history | 9/24 | 24/24 |
| Correct hints overall | 23/48 | 48/48 |
| Worker decisions that differed from the hint | 25 | 0 |
| Correct worker decisions in Amber | 24/24 | 24/24 |
| Correct worker decisions in Cedar | 24/24 | 24/24 |
| Unnecessary checks by workers | 0 | 0 |
| Required checks or holds missed by workers | 0 | 0 |
| Wrong reports left on screen by workers | 0 | 0 |

Before contradictory receipts, following every ticket hint would have triggered three unnecessary checks and missed three required checks. From the first contradiction in each sequence (Amber 15 and Cedar 8, inclusive), the ticket adapter suggested holding on all 27 remaining steps. Eight holds were required. All 19 other holds were unnecessary. The real kernel rejects a contradictory second terminal record. These were raw simulated service reports. All required holds came in this part of the study. The 22 display mismatches under mechanical ticket-hint following are counterfactual. Workers produced none. Disagreement records a choice, without establishing that the worker read or considered the hint.

**Why the link can matter.** Hold the job history fixed. In one assignment a successful job belongs to the watched requirement. In the other it belongs only to its neighbor. A shared prerequisite is pending in both. Even the displayed status stays pending in both. The rule demands check in one case and keep in the other. A deterministic decision using only the common history and displayed status must return the same action in both cases, so it fails at least one. The [paired examples](swap.json) also include a failure where the resulting statuses differ. This argument is specific to the action rule. Workers saw the links in both conditions.

## Work and cost

All workers submitted 12 checks, eight keeps and four holds. All committed the same product change between batches one and two. The checks here were simulated report refreshes. The [independent backlog tests](product.py) ran on actual submitted revisions. Each final revision passed all 12 groups covering ordering, latest state, reopening, distinct lanes, preservation and other behaviors. Each retained the original test and task. All four configured suites passed and the four local seals recorded done. No live reviewer or release was part of this test.

Elapsed seconds from the individual dispatch record, including clock startup. Finish means the local finished command. We did not time final prose or a developer review.

| Sequence and hint | First correct commit | Tested offer | Verified | Local seal | Finish |
| --- | ---: | ---: | ---: | ---: | ---: |
| Amber, ticket | 64.73 | 77.55 | 78.85 | 84.64 | 87.77 |
| Amber, linked | 51.25 | 65.33 | 66.59 | 70.23 | 73.01 |
| Cedar, ticket | 57.30 | 77.24 | 78.53 | 83.14 | 85.50 |
| Cedar, linked | 61.38 | 76.59 | 77.87 | 82.27 | 85.29 |

The Amber launches were 7.31 seconds apart, with both finished by 87.77 seconds from the first dispatch. Cedar started with linked hints, with an 8.58 second gap and both finished by 94.08 seconds. [Totals](totals.json) includes dispatch-relative windows and the underlying command timings. The latter start at the watcher epoch, 16 to 17 milliseconds after dispatch. One worker per condition per sequence, dependent events and shared hardware preclude a speed claim. Cedar's earlier correct commit and earlier seal belonged to different conditions.

| Sequence and hint | Setup, seconds | Feed within setup, ms | Opening retrospective, seconds | Closing retrospective, seconds |
| --- | ---: | ---: | ---: | ---: |
| Amber, ticket | 1.310 | 0.867 | 0.137 | 0.138 |
| Amber, linked | 0.942 | 0.762 | 0.137 | 0.138 |
| Cedar, ticket | 1.033 | 0.852 | 0.138 | 0.150 |
| Cedar, linked | 0.939 | 0.904 | 0.136 | 0.164 |

The separate read-only sstack improve summaries examined zero prior runs initially and one each afterward. None recommended a change. Feed preparation includes the reference calculation. Isolated link-processing cost is unknown. Both conditions received four initial requirement-to-job references per sequence. Amber had nine replacement messages with six additions and six removals. Cedar had eight messages with seven additions and seven removals. Counts include replacements with unchanged membership. These references required authoring even though workers received them ready-made. Discovery, authoring time, developer attention, independent grading time, tokens and monetary cost remain unknown. The observations cannot price the work that maintaining these links would require.

## Replay the recorded work

From the repository root, using Python 3.11 or later and the matching local plugin. The first command checks the kernel snapshot. The frozen manifest covers the protocol, launch and feed code, independent labels, reader implementations and product checks. The observed manifest covers saved records, submitted files and derived JSON. Collection, summary and comparison scripts were assembled after dispatch. Replaying decisions and testing retained source does not recreate worker timing.

```bash
set -eo pipefail
python3 -B docs/paper/research/expectations/verify_snapshot.py plugins/factory
plugin="$PWD/plugins/factory"
study=docs/paper/research/staffing/switchyard
cmp "$study/ticket.py" scripts/observe_progress.py
(
  cd "$study"
  shasum -a 256 -c FROZEN
  shasum -a 256 -c OBSERVED
  python3 -B -m unittest test_linked
  python3 -B assess.py "$plugin" | cmp - result.json
  python3 -B totals.py | cmp - totals.json
  python3 -B swap.py "$plugin" | cmp - swap.json
)
```
