"""Load user records from a JSON lines file, plain or gzip-compressed."""
import gzip
import json


def load_users(path, compressed=None):
    if compressed is None:
        compressed = str(path).endswith(".gz")
    opener = gzip.open if compressed else open
    users = []
    with opener(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                users.append(json.loads(line))
    return users
