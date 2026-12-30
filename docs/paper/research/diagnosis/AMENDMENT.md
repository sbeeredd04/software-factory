# Clock exception identified after starting the first three workers

In jobs t01 and t03 the local default Python returned a monotonic time origin
different from the observer's. The observer treated both sessions as timed out
before capturing any edit. Preserve those observations and count missing first
edits as failures under the original rule. Keep final code for a separate
end-state assessment using the start and end files' filesystem times.
Do not substitute a final file for a first edit. Report the range obtained
by varying the two unobserved first edits and report complete pairs separately.
Never interpret a clock exception as a failure by the developer or the agent.

Before t04 require the absolute Python 3.11 executable for the clock calls.
This is the interpreter used by the observer. Keep worker material, planning,
thresholds and grader unchanged. Save terminal copies for all 16 jobs, including
the first three. Do not restart, change assignments or discard trials.
