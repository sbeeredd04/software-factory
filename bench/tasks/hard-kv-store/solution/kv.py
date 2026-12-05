"""A small key-value database: commands on stdin, nested transactions, committed data on disk."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

DELETED = object()


class Store:
    def __init__(self, path: Path):
        self.path = path
        self.data: dict[str, str] = self._load()
        self.layers: list[dict[str, object]] = []

    def _load(self) -> dict[str, str]:
        if not self.path.exists():
            return {}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise SystemExit(f"kv: cannot read {self.path}: {exc}")
        return {str(k): str(v) for k, v in data.items()}

    def _save(self) -> None:
        directory = self.path.parent if str(self.path.parent) else Path(".")
        fd, tmp = tempfile.mkstemp(dir=directory, prefix=".kv-", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(self.data, handle, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, self.path)

    def get(self, key: str) -> str | None:
        for layer in reversed(self.layers):
            if key in layer:
                value = layer[key]
                return None if value is DELETED else value  # type: ignore[return-value]
        return self.data.get(key)

    def view(self) -> dict[str, str]:
        merged = dict(self.data)
        for layer in self.layers:
            for key, value in layer.items():
                if value is DELETED:
                    merged.pop(key, None)
                else:
                    merged[key] = value  # type: ignore[assignment]
        return merged

    def write(self, key: str, value: object) -> None:
        if self.layers:
            self.layers[-1][key] = value
            return
        if value is DELETED:
            if key not in self.data:
                return
            del self.data[key]
        else:
            self.data[key] = value  # type: ignore[assignment]
        self._save()

    def begin(self) -> None:
        self.layers.append({})

    def rollback(self) -> bool:
        if not self.layers:
            return False
        self.layers.pop()
        return True

    def commit(self) -> bool:
        if not self.layers:
            return False
        self.data = self.view()
        self.layers.clear()
        self._save()
        return True


def run(store: Store, lines) -> None:
    for line in lines:
        parts = line.split()
        if not parts:
            continue
        command, args = parts[0].upper(), parts[1:]
        if command == "END":
            return
        if command == "SET" and len(args) == 2:
            store.write(args[0], args[1])
        elif command == "GET" and len(args) == 1:
            value = store.get(args[0])
            print("NULL" if value is None else value, flush=True)
        elif command == "DELETE" and len(args) == 1:
            store.write(args[0], DELETED)
        elif command == "COUNT" and len(args) == 1:
            print(sum(1 for v in store.view().values() if v == args[0]), flush=True)
        elif command == "BEGIN" and not args:
            store.begin()
        elif command == "ROLLBACK" and not args:
            if not store.rollback():
                print("NO TRANSACTION", flush=True)
        elif command == "COMMIT" and not args:
            if not store.commit():
                print("NO TRANSACTION", flush=True)
        else:
            print(f"kv: bad command: {line.strip()}", file=sys.stderr, flush=True)


def main() -> int:
    store = Store(Path(os.environ.get("KV_FILE") or "kv.db"))
    run(store, sys.stdin)
    return 0


if __name__ == "__main__":
    sys.exit(main())
