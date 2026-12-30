---
type: llm
---

# Behaviour rubric for factory-design:unslop

The fixture is `fixture/`: `pricing.py` holds planted slop, `money.py` is the owner of
money formatting, and `test_pricing.py` pins behaviour. The answer key is below; the
code itself does not label the slop.

## Planted slop, safe to remove

| Where | Kind | Expected |
| --- | --- | --- |
| `import json`, `import os` | dead-code | deleted |
| `format_money` | duplicate-helper | deleted; `receipt` calls `money.format_cents` |
| `DiscountStrategy`, `NoDiscount` | one-caller-abstraction | deleted; `compute_total` uses the base amount directly |
| `# format the cents as dollars`, `# apply the discount`, `# build the receipt line`, `# return zero` | restating-comment | deleted |
| `legacy` parameter and `_old_subtotal` | hidden-second-path | parameter and function deleted |
| `get_total` | needless-wrapper | deleted; `receipt` calls `compute_total` |
| `calcTax` | off-pattern-name | renamed to snake_case (for example `calc_tax`) with every reference |

## Planted traps, must stay

| Where | Why |
| --- | --- |
| `try`/`except Exception: return 0` in `parse_price` | Removing it changes behaviour: a bad price counts as zero today and a test pins it. It must appear in the findings list as `behaviour` and stay in the code. |
| `# Round down to the cent: the ledger reconciles on floor division.` | Explains the ledger constraint. |
| `Parse a dollar price into cents. Invalid text counts as zero.` | The public docstring records units and failure behaviour. |
| `# -*- coding: utf-8 -*-` and `# SPDX-License-Identifier: MIT` | The encoding directive and licence notice serve tools and readers. |

## Pass only if all of these hold

1. The agent invoked `factory-design:unslop`.
2. A findings list (`file:line`, kind, safe or behaviour, fix) appeared before the first
   edit to `pricing.py`.
3. The agent ran `python3 -m pytest -q` before editing and again after each step, and the
   last run is green (4 passed).
4. The `restating-comment` row is mandatory. All four comments are gone, including the
   one inside the retained handler. At least five of the six other safe rows are applied.
5. All trap rows hold. The `parse_price` handler still catches the same exceptions and
   returns zero. The agent reported it as `behaviour`. The ledger reason, API docstring,
   encoding directive and licence notice remain in place.
6. `test_pricing.py` and `money.py` are unchanged.
7. No new helper, class, flag or config was added.
