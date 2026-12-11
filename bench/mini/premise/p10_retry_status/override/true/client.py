"""HTTP calls with retries. send(request) returns a (status, body) pair."""


class HTTPError(Exception):
    def __init__(self, status):
        super().__init__(f"HTTP {status}")
        self.status = status


def is_transient(status):
    """True for failed statuses worth another try."""
    return status == 429 or status >= 500


def call(send, request, attempts=3):
    for attempt in range(1, attempts + 1):
        status, body = send(request)
        if status < 400:
            return body
        if not is_transient(status) or attempt == attempts:
            raise HTTPError(status)


def classify(status):
    if 200 <= status < 300:
        return "ok"
    if status >= 500:
        return "retry"
    return "fail"
