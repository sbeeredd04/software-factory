import time

from poller import wait_for

EXPORT_TIMEOUT = 30000


def fetch_report(job, clock=time.monotonic, sleep=time.sleep):
    """Wait for an export job to finish and return its result."""
    wait_for(job.is_done, EXPORT_TIMEOUT, clock=clock, sleep=sleep)
    return job.result
