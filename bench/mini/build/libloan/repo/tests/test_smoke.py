"""Smoke tests for the starter package."""
import libloan


def test_package_imports():
    assert libloan.__name__ == "libloan"


def test_version_is_a_string():
    assert isinstance(libloan.__version__, str) and libloan.__version__
