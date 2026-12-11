`with_retries` in retry.py counts the first call as one of its `attempts`. Please add
`fetch_status(client)` to api.py that returns `client.get_status()`. On connection errors it
should keep retrying until a call succeeds or 5 calls to `get_status` have been made in total.
