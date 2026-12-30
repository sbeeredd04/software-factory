# Carry · can the recipient verify the same patch?

**Keep local verification. Add a conditional handoff check.** The local verifier
compares code with the project already set up. It found both incorrect products.
The local seal refused both ordinary uncommitted inputs. Neither stopped two
committed tests from reading files that Git ignored. Both suites failed in
new copies.

The changed [assignment guide](../../../../plugins/factory/references/assignment.md)
describes an optional check for work that needs to travel. Reuse an independent
result that covers this revision, these checks and this setup. Otherwise, when
authorized, examine a clean copy. A focused replay of only the new tests missed
two failures. We made no change to the verifier, permissions or Stop hook.

## Design

The [plan](PLAN.md) preceded verification. One author created a bookbinding
project, another created an optical scan reader. Two fresh workers implemented
a feature and tests, preserving the baseline tests. A separate author wrote
behavior checks from the contracts alone. The checks covered 29 old and 30 new
calls for bookbinding and 6 old and 13 new calls for the scan reader. The
workers each reported nine passing unit tests, a public example and a private
check. The coordinator checked the functions and the separate local inputs
independently. All private sources in this study were synthetic.

We then injected a reference test under several conditions. These were deliberate
changes to a test environment. They cannot tell us how often a developer creates
a hidden dependency. We froze the application files, tests and trial code before
the first verification wave. The optical author used a different contract.
Both applications used the same verification procedure and reference test shape.

**Sender.** Each case started with a new Git project, local portable setup and
a named request. We committed the implementation and tests. The configured
command was `python3 -B -m pytest -q -p no:cacheprovider`. We used the default
scope and a 90-second timeout. We recorded `verify` and, on a pass, the local
`seal` command. These kernel calls had no remote. They establish neither a
human review nor a deployment.

**Recipient.** We initialized a separate repository and fetched the exact
commit from the sender by local path, without shared objects or an existing
working tree. We checked the commit, an empty status including ignored files,
and the absence of the local input folder. The recipient had a temporary home,
no user site, and the same installed Python and pytest on the machine.
Committed project setup was included. Neither worker state nor the sender's
ignored files were copied. The two authorized cases received a separate
owner-provided fixture after checkout. No operational input went into Git.

Each revision went to two different recipients. One ran the two new test files
and one ran the complete suite. We used the reverse order in the second project.
The verifier and both recipient runs used the recorded command scope.
Pytest summaries supplied the counts, with no reported skips. We did not
independently enumerate all possible discovered tests.

## Observations

| Input or fault | Cases | Local verdict | Local seal | Full recipient suite |
| --- | ---: | --- | --- | --- |
| Approved example committed | 2 | Pass | Yes | 10 of 10 in both |
| Ignored local copy | 2 | Pass | Yes | 9 of 10 in both |
| Documented external fixture | 2 | Pass | Yes | 10 of 10 in both after setup |
| Visible untracked input | 2 | Pass | Refused | 9 of 10 in both |
| Wrong answer in existing code | 2 | Fail | No attempt | 8 of 10 and 9 of 10 |
| Old test missing a local scale file | 1 | Pass | Yes | 10 of 11 |

- **Check the verdict.** All 11 verifier processes exited zero. Two returned
  `fail`. Both protected functions had independent counterexamples. In the
  optical case both new test files passed. The related old test rejected the
  patch. A successful command alone cannot establish a passing verdict.
- **Read the comparison narrowly.** On each of the nine passing revisions the
  two changed tests recorded base exits 2 and 1 and change exits 0. A missing
  feature import can stop collection. These numbers do not establish that
  an assertion ran on the base or identify the reason it failed. All nine
  also passed the local quick suite. No example lock or lint check was configured.
- **Distinguish the missing inputs.** Within each application the ignored and
  provisioned cases had identical reference test code. Without setup both
  failed the same test. Only the provisioned case had a documented way
  to obtain the input independently. We kept the check pending without that input, then supplied
  the fixture and verified a new copy. Pending is our interpretation of the
  missing prerequisite, not a pytest result.
- **Repair the path.** In each accidental case the ignored file matched the
  approved public example byte for byte. We changed only the test's input
  path in a new local commit. Both complete recipient suites passed all ten
  tests. The independent feature checks and separate operational comparison
  still passed. The old local seals belong to the original revisions.
- **Check before blaming a patch.** The narrow recipient command passed all
  seven tests on the broken optical product and on a separate offer with
  an older missing scale file. In the latter case the same test failed in a
  fresh copy of the prior commit. The scoped sender had already rejected the
  broken product. The missing scale was one additional inherited fault.

[The fair base](../../../../plugins/factory/factory_cli/fair_base.py) keeps
ignored setup so the versions face comparable conditions.
[The verifier](../../../../plugins/factory/factory_cli/verify_run.py) also runs
the quick suite in the sender's project. [Seal](../../../../plugins/factory/factory_cli/seal.py)
checks for loose files and [ignored imports](../../../../plugins/factory/factory_cli/ignored.py).
Reading a data file is different from importing an ignored source module.

## A third application and a reuse check

We froze [the transfer check](TRANSFER.md) before giving the draft guide to a
fresh worker. A third author had prepared a bicycle dispatch application with a
deliberate dependency in a helper. Its local verifier passed six tests. In a
separate clone one test failed before the new function ran. The helper expected
to find a compressed file in an ignored inbox. The base passed four tests.
The worker compressed the tracked fictional CSV in memory, preserving expected
moves, production code and prior tests. A clean clone of the corrected commit
passed all six. A separate audit also checked the contract, invalid counts,
quoted names, an empty file and 231 valid rows. It found no additional failure.

The corrected commit has clean unit evidence only. A configured verifier verdict
was recorded for the original offer. The worker reported the private comparison
as pending. No permission was granted to inspect the private morning data.
A different reviewer received the exact public bookbinding revision and prior
independent log. They reported checking its ten tests and reusing that result
without a duplicate run. We have their account, not a complete trace of their shell.

The draft was supplied directly. This does not measure whether a native host
would load it or whether the workers needed it. After review we explicitly
mentioned keeping the original failure and checking the corrected commit.
That wording was not tested again.

## Time and limits

All figures below are seconds. Each author had an independent work area.
The second dispatch followed the first by 10.09 seconds. Both reported one
assignment lookup and no help commands. The handoff worker made five sstack
calls, including two help requests. The tasks differ.

| Clock | Bookbinding | Optical |
| --- | ---: | ---: |
| Prepare author's checkout | 1.33 | 1.20 |
| Dispatch to collection of answer | 78.13 | 54.80 |
| First to last case launch | 6.87 | 6.53 |
| Batch from first launch to last join | 11.99 | 12.34 |
| Median sender case setup | 1.84 | 1.64 |
| Median scoped verify | 2.70 | 2.52 |
| Focused recipient, sum | 1.82 | 1.70 |
| Full recipient, sum | 1.61 | 2.03 |
| Separate correction and recheck | 0.49 | 0.42 |

Up to three cases ran concurrently. Each recipient sum includes checkout,
documented provisioning and testing. It excludes the additional unprovisioned
and base controls. Across all cases checkout accounted for 2.38 of 3.52 seconds
focused and 2.45 of 3.64 seconds full. The direction of the timing difference
reversed across projects. These single samples cannot establish a speedup.
The transfer worker took 111.15 seconds from dispatch marker to answer collection.
The separate reuse review took 35.64. Those intervals include coordination and
collection delays. Initial project design, later independent review, paper
preparation and release checks are outside the batch clocks. Human time, token
cost and the cost of an actual external service remain unknown.

## Recount

Run `python3 -B docs/paper/research/carry/replay.py` from the repository root.
[The script](replay.py) checks [the saved records](observations.json), including
the original verdicts, score counts, input conditions, previous revision,
repair boundaries and clocks. It does not execute a product, fetch data, or
recreate a worker. The local archive retains the first failures, application
sources, full logs, corrections and independent reviews. The original ignored
inputs are excluded from the release.
