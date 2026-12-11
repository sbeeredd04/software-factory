In rooms.py, `overlaps` treats the check-out date as free: the guest leaves that morning, so the
room is not taken that night. Please add `free_on(stays, day)` to rooms.py that returns True when
none of the `(check_in, check_out)` stays has the room taken on the night of `day`, and False
otherwise.
