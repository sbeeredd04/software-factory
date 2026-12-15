# Report

Goal: the director knows in under a minute what happened and what is next.

If `factory seal` returned phase `done`, it already recorded this report. Do not integrate
or push. Say what seal's `report.summary` says in one line, then go to "Next ticket". Read
the rest of this file only when a remote is still open or the run is parked.

## 1. Gather the evidence

- `factory run show <id>`: phase, tier, attempts, question, and history.
- The last `verdict` event's evidence.
- The pull request url and its checks from integrate.

## 2. Write the report

Four short sections, in this order, plain words:

- **Done**: what changed, in one to three lines, with "PR open: <link>" and its CI state
  (`passing`, `pending` or `failing`) from `gh pr checks <number>`. `done` means verified;
  call it merged only when seal's or land's JSON says `landed: true` or `gh pr view
  <number> --json state` says `MERGED`. A run you advanced from `report` has its PR open.
- **Next**: the one thing that should happen next, and who does it (for example "review
  and merge the pull request", or "answer the question below").
- **Blocked**: what is blocked and why, or "nothing".
- **Evidence**: the verdict and the checks that ran, the tier and its reasons, attempts
  used of the budget, and the intent version the run read.

For a parked run, put the question under Blocked in the shape from `escalate.md`.
Keep it short. Do not repeat the plan.

## 3. Record one lesson when the run was hard

The run was hard when any of these holds in the record: `attempts` above 0, the phase is
`parked`, the history has a `rerun` event (a flaky check), or a verdict was `mismatch`.
Then append exactly one lesson, so later runs and factory:improve can learn from it.
Skip it when an active `lesson` entry in `factory intent show` already starts with `<id>:`
and says the same thing; a re-reported run gets no second lesson.

`factory intent append --type lesson --source event --text "<id>: <what happened>. Next time: <what to do>."`

Then `factory intent render`. Write the text yourself in one line, with no quotes,
backticks or `$`. Name the check, file or cause, not a feeling. An easy run gets no lesson.

## 4. Close the run

- Phase `report`: after writing the report,
  `factory run advance <id> done --session <session> --detail "<pr url>"`.
- Phase `done`, `closed` or `parked`: nothing to advance.
- `factory run release <id> --session <session>`. A `not_claimed` refusal here is fine;
  the claim is already gone.
- Commit the records last, since release also writes the record, so the next ticket
  starts from a clean tree: run
  `git status --short .factory/intent .factory/runs/<id>.json`. If it lists anything,
  `git add .factory/intent/log.jsonl .factory/intent/INTENT.md .factory/runs/<id>.json`
  then `git commit -m "chore(factory): record run <id>"` on the run's branch (check with
  `git branch --show-current`; switch to it first if needed). If the branch was pushed
  before, `git push origin <branch>` (a plain push).

## Next ticket

Run `factory next --session <session>`. It prints `{"ticket": <id or null>, "reason"}`.

- A ticket id: say in one line that you are moving on to it, then ground on it
  (`ground.md`) with the same session id.
- `null`: no workable ticket is left. Parked runs wait for the director and are not
  workable. Stop and give the final report.
- The same ticket you already handled in this conversation, with its phase unchanged:
  stop, so you do not loop. Report why it did not move.

## Final report

When you stop, list every ticket you touched in this conversation, one line each: the
ticket, its phase now, "PR open" with the link and CI state, and the open question for
any parked run.
Keep that line per ticket as you go. Each run's record is committed on its own branch, so
after a compaction rebuild the list from `git branch --list 'factory/*'` and
`git show factory/<id>:.factory/runs/<id>.json`, keeping runs whose history has a
`claimed` event with your session id.
