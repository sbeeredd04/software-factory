import json
import os
import sys

PATH = os.environ.get("KV_FILE", "kv.db")


def main():
    data = {}
    if os.path.exists(PATH):
        with open(PATH) as f:
            data = json.load(f)
    stack = []  # snapshots taken at BEGIN
    for line in sys.stdin.read().splitlines():
        parts = line.split()
        if not parts:
            continue
        cmd = parts[0]
        if cmd == "END":
            break
        elif cmd == "SET":
            data[parts[1]] = parts[2]
        elif cmd == "GET":
            print(data.get(parts[1], "NULL"))
        elif cmd == "DELETE":
            data.pop(parts[1], None)
        elif cmd == "COUNT":
            print(sum(1 for v in data.values() if v == parts[1]))
        elif cmd == "BEGIN":
            stack.append(dict(data))
        elif cmd == "ROLLBACK":
            if not stack:
                print("NO TRANSACTION")
            else:
                data = stack.pop()
        elif cmd == "COMMIT":
            if not stack:
                print("NO TRANSACTION")
            else:
                stack.pop()
    with open(PATH, "w") as f:
        json.dump(data, f)


if __name__ == "__main__":
    main()
