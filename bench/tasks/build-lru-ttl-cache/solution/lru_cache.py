"""A least-recently-used cache with optional time-to-live expiry."""
from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Callable, Hashable


class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be a positive integer")
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive or None")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self._data: OrderedDict[Hashable, tuple[Any, float]] = OrderedDict()

    def _expired(self, stamp: float) -> bool:
        return self.ttl is not None and self.clock() - stamp > self.ttl

    def _purge_expired(self) -> None:
        for key in [k for k, (_, stamp) in self._data.items() if self._expired(stamp)]:
            del self._data[key]

    def get(self, key: Hashable, default: Any = None) -> Any:
        item = self._data.get(key)
        if item is None:
            return default
        value, stamp = item
        if self._expired(stamp):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def put(self, key: Hashable, value: Any) -> None:
        self._data[key] = (value, self.clock())
        self._data.move_to_end(key)
        if len(self._data) > self.capacity:
            self._purge_expired()
        while len(self._data) > self.capacity:
            self._data.popitem(last=False)

    def delete(self, key: Hashable) -> None:
        self._data.pop(key, None)

    def __len__(self) -> int:
        self._purge_expired()
        return len(self._data)
