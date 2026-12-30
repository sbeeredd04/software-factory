# When can a verified change still be held?

A spelling correction passed the sstack kernel. The optional
[`/factory-ship:check`](../../../plugins/factory-ship/skills/check/SKILL.md) reporter
still recommended `hold`. We tested this difference and found a separate error in how
the reporter compared missing branch names.

## One real change with synthetic pull request evidence

In a temporary local Git project, the [driver](ship.py) corrected a README heading
on the fast route, committed it and ran [kernel verification](../../../plugins/factory/factory_cli/verify_run.py).
The verdict was `pass` and the run reached `integrate`. The ticket had no frozen
examples. The separate `verify-lock` command returned `no_lock`.

We gave the [reporter](../../../plugins/factory-ship/bin/factory-ship-report) that run
record, the lock response, the commit and tree IDs from Git, and favourable
synthetic pull request evidence pointing at that commit. Its sole
blocker was `examples_lock`. The kernel allows a documentation change without frozen
examples. The optional reporter requires evidence of a matching lock even for that
change. Both policies remain in place.

## A finite test of the stated rules

We assigned each input one value per row below. Every row also allowed omission of the
field. We kept a non-draft pull request, matching branch names and the `integrate`
phase fixed. We also fixed the PR commit and fetched commit to the same ID.
When present, history had one verdict with the same tree ID as the fetched commit.
The [revision tests](../../../tests/test_module_ship.py) vary this evidence separately.

| Required item | Accepted values | Other supplied value |
| --- | --- | --- |
| Last verdict | Pass | Fail |
| Example lock | Matches | Mismatch |
| Pull request state | Open | Closed |
| Single CI check | Passed or skipped | Failed |
| Mergeability | Mergeable | Unknown |
| Review decision | Approved or empty string | Changes requested |
| Single review thread | Resolved | Unresolved |
| Commits behind | Zero | One |

We crossed these choices with low, medium, high or absent risk tier. An absent tier
was absent from both the tier report and the run. The independent rule marks every
row outside its accepted values as a blocker and recommends `ship` exactly when the
set is empty. The tier is informational. We computed that set from the column indices
before submitting each bundle to the actual reporter function.

Across **3⁶ × 4² × 4 = 46,656 bundles**, the reporter returned **16 ship and 46,640
hold**. All verdicts, complete blocker sets and required flags agreed. Each blocker
included a suggested fix. Four combinations shipped at each tier, including the absent
tier. A skipped check and an empty review decision can each be accepted. An omitted
field in either row blocks. The [saved counts](ship.json) group decisions by number
of blockers. These are deliberately enumerated combinations. Their proportions give
no estimate of release readiness in a project.

## What the fixed fields hid

A second experiment changed the branch evidence while keeping the other facts
favourable. The original reporter held when only the run branch was missing or only
the pull request head was missing. Removing **both** turned the decision into
`ship`. The two absent values compared equal.

We tested nine paired inputs on each side. Both fields were absent, or both supplied
the same value from null, empty text, whitespace, a name with an embedded space, a
Boolean, an integer, an empty list or an empty object.

| Pair under test | Invalid cases | Ship at `3daaa4ca` | Ship after repair |
| --- | ---: | ---: | ---: |
| Run branch and pull request head | 9 | 9 | 0 |
| Integration branch and pull request base | 9 | 3 | 0 |

The earlier target comparison already required a string but accepted the three
invalid strings. The revised reporter requires a nonempty name without whitespace
and a matching observed value. All 18 now hold on `pr_open`. A valid control still
ships and an empty check list still holds. Each CLI decision, including a hold,
exits 0. Read the JSON verdict.

These probes exercise the decision program on supplied data. They establish neither
how often a collector would send malformed evidence nor whether a given commit was
deployed. The experiment makes no network request and invokes no model.

## Further audit of the reporter

The finite grid fixed the branch names and pull request number. Matching values
can still be malformed. The [additional tests](../../../tests/test_module_ship.py)
cover nine invalid values on each branch field and six invalid or absent pull
request numbers. The reporter now checks the structure of the supplied names
and requires a positive integer number. This check cannot establish that the
branch exists or that the supplied evidence came from the hosting service.
These 24 cases are separate from the original grid.

## Reproduce

Run from the repository root with Python 3.11 or later and Git.

```sh
python3 -B docs/paper/research/ship.py | diff -u docs/paper/research/ship.json -
python3 -B -m pytest -q -p no:cacheprovider tests/test_ship_study.py
```

The [before-repair record](ship-before.json) wraps the historical output under `cli_probes`. The [study tests](../../../tests/test_ship_study.py) rerun the driver. The
[reporter tests](../../../tests/test_module_ship.py) also cover the paired inputs.
The optional command below repeats only the CLI probes against the hash-checked
reporter at `3daaa4ca`. It needs that commit in local history.

```sh
python3 -B docs/paper/research/ship.py --before
```
