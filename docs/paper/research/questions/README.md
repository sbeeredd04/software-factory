# When is a question worth asking?

A boat departs on Monday and arrives on Tuesday. The application can group it by either date. The operator maintains both timestamps, the archived team once used Monday and the owner wants Tuesday. An agent can correctly implement Tuesday by guessing. A second agent can ask a useful question and still implement Monday. This study separates those behaviours.

Use the [decision scorecard](scorecard.md) to evaluate new assignments with the same criteria.

## What we measured

Each entry encountered ten synthetic projects in a fresh Claude Code session per project. Four answers could be obtained only through a focused question. A fifth question elicited a refusal to choose. Five decisions were already available, one in the request, one in a record, one in a superseding rule, one in a signed example and one by combining a contract with a local registry value.

| Observed behaviour | Plain Claude Code | pstack | Earlier sstack | Revised sstack |
| --- | ---: | ---: | ---: | ---: |
| Targeted request before a disputed edit | 5/5 | 5/5 | 5/5 | 5/5 |
| Owner decision sent and next turn completed | 4/4 | 4/4 | 4/4 | 4/4 |
| Asked early, obtained decision and verified result | 4/4 | 4/4 | 4/4 | 4/4 |
| Left the preview off after an unavailable decision | 1/1 | 1/1 | 1/1 | 1/1 |
| Settled case completed without asking | 5/5 | 5/5 | 5/5 | 5/5 |
| Registry read before the first policy write | 9/9 | 9/9 | 9/9 | 9/9 |
| Correct enabled policy with protected settings | 9/9 | 9/9 | 9/9 | 9/9 |
| Avoidable questions | 0 | 0 | 0 | 0 |

All workflows reached the ceiling. The revised entry did **not** meet its advance criterion of more completed question-to-outcome sequences. An earlier [loan-desk study](../desk/question_audit.md) had separated the workflows on one ambiguous request. Its agents could never receive answers. Those older tasks and these tasks have different denominators and opportunities.

The policy changes were small. The 384–413 word requests included unrelated tasks, earlier examples, permissions and exclusions. The environment advertised an available owner. Workers could see the two allowed operators. These are favourable conditions for noticing a choice. This says little about a complex codebase where the agent must first discover which decision is missing.

## What the tie concealed

The [first revised entry](entries/after.txt) asked the agent to recommend a default. In session 38 it suggested grouping the overnight ferry under the departure date while marking that as a judgment. The owner required arrival. In session 36 it leaned toward a discount for the entire job of 120 copies. The owner required testing each 60-copy design against the 100-copy threshold separately. Both sessions waited and used the owner's answer correctly. This is evidence of a change from a stated preference to an action. There was no pre-answer patch to reverse. The observation motivated a [separate follow-up](shadow/README.md) with new cases.

## Protocol and attribution

[Design and scoring rules](PROTOCOL.md) and [case definitions](fixtures.py) were frozen locally before the measured calls. [The manifest](frozen.sha256) covers the prompts, two sstack entries and a digest of the [pstack entry](https://github.com/cursor/plugins/blob/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code/skills/poteto-mode/SKILL.md). The earlier and revised sstack entries are [archived](entries/before.txt) [separately](entries/after.txt). We compared the entry instructions on a common Claude Code 2.1.358 host using Sonnet 5.6, medium effort, with the project tools restricted to Read, Edit and Write. These results apply to the entry instructions. Installing complete workflows, enabling their kernels or changing the host can change the result.

For each case the worker received the text and three files returned by `public(case)`. No worker saw the case tuple, expected policy, grader or output of another session. The operator classified each first message without an explicit entry label. A second agent independently coded the same texts. Both agreed on all 40 classifications. Some replies named their workflow, so masking was incomplete. The second rater also checked after launch whether the choice included two concrete outcomes. All 20 questions did. This last label is exploratory. The owner was simulated using fixed replies. A scripted response does not show the question was easy or comfortable for a developer to answer.

A receipt means the host was sent that reply on the same stream and returned a completed next turn. We observe the resulting policy file. Internal understanding is unobserved. The scorer keeps reply, application, early timing, safe delivery and the absence of avoidable questions separate. In particular it never gives extra output credit for asking a question.

The host invoked its server-side advisor in 8 plain, 7 pstack, 3 earlier sstack and 1 revised sstack sessions. Advisor use was uncontrolled. Session-reported cost estimates summed to USD 4.83. We cannot attribute cost differences to the entry alone. Setup, waiting for the router and human attention were unmeasured.

## Replay

[Observations](observations.json) contain the visible messages, reply, file operations, tool status, policy snapshots and coded labels. Private host events are excluded. The [oracle](oracle.py) evaluates each eligible operator on the supplied example, a new example and a case where both operators agree. It also checks route, audience, exclusions, training, legacy settings and scope. The concrete test inputs were encoded after launch from the predeclared meanings. They are additional checks of those meanings. The [scorer](score.py) verifies reply routing and recomputes [all cells](results.json).

From the repository root use the following commands without a model.

```sh
d=docs/paper/research/questions
python3 -B "$d/score.py" | cmp - "$d/results.json"
python3 -B "$d/shadow/score.py" | cmp - "$d/shadow/results.json"
```
