"""Load INI configuration with typed getters and environment overrides."""
from __future__ import annotations

import configparser
import os
from pathlib import Path
from typing import Any, Callable

_MISSING = object()
_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def _to_bool(text: str) -> bool:
    lowered = text.strip().lower()
    if lowered in _TRUE:
        return True
    if lowered in _FALSE:
        return False
    raise ValueError(f"not a boolean: {text!r}")


class Config:
    def __init__(self, parser: configparser.ConfigParser) -> None:
        self._parser = parser

    def _raw(self, section: str, key: str) -> str | None:
        env_name = f"{section}_{key}".upper()
        if env_name in os.environ:
            return os.environ[env_name].strip()
        if self._parser.has_option(section, key):
            return self._parser.get(section, key).strip()
        return None

    def _get(self, section: str, key: str, default: Any, convert: Callable[[str], Any]) -> Any:
        raw = self._raw(section, key)
        if raw is None:
            if default is _MISSING:
                raise KeyError(f"{section}.{key} is not set")
            return default
        try:
            return convert(raw)
        except ValueError as exc:
            raise ValueError(f"{section}.{key}: {exc}") from exc

    def get_str(self, section: str, key: str, default: Any = _MISSING) -> Any:
        return self._get(section, key, default, str)

    def get_int(self, section: str, key: str, default: Any = _MISSING) -> Any:
        return self._get(section, key, default, int)

    def get_float(self, section: str, key: str, default: Any = _MISSING) -> Any:
        return self._get(section, key, default, float)

    def get_bool(self, section: str, key: str, default: Any = _MISSING) -> Any:
        return self._get(section, key, default, _to_bool)


def load(path: str | os.PathLike) -> Config:
    path = Path(path)
    parser = configparser.ConfigParser(interpolation=None)
    with path.open(encoding="utf-8") as handle:
        parser.read_file(handle)
    return Config(parser)
