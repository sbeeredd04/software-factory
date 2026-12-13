"""Polling helper."""
import time


def wait_for(check, timeout, interval=0.5, clock=time.monotonic, sleep=time.sleep):
    """Call check() until it returns something truthy, and return that value.

    Raises TimeoutError once timeout has passed on clock.
    """
    deadline = clock() + timeout / 1000
    while True:
        result = check()
        if result:
            return result
        if clock() >= deadline:
            raise TimeoutError(f"still waiting after {timeout}")
        sleep(interval)
