# Promote

## Propose

Numbered, in this shape:

```text
1. <kind>: <the principle text, the check command, or the issue title>
   Repeat: <what keeps happening, in one line>
   Evidence: <lesson ids, run ids, the failing check>
   Why it helps: <one line>
```

When unattended, list proposals and stop. Otherwise ask which numbered local principles
or checks to apply. Describe any settings, permissions and commits the change requires.
Ask separately about trials and publication. Keep their scopes distinct.

- **Principle.** A project rule the director agrees should hold next time.
- **Check.** A test or lint command that reliably catches the mistake.
- **Trial.** A proposed change to a skill, design workflow or host capability. Follow
  `trial.md`. Include scope, contrary evidence, the outcome to measure, protected cases
  and how to reverse it. Permission covers the comparison alone.
- **Factory change.** A reproducible defect or a change approved after a trial.
  Draft an upstream issue for review.

## Apply

Write every text yourself in one line, with no quotes, backticks or `$`.
Before any edits, check `factory intent show`. Use `--supersedes` only for active
lessons without `adaptation` that the approved change resolves. Omit the flag
if none qualify. For a protected lesson, follow “Withdraw a lesson” separately.

### principle

`factory intent append --type principle --source developer --supersedes <lesson ids> --text "<the principle>"`
then `factory intent render`.

### check

- For a new command, read `factory config get checks.test` and
  `factory config get checks.lint` before proposing it and again immediately
  before applying it. Stop on an unreadable list or changed scope. Reconcile
  any drift with the director. Skip a command already present.
  `factory config set-checks` replaces each supplied list. Keep the other flag
  absent and preserve every existing entry in order, appending only the
  approved command. For a single existing lint command this means
  `factory config set-checks --lint "<existing 1>" --lint "<new command>"`.
  Read both lists again and inspect the diff. Stop before setup if any
  unrelated change or lost entry appears. Otherwise run
  `factory setup --commit`, which allows the command in the project's settings and commits both files: without it the next
  `factory begin` stops at `unhealthy`. Then
  `factory intent append --type decision --source developer --supersedes <lesson ids> --text "Added check <command>: <the repeat it stops>."`
  and `factory intent render`.
- New test code: never write it here; hand `factory:start` the ask word for word from your
  proposal, e.g. "Add a test that fails when <the repeat>".

### factory change

1. Repository: `extraKnownMarketplaces.software-factory.source.repo` (`owner/name`) in
   `.claude/settings.json`; missing -> ask the director for it as your one question.
2. Check the destination and search for an open issue first.
   `gh issue list --repo <owner/name> --search '<three plain words>' --state open`.
3. If there is no match, show the director the destination, title and body. Exclude
   secrets, private paths and project code. Publish only after explicit approval of
   this exact message and destination. Otherwise keep the draft local.

   ```text
   gh issue create --repo <owner/name> --title "<kind>: <short title>" --body-file - <<'FACTORY_IMPROVE_BODY'
   <what keeps happening, the evidence, the proposed change>
   FACTORY_IMPROVE_BODY
   ```

4. Record an approved filing with
   `factory intent append --type note --source developer --text "Filed factory issue <url>."`
   and `factory intent render`. Keep unresolved lessons active.

## Project lessons

Start with `factory improve --brief --ticket <id> --check "<label>"`. Check both
failures and the comparable success. Confirm the common cause in the evidence.
Use [a named trial](trial.md) on independent work. Never reuse the sample numbers.

For one local change pass a JSON object on standard input to `factory improve --propose`.
Use the exact `check`, `scope`, one short `reason`, the proposed `lesson` and a
`trial` object in schema 2. Set `trial.sources` to the two example IDs, focused ticket
first. Preserve the private input for this review. A `workflow` lesson can influence
future starts. An `improve` lesson can break a tie only when the check and
set of failed commands match the first source. Even then, two failures of
the same command can have different causes.
Treat both as advice. A suggestion cannot grant permissions or lower a check.

Show the exact lesson, location, before and after, evidence, cost, a protected case,
and how you can undo the change. Check the preview's impact on open plans.
If a high-risk plan is active, mention the need for fresh approval and offer to
save the lesson after delivery. Ask one question in plain language. For example,
“Should I save ‘Check the existing export columns before adding new ones’ in this
project so the next worker sees it?” Leave the proposal untouched when unattended,
when the developer declines or when approval is uncertain.

After explicit consent, supply the same JSON to `factory improve --approve <digest>
--session <session>`. A stale proposal needs a new preview and decision. Confirm
the returned lesson ID.

When checking for repeats, compare `approved_at` in `factory improve --review`
with the run's `created` time. Count only later starts. Leave ties and missing
times unresolved. Match the command and cause, separate recoveries from open
failures and check unrelated work for extra cost. Timing alone cannot tell
you whether anyone used the lesson or whether it helped.

### Withdraw a lesson

Use `factory improve --review` to preview each withdrawal separately. Check
`resurfaces` for older advice that would become eligible. All active lessons
remain in the project intent even when they fall outside the next brief.
A `notice` flags a withdrawal on the local target. The working branch can
still require the check. The notice grants no permission to change advice.
Show the exact text, evidence, effect on future work and any need to renew
high-risk approvals. Ask for one decision on that change.
Use the digest and effect from the same preview's `guarded_rollback`.
The older `rollback` command alone cannot detect a change in which lesson
returns. Branch changes can renumber lesson IDs.

Only with explicit, attended approval, run `factory improve --revoke <digest>
--if-effect <effect> --session <session>`. If the preview is stale, run
`factory improve --review` again. Show the changed effect and renew consent
before retrying. Keep the guard on the retry. Confirm the result with
`factory improve --review`. The history stays in the intent log.
Installed code requires a separately reviewed software change.
