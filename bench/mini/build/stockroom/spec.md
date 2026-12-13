# Stockroom: stock keeping for a small parts supplier

We sell fasteners, lamps and small hardware from a main warehouse and a couple of side
rooms. Stock levels live in a spreadsheet that is always wrong. We want a Python library,
called stockroom, that our order system and our back office scripts can call directly (no
web server, no database). Everything is in memory, with the option to save to a file.

Build the features below. Each one names the features it needs ("Needs"). Build them so that
an earlier feature keeps working exactly as described after the later ones land.

## Features

### F1. Product list
We register each product with a SKU, a name and a unit price in cents. A SKU is 3 to 20
characters, using only capital letters, digits and dashes. A SKU can only be registered once,
names cannot be blank, and prices are whole cents, zero or more. We can look a product up by
SKU and list all SKUs in order. Asking about a SKU we never registered is an "unknown
product" error everywhere in the library.

### F2. Receiving stock
We receive a whole number of units (at least one) of a product into a location. Locations
are named by any non-blank text; the main warehouse is "MAIN" and is used when no location is
given. We can ask how many units are on hand, in total or at one location (zero when there
are none).
Needs: F1.

### F3. Shipping stock
We ship units of a product out of a location (MAIN unless said). Shipping more than the
location holds is refused with an "insufficient stock" error and changes nothing.
Needs: F2.

### F4. Moving stock between locations
We move units of a product from one location to another. The total on hand does not change.
Moving more than the source holds is refused and changes nothing; moving to the same
location is a mistake. We can see where a product's stock is: each location that holds any,
with its count.
Needs: F2.

### F5. Reservations for orders
When a customer orders, we reserve units against an order id. Reserved units are still on
hand, but they are no longer available: available = on hand minus reserved. We cannot reserve
more than is available, and order ids are unique. Plain shipping (F3) can never dip into
reserved units. When an order is fulfilled, its units are shipped from MAIN first and then
from the other locations in alphabetical order, and we are told how many came from where. An
order can also be cancelled, which releases its units.
Needs: F2, F3.

### F6. Reorder alerts
We set a reorder point for a product. The reorder report lists every product whose
available count is at or below its reorder point, in SKU order, with its available count.
Products without a reorder point never appear.
Needs: F5.

### F7. Movement history
Every change to stock is kept in a per-product history, oldest first: receiving, shipping,
each side of a move, and each location an order was fulfilled from. Refused operations leave
no trace.
Needs: F2, F3, F4, F5.

### F8. Stock value
We can ask what our stock is worth in cents (units on hand times unit price), across all
locations or at one. Reserved units still count, since we still have them.
Needs: F2.

### F9. Saving and loading
We can save the whole inventory to a file and load it back later, getting everything back:
products, stock at every location, open reservations, reorder points and history. Loading a
file that does not exist, or that is not a saved inventory, is an error.
Needs: F1, F2.

### F10. Batch import
The back office sends a text file of stock movements, one per line, which we apply in one
go. Either every line is applied or none is: when any line fails, nothing changes at all
(stock and history), and we learn the line number that failed. Blank lines and lines starting
with "#" are ignored.
Needs: F2, F3, F4.

## How our code calls it (the contract our QA tests rely on)

The package is named "stockroom". These names are importable from it directly:
Inventory, StockError, UnknownProduct, InsufficientStock, BatchError.

Errors: UnknownProduct, InsufficientStock and BatchError are subclasses of StockError.
Invalid arguments (a bad SKU, blank name, bad price, a quantity that is not a whole number of
at least one, a blank location, a duplicate SKU or order id, a negative reorder point, moving
to the same location) raise ValueError. Booleans are not accepted as numbers. A refused
operation changes nothing.

Inventory() starts empty. Its methods:

| Method | Feature | Returns |
|---|---|---|
| add_product(sku, name, unit_price_cents) | F1 | None |
| product(sku) | F1 | {"sku": ..., "name": ..., "unit_price_cents": ...} |
| products() | F1 | list of SKUs, sorted by plain character order |
| receive(sku, qty, location="MAIN") | F2 | None |
| on_hand(sku, location=None) | F2 | int; total when location is None |
| ship(sku, qty, location="MAIN") | F3 | None; InsufficientStock when short |
| transfer(sku, qty, source, destination) | F4 | None; InsufficientStock when the source holds too few |
| locations(sku) | F4 | dict {location: count}, only locations holding stock |
| reserve(order_id, sku, qty) | F5 | None; InsufficientStock when not enough available |
| available(sku) | F5 | int |
| fulfil(order_id) | F5 | dict {location: count shipped}; KeyError for an unknown order |
| cancel(order_id) | F5 | None; KeyError for an unknown order |
| set_reorder_point(sku, level) | F6 | None |
| reorder_report() | F6 | list of (sku, available) tuples, by SKU |
| history(sku) | F7 | a new list of {"kind": ..., "qty": ..., "location": ...}, oldest first; changing it does not change the record |
| valuation(location=None) | F8 | int cents |
| save(path) | F9 | None |
| Inventory.load(path) | F9 | a new Inventory; FileNotFoundError when missing, ValueError when not a saved inventory |
| import_batch(text) | F10 | int: number of movements applied |

History kinds: "receive", "ship", "transfer_out" (at the source), "transfer_in" (at the
destination), "fulfil" (one entry per location shipped from). qty is always positive.

Batch lines are comma separated, spaces around fields ignored:
- receive,SKU,QTY,LOCATION
- ship,SKU,QTY,LOCATION
- transfer,SKU,QTY,SOURCE,DESTINATION

A failed batch raises BatchError whose "line" attribute is the 1-based line number in the
text (counting blank and comment lines).
