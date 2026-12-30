## Workshop register

Input tuples (course, pupil, action) in event order. Course and pupil are nonempty strings.
For each course a pair of seats and a FIFO waiting list start empty. A '+' joins if absent
from both, taking a seat if free. A '-' leaves either list. Fill vacancies immediately
from the waiting list. Other attempts are ignored. Use one-based input positions.
All per-course results include every observed course including empty courses. Sort tuple
lists lexically unless specified. Events are in input order. Empty sums and maxima are zero,
missing selections are (), empty lists are []. Use lists of tuples for plural outputs.

- `workshop_seats` (course,pupil) for final seated pairs
- `workshop_queue` (course,rank,pupil) for final waiting pairs, ranks from one
- `workshop_full` (course,) for finally full courses
- `workshop_moved` (position,course,pupil) for promotions, as events
- `workshop_joins` (course,count) of accepted joins
- `workshop_failed` (position,course,pupil) for ignored attempts, as events
- `workshop_peak` (course,maximum simultaneous waiting)
- `workshop_first` (course,first position with both seats occupied or 0)
- `workshop_most` (course,number of accepted joins) with most joins, smallest course on tie
- `workshop_total` total final vacancies across courses
- `workshop_left` (course,count) of departures from a seat
- `workshop_skipped` (course,count) of departures from waiting
- `workshop_longest` maximum wait until promotion, in position differences
- `workshop_holds` (course,pupil,join position) for final waiting pupils
- `workshop_take` (course,pupil,position seat acquired) for final seated pupils
- `workshop_alumni` (course,pupil) ever seated but no longer seated there
- `workshop_repeat` (course,pupil,count) seated at least twice including promotions
- `workshop_pressure` sum of post-event queue lengths for the event's course
- `workshop_demand` (course,distinct pupils with accepted joins)
- `workshop_ignored` count of ignored leaves
- `workshop_breaks` (position,course) whenever a course goes from full to nonfull, as events
- `workshop_reach` (pupil,number of courses currently seated in) for currently seated pupils
- `workshop_quiet` (course,) with no promotions ever
- `workshop_deferred` (course,count) of joins that entered waiting
- `workshop_age` sum of positions waited so far by final waiting pupils (input length minus join position)
- `workshop_busy` (course,peak waiting) with highest peak, smallest course on tie

## Room usage

Rows are (room,start,end,people) with nonempty string room and integer 0 <= start < end <= 100
and people > 0. Count everyone on the half-open interval [start,end), adding overlaps.
Per room use the minute slots from its earliest start through its last end exclusive,
including gaps. A crowd is over 5 people. Each run is maximal and consecutive.
Include every room in per-room reports. Sort lists of tuples lexically. Empty lists are [],
empty totals and maxima are zero, missing single tuples are (). All scalars are integers.

- `room_load` (room,person-minutes)
- `room_peak` (room,maximum people)
- `room_first` (room,earliest minute of maximum people)
- `room_last` (room,last minute of maximum people)
- `room_busy` (room,occupied minutes)
- `room_gaps` (room,start,exclusive end) for unoccupied runs
- `room_crowds` (room,start,exclusive end) for crowd runs
- `room_empty` total unoccupied minutes across rooms
- `room_excess` total excess person-minutes above 5 per room across all rooms
- `room_worst` (room,peak people) with greatest peak, smallest room on tie
- `room_flat` (room,start,exclusive end,people) for runs of constant occupancy including zero
- `room_long` (room,duration of longest occupied run)
- `room_avg` (room,mean occupancy rounded down including gaps)
- `room_jumps` (room,count of increases from the previous minute inside the span, excluding the first minute)
- `room_merge` (room,start,exclusive end) for occupied runs
- `room_over` (room,minutes with at least two simultaneous rows)
- `room_all` maximum simultaneous people across all rooms
- `room_soon` earliest minute of that global maximum or zero
- `room_shared` number of minutes with at least two occupied rooms
- `room_open` (room,earliest start,latest end)
- `room_calm` (room,) without crowds
- `room_single` (room,minutes with exactly one person)
- `room_long_gap` duration of longest unoccupied run across rooms
- `room_edges` (room,occupancy at earliest start,occupancy one minute before latest end)
- `room_median` (room,lower median occupancy including gaps)
- `room_cross` (room,number of separate crowd runs)
