# One release for the rental counter

Add the following independent capabilities to Shop in app.py. Keep the existing API and behavior.
Each change must work on the same shop. Reads never mutate it. Errors leave it unchanged.
Use existing interval and item validation for all new ranges. Unknown booking keys raise
KeyError and edits to cancelled bookings raise ValueError. Durations are integer days.

1. move(key, start, end) reschedules the same item at its booked rate. Ignore its own
   occupancy. Reject conflicts with ValueError and return the updated charge.
2. gaps(item, start, end) returns all maximal free intervals inside the window as a
   chronological list of (start, end) tuples. Merge touching free time.
3. earliest(item, day, length) returns the first free start at or after day for that
   duration. Reject negative days and nonpositive lengths with ValueError.
   Search by booking boundaries even for spans of a billion days.
4. split(key, new_key, day) divides an active booking strictly inside its range.
   Keep the earlier part under key. The later part uses a never-used key and the same
   booked rate. Return both charges as a tuple in that order. Invalid cuts and reused
   keys raise ValueError. Each part is independently cancellable.
5. reserve_many(rows) takes a list of (key, item, start, end) tuples and applies the same
   rules as reserve, including between rows. Return the sum of new charges. Reject the
   whole list on any error, with no keys consumed.
6. revenue(start, end) returns a dict of item to cents earned on active days
   within the half-open window, prorating each booking by overlap at its booked rate.
   Include every item even when zero.
7. transfer(key, item) switches an active booking to a different available item for its
   original dates at the destination's current rate. Reject the same item, unknown item
   or conflicts with ValueError. Release the old item and return the new charge.
