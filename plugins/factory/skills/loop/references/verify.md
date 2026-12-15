# Verify

`factory verify` already ran the gate. You do not grade the change and you do not
dispatch `factory:verifier`.

Read its whole output in one call, never through `head`, `tail` or `sed`. The first key,
`brief`, is one line: the verdict, phase, tier, attempts, the failing checks and the next
step. Run verify again only after a change: each run re-runs every check, and a fail spends
an attempt.

| Field | What to do |
| --- | --- |
| `verdict` `pass`, phase `integrate` | `factory seal <id> --session <session>`. Read `integrate.md` only if seal leaves the run in `integrate` with a remote. |
| `verdict` `fail`, phase `build` | Fix what the evidence names and commit. Do not edit a frozen example. Verify again. |
| `inconclusive` not empty | Those checks failed on the base too, so they neither pass nor fail the change. Name each one in the report. |
| `verdict` `mismatch` or `environment`, or phase `parked` | Report the question from `factory run show <id>`. Release the claim: `factory run release <id> --session <session>`. |
| `reviewer` `advisory` | Before seal, one fresh `factory:reviewer`, not in the background, given the ticket, branch, base sha and tier. A finding it files with `factory finding add` that comes back `blocking` moves the run to build: fix it as a failed verify. Report the rest. |
| `reviewer` `skipped` | Do not dispatch a reviewer. |
| `test` `skipped`, detail names `--whole-suite` | A pytest or `go test` suite did not run whole; only the change's tests and the tests related to it did. Add `--whole-suite` only when the ticket asks for a full run. |
| detail starts "scope fell back to the configured command" | The runner (not pytest or `go test`) cannot be aimed at files, so its configured command ran whole. Read the result as usual. |

A check that passed on the base does not discriminate. Do not weaken the example to make
the next verify pass. The kernel leaves the example file alone and records the failure.
