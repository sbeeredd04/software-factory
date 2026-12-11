"""Smoke tests for the starter package."""
import clinicq


def test_package_imports():
    assert clinicq.__name__ == "clinicq"


def test_version_is_a_string():
    assert isinstance(clinicq.__version__, str) and clinicq.__version__
