# Doctor and repair

## Doctor

`factory doctor` prints `{"healthy", "faults": [...], "recommendations": [...]}`; each
fault is `{code, path, message, repair}`, `repair: true` meaning `factory repair` fixes it.

| Code | Meaning | Repairable |
| --- | --- | --- |
| `missing_file` | a required file or folder is missing | yes |
| `version_mismatch` | `installed.json` core version differs from the plugin | yes |
| `edited_render` | `intent/INTENT.md` differs from its `log.jsonl` render | yes |
| `corrupt_config` | a config, settings or state file does not parse | no |
| `unknown_key` | `overrides.toml` sets a key not in the defaults | no |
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
- `missing_trunk`: name the branch from `message` and the branches there are, recommend one; the
  change is the director's.
- `missing_dependency`: name both plugins from `message`; the director installs the
  missing one from the marketplace.
- `python_version`: report the version found (3.11+ needed).
- `edited_render` that stays: INTENT.md is rendered from the intent log; changes go in
  through `factory intent append`.

`recommendations` are explained in step 4, never applied.
