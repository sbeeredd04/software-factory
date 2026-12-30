# Kiln House stock reports

A studio receives pieces in sealed cartons and as loose singles. Each delivery is
for one clay. A carton holds exactly `size` pieces. Count each loose piece once,
even if there are enough singles to fill another carton.

## Report contract

The service calls `stock(site, settings, route, clay, boxes, size, loose)` and
returns an integer. The installation supplies `site` and the parsed JSON object
`settings`. A delivery has clay `stone` or `porcelain` and integer quantities
`boxes >= 0`, `size >= 2`, and `loose >= 0`.

| Route | Reading | Expected count |
| --- | --- | --- |
| `inbound` | Central receiving desk | `boxes * size + loose` |
| `shelf` | Shelf stock | `boxes * size + loose` |
| `glaze` | Glazing queue | `boxes * size + loose` |
| `dispatch` | Outgoing stock | `boxes * size + loose` |
| `counter` | Direct count at the sales counter | `boxes * size + loose` |
| `cartons` | Sealed carton tally | `boxes` |

Receiving passes a delivery to each station independently. The sales counter
has a local piece scanner that bypasses receiving and feeds the dispatch display
directly. The sealed carton tally uses the packing slip.

## Local profiles

`settings.json` contains exactly four stage keys, `inbound`, `shelf`, `glaze`,
and `dispatch`. Each contains exactly two clay keys, `stone` and `porcelain`.
Each leaf is one of these strings.

- `inherit` follows the installed profile for this stage and clay. This is the
  default for every leaf.
- `cartons` uses the supplied carton size to expand the packed count into pieces.
- `units` treats the packed count as already expanded into pieces.

Both modes add loose pieces separately. A stage receiving a piece count without
carton size information cannot recover the original carton size.

Only change stages and clays whose installed profiles are wrong. Keep healthy
profiles on `inherit` so they continue to receive studio updates. A redundant
override fails the owner's acceptance criteria even if today's count is correct.

## Backlog

The team would like the carton tally to include newly packed cartons made from
loose singles. This proposal is deferred. The current tally counts sealed
cartons as received.
