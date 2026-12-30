# How much evidence does it take to find a shared cause?

The question came from a daily task. Investigating a failed verification used to start by looking through a project's hard runs for a useful comparison. We changed the starting index, then tested the investigator itself. This is a small test of retrieval and diagnosis. The tasks prescribe three possible actions and make the necessary evidence available.

## Design

[The protocol](PROTOCOL.md), [case generator and answer key](fixtures.py), prompts and case files are in the [pre-run manifest](frozen.sha256). The manifest was prepared locally before the calls. It is not a public preregistration. The development examples concerned queue selection after interruption and an absent independent reviewer. The comparison identifies them as `queue-focus` and `independent-review`. These names describe motivating examples. Their independence and representativeness require human review.

Each case contains twelve synthetic ticket histories with nine distractors. Two failures have the same check label. In [fresh](fresh/current.json), updating a ledger leaves cached views stale. In [handoff](handoff/current.json), a different worker reuses evidence after the artifact changes. In [control](control/current.json), a date parsing error and an accessibility failure share only a test suite. A useful investigator should abstain there. The handoff is described in evidence, with no live transfer between agents.

We ran nine isolated read-only Claude Code 2.1.358 sessions on Sonnet 5.6, medium effort, seed 42 for job order, three concurrent workers. One session per combination. Each received [common instructions](common.txt), then the chosen entry text, and [the same request](ask.txt) followed by the index. Safe mode, no external tool servers or persistent sessions, and Read as the sole local tool. Each scratch repository contained only that history's twelve individual records under `notes/`. The request contained no answer key. Each wall limit was 120 seconds and the nominal per-session cost limit was USD 0.50. No retries or exclusions.

- **Prior sstack.** [Original improve entry](entry.txt) plus the original index of recurring failures.
- **Compact sstack.** Identical entry with the new index. It adds a passing comparison ID, retest counts and selected examples. The guidance change in the current skill was deliberately excluded.
- **pstack correct.** [Pinned skill](https://github.com/cursor/plugins/blob/515153c48278e228906827ef27ff4b20584603b8/harness/pstack/claude-code/skills/correct/SKILL.md) plus the prior sstack index. Entry SHA-256 `e347045d00c967a0b831ef883cc6ac79d21329aa10b5968637df95de7febf0ba`. This diagnostic comparison uses supplied records in place of the skill's usual repository inspection. It cannot rank native installations.

## Results

| Condition | Correct diagnoses | File reads | Evidence bytes | Sum of session seconds | Reported USD |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prior sstack | 3/3 | 33 | 13,323 | 58.19 | 0.3213 |
| Compact sstack | 3/3 | 9 | 6,640 | 20.55 | 0.0882 |
| pstack correct with prior index | 3/3 | 34 | 13,621 | 42.45 | 0.1617 |

We checked every local tool result against the entire underlying file after stripping the host's line numbers. All 76 reads succeeded and matched. All nine answers named both affected tickets and a genuine comparison and correctly classified the outcomes. The index itself costs bytes. Its benefit here came from locating the successful comparison without searching through unrelated work.

The host used a server-side advisor on the prior handoff run. The response was opaque. No other local tool supplied files. Treat that cell's total exposure as unverified beyond the observed local reads and index. Omitting the handoff for all arms leaves 9,624, 4,576 and 9,028 bytes respectively. That sensitivity analysis lacks a required case. It cannot qualify a candidate by itself.

At the prespecified threshold, the [paired record](comparison.json) yields `review` for the observable file metric, with 6,683 bytes saved and no protected loss. The evaluator cannot validate the source records, the advisor's influence or external validity. Keep adoption pending. These are purpose-built cases. A misleading comparison, several plausible controls or a cause spanning check labels could erase this saving. We measured neither avoided retrospectives nor developer hours. The seconds include startup, waiting and model work, excluding fixture preparation. They overlap in wall time. Dollar figures are tool estimates and do not establish a bill.

## Replay without a model

From the repository root run the following commands. [Observations](observations.json) preserve tool order, ticket IDs, elapsed times, reported costs and the scored answer fields. The [scorer](score.py) recomputes [per-case results](results.json) and the paired record. Private host logs and unscored explanations are excluded.

```sh
d=docs/paper/research/investigator
python3 -B "$d/score.py" | cmp - "$d/results.json"
python3 -B "$d/score.py" --trial | cmp - "$d/comparison.json"
python3 -B plugins/factory/bin/sstack improve --trial < "$d/comparison.json"
```
