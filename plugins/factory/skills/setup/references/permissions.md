# Permissions

Read this for the test and lint commands (step 3) and to explain the profile (step 4).

## Test and lint commands

The factory runs the project's own tests and linters while it verifies work. Setup allows
exactly the commands listed in `[checks]`, so they run without a prompt.

1. Run `factory config get checks.test`, `checks.lint` and `checks.types`. Each prints
   `{"value": [...]}`.
2. Read `.factory/overrides.toml`. If it has an uncommented `[checks]` header, the
   developer has answered before, even if a list is empty. Skip to step 6. The commented
   `# [checks]` block from the template does not count.
3. Look for the commands yourself first: CI workflows, the package manifest, a Makefile, or
   the contributing guide. Propose what you find.
4. Ask the developer once which commands the project uses to test, to lint and to
   type-check, showing your proposal. Accept "none" for any.
5. Record the answer with one command, each command exactly as the developer gave it:

   ```bash
   factory config set-checks --test "python3 -m pytest -q" --lint "ruff check ."
   ```

   - Repeat a flag for each command: `--test "<a>" --test "<b>"`. A flag you give replaces
     that key's whole list, so pass every command for it.
   - "None" for a key: leave its flag out. A flag left out keeps the key's current value,
     which is empty unless set before. With both answers "none", run it with no flags; it
     writes an empty `[checks]` table, so the question is not asked again.
   - The command cannot clear a list. If the developer wants a command removed, say so
     and leave that edit of `[checks]` to them.
   - Add `--types "<command>"` for a type checker, such as `--types "mypy ."`.
   - It prints `{"path", "checks": {"test", "lint"}, "changed"}`, plus `types` once set.
     `changed: false` means the values were already set.
6. Run `factory setup` again. It adds `Bash(<command>)` to the allow list for each command.
   Confirm the new rules appear in `merged.allow`, or were already present.

Each entry is both the command the factory runs and the allow rule setup adds, so store
the exact form the factory should run, with no wildcards.

When `set-checks` refuses:

- `unsafe_permission`: the command is empty, `*`, multi-line, or would allow every Bash
  command. Ask the developer for the exact command, as your one question.
- `unsupported_override`: `[checks]` is written in a form the command cannot rewrite
  safely, such as dotted `checks.test` keys or an inline table. Report the message and
  show the plain `[checks]` table it needs; the file is the developer's.
- `corrupt_config`: `overrides.toml` does not parse. Follow `doctor-and-repair.md`.

## What the profile allows

The allow list comes from the plugin's defaults. Group it for the developer:

- the `factory` CLI and the `factory-ship-report` helper;
- everyday git: status, diff, log, show, branch, `branch --show-current`, switch,
  `checkout -b`, add, commit, fetch, merge, rev-parse, worktree, stash, rebase and push;
- gh reads plus `pr create`, `pr edit`, `pr comment`, `issue create` and `issue comment`;
- the test, lint and type-check commands from `[checks]`.

## What the profile denies

- force pushes and pushes to the default branch;
- admin merges with `gh pr merge --admin`;
- `git reset --hard` and `git clean -f`;
- a bare `sh`, `bash` or `zsh`;
- `rm -rf` on root, home or parent paths;
- the `claude`, `codex` and `cursor-agent` CLIs, so the factory never starts another agent
  session by itself;
- reads of `.env` files and key files.

The factory's guard hook adds denies that text rules miss, such as a commit on the default
branch, any force push, `rm -rf` outside the repo, and direct writes to kernel state and
frozen examples. It never allows anything; it only denies, and each reason says what to do
instead.

Permission overrides only add. The project can list extra `allow` and `deny` rules under
`[permissions]` in `.factory/overrides.toml`; every shipped rule stays, so `deny = []`
keeps every shipped deny. An added allow rule that opens every Bash command (`Bash`,
`Bash(*)` and the like) is refused with `unsafe_permission`, and doctor reports it as
`unsafe_override`. Changing `[permissions]` is the developer's call; do not change it.

## User-level recommendations

`factory doctor` lists them under `recommendations`. Explain each in plain words:

- Auto mode allow lists and the default permission mode live only in user settings.
  Project files cannot set them.
- If the developer uses auto mode, they can add the factory commands to their own user
  settings.

Never edit user-level settings yourself, even when asked in passing. Say which setting
they would change and why, and leave it to the developer.
