# Install

Inspect `factory status --files` after setup to locate live records and identify Git exposure.
Tell the director about untracked host entries and unexpected runtime files in Git.
On older installations setup can stage removal of tracked runs while leaving them on disk.
Review `git diff --cached --name-status` before any commit.

Setup maintains the following project files.

- `.factory/` with `intent/`, `tickets/`, `runs/`, `cache/`, an empty
  `intent/log.jsonl`, a `.gitignore` (run records and locks, cache, autopilot's state; reruns
  add missing lines) and `overrides.toml`, created once and never rewritten except its
  `[checks]` table by `factory config set-checks`.
- the permission profile and factory marketplace, merged into `.claude/settings.json`
  without removing project entries, and recorded in `.factory/installed.json` under
  `settings_added` so `factory repair` and `factory uninstall` are exact.

Flags: `--commit` ("The commit", below), and `--marketplace-repo OWNER/REPO` when the director
names a fork of the marketplace.

## Read the result

It prints `{"created": [...], "merged": {...}}`.

- `created`: name the paths.
- `merged.allow` / `merged.deny`: rules added now; give each count and a few examples
  (groups: `references/permissions.md`).
- `merged.extraKnownMarketplaces`: the marketplace, so cloners find the plugin.
  `merged.enabledPlugins`: the plugin, enabled here.
- All empty -> say "already set up".
- `trunk`: the branch the guard protects as the one this repository starts from. Always pass its
  `note` on. When the director names another branch, set that one key in `overrides.toml` with
  Edit before the commit, then run `factory setup` again and read `trunk`.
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

## The commit

`.factory/overrides.toml`, `.factory/installed.json`, `.factory/intent/`, `.factory/.gitignore`
and `.claude/settings.json` belong in git. Verify holds a change that touches the settings or the
overrides for a person, so while they are uncommitted `factory begin` refuses
(`setup_uncommitted`). `factory setup --commit` commits exactly these files as
`chore(factory): set up`, also as the first commit of an empty repository, and again after
`factory config set-checks`. Say which branch it is on and that nothing was pushed.

- `committed.files` empty: already committed, or ignored by git. A change to these files inside a
  run is the director's to approve; do not work around that.
- `no_commit`: the project's own files are in no commit yet. Ask the director to commit the project
  as it is, then run it again.
- `not_setups`: the named file also holds the director's own uncommitted lines. Show them and ask
  the director to commit that file; do not take their lines out.
- `git_failed`: a commit hook, a missing git identity, or a repository git does not work in, such
  as one of another user. Report its message.
- `attended_only`: an unattended session cannot do this.

## Existing feature inventory

When asked to register a reviewed inventory, use `factory feature add-many --preview` with the JSON array on stdin.
Check the paths, statuses and test commands against project evidence and the authorized scope. Apply the same input
with `factory feature add-many` only for new features. For changes to existing entries use `factory feature update`.
An unmapped reader needs investigation before parallel work. Ordinary setup needs no inventory.
