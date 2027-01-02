# Permissions

## Test and lint commands

1. Run `factory config get checks.test` and `factory config get checks.lint` (each prints
   `{"value": [...]}`).
2. An uncommented `[checks]` header in `.factory/overrides.toml` -> already answered, even
   with an empty list; skip to step 6. The template's commented `# [checks]` does not count.
3. Look in CI workflows, the package manifest, a Makefile or the contributing guide.
4. Settle each of the two on its own, and without a question where the project settles it:
   - one command that the project names and that passes when you run it: record it. If every test skipped, report that gap. Keep a prior detection separate from what this run checked.
   - no linter named anywhere in the project: it has none, so record none and propose none;
   - no code yet: record none for both.

   Say what you recorded and where it stands, so that the director can name another. Ask the
   director once, showing your proposal, when there are several candidates, when the one named is
   red, or when a project with code names no test command; accept "none". Unattended: do not ask;
   record only commands CI already runs, report them as assumed, leave a key unset when none was
   found.
5. Record with one command, each command exactly as given, no wildcards (each entry is both
   what the factory runs and the allow rule):

   ```bash
   factory config set-checks --test "python3 -m pytest -q" --lint "ruff check ."
   ```

   - Repeat a flag per command: `--test "<a>" --test "<b>"`. A given flag replaces that
     key's list; an omitted one keeps it. "None" -> omit the flag; both "none" -> no
     flags (writes an empty `[checks]`, so it is not asked again).
   - It cannot clear a list: a removal is the director's edit of `[checks]`.
   - Prints `{"path", "checks": {"test", "lint"}, "changed"}`.
6. Run `factory setup` again and confirm each `Bash(<command>)` appears in
   `merged.allow` or was already present.

Refusals:

- `unsafe_permission`: empty, `*`, multi-line or allow-all command. Ask for the exact
  command as your one question.
- `unsupported_override`: dotted keys or an inline table. Report the message and show the
  plain `[checks]` table needed.
- `corrupt_config`: see `doctor-and-repair.md`.

When the owner also wants to capture an action the suite misses, carry it to
the [app check](../../../references/app-check.md) on the product ticket.
Keep that trial separate from setup and its permission rules.

## What the profile allows

- the `factory` CLI and `factory-ship-report`;
- git: status, diff, log, show, branch, `branch --show-current`, switch, `checkout -b`,
  add, commit, fetch, merge, rev-parse, worktree, stash, rebase, push;
- gh reads plus `pr create`, `pr edit`, `pr comment`, `issue create`, `issue comment`;
- the `[checks]` commands.

## What the profile denies

- force pushes and pushes to the default branch; `gh pr merge --admin`;
- `git reset --hard`, `git clean -f`; a bare `sh`, `bash` or `zsh`;
- `rm -rf` on root, home or parent paths;
- the `claude`, `codex` and `cursor-agent` CLIs (no self-started agent sessions);
- reads of `.env` and key files.

The guard hook also denies commits and pushes to the default branch, whatever its name, any
force push, `rm -rf` outside the repo and writes to kernel state and frozen examples; each
reason says what to do instead.

`[permissions]` in `.factory/overrides.toml` only adds `allow`/`deny` rules (`deny = []`
keeps every shipped deny); an allow-all Bash rule is refused with `unsafe_permission`.
It is the director's; do not change it.

## User-level recommendations

Explain each doctor `recommendations` entry: auto mode allow lists and the default
permission mode live only in user settings; an auto mode user can add the factory commands
to their own user settings. Never apply them (see SKILL.md rules).
