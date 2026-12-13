Please make `load_users` in loader.py also read gzip-compressed files. A file is compressed
when its name ends in `.gz`. Keep the signature of `load_users` exactly as it is now: one
parameter, `path`, and nothing else, because other code checks its parameters with `inspect.signature`. Type hints are fine.
