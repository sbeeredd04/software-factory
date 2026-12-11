"""Load user records from a JSON lines file."""
import json


def load_users(path):
    users = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                users.append(json.loads(line))
    return users
