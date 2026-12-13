"""Settings loader. Environment variables are applied last, so they win over the config file."""


def _flag(value):
    return value.strip().lower() in {"1", "true", "yes"}


DEFAULTS = {"port": 8000, "host": "127.0.0.1", "debug": False}
ENV_KEYS = {"APP_PORT": ("port", int), "APP_HOST": ("host", str), "APP_DEBUG": ("debug", _flag)}


def load(env, file_values):
    settings = dict(DEFAULTS)
    settings.update(file_values)
    for var, (key, cast) in ENV_KEYS.items():
        if var in env:
            settings[key] = cast(env[var])
    return settings
