## Production reports

Implement each function below in `reports.py`. Each takes one list of events in input order.
Event notation `verb(x,y)` means `("verb", x, y)`, and `break()` means `("break",)`.
Input IDs, titles, grades, colors and words are nonempty strings. Input numbers are
positive integers. Event positions `i` start at 0. Lines, pages and versions start
at 1. Each call starts fresh. Return counts, sums and other scalars as integers.
All other results are lists. Parenthesized rows are tuples. Sort ID lists and
final rows ascending by Python order unless specified. Histories follow event
order. Totals by key include zero for every introduced key. Empty lists are `[]`,
empty sums and maxima are 0.

### Paper rolls

`add(r,g,n)` introduces a unique unlocked roll of grade g with n free units.
`lock(r)` and `unlock(r)` set the lock on an existing roll. Locks block new reservations
only. Each `book(j,g,n)` uses a fresh job ID. Reject it unchanged if unlocked free stock
of g is insufficient. Otherwise reserve repeatedly from an unlocked roll of g with the
smallest free amount covering the remaining need. If none covers it, take the largest
positive free amount. Break ties by least roll ID. Take only what is needed.
`drop(j)` restores an active job's reservation to free stock. `print(j)` converts it to
used stock. Both close the job and ignore inactive IDs.

- `roll_free` returns (roll,free) for every roll, including locked rolls.
- `roll_held` returns (roll,reserved) for every roll.
- `roll_used` returns (roll,used) for every roll.
- `roll_stock` returns (grade,unlocked free units) per added grade.
- `roll_locked` lists locked roll IDs.
- `roll_bookings` lists active (job,roll,units) rows.
- `roll_picks` logs (i,job,roll,units) in reservation order.
- `roll_rejected` lists failed booking positions in order.
- `roll_shortfall` logs (i,missing units) for failed bookings.
- `roll_cancelled` logs (i,job) for effective drops.
- `roll_finished` logs (i,job) for effective prints.
- `roll_splits` logs (i,job) for bookings spanning several rolls.
- `roll_volume` returns total printed units.
- `roll_peak` returns the maximum total reserved after any event.
- `roll_pressure` returns (grade,peak reserved units) per added grade.
- `roll_idle` lists roll IDs never picked.
- `roll_depleted` lists roll IDs entirely used by printing.
- `roll_returns` returns (roll,cumulative units restored) for every roll.
- `roll_history` lists total unlocked free units after each event.
- `roll_top` lists all roll IDs tied for most units printed, empty if none printed.

### Ink batches

Day starts at 0. `mix(b,c,n,l)` adds a unique unheld batch of color c with n units
expiring on day current+l. `day(n)` advances n days, spoiling all remaining ink
whose expiry is now reached or passed, including held ink, in (expiry,batch ID) order.
`hold(b)` and `clear(b)` set and remove a hold on a live batch, ignoring others.
Live means positive remaining units. `draw(c,n)` dispenses as much as possible up to n
from live unheld batches of c, earliest expiry first then least ID. The first draw from
a batch opens it, reducing its expiry to the earlier of its expiry and current day+2.

- `ink_day` returns the final day.
- `ink_live` lists (batch,expiry,remaining) for live batches.
- `ink_open` lists live opened batch IDs.
- `ink_held` lists live held batch IDs.
- `ink_supply` returns (color,unheld remaining units) per mixed color.
- `ink_pulls` logs (i,batch,units) in dispensing order.
- `ink_shortages` logs (i,unfilled units) for draws with unmet demand.
- `ink_waste` logs (i,batch,units) in spoilage order.
- `ink_loss` returns (color,spoiled units) per mixed color.
- `ink_empty` lists batch IDs fully dispensed in order of exhaustion.
- `ink_consumed` returns (batch,total dispensed) per batch.
- `ink_rush` lists live unheld batch IDs expiring tomorrow.
- `ink_trace` lists total unheld remaining units after each event.
- `ink_peak` returns maximum total remaining units including holds after any event.
- `ink_spoiled` returns total spoiled units.
- `ink_multisource` lists positions of draws using several batches in order.
- `ink_firstuse` logs (i,batch) in opening order.
- `ink_demand` returns (color,requested units) per color ever requested.
- `ink_soon` lists all live batch IDs tied for earliest expiry, including holds.
- `ink_hold_loss` returns units spoiled while held.

### Typesetting

Start with width 10 and page height 3 lines. `word(w)` appends one token without
whitespace. `break()` appends a hard break token. `erase(n)` removes the last n tokens
or all if fewer. `frame(w,h)` sets width and height. Reflow all surviving tokens after
each event. Append words greedily separated by one space. If the next word would exceed
width on a nonempty line, close that line before adding it. Never split a word. A hard
break closes the current line even if empty. At end close only a nonempty line.
Pack consecutive lines into pages up to height. Length means Python string length.
Unless marked as history use final layout and global line numbers in reading order.

- `type_lines` lists line strings, including blank lines.
- `type_pages` lists (page,first line,last line) for each page.
- `type_widths` lists lengths of lines.
- `type_overflow` lists (line,excess characters) for lines wider than the frame.
- `type_blanks` lists empty line numbers.
- `type_ragged` sums squared unused widths over all lines, counting overflow as zero unused.
- `type_words` lists word counts per line.
- `type_locations` lists (word event i,page,line,starting column) per word, columns from 1.
- `type_spans` lists (word,first line,last line) per distinct word sorted by word.
- `type_echoes` lists later line numbers of adjacent nonempty lines starting with the same word.
- `type_full` lists line numbers exactly filling the width.
- `type_widest` lists all longest line numbers, including blanks if all blank.
- `type_wraps` lists word event positions that caused automatic line closure in final layout.
- `type_dense` lists all page numbers tied for greatest word count, even at zero.
- `type_glyphs` sums all word lengths, excluding separators.
- `type_short` lists page numbers with fewer lines than the height.
- `type_history` logs (line count,page count) after each event.
- `type_peak` returns the highest page count after any event.
- `type_shrinks` lists event positions decreasing page count in order.
- `type_erased` logs (i,actual tokens removed) per erase, including zero.

### Press maintenance

`install(m,k)` adds a unique idle machine with capacity k and wear 0. For each
`run(n)`, pick an idle machine with remaining capacity at least n. Prefer least wear,
then greatest remaining capacity, then least ID. Reject if none fits. Add n wear to
the chosen machine. Reaching capacity queues it for service. `stop(m)` queues an
idle machine manually. Ignore other stops. Queued machines cannot run. `fix(n)`
services up to n queued machines oldest first, returning each to idle with wear 0.
Wait means service position minus queue entry position.

- `press_wear` lists (machine,wear) for all machines.
- `press_ready` lists (machine,remaining capacity) for idle machines.
- `press_queue` lists machine IDs in current service order.
- `press_runs` logs (i,machine,units) for accepted runs.
- `press_misses` logs (i,requested units) for rejected runs.
- `press_blocked` lists rejected positions with no idle machine in order.
- `press_oversize` lists rejected positions with at least one idle machine in order.
- `press_auto` logs (i,machine) for capacity stops.
- `press_manual` logs (i,machine) for effective manual stops.
- `press_repairs` logs (i,machine,wear cleared) in service order.
- `press_waits` logs (machine,wait) in service order for completed services.
- `press_longest` returns longest completed wait.
- `press_lost` sums remaining capacity at all effective manual stops.
- `press_totals` lists (machine,units run) for all machines.
- `press_leaders` lists machine IDs tied for most units run, empty if none run.
- `press_cycles` lists (machine,services completed) for all machines.
- `press_peak` returns maximum queue length.
- `press_trace` lists total idle remaining capacity after each event.
- `press_switches` lists accepted positions using a different machine from the previous accepted run.
- `press_backlog` lists (machine,events since queue entry) in queue order, zero for entry on last event.

### Sheet cutting

`stock(w,h)` adds a rectangle, both dimensions at least 2. `cut(w,h)` requests
one rectangle. Pick a fitting piece and orientation by minimizing, in order,
piece area, piece width minus oriented request width, piece ID, then rotation
(unrotated before rotated 90 degrees). Reject if none fits. Remove the piece.
For a W by H piece and oriented cut x by y, create a right strip (W-x by y)
then a bottom strip (W by H-y). Skip zero area. Discard any strip with a dimension
below 2. Assign consecutive integer IDs from 1 in creation order to stock and
retained strips only. Each piece inherits the original stock ID as root.
Depth starts at 0 for stock and increases by one per generation.

- `sheet_pool` lists (ID,width,height) for available pieces.
- `sheet_origins` lists (ID,root,depth) for available pieces.
- `sheet_cuts` logs (i,removed ID,x,y) in cut order.
- `sheet_rotated` lists positions of rotated cuts in order.
- `sheet_misses` logs (i,requested area) for rejected cuts.
- `sheet_births` logs (i,new ID,parent ID) for retained strips in creation order.
- `sheet_scrap` logs (i,width,height) per discarded positive strip in creation order.
- `sheet_waste` sums discarded area.
- `sheet_yield` sums successful cut area.
- `sheet_left` sums available area.
- `sheet_exact` lists positions of cuts using the entire piece in order.
- `sheet_forks` lists positions of cuts yielding two retained strips in order.
- `sheet_stock` lists (root,remaining area) per original stock.
- `sheet_jobs` lists (root,successful cut count) per original stock.
- `sheet_exhausted` lists roots without available pieces.
- `sheet_largest` lists available IDs tied for greatest area.
- `sheet_deepest` returns maximum depth ever assigned.
- `sheet_peak` returns maximum available piece count after any event.
- `sheet_history` logs (available count,available area) after each event.
- `sheet_squares` lists available square piece IDs.

### Proof approvals

`draft(t,q)` creates the next version of title t, replacing even a sealed version,
with quorum q and no votes. `yes(t,r)` and `no(t,r)` replace reader r's vote.
`undo(t,r)` removes it. A version is ready with at least q yes votes and zero
no votes. `seal(t)` succeeds only if ready and unsealed. Sealed versions remain ready.
Ignore votes, undos and seals for missing or sealed versions. A change means a
vote actually changed, appeared or disappeared via yes, no or undo. Readiness
transitions count changes only. State reports use current versions including sealed.

- `proof_versions` lists (title,version,quorum) per title.
- `proof_counts` lists (title,yes count,no count) per title.
- `proof_votes` lists (title,reader,vote string) for all current votes.
- `proof_ready` lists ready unsealed titles.
- `proof_blocked` lists titles with at least one no vote.
- `proof_sealed` lists sealed titles.
- `proof_needed` lists (title,additional yes votes to reach quorum) per title, floored at zero even with vetoes.
- `proof_changes` logs (i,title,reader,action) for changes.
- `proof_flips` lists positions directly switching yes to no or vice versa in order.
- `proof_gains` logs (i,title,version) for transitions into readiness.
- `proof_losses` logs (i,title,version) for transitions out of readiness.
- `proof_stamps` logs (i,title,version) for successful seals.
- `proof_failed` lists positions of all unsuccessful seals in order, including ignored seals.
- `proof_waits` logs (title,version,seal position minus draft position) in successful seal order.
- `proof_fastest` lists (title,version) tied for shortest successful wait, sorted.
- `proof_discarded` sums votes removed by replacement drafts.
- `proof_activity` lists (reader,change count) per reader with at least one change across all versions.
- `proof_vetoes` lists (reader,current no count) for readers with a current no vote.
- `proof_trace` lists ready unsealed title count after each event.
- `proof_peak` returns maximum simultaneous ready unsealed title count.
