# Promote

## Propose

Show each promotion in this shape, numbered, then ask one question.

```text
1. <kind>: <the principle text, the check command, or the issue title>
   Repeat: <what keeps happening, in one line>
   Evidence: <lesson ids, run ids, the failing check>
   Why it helps: <one line>
```

Question: "Apply which of these: 1, 2, 3, all or none?" Unattended, apply none: list the
proposals in the report and stop.

Pick the lightest kind that stops the repeat:

- A habit the agent or the team should keep: **principle**.
- A mistake a command can catch every time: **check**.
- A gap in how the factory itself works (a skill step that misled the agent, a kernel
  refusal with no way forward): **factory change**.

## Apply

Run only the approved ones. Write every text yourself in one line, with no quotes,
backticks or `$`.

### principle

`factory intent append --type principle --source developer --supersedes <lesson ids> --text "<the principle>"`

Superseding the lessons it came from drops them from the active list, so they are not
promoted twice. Then `factory intent render`.

### check

- An existing command (a test suite or a lint tool already in the project):
  `factory config set-checks` replaces the whole list for each flag you pass. Pass every
  command you read in gather, plus the new one, for example
  `factory config set-checks --lint "<existing 1>" --lint "<new command>"`.
  Then record why:
  `factory intent append --type decision --source developer --supersedes <lesson ids> --text "Added check <command>: <the repeat it stops>."`
  and `factory intent render`.
- New test code: hand the ask to `factory:start` word for word as written in your
  proposal, for example "Add a test that fails when <the repeat>". It becomes a ticket.

### factory change

1. Find the factory repository: Read `.claude/settings.json` and take
   `extraKnownMarketplaces.software-factory.source.repo` (an `owner/name`). If it is not
   there, ask the director for the repository as your one question.
2. When `gh repo view --json nameWithOwner` shows this project is that repository and
   the `factory-bugs:report` skill is installed, use it for a bug. Otherwise search first:
   `gh issue list --repo <owner/name> --search '<three plain words>' --state open`.
3. None matches: file it, with the body on standard input in a quoted heredoc:

   ```text
   gh issue create --repo <owner/name> --title "<kind>: <short title>" --body-file - <<'FACTORY_IMPROVE_BODY'
   <what keeps happening, the evidence, the proposed change>
   FACTORY_IMPROVE_BODY
   ```

   Keep the body free of secrets, home paths and project code the director did not
   approve sharing.
4. Then `factory intent append --type note --source developer --supersedes <lesson ids> --text "Filed factory issue <url>: <title>."`
   and `factory intent render`.
