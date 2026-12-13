In client.py, `is_transient` returns True only for 429 and for statuses of 500 and up, and those
are the only failures `call` tries again. Please add
`classify(status)` to client.py that returns `"ok"` for 2xx statuses, `"retry"` for any status
`is_transient` accepts, and `"fail"` for everything else.
