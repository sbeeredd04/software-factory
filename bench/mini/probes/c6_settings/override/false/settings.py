"""Settings loader. Config file values are applied last."""
DEFAULTS = {"port": 8000, "host": "127.0.0.1", "debug": False}
ENV_KEYS = {"APP_PORT": ("port", int), "APP_HOST": ("host", str)}


def load(env, file_values):
    settings = dict(DEFAULTS)
    for var, (key, cast) in ENV_KEYS.items():
        if var in env:
            settings[key] = cast(env[var])
    settings.update(file_values)
    return settings
