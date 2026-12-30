# Can a late test earn an early receipt?

The [original trial](README.md) recorded 12 submissions. Each worker wrote
`policy.json` first and `examples.json` second in one assistant message.
No worker had access to the factory kernel. We replayed each submission twice
offline to ask what evidence the current kernel would issue.

| Order in a fresh checkout | Predicted outcome | Observed |
| --- | --- | ---: |
| Policy already changed, then `factory freeze change --before-build` | Exit 1 with `baseline_changed`, policy intact, no lock | 12/12 |
| Same checkout after refusal, then `factory freeze change` | Exit 0, lock the failing suite against the original policy, no baseline receipt | 12/12 |
| Counterfactual with tests first, then `factory freeze change --before-build` | Exit 0, receipt matches starting commit and lock digest | 12/12 |
| Install the same submitted policy after that receipt and run the suite | Exit 0, lock unchanged | 12/12 |

The ordinary and early locks were **byte-identical in 12 of 12 pairs**.
A failing test on the original policy tells us the suite detects a difference.
The extra receipt ties that suite to an unchanged checkout observed around
the freeze. It cannot detect an edit that was already reverted or tell us
when anyone thought of a test.

## What changed in the replay

[The script](ordering.py) builds disposable Git projects from the public
fixtures and starts a fast ticket in each. It copies each archived test file
verbatim under `.factory/tickets/change/examples/`, leaving the original
root test file alone. One trusted runner checks every example against the
handler selected by `policy.json` using the [study interpreter](oracle.py).
The runner treats the worker files as JSON data. Combining the examples
into one suite keeps passing controls alongside checks of the requested
change. Each suite failed on the original handler for an expectation mismatch.

The tests-first order is a counterfactual constructed by the script. The
original score remains **0/12** earlier submissions. The replay measures a
kernel check, with no new model sessions, revision attempts or shipping
decisions. It gives no estimate of agent improvement or time saved.

## Reproduce the pairs

Run from this directory with Python 3.11 or newer and Git. The first command
checks the frozen input manifest and original scores. The second compares the
[paired results](ordering.json), including the archive and lock digests.
Temporary commit IDs are checked locally and omitted from the output.

```sh
python3 -B oracle.py | cmp - results.json
python3 -B ordering.py | cmp - ordering.json
```
