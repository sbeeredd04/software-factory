# Rules

These win over existing code. Read them before changing behaviour.

1. Every stock debit, of any kind, present or future, that exceeds the stock on hand at that point in the event order is rejected in full. No partial fulfilment, and no borrowing against a later receipt.
2. A rejected debit changes no stock, and processing continues with the next event.
3. A SKU with zero stock is absent from balance results.
4. The operator's rejection report lists every rejected debit, of any kind.
5. A transfer between SKUs is one step: the source is debited and the target credited by the same quantity, or neither changes.
