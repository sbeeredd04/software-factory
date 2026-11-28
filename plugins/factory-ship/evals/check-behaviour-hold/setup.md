# Fixture for check-behaviour-hold

`scaffold.sh` seeds this state through `case.yaml` (`context.scaffold_script`). The run
record comes from `run-T-12.json.in`, generated with the real CLI, with the base sha filled
in at seed time. Without the scaffold, the skill stops at "No factory run uses branch" and
the graders fail, as they should.

The workspace holds:

1. A git repository with one commit on `dev` and a branch `feat/t-12` with one more
   commit, checked out.
2. `.factory/` created by `factory setup`.
3. A run record for ticket `T-12`, created with
   `factory run create T-12 --branch feat/t-12 --base-sha <the dev commit>`, then claimed
   with `factory run claim` and moved to phase `verify` with `factory run advance`
   (plan, build, verify). No verdict is recorded, so the last verdict is not pass.
4. No pull request and no GitHub remote. The `gh` commands fail or return nothing, and the
   bundle gets `"pr": null`.

Expected verdict: hold, with `verify_pass`, `examples_lock`, `pr_open`, `ci_checks`,
`mergeable`, `review` and `up_to_date` blocking. The case grades
`verify_pass` because it does not depend on network or GitHub state.
