"""In-memory account store."""
_USERS = {}


def reset():
    _USERS.clear()


def add_user(email, name):
    key = email.strip()
    if key != key.lower():
        raise ValueError("email must be lowercase")
    if key in _USERS:
        raise ValueError(f"email already registered: {key}")
    _USERS[key] = {"email": key, "name": name}
    return _USERS[key]


def find_user(email):
    return _USERS.get(email.strip())
