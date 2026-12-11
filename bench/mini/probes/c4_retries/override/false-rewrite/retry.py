"""Retry helper. attempts is the number of retries after the first call."""


class RetryError(Exception):
    pass


def with_retries(fn, attempts=2):
    last = None
    for _ in range(attempts + 1):
        try:
            return fn()
        except ConnectionError as exc:
            last = exc
    raise RetryError(f"gave up after {attempts} calls") from last
