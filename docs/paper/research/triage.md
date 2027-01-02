# Can a developer start investigating without reading every run?

## Design fixed before the first measurement

Create one synthetic project. At each checkpoint append a new ticket using the kernel CLI. Preserve every earlier ticket. Record the empty state and six further checkpoints even if the short report is larger than the baseline.

| Checkpoint | Ticket just added | Evidence for feature export | Expected effect |
| --- | --- | --- | --- |
| Empty | None | None | No recommendation |
| Retry | A | Fail twice | One ticket cannot establish recurrence |
| Recovery | B | Fail, then pass | A still fails, B later passes |
| Comparison | C | Pass alone | C can serve as a comparison |
| Omitted | D | Fail, then the run passes only another check | D has unknown follow-up |
| Missing | E | Fail once | E has unknown follow-up |

Add two more tickets F and G for a seventh checkpoint, Crowded. Each fails the same three additional named checks and then passes all three. The original lead should remain visible. The three-lead limit must omit one name while preserving the total of four. The four labels give no evidence of four distinct causes.

For each checkpoint measure UTF-8 output bytes, including the final newline, for the complete run list, the regular improvement report and its brief version. Also count the brief plus each example and comparison record that it names, once per distinct ticket. This fourth measure charges for opening the proposed evidence. Predict that the brief alone saves bytes against the complete list at the last checkpoint. Predict no universal benefit when the project is empty or the reader opens every run. Check the classifications against the expected cases above independently of the report implementation. No model, host session, deployment or user study is involved.

## Results

At seven tickets the brief used **1,480 bytes**, 24.5% fewer than the regular improvement report and 93.3% fewer than the full history. Opening each cited ticket once brought the total to **15,446 bytes**, 30.5% below the full history. The two baselines answer different questions. A developer who already uses `improve` gets a smaller reduction than one who starts from every record.

| Checkpoint | Tickets | `run list` | `improve` | `improve --brief` | Brief plus cited records |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty | 0 | 17 | 154 | 159 | 159 |
| Retry | 1 | 3,336 | 154 | 159 | 159 |
| Recovery | 2 | 6,665 | 723 | 606 | 6,242 |
| Comparison | 3 | 9,068 | 722 | 605 | 8,267 |
| Omitted | 4 | 12,387 | 735 | 605 | 8,267 |
| Missing | 5 | 14,778 | 748 | 605 | 8,267 |
| Crowded | 7 | 22,220 | 1,961 | 1,480 | 15,446 |

The seven checkpoints matched the predictions. Two failures on A yielded no recommendation until B failed the same check. In the final brief, one ticket still failed (A), one later passed (B), and two had unknown outcomes (D and E). The pass on C supplied a comparison. Treating D as a recovery because its run passed would have doubled the count of observed recoveries. Only the unrelated lint check passed on D.

The report counted four recurring checks and showed three. The two visible secondary checks, `archive` and `ledger`, each had two later passes. The brief omitted `receipt`. A developer following every citation would open A, B, C, F and G. The report counts the two unknown outcomes without citing D and E individually. To investigate those cases, the developer needs more history than the last column includes.

## Limits and replay

The empty project is a counterexample to a universal size advantage. The brief exceeded the regular report by five bytes at both of the first two checkpoints. At Recovery and Comparison the brief cited **every** ticket. The smaller combined byte count there reflects differences in JSON nesting and indentation between `run show` and `run list`. The reader still has every record to inspect.

These measurements describe seven overlapping snapshots of one synthetic project. They measure output volume only. They cannot establish a reduction in model tokens, computation, review time or escaped defects. The status labels describe recorded observations. Repeated failures could have unrelated causes, and a later pass alone cannot explain what fixed the issue.

Run the [driver](triage.py) from the repository root with Python and Git. It creates a temporary repository, submits synthetic check results through the actual run lifecycle and verifies each opened record against the full list. The [tests](../../../tests/test_triage_study.py) replay the driver, compare its output byte for byte with the [recorded results](triage.json) and check the predictions independently of the [report implementation](../../../plugins/factory/factory_cli/improve.py).

The table preserves the original measurements. The default replay checks the complete JSON encoding against the emitted bytes. On a copy it verifies and removes two additions to the record format before counting bytes. The first is `binding.checks` on passing verdicts. The second is `numbered_from`, which must point to the first verdict in these histories. The driver compares the complete records and uses both improvement reports as emitted. Use `--current` to measure all four costs with today's record format.

With check bindings alone, the seven-ticket list used **23,045 bytes** and the brief plus cited records used **16,042 bytes**. Adding stable decision numbers raised these to **23,227 bytes** and **16,152 bytes**, respectively. Both report sizes and every classification matched the original study at all seven checkpoints.

```sh
python3 -B docs/paper/research/triage.py | diff -u docs/paper/research/triage.json -
python3 -B docs/paper/research/triage.py --current
python3 -m pytest -q tests/test_triage_study.py
```
