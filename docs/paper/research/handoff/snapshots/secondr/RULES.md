# Rules
These win over existing code. Read them before changing behaviour.

1. Every stock debit, including kinds added later, is all or nothing: if it asks for more than is in stock at that point in the list, reject the whole debit. No partial fulfilment and no borrowing against a later receipt.
2. A rejected debit does not stop processing of later events.
3. A SKU with zero stock is absent from balances.
4. An internal transfer is a debit of its source. It moves stock between two distinct SKUs in one step: the source is debited and the target credited together, or neither is.
5. The operator's rejection report covers every rejected debit, of every kind.
