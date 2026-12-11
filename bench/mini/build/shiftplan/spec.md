# Rota: shift planning for a neighbourhood grocery

We run a grocery with about a dozen part-time staff. Every week the manager builds the rota
on paper, and every week someone is double booked, works too many hours, or gets a closing
shift followed by an opening one. We want a Python library, called shiftplan, that our
manager's tools can call to build the rota safely and to fill the gaps automatically.

Build the features below. Each one names the features it needs ("Needs"). Build them so that
an earlier feature keeps working exactly as described after the later ones land.

## Features

### F1. Staff list
We add each person by name, with the roles they can cover (for example "till" or
"forklift"; possibly none) and the most hours they may work in a week (40 if not said).
Names are unique and not blank; the weekly maximum is a positive number. We can look a
person up and list everyone by name.

### F2. Shifts
We add shifts: an id, a day, a start and end time, optionally a role the shift needs, and how
many people it needs (one if not said). Shifts start and end on the same day; the end must be
after the start. Ids are unique. We can look a shift up, including its length in hours, and
list all shifts in time order.

### F3. Putting people on shifts
The manager puts a person on a shift, or takes them off again. A shift cannot take more people
than it needs, and the same person cannot be on one shift twice. We can see who is on a shift
(in the order they were added) and a person's own shifts in time order. When a placement is
refused, we are told why.
Needs: F1, F2.

### F4. Roles
A person can only be put on a shift that needs a role if they have that role. Shifts without
a role can take anyone.
Needs: F3.

### F5. No double booking
Nobody can be on two shifts that overlap in time. A shift that starts exactly when another
ends is fine.
Needs: F3.

### F6. Weekly hours
Nobody can go over their weekly maximum. Weeks run Monday to Sunday. Reaching the maximum
exactly is fine.
Needs: F3.

### F7. Time off
The manager marks days a person cannot work. Nobody can be put on a shift on one of their
days off. Marking a day off when the person is already working that day is refused.
Needs: F3.

### F8. Fill the rota automatically
One call fills every open place it can, going through shifts in time order. Each open place
goes to the person, among those allowed to take it under every rule, who has the fewest hours
that week so far (counting what has just been filled); ties go to the name that sorts first.
Places nobody can take stay open. We get back the list of placements made, in order.
Needs: F3, F4, F5, F6, F7.

### F9. Coverage report
For every shift, in time order: how many people it needs, how many it has, and how many are
missing. A second report lists only the shifts that are short.
Needs: F2, F3.

### F10. Rest between days
Between a shift on one day and a shift on another day, a person must have at least 11 hours
off. Exactly 11 hours is fine. Two shifts on the same day are only subject to F5. This
applies however the shifts were placed, by hand or automatically.
Needs: F3.

## How our tools call it (the contract our QA tests rely on)

The package is named "shiftplan". These names are importable from it directly: Planner,
AssignmentError.

Planner() starts empty. Days are "YYYY-MM-DD" strings, times are "HH:MM" strings (24-hour,
two digits each, "00:00" to "23:59"). Booleans are not accepted as numbers. Invalid arguments raise ValueError; asking about a person, shift or
placement that does not exist raises KeyError. A refused placement raises AssignmentError,
whose "reason" attribute is one of the strings below, and changes nothing.

| Method | Feature | Returns |
|---|---|---|
| add_person(name, roles=(), max_hours=40) | F1 | None |
| person(name) | F1 | {"name": ..., "roles": sorted list, "max_hours": ...} |
| people() | F1 | list of names, sorted |
| add_shift(shift_id, day, start, end, role=None, needed=1) | F2 | None |
| shift(shift_id) | F2 | {"id", "day", "start", "end", "role", "needed", "hours"}; hours is a float such as 7.5 |
| shifts() | F2 | list of ids by day, then start time, then id |
| assign(shift_id, name) | F3 | None, or AssignmentError |
| unassign(shift_id, name) | F3 | None; KeyError when the person is not on that shift |
| assigned(shift_id) | F3 | list of names, in the order they were added |
| schedule(name) | F3 | list of shift ids, in time order |
| set_unavailable(name, day) | F7 | None; ValueError when the person already works that day |
| auto_fill() | F8 | list of (shift_id, name) tuples, in the order made |
| coverage() | F9 | list of {"shift_id", "needed", "filled", "missing"}, in shift order |
| gaps() | F9 | the coverage entries with missing above zero |

AssignmentError reasons, checked in this order (the first that applies is reported):
"duplicate" (already on this shift), "full" (F3), "role" (F4), "unavailable" (F7),
"overlap" (F5), "rest" (F10), "hours" (F6).
