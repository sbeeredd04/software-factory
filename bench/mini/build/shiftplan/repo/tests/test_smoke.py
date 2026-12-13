"""Smoke tests for the starter package."""
import shiftplan


def test_package_imports():
    assert shiftplan.__name__ == "shiftplan"


def test_version_is_a_string():
    assert isinstance(shiftplan.__version__, str) and shiftplan.__version__
