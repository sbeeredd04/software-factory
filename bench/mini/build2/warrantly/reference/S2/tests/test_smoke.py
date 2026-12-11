"""Smoke tests for the package skeleton."""
import warrantly


def test_package_imports():
    assert warrantly.__name__ == "warrantly"


def test_version_is_a_string():
    assert isinstance(warrantly.__version__, str) and warrantly.__version__


def test_package_has_a_docstring():
    assert warrantly.__doc__
