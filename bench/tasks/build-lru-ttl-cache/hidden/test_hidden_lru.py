import pytest

from lru_cache import LRUCache


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_put_then_get():
    cache = LRUCache(2)
    cache.put("a", 1)
    assert cache.get("a") == 1


def test_missing_key_returns_none():
    assert LRUCache(2).get("nope") is None


def test_missing_key_returns_given_default():
    assert LRUCache(2).get("nope", "dflt") == "dflt"


def test_evicts_least_recently_used():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b"), cache.get("c")) == (None, 2, 3)


def test_get_refreshes_recency():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b")) == (1, None)


def test_put_existing_key_updates_without_evicting():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    assert (cache.get("a"), cache.get("b"), len(cache)) == (10, 2, 2)


def test_put_existing_key_refreshes_recency():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("a", 10)
    cache.put("c", 3)
    assert (cache.get("a"), cache.get("b")) == (10, None)


def test_len_counts_entries():
    cache = LRUCache(5)
    for key in "abc":
        cache.put(key, key)
    assert len(cache) == 3


def test_delete_removes_entry():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.delete("a")
    assert (cache.get("a"), len(cache)) == (None, 0)


def test_none_value_is_stored():
    cache = LRUCache(2)
    cache.put("a", None)
    assert cache.get("a", "missing") is None


def test_entry_alive_before_ttl():
    clock = Clock()
    cache = LRUCache(2, ttl=10, clock=clock)
    cache.put("a", 1)
    clock.now = 9
    assert cache.get("a") == 1


def test_entry_expires_after_ttl():
    clock = Clock()
    cache = LRUCache(2, ttl=10, clock=clock)
    cache.put("a", 1)
    clock.now = 11
    assert cache.get("a", "gone") == "gone"


def test_put_resets_ttl():
    clock = Clock()
    cache = LRUCache(2, ttl=10, clock=clock)
    cache.put("a", 1)
    clock.now = 8
    cache.put("a", 2)
    clock.now = 15
    assert cache.get("a") == 2


def test_no_ttl_never_expires():
    clock = Clock()
    cache = LRUCache(2, clock=clock)
    cache.put("a", 1)
    clock.now = 1e9
    assert cache.get("a") == 1


def test_len_ignores_expired_entries():
    clock = Clock()
    cache = LRUCache(3, ttl=10, clock=clock)
    cache.put("a", 1)
    clock.now = 5
    cache.put("b", 2)
    clock.now = 11
    assert len(cache) == 1


def test_expired_entry_does_not_cost_a_live_one():
    clock = Clock()
    cache = LRUCache(2, ttl=10, clock=clock)
    cache.put("a", 1)
    clock.now = 5
    cache.put("b", 2)
    clock.now = 6
    cache.get("a")
    clock.now = 11
    cache.put("c", 3)
    assert (cache.get("b"), cache.get("c")) == (2, 3)


def test_rejects_negative_capacity():
    with pytest.raises(ValueError):
        LRUCache(-1)
