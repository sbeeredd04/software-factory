import configparser
import os


class Config:
    def __init__(self, parser):
        self.parser = parser

    def _raw(self, section, key, default):
        env = os.environ.get(f"{section}_{key}".upper())
        if env is not None:
            return env
        if self.parser.has_option(section, key):
            return self.parser.get(section, key)
        if default is None:
            raise KeyError(key)
        return default

    def get_str(self, section, key, default=None):
        return self._raw(section, key, default)

    def get_int(self, section, key, default=None):
        return int(self._raw(section, key, default))

    def get_float(self, section, key, default=None):
        return float(self._raw(section, key, default))

    def get_bool(self, section, key, default=None):
        value = self._raw(section, key, default)
        if isinstance(value, bool):
            return value
        return value.strip().lower() in ("1", "true", "yes", "on")


def load(path):
    parser = configparser.ConfigParser()
    if not parser.read(path):
        raise FileNotFoundError(path)
    return Config(parser)
