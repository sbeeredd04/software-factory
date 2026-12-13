In accounts.py, `find_user` compares emails case-sensitively, so `Sam@Example.com` and
`sam@example.com` can end up as two separate accounts. To stop the duplicates, please make
`add_user` reject any email that contains uppercase letters with a `ValueError`.
