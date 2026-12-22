# Verify fields

Verify already ran the gate: do not grade the change or dispatch `factory:verifier`. Verify
again only after a change; each run reruns every check and a fail spends an attempt.

- `inconclusive` not empty: those checks failed on the base too; name each in the report.
- `reviewer` `advisory`: before seal, one fresh `factory:reviewer`, not in the background,
  given the ticket, branch, base sha and tier. A finding it files with `factory finding add`
  that comes back `blocking` moves the run to build: fix it as a failed verify. Report the rest.
- `reviewer` `skipped`: no reviewer.
- `limits` `advisory`: before seal, one fresh `factory:limits`, not in the background, given the
  ticket, branch and base sha. It returns up to five limits the change adds: places where it
  refuses, caps or decides something for a user or the product's agent. Nothing blocks on them.
  - `against` a ruling: take the limit out, or hand over the fact instead of the refusal, commit
    and verify again. Keep it only when the ticket asks for it.
  - The first three that stay, in the order given, one call each: `factory assume <id> --session
    <session> --limit --text "<rule> (<file>)"`, fit for a pull request. The report shows them, and
    the director strikes what is not wanted.
  - A verify that only took limits out needs no second list.
- `limits` `skipped`: under five added lines of code, so no list.
- `test` `skipped` with `--whole-suite` in the detail: only the change's and related tests
  ran; add `--whole-suite` only when the ticket asks for a full run.
- Detail "scope fell back to the configured command": the runner cannot be aimed at files and
  ran whole; read it as usual.
- A check that passed on the base does not discriminate; never weaken the example to pass.
