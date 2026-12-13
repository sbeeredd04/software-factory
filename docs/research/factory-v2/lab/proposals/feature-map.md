# Proposal: a feature map in the kernel (`.factory/features.json`, `factory feature`)

Status: built on branch exp/v3-featuremap, unit-tested, not measured in a container run. It adds
one kernel file, one top-level command and one evidence leg to `factory verify`. The SPINE
changes are listed at the end and applied as AD-17, pending director sign-off.

## Problem

The plugin has no record of which features exist, what state each is in, which files implement
them, which data they share, or which tests prove them. Three needs meet there:

1. Tracking. What is pending, in progress, blocked, verified, shipped or regressed.
2. Parallel lanes. Which pending features can be built at the same time without colliding.
3. Regression scope. Which old tests to run when a change touches code or data that older
   features rely on.

`factory verify` today runs the ticket's frozen examples, every `done` ticket's frozen examples
(T1) and the configured project checks. When the project check is a narrowed or slow suite, an
old feature that shares data with the change has nothing tying its tests to the change.

## Evidence

H20 (lab/experiments/trusted-throughput/h20, Tier 0, no model, 3 specs x 20 seeds, 54
non-equivalent seeds) ran a seeded out-of-scope regression against oracles that pick tests
from a feature map:

- Oracle A (only the changed feature's tests) caught 3.7% pooled.
- Oracle B (changed feature, features owning a touched module, dependents) caught 100%, as
  did the full suite, at about half the test count (B/C 0.51). RESULTS.md calls B's 100%
  near-tautological: the seed sits in a touched module and the map is correct by
  construction. It shows that a correct map plus per-feature tests lose nothing against the
  full suite on in-diff regressions, not that the map finds what an agent would miss.
- Oracle B' (map used only through "who depends on the changed feature") is the informative
  one: 48.1% pooled, +44.5 points over A; in the stratum where the seeded feature is not a
  dependent, +26.8 points (31.7% vs 4.9%, 41 seeds), and only one spec of three clears 30
  points alone.
- No oracle raised a false alarm on the unseeded correct change (0/60).

So the claim this proposal rests on is narrow: selecting old tests by files touched plus a
coupling relation costs about half the full suite and, with a correct map, matched it on this
corpus. Whether agents keep the map correct is untested; that is the first thing to measure
(see "Measurement").

The backlog bench already uses a feature map (`features.toml`, bench/backlog/backlog_layout.py:
`[features.Tnn]` with `title`, `kind`, `changed_in`, `interacts`). That file is a grading
artifact the agent never sees. The kernel map is the agent's own working state; the two share
the id convention only.

## Design

### Store

`.factory/features.json`, canonical JSON like every kernel document (`write_json`), written under
`file_lock(.factory/cache/features.lock)` (cache/ is git-ignored by setup). The lock serialises
writers inside one checkout only; each lane worktree has its own `.factory/`, so how lanes share
one map is open question 5. JSON, not TOML: the
kernel is stdlib only and `tomllib` cannot write.

```json
{
  "schema": 1,
  "features": {
    "loans": {
      "title": "Members borrow and return items",
      "status": "shipped",
      "tests": ["python3 -m pytest -q tests/test_loans.py"],
      "files": ["src/loans.py", "src/loans/"],
      "reads": ["data/members.json"],
      "writes": ["data/loans.json"],
      "lane": "wt-loans",
      "ticket": "T03",
      "updated": "2026-12-12T00:00:00Z",
      "history": [{"at": "...", "from": "verified", "to": "shipped"}]
    }
  }
}
```

- `tests`: shell commands run from the project root. A command, not a test id, so the map is
  runner-neutral like `checks.test`.
- `files`: paths, directories (a trailing `/` or any path that prefixes the changed file) or
  `fnmatch` globs.
- `reads` / `writes`: data names. A name is free text (`table:loans`, `queue:emails`) or a
  path; a path-like name also matches changed files the same way `files` does, so a change to
  a fixture or schema file touches that data.
- `lane`: free text naming the worktree, branch or session building it. It is not the
  kernel's process lane (fast, full, high); the name collision is open question 3.
- `ticket`: optional link to `.factory/tickets/<id>`.

The file is kernel state: the guard refuses direct writes (`protect.KERNEL_FILES`).

### Status

pending, in_progress, blocked, verified, shipped, regressed. Allowed moves, from EXPLAINER
section 6, plus two that the diagram implies in practice (rework of a verified feature, and a
verified feature found broken before it ships):

| From | To |
| --- | --- |
| pending | in_progress, blocked |
| in_progress | verified, blocked |
| blocked | in_progress |
| verified | shipped, in_progress, regressed |
| shipped | regressed |
| regressed | in_progress |

Any other move is refused with `invalid_transition`. Each move appends to `history`.

### Commands

| Command | Effect | Output keys |
| --- | --- | --- |
| `feature add ID --title T [--status S] [--lane L] [--ticket T] [--test CMD]... [--file P]... [--reads D]... [--writes D]...` | add one feature; refuse an existing id | `feature`, `path` |
| `feature update ID [--status S] [--title T] [--lane L] [--ticket T] [--test CMD]... [--file P]... [--reads D]... [--writes D]...` | checked transition; a list option given replaces that list | `feature`, `path` |
| `feature show [ID]` | read one or all | `feature` / `features{}`, `counts{}` |
| `feature affected [--base SHA] [--file P]...` | the verify selection for a change, without running it | `changed[]`, `touched[]`, `data[]`, `selected[]`, `skipped[]`, `tests[]` |
| `feature parallel` | which pending features can run beside each other and beside the work in progress | `pending[]`, `busy[]`, `conflicts[]`, `free[]`, `group[]` |

### Verify rule (the H20 oracle, generalised from modules to files and data)

Given the change's files C (`git diff --name-only --no-renames` from the run's `base_sha` to the
working tree, so a moved file counts at its old path too, plus untracked files, minus `.factory/`):

1. Touched features T: every feature, whatever its status, with a `files` entry matching a
   file in C.
2. Touched data D: every `writes` entry of a feature in T, plus every `reads`/`writes` name of
   any feature that matches a file in C.
3. Selected S: T plus every feature that reads or writes a name in D. Data names are compared
   with the same matcher as files, so `writes data/` links to `reads data/loans.json`.
4. Run: the `tests` of each feature in S whose status is verified, shipped or regressed.
   Pending, in_progress and blocked features, and selected features with no tests, each give one
   `skipped` evidence item: their tests are expected to be red (as `regress` treats tickets that
   are not `done`), and the item keeps the narrowing visible.

Step 2 uses writes only for T because a change that only reads data cannot change what other
readers see. That is H20's "dependents" relation restated for data: a feature that reads what
the change may write depends on it.

Each test command becomes one evidence item, check `feature <id>`. A command that fails on
the change runs again on the fair base (exp/v3-kernel `fair_base.py`: the project's own checkout
with the change's files, tests included, put back to `base_sha` for that one command): base green or
base error makes it `fail`; base red makes it `inconclusive`, as for configured checks. These
items never count as discrimination: `_needs_discrimination` skips the `feature ` prefix the
way it skips `regress `, so passing old tests cannot earn a pass for the new ticket. With no
map file, verify output is unchanged.

Verify does not write the map. A failing shipped feature is reported, not flipped to
`regressed`: the change under verify may never merge. Marking a feature regressed is a
`factory feature update`, by a lane that sees the failure on the integration branch.

### Parallel-safety query

Two features conflict when they share a file or a data name (data names compared with the file
matcher). Taken literally, any shared data name is a conflict, read/read included. Files overlap when one entry matches the other
(equal, directory prefix, or glob match either way). Glob against glob is approximate: two
globs that could name a common file but do not match each other are not flagged.

`feature parallel` returns:

- `conflicts`: every conflicting pair among pending and in_progress features, with the shared
  files and data;
- `free`: pending features that conflict with no in_progress feature;
- `group`: a mutually conflict-free subset of `free`, chosen greedily in id order, so the same
  map always gives the same group. It is a maximal set, not a maximum one.

A feature with no `files` and no data is listed in `free` with a note in `unmapped[]`: nothing
says it collides, and nothing says it does not.

## SPINE changes (applied as AD-17, pending director sign-off)

1. Kernel CLI table, five rows: the command table above.
2. `verify` row: "every other shipped ticket's examples (T1)" becomes "... (T1), the tests of
   every mapped feature whose files or data the change touches".
3. Kernel-owned files: add `.factory/features.json` beside the run records and the intent log.
4. A short AD (or an addition to the verification AD): the feature map is kernel state; the
   verify rule above; verify reports and does not write map status.

These are now in SPINE, with AD-17 marked pending director sign-off.

## Open questions

1. Read/read sharing. Readers of the same data cannot collide, so the parallel query could
   allow them. Kept strict until a run shows the cost.
2. Who maintains `files` and `data`. An agent can drift from the truth; a stale map silently
   narrows verify. A check that every changed file is mapped (or a warning listing unmapped
   changed files in `affected`) is the cheap guard; not built.
3. The word lane. The kernel already uses it for fast/full/high. A rename (`worker`,
   `worktree`) may read better.
4. Status from evidence. `seal` could move a linked feature to verified and the integration
   branch could mark regressions; both need the stacked-lane flow of EXPLAINER section 9 first.
5. Sharing the map across lanes. With one worktree per lane, each lane holds its own copy, and
   `feature parallel` in one lane cannot see another lane's `in_progress`. Options: commit the map
   and merge it (`updated` and `history` will conflict), or keep one map in the main checkout
   that every lane addresses with `--project`.
6. Verify reads the map from the working tree, which the session under verify can change through
   the CLI (move a broken feature out of a tested status, or swap its tests). Selected features
   that are not run are listed as `skipped` evidence so the narrowing is visible; reading the map
   at `base_sha` closes the hole once question 5 settles whether the map is committed.

## Measurement

- Map accuracy: on the backlog bench, compare the agent-written map's `files` with the files
  each ticket's reference diff touches (precision and recall per feature).
- Catch: rerun H20 with B built from the agent-written map instead of the reference map; the
  drop from 100% is the cost of map error.
- Parallel: count merge conflicts between lanes started from `group` versus lanes started in
  ticket order.
