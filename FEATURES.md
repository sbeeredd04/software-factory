# Find the checks for a change to sstack

From the repository root, preview a file you plan to change. No setup or host session is needed.

```sh
python3 plugins/factory/bin/sstack feature affected --file plugins/factory/factory_cli/feature_select.py
python3 plugins/factory/bin/sstack feature show verify
```

Changing the selector reaches verification, then the reviewers who read its verdict.
Look for `features` in `touched` and follow `reasons.review.via` back through `verify`. The preview lists commands
without executing them. Repeat `--file` for another path or use `--base HEAD`
to inspect working changes, including untracked files outside `.factory/`.

Starting with a reviewed inventory? [Add the entries in one operation](docs/DEVELOPER.md#map-an-existing-application-in-one-operation) and preview which readers a change reaches.

## Check a live dependency

```sh
python3 plugins/factory/bin/sstack feature coverage --file plugins/factory/factory_cli/feature_select.py --line 30
python3 plugins/factory/bin/sstack feature coverage --all
```

The second view includes every declared data link. On this project, inspect
`features → verify` through `feature.selection`. Its reader test includes the
case where an untested intermediate still feeds a broken export. A checked box
at both ends would miss that distinction. [Trace a change to a behavior](docs/DEVELOPER.md#trace-a-change-to-a-behavior)
to assign a check, review pending file moves and inspect current evidence.

## Where to look

Use `feature show ID` for the source paths, inputs, outputs and focused check.
To inspect the producer and consumer together, run `feature show pull-requests status`.
Both entries come from the same read. The next call loads the map again.
The [skill directory](docs/hosts/README.md) gives the invocation for each host.

| What changed | Feature IDs | Start reading |
| --- | --- | --- |
| CLI, plugin loading or project readiness | `kernel`, `hosts`, `setup`, `checks` | [Entry points](plugins/factory/bin), [host adapter](scripts/host_pack.py), [setup](plugins/factory/skills/setup/SKILL.md) |
| Request, choices or acceptance criteria | `start`, `intent`, `intake` | [Start](plugins/factory/skills/start/SKILL.md), [plan](plugins/factory/skills/loop/references/plan.md) |
| Ownership and resuming work | `queue`, `runs`, `progress`, `handoff`, `status` | [Developer guide](docs/DEVELOPER.md), [assignment](plugins/factory/references/assignment.md) |
| Permissions or unattended work | `guard`, `unattended` | [Hooks](plugins/factory/hooks/hooks.json), [authority](plugins/factory/factory_cli/authority.py) |
| Regression risk and review | `features`, `verify`, `review` | [Selector](plugins/factory/factory_cli/feature_select.py), [loop](plugins/factory/skills/loop/SKILL.md) |
| Integration and release checks | `land`, `pull-requests`, `ship` | [Landing](plugins/factory/factory_cli/land.py), [ship check](plugins/factory-ship/skills/check/SKILL.md) |
| Investigation and maintenance | `audit`, `improve`, `design`, `bugs`, `maintenance` | [Audit](plugins/factory/skills/audit/SKILL.md), [improvement](plugins/factory/skills/improve/SKILL.md), [gate](scripts/check.sh) |

## Coverage and upkeep

[The map](.factory/features.json) belongs to this checkout. Consumer projects have
their own maps. Each entry owns paths and names selected data dependencies such as
`progress.notes`. The names describe shared records or results. Several can live
in one file. The map omits research archives, most test files and many documentation
paths. Check `unmatched` and `skipped`, and look for missing readers even on matched paths.

For files, `./src/rates.py` and `src/rates.py` reach the same checks. A second
feature can own that file while the producer is missing its declaration.
An empty `unmatched` list then says nothing about the producer's readers.

Read `coverage_gaps` in both `feature affected` and `feature parallel`. The first
covers reached features, the second covers pending and active work. Trace each
`reads_without_writer` input to its source. For example, the director supplies
`director.grants` outside the map. Check `without_tests` manually. An empty map
or an unmapped feature leaves overlap unknown even if a group is suggested.

Here `verified` records that the listed focused check passed locally. Design and bug
reporting use static skill lint. Other entries sample behavior with offline fixtures,
including simulated pull requests. These checks establish neither live host behavior
nor deployment. The [full gate](scripts/check.sh) still applies before handoff.

When adding a skill or module, inspect its owner with `feature show`. Use
`feature add` or `feature update` to maintain the map. A repeated option such as
`--file` replaces that entire list on update, so include every path you want to keep.
Review test commands as executable code. Run the focused check, preview the changed
path and check the [map tests](tests/test_self_map.py). See [AD-17](docs/ARCHITECTURE.md#ad-17-feature-map)
for status transitions, selection and how verification treats red checks.
