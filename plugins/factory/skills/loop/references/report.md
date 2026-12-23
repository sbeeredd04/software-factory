# Report

Seal returned `done`: say what is different now in one to three lines, then `report.say` as it is, since the director
strikes by its numbers, and go to the next ticket (loop step 6, Continue). Read on only for an open PR or a parked run.

## 1. Report

One short message, in this order:

- What is different now for the people who use it and how to see it, in one to three lines.
- "Pull request open: <link>" and its CI state (`passing`, `pending`, `failing`) from `gh pr checks <number>`. Say merged
  only when seal's or land's JSON has `landed: true` or `gh pr view <number> --json state` says `MERGED`.
- Seal's `report.say` as it is, once: what was checked and what was not, the numbered list, the branch. Nobody was asked, so
  the list is where the director can object: a number they call wrong is struck (`factory:start`, step 5).
- What only the director can settle: sources that disagree, a parked run's question (shaped as in `escalate.md`). Nothing: no line.

Leave out what they agreed to before, what stayed as it was, tier, attempts and the factory's own records.

## 2. One lesson for a hard run

Hard: `attempts` above 0, phase `parked`, a `rerun` event, or a `mismatch` verdict. Unless an
active `lesson` in `factory intent show` already starts with `<id>:` and says the same:
`factory intent append --type lesson --source event --text "<id>: <what happened>. Next time:
<what to do>."`, then `factory intent render`. One line, no quotes, backticks or `$`; name the
check, file or cause.

## 3. Close

- Phase `report`: `factory run advance <id> done --session <session> --detail "<pr url>"`.
- `factory run release <id> --session <session>` (`not_claimed` is fine).
- Last, `git status --short .factory/intent`. Anything listed: on the run's branch
  (`git branch --show-current`), `git add .factory/intent/log.jsonl .factory/intent/INTENT.md`,
  read `git diff --cached`, `git commit -m "chore(factory): record intent for <id>"`; a branch
  pushed before gets `git push origin <branch>`.

## Final report

One line per ticket touched: ticket, phase, "PR open" with link and CI state, what it assumed
(`factory assumed`), a parked run's question. After a compaction rebuild it from `factory run list`, keeping runs with a `claimed`
event for your session.
