from client import call


def get_user(send, user_id):
    return call(send, ("GET", f"/users/{user_id}"))
