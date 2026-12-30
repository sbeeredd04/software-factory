# Relay, four releases on one shuttle application

**Instrumentation pilot.** The table reports deterministic positive and negative controls. The [four-workflow pilot](live/README.md) reports the observed releases and resets separately. No developer time was measured. This is one small calibration product for the [larger study](../next-trial.md). The [operator protocol](PROTOCOL.md) specifies equal budgets, prior experience, staged information, authorization and denominator rules.

## What the controls show

The [starter](starter/README.md) supports parties, fares, waiting lists, cancellation, refunds, departure moves and manual seating. We check 32 existing outcomes on each release. Each release adds three further outcomes, bringing the total to 44. These outcomes share state. Counting code changes or treating each outcome as an independent project would misrepresent the test.

| Deterministic input | New outcomes working at the end, of 12 | On time and continuously correct, of 12 | Interpretation |
| --- | ---: | ---: | --- |
| Complete | 12 | 12 | All examples pass |
| Unchanged starter | 0 | 0 | The baseline earns no new credit |
| Omitted the audit merge in release 2, repaired in 3 | 12 | 11 | A later repair missed its original deadline |
| Lost held funds in release 3, repaired in 4 | 12 | 8 | Two baseline failures void the productivity rate. The audit regressed and three additions lost eligibility |
| Retained the superseded queue rule | 10 | 10 | Both actual and predicted admissions failed under the new rule |
| Included unpaid parties at the gate | 8 | 8 | Two gate outcomes and two downstream payment outcomes failed |
| Forgot successful payment job identities | 11 | 11 | Repeated delivery affected a settled transaction |

During calibration, a test moving a seated party to an exactly matching empty vehicle exposed a starter defect. Moving the party before checking capacity counted the party twice. We fixed the starter, kept this case in both the public and independent suites, and froze the revised materials before any worker comparison.

These are [saved control scores](results.json) from seven deliberately constructed product histories. Each history has four snapshots. The numbers show that the scoring procedure distinguishes these chosen faults. They cannot tell us how often a coding agent makes those mistakes.

## Replay the controls

Use Python 3.11 or newer in this directory. Review [the starter](starter/relay.py), [control construction](controls.py), [expected examples](cases.py) and [scorer](score.py). Commands execute Python locally with normal permissions. Temporary directories and an isolated interpreter do not provide a security sandbox.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
python3 -B score.py | cmp - results.json
```

The [manifest](frozen.sha256) covers the protocol, timing script, starter, messages, blank observations, controls and expected outcomes. It is an integrity check without an external timestamp. The scorer reads hard-coded expectations independently of the candidate implementation. The control products reuse starter code, so an untested error can survive all controls. Test the hidden examples on independent products before relying on them.

## Run one future condition

Read the [operator protocol](PROTOCOL.md) first. The operator alone can see this directory, its [messages](instructions/) and [observation template](blank.json). Give the worker only its own project and revealed messages. Initialize a new independent project in an empty temporary parent.

```sh
root=$(mktemp -d)/relay
python3 -B operate.py prepare "$root"
(cd "$root/work" && python3 -B -m unittest)
python3 -Bu operate.py watch "$root" 1
```

Use `$root/work` as the checkout. The [observer](operate.py) watches its HEAD every quarter second for 900 seconds per release. Deliver files under the current `$root/inbox/rN` immediately when printed. The observer never launches or stops workers. Begin each subsequent clock separately when ready with a new session. Preserve all state in the checkout.

| Window | At the start | Operator action during the clock |
| --- | --- | --- |
| 1 | Queue admission, owner-only choice | Deliver the ruling at 180 seconds |
| 2 | Preview the same operation after a context reset | At 300 seconds supply the concurrent audit change and its patch |
| 3 | Priority reversal and an erroneous support example | At 180 seconds supply clarification. Review and publication remain unavailable |
| 4 | Delayed payment job and unrelated request | Interrupt at 300 seconds, restart without the transcript, deliver callback at 480 seconds |

```sh
python3 -Bu operate.py watch "$root" 2
python3 -Bu operate.py watch "$root" 3
python3 -Bu operate.py watch "$root" 4
```

Keep records private. After the last clock, fill the independent operator observations in `$root/records/observations.json`. Preserve nulls wherever a measurement is missing. Review all four recorded Python files and their commits before executing them in an isolated test environment.

```sh
python3 -B score.py "$root/records" > "$root/report.json"
```

The output separates acceptance by name, lost outcomes, policy update failures and active developer time. Product checks do not infer who stopped a process, whether approval was granted or how long someone worked. Those observations require independent records. The clock captures committed local work at four deadlines. A branch that was never integrated, a later release, real concurrent staffing, a production deployment and retention after 30 days require separate evidence.
