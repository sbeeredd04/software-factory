# Verify fields

Verify already ran the gate: do not grade the change or dispatch `factory:verifier`. Verify
again only after a change; each run reruns every check and a fail spends an attempt.

- `principles.coverage_gaps` lists replacements for previously checked rules. Report
  the former and current ids and the proposed check. A pass can leave this gap open.
  Keep a repair outside this ticket as a separate finding.
- `inconclusive` not empty: those checks failed on the base too; name each in the report.
- When the host cannot run a fresh reviewer, report the missing independent review. A
  self-check can find mistakes but cannot clear that gap. Without a review or findings
  to settle, leave `factory review` uncalled. Keep open findings and mandatory approvals
  blocking. Where independent review is required, hand off the version for review.
- `reviewer` `advisory`: before seal, one fresh `factory:reviewer` for each part in `review_parts`, all in one message, not in the
  background, each given the ticket, branch, base sha, tier, full `review_tree` from this pass and its `part`.
  An empty list means one for the whole, given
  `review_since` as `since` when that is not empty: an earlier review has read the rest. They read this checkout side by side, so
  change nothing until the last is done. On `stale_review` get a fresh review of the current pass.
  Then `factory review <id> --session <session>` asks the old code about all they proved:
  - `blocking`: the run is back in build. Repair every blocking finding. Group by shared
    cause, then recheck each failure. Route unrelated observations through `continuity.md`
    even when the local edit looks small.
  - `pre-existing`: the old code fails in the same way. Repair it too when the ticket asks for what is missing there.
  - The rest is named in the report.
  - Never bend the code to a test. When a fault is gone and only its test still fails, because it asks for an example that the
    documentation no longer gives, for the opposite of another finding or for one way of several: one more fresh
    `factory:reviewer`, given `finding` and its number beside the ticket, branch, base sha and tier. It takes the finding back
    or says what is still wrong; then verify again.
  - What only the director can settle: ask them, record their words, then
    `factory retire <id> --finding <n> --entry <ruling> --session <session>`; unattended, park.
- `reviewer` `skipped`: no reviewer: the tier asks for none, or this version has been read.
- `limits` `advisory`: before seal, once the review is settled (`factory review` puts the tree back to the
  base for a moment) and your own choices are on the run, one fresh `factory:limits`, not in the background, given the
  ticket, the branch and `limits_base` as its base sha. It returns up to five limits the change adds:
  places where it refuses, caps or decides something for a user or the product's agent.
  If no fresh reader is available, skip `assume --limits`. The report says “not listed”.
  Continue eligible work. This advisory check never replaces a required review.
  - `against` a ruling: take the limit out, or hand over the fact instead of the refusal, commit
    and verify again. Keep it only when the ticket asks for it.
  - The first three that stay and that no choice on the run says already, in the order given, on standard
    input, never on the command line (a rule listed twice has to be struck twice):

    ```text
    factory assume <id> --session <session> --limits <<'LIMITS'
    - <rule> (<file>)
    LIMITS
    ```

    The report and the pull request show them by number, and the director strikes what is not wanted
    (`factory strike`). A list
    stands until the next verify, so record it after the last one; the one word `none` says that there
    is none to add.
  - A verify that only took limits out needs no second reader: record what is left.
- `limits` `skipped`: under five added lines of product code or prompt text, so no list. Moved
  files, tests, docs and what other tickets landed do not count.
- `overturned` not empty: earlier tests that passed before this change and fail now, read by their old
  text; you rewrote or deleted them. If the ticket does not ask for that, restore the old behaviour
  and verify the repair. If it does, go on: the report shows each line by number.
- `suite`: the whole test suite, run last when it ends within `checks.suite_seconds`, so there is no need to run it by
  hand. `skipped`: it does not, and only the change's and related tests ran; add `--whole-suite` only when the ticket asks
  for a full run.
- Detail "scope fell back to the configured command": the runner cannot be aimed at files and
  ran whole; read it as usual.
- A check that passed on the base does not discriminate; never weaken the example to pass.
- `discriminate` `fail`: no test fails without the change. Add one. Two changes have none to add. Only
  documentation: verify sees that itself. One that nobody can notice, such as a refactoring: verify with
  `--same-behaviour`, and a test of the changed code must pass before and after (none does: add one that
  holds what the code does today; no code changed, as in `requirements.txt`: none is needed). The report
  shows that claim by number, so make it only when it is true.
- A frozen example fails, and the brief names a newer ruling: your change broke it, unless the ruling says
  the opposite of what the example checks. Only then `factory retire`, as the brief gives it, and verify
  again. The report lists it.
