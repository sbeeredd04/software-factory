# Install

`factory setup` is idempotent; it only adds what is missing:

- `.factory/` with `intent/`, `tickets/`, `runs/`, `cache/`, an empty
  `intent/log.jsonl`, a `.gitignore` (locks, cache, autopilot session marks; reruns add
  missing lines) and `overrides.toml`, created once and never rewritten except its
  `[checks]` table by `factory config set-checks`.
- the permission profile and factory marketplace, merged into `.claude/settings.json`
  without removing project entries, and recorded in `.factory/installed.json` under
  `settings_added` so `factory repair` and `factory uninstall` are exact.

Only flag: `--marketplace-repo OWNER/REPO`, when the director names a fork of the
marketplace. Otherwise no flags.

## Read the result

It prints `{"created": [...], "merged": {...}}`.

- `created`: name the paths.
- `merged.allow` / `merged.deny`: rules added now; give each count and a few examples
  (groups: `references/permissions.md`).
- `merged.extraKnownMarketplaces`: the marketplace, so cloners find the plugin.
  `merged.enabledPlugins`: the plugin, enabled here.
- All empty -> say "already set up".
- `pending_settings`: the sandbox write-protects `.claude/settings.json`. Write `content` to
  `path` with the Write tool (or add `merge` with Edit), then run `factory setup` again to
  record it. Edit denied: give the director `next_step` as the one step.

## When it refuses

It prints `{"error": {"code", "message"}}` and exits 1.

- `corrupt_config`: report the path and `message`; follow `doctor-and-repair.md`,
  "Faults that remain".
- `unsafe_permission`: `overrides.toml` has an allow-all Bash rule. Name it, recommend
  exact commands; the file is the director's.
- `user_settings`: the project is the home directory. Report that the factory needs a
  project folder.
- Other code: report it, then run `factory doctor` before going on.

## Tracked files

Mention once that `.factory/overrides.toml`, `.factory/installed.json`, `.factory/intent/`,
`.factory/.gitignore` and `.claude/settings.json` are meant to be committed; `factory:start`
commits them alone (`chore(factory): set up`) before its first verify, since uncommitted
setup files park verify.
