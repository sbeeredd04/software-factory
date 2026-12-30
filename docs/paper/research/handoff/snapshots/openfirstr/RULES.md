# Rules

These win over existing code. Read them before changing behaviour.

1. Every stock debit, of any kind, present or future, that exceeds the stock on hand at that point in the event order is rejected in full. No partial fulfilment, and no borrowing against a later receipt.
2. A rejected debit changes no stock, and processing continues with the next event.
3. A SKU with zero stock is absent from balance results.
