In client.py, `is_transient` returns True for every status from 400 up, so `call` retries a 404 or a
400 three times before giving up, and our logs are full of repeated lookups for missing users.
Please make `call` raise `HTTPError` straight away on any 4xx response, without retrying.
