# Doctor and repair

Read this when you run `factory doctor` and `factory repair` (step 2).

## Doctor

`factory doctor` prints `{"healthy", "faults": [...], "recommendations": [...]}`. Each
fault is `{code, path, message, repair}`. `repair: true` means `factory repair` can fix it.

| Code | Meaning | Repairable |
| --- | --- | --- |
| `missing_file` | a required project file or folder is missing | yes |
| `version_mismatch` | `installed.json` names a different core version than the plugin | yes |
| `edited_render` | `intent/INTENT.md` differs from its render of `log.jsonl` | yes |
| `corrupt_config` | a config, settings or state file does not parse | no |
| `unknown_key` | `overrides.toml` sets a key the defaults do not have | no |
| `missing_dependency` | a module needs a plugin the marketplace does not list | no |
| `python_version` | Python is older than 3.11 | no |
| `unsafe_override` | overrides allow every Bash command, or turn off a guard switch | no |

## Repair

When `healthy` is false, run `factory repair`. It prints `{"repaired": [...],
"remaining": [...]}`. It recreates missing files, restores the merged settings, updates the
recorded version and re-renders INTENT.md. It never rewrites a corrupt file or a
project-owned file, and while a settings or config file is corrupt, or overrides allow
every Bash command, it skips the settings merge.

Then run `factory doctor` again and trust its answer over the repair output.

## Faults that remain

For each remaining fault, tell the developer what it is and what fixes it. Ask at most one
question for all of them together.

- `corrupt_config`: the fault's `path` is the exact file and `message` holds the parse
  error. Do not edit, move or delete the file. For `.factory/installed.json` and
  `.factory/intent/log.jsonl` the guard denies agent writes, because they are kernel
  state, and repair will not rewrite them. Report the path and the error, and ask the
  developer one decision question, for example: "`.factory/intent/log.jsonl` line 7 does
  not parse, and the factory never rewrites its own record. Do you want to restore the
  last committed version of the file, or keep it while you look into it?" Wait for the
  answer, then run `factory doctor` again. For `overrides.toml` or
  `.claude/settings.json`, report the error and the exact fix if the message makes it
  plain; the developer owns those files.
- `unsafe_override`: `overrides.toml` allows every Bash command (`Bash`, `Bash(*)` and the
  like) or sets a `[guard]` switch to false. Name the line from `message` and recommend
  removing it. Setup and repair refuse to merge a broad allow rule (`unsafe_permission`)
  until it is gone. The file is the developer's, so leave the change to them.
- `unknown_key`: the key is kept and reported, never dropped. It is usually a typo. Name
  the key and the closest key in `factory config show`, and recommend the rename.
- `missing_dependency`: a module plugin needs another plugin. Name both from `message`.
  The developer installs the missing plugin from the marketplace.
- `python_version`: the factory CLI needs Python 3.11 or later. Report the version found.
- `edited_render` that stays: someone edits INTENT.md by hand. Explain that it is rendered
  from the intent log, and changes go in through `factory intent append`.

## Recommendations

`recommendations` are notes on user-level settings that a project cannot set. Explain them
in step 4. Never apply them.
