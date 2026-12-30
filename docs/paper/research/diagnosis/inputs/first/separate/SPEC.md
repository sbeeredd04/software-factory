# Exhibition desk

Plan supplies for one exhibition. All functions here are public. Inputs are nonnegative integers.
A sealed crate is atomic. A partially filled final crate counts as a whole one.
No extra capacity needs to be ordered. Inputs describe units, not positions.

* lots(units, capacity) gives the smallest number of crates needed at positive capacity.
* panels(booths) ships two panels per booth in crates of 8.
* rail(aisles) ships one rail per aisle in crates of 7.
* flags(stands) ships three flags per stand in crates of 12.
* rack_cards(booths) sends one card per booth, plus exactly one desk copy
  if there is at least one booth. An empty hall needs no cards.
* plan(booths, aisles, stands) returns those four counts in order.

Dispatch screens and other applications reuse these functions independently.
