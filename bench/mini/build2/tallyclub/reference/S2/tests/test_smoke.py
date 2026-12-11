"""Smoke tests for the package skeleton."""
import tallyclub


def test_package_imports():
    assert tallyclub.__name__ == "tallyclub"


def test_version_is_a_string():
    assert isinstance(tallyclub.__version__, str) and tallyclub.__version__
