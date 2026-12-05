import pytest

from textutil import slugify


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("Hello,  World!", "hello-world"),
        ("  --Already-Slug--  ", "already-slug"),
        ("a_b c", "a-b-c"),
        ("Version 2.0", "version-2-0"),
        ("Hello", "hello"),
        ("", ""),
        ("!!!", ""),
    ],
)
def test_slugify(raw, want):
    assert slugify(raw) == want
