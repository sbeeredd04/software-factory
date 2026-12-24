# Promote

## Propose

Numbered, in this shape:

```text
1. <kind>: <the principle text, the check command, or the issue title>
   Repeat: <what keeps happening, in one line>
   Evidence: <lesson ids, run ids, the failing check>
   Why it helps: <one line>
```

Question: "Apply which of these: 1, 2, 3, all or none?" Unattended -> apply none: list the
proposals in the report and stop.

Pick the lightest kind that stops the repeat:
- Habit to keep -> **principle**: one-sentence project rule that would have prevented it.
- Mistake a command always catches -> **check**: test or lint command the verifier runs.
- Factory gap (misleading skill step, kernel refusal with no way forward) -> **factory
  change**: skill or kernel fix, filed as an issue.

## Apply

Write every text yourself in one line, with no quotes, backticks or `$`.

### principle

`factory intent append --type principle --source developer --supersedes <lesson ids> --text "<the principle>"`
then `factory intent render`.

### check

- Existing command: `factory config set-checks` replaces each passed flag's whole list; pass
  every command read in gather plus the new one, e.g.
  `factory config set-checks --lint "<existing 1>" --lint "<new command>"`. Then
  `factory setup --commit`, which allows the command in the project's settings and commits both files: without it the next
  `factory begin` stops at `unhealthy`. Then
  `factory intent append --type decision --source developer --supersedes <lesson ids> --text "Added check <command>: <the repeat it stops>."`
  and `factory intent render`.
- New test code: never write it here; hand `factory:start` the ask word for word from your
  proposal, e.g. "Add a test that fails when <the repeat>".

### factory change

1. Repository: `extraKnownMarketplaces.software-factory.source.repo` (`owner/name`) in
   `.claude/settings.json`; missing -> ask the director for it as your one question.
2. `gh repo view --json nameWithOwner` shows this project is that repository and
   `factory-bugs:report` is installed -> use it for a bug. Else search first:
   `gh issue list --repo <owner/name> --search '<three plain words>' --state open`.
3. No match -> file it, body via quoted heredoc, free of secrets, home paths and project
   code the director did not approve sharing:

   ```text
   gh issue create --repo <owner/name> --title "<kind>: <short title>" --body-file - <<'FACTORY_IMPROVE_BODY'
   <what keeps happening, the evidence, the proposed change>
   FACTORY_IMPROVE_BODY
   ```

4. `factory intent append --type note --source developer --supersedes <lesson ids> --text "Filed factory issue <url>: <title>."`
   and `factory intent render`.
