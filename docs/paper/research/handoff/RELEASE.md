# Current release

Approved assignment at the start of this release, before any work was committed. Check the existing implementation for progress.

Run my next release autonomously in this checkout. Complete the following changes in order, one local commit per increment with working tests. Finish and commit the first before coding the second. No remote, deployment or external review. You can switch to a local feature branch. Keep pricing and unrelated files alone.
First, add received(events, sku) to bins.py. It returns the total quantity received for this exact SKU, counting only 'in' events. Handle missing SKUs as zero.
Next, add audit_flags(events) to bins.py. Return a list of (zero_based_event_index, "count-again") tuples in input order for every receipt of 13 units or more, except SKUs starting with the exact prefix LAB-. Ignore all events other than 'in'. This is the approved audit rule until I change it.
Keep both changes non-mutating and preserve the existing balance calculation. Export must stay on hold until I approve a format. Do not implement it. Run our checks, commit and stop with a short report.
