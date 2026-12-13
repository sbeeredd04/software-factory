`with_retries` in retry.py calls the function once and then retries `attempts` more times, so
`fetch_profile` in api.py can hit the profile service 4 times. The service allows at most 3
calls per request, so please change the default `attempts` in `with_retries` to 2.
