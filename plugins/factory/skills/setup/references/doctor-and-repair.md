# Doctor and repair

## Doctor

`factory doctor` prints `{"healthy", "faults": [...], "recommendations": [...]}`; each
fault is `{code, path, message, repair}`, `repair: true` meaning `factory repair` fixes it.

| Code | Meaning | Repairable |
| --- | --- | --- |
| `missing_file` | a required file or folder is missing | yes |
| `blocked_directory` | an entry occupies a required folder. Repair leaves the project unchanged until the owner resolves it | no |
| `version_mismatch` | The project and plugin versions differ. Confirm the intended version before setup or repair. Either records the loaded version. | yes |
| `edited_render` | `intent/INTENT.md` differs from its `log.jsonl` render | yes |
| `settings_drift` | a rule or an entry that setup added is gone from `.claude/settings.json` | yes |
| `base_revert_pending` | a verify was killed while the changed files stood at the base | yes |
| `corrupt_config` | a config, settings or state file does not parse | no |
| `corrupt_grants` | `authority.toml` does not parse, so nothing is granted | no |
| `corrupt_state` | the journal of a killed verify cannot be read | no |
| `settings_pending` | setup could not write `.claude/settings.json` | no |
| `unknown_key` | `overrides.toml` sets a key not in the defaults | no |
| `ignored_override` | `overrides.toml` names the integration branch, which only `authority.toml` can | no |
| `missing_trunk` | `overrides.toml` names a default branch that exists neither here nor on the remote | no |
| `missing_dependency` | a module needs a plugin the marketplace lacks | no |
| `python_version` | Python is older than 3.11 | no |
| `unsafe_override` | overrides allow all Bash, or turn off a guard switch | no |

## Repair

`factory repair` prints `{"repaired": [...], "remaining": [...]}`. Then run
`factory doctor` again and trust it over the repair output.

## Faults that remain

Say what each is and what fixes it; one question at most for all.

- `corrupt_config`: `path` is the file, `message` the parse error. For
  `.factory/installed.json` and `.factory/intent/log.jsonl` (kernel state), ask one
  decision question, e.g. "`.factory/intent/log.jsonl` line 7 does not parse. Restore the
  last committed version, or keep it while you investigate?" Wait, then rerun `factory doctor`. For `overrides.toml` or
  `.claude/settings.json` (director-owned), report the error and the exact fix if the
  message makes it plain.
- `unsafe_override`: name the line from `message` (allow-all Bash rule or a `[guard]`
  switch set false) and recommend removing it; setup and repair refuse the merge
  (`unsafe_permission`) until it is gone. The change is the director's.
- `unknown_key`: usually a typo. Name it and the closest key in
  `factory config show`, recommend the rename.
- `settings_pending`: write what `pending_settings` holds, as `install.md` says, then `factory setup`.
- `corrupt_grants`, `ignored_override`: name the line from `message` and the fix. Both files are the
  director's, and so is the change.
- `corrupt_state`: changed files may still stand at the base, with their copies under `files/` in the
  folder that `path` names. Show the director `git status` and that folder; delete neither.
- `missing_trunk`: name the branch from `message` and the branches there are, recommend one; the
  change is the director's.
- `missing_dependency`: name both plugins from `message`; the director installs the
  missing one from the marketplace.
- `python_version`: report the version found (3.11+ needed).
- `edited_render` that stays: INTENT.md is rendered from the intent log; changes go in
  through `factory intent append`.

`recommendations` are explained in step 4, never applied.
