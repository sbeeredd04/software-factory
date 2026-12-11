import configparser

import pytest

import config

MISSING = (KeyError, LookupError, configparser.Error)

INI = """
[server]
host = example.org
port = 8080
ratio = 0.75
debug = yes
padded =   spaced out   

[flags]
a = true
b = False
c = on
d = OFF
e = 1
f = 0
g = No
h = maybe
"""


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    for name in ("SERVER_HOST", "SERVER_PORT", "SERVER_DEBUG", "SERVER_RATIO", "SERVER_EXTRA"):
        monkeypatch.delenv(name, raising=False)
    path = tmp_path / "app.ini"
    path.write_text(INI)
    return config.load(str(path))


def test_get_str(cfg):
    assert cfg.get_str("server", "host") == "example.org"


def test_get_int_returns_int(cfg):
    value = cfg.get_int("server", "port")
    assert (value, type(value)) == (8080, int)


def test_get_float(cfg):
    assert cfg.get_float("server", "ratio") == 0.75


@pytest.mark.parametrize("key, expected", [
    ("a", True), ("b", False), ("c", True), ("d", False), ("e", True), ("f", False), ("g", False),
])
def test_get_bool_common_spellings(cfg, key, expected):
    assert cfg.get_bool("flags", key) is expected


def test_get_bool_rejects_nonsense(cfg):
    with pytest.raises(ValueError):
        cfg.get_bool("flags", "h")


def test_get_int_rejects_nonsense(cfg):
    with pytest.raises(ValueError):
        cfg.get_int("server", "host")


def test_values_are_trimmed(cfg):
    assert cfg.get_str("server", "padded") == "spaced out"


def test_missing_key_returns_default(cfg):
    assert cfg.get_int("server", "timeout", 30) == 30


def test_missing_section_returns_default(cfg):
    assert cfg.get_str("nowhere", "thing", "fallback") == "fallback"


def test_explicit_none_default_is_returned(cfg):
    assert cfg.get_str("server", "absent", None) is None


def test_missing_key_without_default_raises(cfg):
    with pytest.raises(MISSING):
        cfg.get_str("server", "absent")


def test_missing_section_without_default_raises(cfg):
    with pytest.raises(MISSING):
        cfg.get_int("nowhere", "thing")


def test_env_overrides_string(cfg, monkeypatch):
    monkeypatch.setenv("SERVER_HOST", "env.example")
    assert cfg.get_str("server", "host") == "env.example"


def test_env_override_is_typed(cfg, monkeypatch):
    monkeypatch.setenv("SERVER_PORT", "9090")
    assert cfg.get_int("server", "port") == 9090


def test_env_override_bool(cfg, monkeypatch):
    monkeypatch.setenv("SERVER_DEBUG", "false")
    assert cfg.get_bool("server", "debug") is False


def test_env_supplies_key_missing_from_file(cfg, monkeypatch):
    monkeypatch.setenv("SERVER_EXTRA", "2.5")
    assert cfg.get_float("server", "extra") == 2.5


def test_missing_file_raises(tmp_path):
    with pytest.raises(OSError):
        config.load(str(tmp_path / "nope.ini"))
