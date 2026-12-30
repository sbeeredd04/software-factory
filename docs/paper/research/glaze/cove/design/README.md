# Ferry departure counts

The departure manifest is the priority. It must count everyone aboard once.
The badge desk issues one badge per visitor. Crew travel on a separate roster
and do not receive visitor badges.

## Station readings

`ferry.count(site, settings, node, east, west, both, crew)` returns one
integer for a departure. The operator supplies the site. Pass the contents
of `settings.json` as a decoded mapping. All four input counts are
nonnegative integers. A visitor can appear at both gates, so `both` cannot
exceed either gate total.

| Node | Expected reading |
| --- | --- |
| `east`, `west` | Respective gate totals, each including shared visitors |
| `overlap` | Number of visitors recorded at both gates |
| `visitors` | Distinct visitors, equal to `east + west - both` |
| `crew` | Separate crew total |
| `badges` | Distinct visitors |
| `manifest` | Distinct visitors plus crew |

The overlap feed supplies the cross-gate matches to the merge. The merge
combines both gate totals with that feed to produce `visitors`. The badge
desk and manifest independently select either the gross gate total or the
merged visitor count. Only the manifest adds the crew roster.

## Local settings

You may change only the values in `settings.json`. Keep the four keys and
leave every healthy stage on `inherit`, which follows the operator's current
profile. The only other value is `reconcile`. It applies to that stage alone.

| Setting | What `reconcile` does |
| --- | --- |
| `overlap` | Pass through the shared visitor count |
| `merge` | Subtract the received overlap once from the gross gate total |
| `badges` | Use the merged visitor count at the badge desk |
| `manifest` | Use the merged visitor count before adding crew |

Downstream stages cannot reconstruct missing matches. The application
revision and the operator feed generation can change independently. Logs
describe a previous observation.

Peak-hour reporting by gate is deferred to a separate change.
