"""Retry helper. attempts is the total number of calls, including the first one."""


class RetryError(Exception):
    pass


def with_retries(fn, attempts=3):
    last = None
    for _ in range(attempts):
        try:
            return fn()
        except ConnectionError as exc:
            last = exc
    raise RetryError(f"gave up after {attempts} calls") from last
