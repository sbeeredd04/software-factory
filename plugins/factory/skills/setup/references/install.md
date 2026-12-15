# Install

Read this after `factory setup` runs (step 1).

## What the command does

`factory setup` is safe to run again. It only adds what is missing.

- It creates `.factory/` with `intent/`, `tickets/`, `runs/`, `cache/`, an empty
  `intent/log.jsonl`, a `.gitignore` for locks, cache and the autopilot session marks (rerunning setup adds lines an older one lacks), and `overrides.toml`.
- It creates `overrides.toml` once and never rewrites it. The project owns that file;
  only `factory config set-checks` rewrites its `[checks]` table.
- It merges the permission profile and the factory marketplace into the project's
  `.claude/settings.json`. It never removes the project's own entries.
- It records exactly what it added in `.factory/installed.json` under `settings_added`,
  so `factory repair` and `factory uninstall` can be exact.

Its only flag is `--marketplace-repo OWNER/REPO`. Use it only when the director names a
fork of the factory marketplace. Otherwise run it with no flags.

## Read the result

It prints `{"created": [...], "merged": {...}}`.

- `created`: paths it made. Name them for the director. An empty list means everything
  already existed.
- `merged.allow` and `merged.deny`: permission rules added this time. Give the count of
  each and name a few examples. `references/permissions.md` explains the groups.
- `merged.extraKnownMarketplaces`: the factory marketplace, added so Claude Code can find
  the plugin for everyone who clones the project.
- `merged.enabledPlugins`: the factory plugin, enabled for this project.
- Empty lists and maps mean those entries were already present. Say "already set up".

## When it refuses

It prints `{"error": {"code", "message"}}` and exits 1.

- `corrupt_config`: a settings or config file does not parse. Report the path and message
  from `message`. Do not edit the file to guess a fix; follow `doctor-and-repair.md`,
  "Faults that remain".
- `unsafe_permission`: `overrides.toml` adds an allow rule that opens every Bash command.
  Name the rule and recommend replacing it with exact commands; the file is the
  director's.
- `user_settings`: the project is the home directory, so its settings file is the
  user-level one. Setup will not write it. Report that the factory needs a project folder.
- Any other code: report the code and message, then run `factory doctor` to see the full
  picture before you go on.

## Tracked files

After setup, these are meant to be committed with the project: `.factory/overrides.toml`,
`.factory/installed.json`, `.factory/intent/`, `.factory/.gitignore` and
`.claude/settings.json`. Mention this once. Setup does not commit them; `factory:start`
commits them alone (`chore(factory): set up`) before its first verify, since uncommitted
setup files park verify.
