# Review a portable upgrade as one change

Start with a **read-only preview** for Codex and Cursor project entries.
Only the later staging steps require tracked, unmodified entries.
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

Continue only for tracked entries on the old release. Handle added or
retired paths separately. Inspect the generated diff and approve each
change before staging. Git returns 1 for a difference. A return of 0
means there is nothing to apply.

```sh
python3 "$OLD/scripts/host_pack.py" check --project "$PROJECT"
git init -q "$STAGE/new"
python3 "$NEW/scripts/host_pack.py" install --project "$STAGE/new"
git -C "$STAGE" diff --no-index --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/ old/.agents new/.agents > "$STAGE/entries.patch"
```

Inspect `$STAGE/entries.patch`. Stop if the generated paths differ.

## Stage and verify

Check the trusted baseline again immediately before staging. Git alone
can accept a newly staged edit outside the changed lines. If another
writer has intervened, start the review again. These checks cannot lock
out concurrent edits.

```sh
python3 "$OLD/scripts/host_pack.py" check --project "$PROJECT" &&
git -C "$PROJECT" apply --index -p2 "$STAGE/entries.patch" &&
python3 "$NEW/scripts/host_pack.py" check --project "$PROJECT"
```

Inspect the staged diff. Before committing, an unchanged staged upgrade
can be reversed with `git -C "$PROJECT" apply --index -R -p2 "$STAGE/entries.patch"`.
Recheck with the old release. If a file changed, preserve it and review
the diff before recovery. Never force a reversal.

Commit approved entries separately from feature work. Point the host to
the matching trusted release. Review the [portable setup](../../INSTALL.md#codex-and-cursor-portable-installation)
and run `sstack doctor` for the kernel. Neither the entry check nor a
kernel refresh confirms that an editor discovered the intended skills.
