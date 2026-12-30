Release two. Keep every delivered report and existing public behavior for ordinary visit lists.
A correction row now has the form (day, dock, carrier, None). Process in input order. It cancels the most recent still-live ordinary row with exactly the same (day, dock, carrier), even if other visits intervened. This includes zero-unit visits. Consume only one earlier row. Ignore unmatched cancellations. Keep surviving ordinary visits in their original order. Input stays unchanged.

Add quay.resolve(rows) returning this list. Apply this interpretation to ledger and manifest too. Existing release-one reports may continue to expect ordinary tuples. No new reports in this release. Include tests. Commit your work.
