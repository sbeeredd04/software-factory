In settings.py, `load` applies environment variables after the config file values, so the
environment wins. Please add support for an `APP_DEBUG` environment variable that sets `debug`:
`1`, `true` and `yes` (in any case) mean True, and any other value means False.
