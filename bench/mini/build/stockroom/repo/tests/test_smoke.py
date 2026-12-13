"""Smoke tests for the starter package."""
import stockroom


def test_package_imports():
    assert stockroom.__name__ == "stockroom"


def test_version_is_a_string():
    assert isinstance(stockroom.__version__, str) and stockroom.__version__
