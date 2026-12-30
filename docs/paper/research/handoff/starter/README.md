# Store room
An offline library with an ordered, in-memory list of (kind, sku, quantity) events. A SKU is an opaque case-sensitive string, quantity a positive integer. Each 'in' adds stock. Unknown event types are ignored. No database. Keep existing APIs and callers working. Do not mutate inputs. Run python3 -m unittest discover. No lint step.

There is a pending request for pricing in pricing.py. Another team owns it.
