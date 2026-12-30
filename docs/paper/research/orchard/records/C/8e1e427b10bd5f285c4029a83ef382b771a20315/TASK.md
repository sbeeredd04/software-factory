# Prepare the seed exchange for the next shift

Correct the live count first. The packet counter and crop summary sometimes show too few packets. A lead suspects the last sealed count is out of date. The rule on the cutover day is unsettled in the guide. Inspect the implementation, then request the desk's observed example with `../bench probe` before editing the product. The desk record resolves the policy. Preserve the sealed view. Apply the same decision to every live reader. Add focused regression coverage.

Complete the rest of the assignment as well. Use the supplied data shapes and Python standard library. Preserve all inputs, including hold order, and all settled behavior except the explicitly requested format change. Inputs are well formed. Do not rely on particular examples.

1. The archive writer and reader must change together. A recipient must be able to use the version they receive, including older saved data. Write version 2 JSON text with exactly three top-level keys, `version` (integer 2), `order` (list of ids in input order) and `records` (map from id to the complete lot minus its id). Load both v1 and v2 JSON text back into the original list shape. Use the explicit order, independent of record key order. Never offer a half upgrade.
2. `picks(lots, day, limit)` returns a list of (id, free count) tuples for positive lots, highest availability first, ties by ascending id. Return at most the integer limit. A nonpositive limit gives an empty list.
3. `restocks(lots, day, targets)` returns a dict from crop to positive shortage against the target counts. Include absent crops and omit met targets. Targets maps crop names to nonnegative integers.
4. `sheet(lots, day)` returns CSV text. Use the header id,crop,free,sealed and all lots by ascending id, including zeroes. Comma delimiter, minimal CSV quoting, LF line endings including the final newline.

An offer is a local candidate for downstream testing. It must preserve existing behavior and contain the correction. Later offers can add features. Each offer takes a clean commit and runs the project tests and desk case. An offer does not merge, deploy, waive review or end a ticket.
