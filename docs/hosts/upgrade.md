# Review a portable upgrade as one change

Start with a **read-only preview** for Codex and Cursor project entries.
It compares files on disk. The staging review below also checks what Git would commit.
Keep the old trusted sstack source available until the project works on
the new release. Use a clean, dedicated upgrade branch with no other
writer. Start in a fresh shell without Git repository, worktree or index
overrides such as `GIT_DIR`, `GIT_WORK_TREE` or `GIT_INDEX_FILE`.
Set `PROJECT`, `OLD` and `NEW` to absolute paths for the project
and the two trusted source checkouts. Run each block in the same shell.
Stop on any error except the documented diff exit.

## Compare the old release, this project and the proposed release

Generate a fresh copy from the old trusted release outside the project.
Capture the complete installer output in the same step. This establishes
which names the old release supplied, including those the new release
has dropped. The preview reads that copy as data. It never runs its code.

```sh
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/sstack.XXXXXXXX")
git init -q "$STAGE/old"
python3 "$OLD/scripts/host_pack.py" install --project "$STAGE/old" > "$STAGE/old/entries.json"
python3 "$NEW/scripts/host_pack.py" preview --project "$PROJECT" --previous "$STAGE/old"
```

Use a new temporary root for each comparison. A second install over an
existing copy reports only newly created entries. The receipt cannot
authenticate a snapshot or recover an unknown prior version. If you lack
the original release, preserve the project and resolve its history first.

| Result | What it means |
| --- | --- |
| `current` | A prior entry already matches the proposed release. |
| `update` | A prior entry still matches the old release and the new release changes it. |
| `add` | A new entry has no local counterpart. |
| `retire` or `retired` | The old entry is unchanged locally or already gone, respectively. |
| `local` | The project changed an entry whose default stayed the same. |
| `conflicts` | Both sides changed the entry. This includes a local edit to a retired skill. |
| `missing` | A previously installed entry is absent locally and still supplied upstream. |
| `collisions` | A new name is occupied, or an entry has a link, extra files or a competing host entry. |

`removed_upstream` lists every retirement, including conflicts. For
example, a successful new-release `check` can coexist with a retired
skill containing personal instructions. The preview identifies its name
without printing those instructions or deleting the file.

Exit 1 means the snapshot failed validation or local differences need
review. Protect local changes, including intentional deletions and version
pins. Compare the affected entries privately and decide which choices
still apply. Keep private discussion preferences outside team files.
Exit 0 still requires review of proposed additions, updates and retirements.
The report neither changes the project nor authorizes a change.

## Review a same-path upgrade

Use this route when the two releases supply the same names and the last
commit contains the old entries. It also works if an earlier attempt
staged some of the proposed entries and stopped before committing.
Keep the trusted sources and the temporary directory unchanged.

```sh
review_entries() {
  python3 "$NEW/scripts/host_pack.py" preview --staged --project "$PROJECT" --previous "$STAGE/old"
}
review_entries > "$STAGE/reviewed.json" && cat "$STAGE/reviewed.json"
```

On failure, inspect the saved report privately. `base_conflicts` marks
entries where HEAD differs from the old release. `index_conflicts` marks
entries where Git would commit different content, modes or unexpected
paths, or where index flags hide changes. `permission_conflicts` marks
changed skills whose file permissions differ from the fresh install.
Git can recreate a read-only file as writable even during reversal.
Keep the same shell and file creation mask throughout. If the project
relies on special ownership, access lists or other file metadata, use
its own deployment procedure. This check covers file mode bits only.
Resolve these differences and any local
edits, missing entries or inventory changes separately. A successful
check covers the managed entries only. Review unrelated staged work
before committing.

On success, `staged` names exactly the changed entries already staged
at the new version. `update` names what remains. If `update` is empty,
skip the patch and run the new release's `check`. Otherwise generate
the full change. Git returns 1 for a difference.

```sh
git init -q "$STAGE/new"
python3 "$NEW/scripts/host_pack.py" install --project "$STAGE/new"
git -C "$STAGE" diff --no-index --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/ old/.agents new/.agents > "$STAGE/entries.patch"
```

Inspect `$STAGE/entries.patch` and approve the exact changes, including
any already staged. Stop if the paths differ or a change is unexpected.

## Stage or resume

Use a dedicated shell. Select **one** of these argument lists. Keep it
for reversal. With an empty `staged` list, first check the old install.

```sh
python3 "$OLD/scripts/host_pack.py" check --project "$PROJECT" &&
set -- --index -p2 "$STAGE/entries.patch"
```

For an interrupted upgrade, exclude exactly the original `staged` paths.
This example applies only when `sstack` and `sstack-audit` were staged.

```sh
set -- --index -p2 \
  --exclude=.agents/skills/sstack/SKILL.md \
  --exclude=.agents/skills/sstack-audit/SKILL.md \
  "$STAGE/entries.patch"
```

Recheck the reviewed state immediately before staging. Stop on a
difference. The checks cannot lock out another writer or grant write
permission. If the patch fails, preserve the files and index for review.

```sh
review_entries > "$STAGE/latest.json" &&
cmp "$STAGE/reviewed.json" "$STAGE/latest.json" &&
git -C "$PROJECT" apply --check "$@" &&
git -C "$PROJECT" apply "$@" &&
review_entries > "$STAGE/finished.json" &&
python3 "$NEW/scripts/host_pack.py" check --project "$PROJECT"
```

Inspect the staged diff and confirm `update` is empty in `finished.json`.

## Reverse only this step

Before committing, use the **same arguments** and unchanged patch to
undo just the work above. Recomputing exclusions from the completed
upgrade loses the original boundary. The final comparison should restore
the original lists, including any entries staged before this step.

```sh
review_entries > "$STAGE/before-reverse.json" &&
cmp "$STAGE/finished.json" "$STAGE/before-reverse.json" &&
git -C "$PROJECT" apply --check -R "$@" &&
git -C "$PROJECT" apply -R "$@" &&
review_entries > "$STAGE/reversed.json" &&
cmp "$STAGE/reviewed.json" "$STAGE/reversed.json"
```

If a file changed, preserve it and review the diff. Never force a reversal.

## Finish a reviewed upgrade

Commit approved entries separately from feature work. Point the host to
the matching trusted release. Review the [portable setup](../../INSTALL.md#codex-and-cursor-portable-installation)
and run `sstack doctor` for the kernel. Neither the entry check nor a
kernel refresh confirms that an editor discovered the intended skills.
