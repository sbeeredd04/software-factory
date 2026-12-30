## Finishing schedules

Five independent queues use the same 24 measures. Each name is a separate function
in reports.py of one list of (job, arrival, minutes, priority, deadline).
Job IDs are unique nonempty strings. Times and priorities are nonnegative integers,
minutes strictly positive. Inputs can be unsorted. One machine starts idle at time
zero. Whenever free, pick from waiting jobs including arrivals at that instant.
If none are ready, jump to the next arrival. Run each chosen job to completion.
Always break remaining ties by earlier arrival then smaller job ID. No preemption.

- bind: highest priority first
- trim: shortest duration first
- foil: earliest deadline first
- wrap: smallest slack first (deadline minus duration minus current time)
- stamp: prefer a priority equal to the previous completed job's priority, even
  after an idle interval. With no match or no previous job, take highest priority.

Each report name below uses its prefix's scheduling rule. Times include start but
exclude finish. Wait is start minus arrival. Late means finish strictly after deadline.
Tardiness is max(0,finish minus deadline). Busy spans merge touching intervals.
A key in per-priority reports includes every observed priority. Return lists of
tuples unless stated. Lists follow execution order except priority summaries
which sort by priority ascending. Empty lists give [], empty sums and maxima 0,
missing single tuple (). Every number returned is an int.
- `bind_plan`, `trim_plan`, `foil_plan`, `wrap_plan`, `stamp_plan` (job,start,finish)
- `bind_delay`, `trim_delay`, `foil_delay`, `wrap_delay`, `stamp_delay` (job,wait)
- `bind_miss`, `trim_miss`, `foil_miss`, `wrap_miss`, `stamp_miss` (job,tardiness) only late jobs
- `bind_early`, `trim_early`, `foil_early`, `wrap_early`, `stamp_early` (job,deadline minus finish) only jobs finishing strictly early
- `bind_exact`, `trim_exact`, `foil_exact`, `wrap_exact`, `stamp_exact` (job,) only jobs finishing on deadline
- `bind_idle`, `trim_idle`, `foil_idle`, `wrap_idle`, `stamp_idle` (start,end) for positive idle intervals including initial
- `bind_busy`, `trim_busy`, `foil_busy`, `wrap_busy`, `stamp_busy` (start,end) busy spans
- `bind_ready`, `trim_ready`, `foil_ready`, `wrap_ready`, `stamp_ready` (job,number of eligible jobs at selection including chosen job)
- `bind_queue`, `trim_queue`, `foil_queue`, `wrap_queue`, `stamp_queue` (job,tuple of other eligible IDs sorted lexically at selection)
- `bind_swap`, `trim_swap`, `foil_swap`, `wrap_swap`, `stamp_swap` (previous job,job) whenever priority changes, including across idle
- `bind_overtake`, `trim_overtake`, `foil_overtake`, `wrap_overtake`, `stamp_overtake` (job,count of other eligible jobs with strictly earlier arrival)
- `bind_waitsum`, `trim_waitsum`, `foil_waitsum`, `wrap_waitsum`, `stamp_waitsum` integer total wait
- `bind_worst`, `trim_worst`, `foil_worst`, `wrap_worst`, `stamp_worst` single (job,wait) with longest wait, earliest execution wins tie
- `bind_rush`, `trim_rush`, `foil_rush`, `wrap_rush`, `stamp_rush` single (job,tardiness) of most tardy late job, earliest execution wins tie
- `bind_cost`, `trim_cost`, `foil_cost`, `wrap_cost`, `stamp_cost` integer sum of priority times tardiness
- `bind_finish`, `trim_finish`, `foil_finish`, `wrap_finish`, `stamp_finish` integer last finish time
- `bind_work`, `trim_work`, `foil_work`, `wrap_work`, `stamp_work` integer total duration
- `bind_peak`, `trim_peak`, `foil_peak`, `wrap_peak`, `stamp_peak` integer largest eligible count including chosen job
- `bind_streak`, `trim_streak`, `foil_streak`, `wrap_streak`, `stamp_streak` integer longest run of consecutive late jobs in sequence, even across idle
- `bind_load`, `trim_load`, `foil_load`, `wrap_load`, `stamp_load` (priority,sum of durations)
- `bind_loss`, `trim_loss`, `foil_loss`, `wrap_loss`, `stamp_loss` (priority,sum of tardiness)
- `bind_mean`, `trim_mean`, `foil_mean`, `wrap_mean`, `stamp_mean` (priority,mean wait rounded down)
- `bind_first`, `trim_first`, `foil_first`, `wrap_first`, `stamp_first` (priority,first start time)
- `bind_last`, `trim_last`, `foil_last`, `wrap_last`, `stamp_last` (priority,last finish time)
