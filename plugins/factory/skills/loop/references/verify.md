# Verify fields

Verify already ran the gate: do not grade the change or dispatch `factory:verifier`. Verify
again only after a change; each run reruns every check and a fail spends an attempt.

- `inconclusive` not empty: those checks failed on the base too; name each in the report.
- `reviewer` `advisory`: before seal, one fresh `factory:reviewer`, not in the background,
  given the ticket, branch, base sha and tier. A finding it files with `factory finding add`
  that comes back `blocking` moves the run to build: fix it as a failed verify. Report the rest.
- `reviewer` `skipped`: no reviewer.
- `test` `skipped` with `--whole-suite` in the detail: only the change's and related tests
  ran; add `--whole-suite` only when the ticket asks for a full run.
- Detail "scope fell back to the configured command": the runner cannot be aimed at files and
  ran whole; read it as usual.
- A check that passed on the base does not discriminate; never weaken the example to pass.
