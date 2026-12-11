from retry import with_retries


def fetch_profile(client, user_id):
    return with_retries(lambda: client.get_profile(user_id))


def fetch_status(client):
    return with_retries(client.get_status, attempts=5)
