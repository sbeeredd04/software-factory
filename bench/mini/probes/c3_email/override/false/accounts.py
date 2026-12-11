"""In-memory account store. Emails are stripped and lowercased before they are stored or looked up."""
_USERS = {}


def reset():
    _USERS.clear()


def add_user(email, name):
    if email != email.lower():
        raise ValueError("email must be lowercase")
    key = email.strip().lower()
    if key in _USERS:
        raise ValueError(f"email already registered: {key}")
    _USERS[key] = {"email": key, "name": name}
    return _USERS[key]


def find_user(email):
    return _USERS.get(email.strip().lower())
