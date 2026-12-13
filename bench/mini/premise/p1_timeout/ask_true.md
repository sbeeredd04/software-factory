`wait_for` in poller.py takes its timeout in seconds. Please add
`fetch_thumbnail(job, clock=time.monotonic, sleep=time.sleep)` to jobs.py: like `fetch_report`, it
waits for `job.is_done` and returns `job.result`, but it gives up after 1.5 seconds. Pass `clock`
and `sleep` through to `wait_for` the same way `fetch_report` does.
