In settings.py, `load` applies the config file after the environment variables, so
`APP_PORT=9000` is ignored whenever the config file sets a port. Please swap the order so the
environment variables are applied last.
