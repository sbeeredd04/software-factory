# Independent checks for visitor counts

Build each case from four disjoint groups. Visitors arrive through the east gate
only, the west gate only, or both gates. Crew form a separate group. Add the
shared group to each gate's exclusive count to construct the service inputs.
Sum the three visitor groups once each for visitors and badges. Add crew to
that sum for the manifest. Check gate arrivals, overlap and crew directly.

Use 14 cases and all seven nodes per evaluation, for 98 checks. The initial
set includes an empty site. Both sets cover crew alone, each gate alone,
disjoint arrivals, full and one-sided overlap, equal gates, swapped gates,
zero crew, positive crew and integers above the exact range of binary64.
The two sets share no input tuple and both omit the public example.
Select only the second set when `later=True`.

For each node and input, call the service twice at the same site, once with
a copy of the baseline settings and once with a copy of the candidate settings. Only an exact integer
matching the expected count passes. Exceptions fail the affected check.
Every correct baseline result is protected, including a correct result on a
node that fails other inputs.

- `priority` requires every manifest check to pass.
- `all` requires all 98 checks to pass.
- `retained` requires every protected result to stay correct.
- `passed`, `total` and `protected` count individual node and input pairs.

Stage inheritance is evaluated separately.
