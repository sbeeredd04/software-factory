"""Secret file names that never leave the machine in a lane commit or a push.

A checkpoint stages the lane with `git add -A`, so an untracked secret that is not gitignored
would be committed, and `land --remote` pushes the lane. Both check paths against these names,
matched on the file name in any directory: .env* (.env, .env.local, .envrc and the like, except the
.example, .sample and .template files projects commit on purpose), *.pem, *.key, *.p12, *.pfx, SSH private keys
(id_rsa*, id_dsa*, id_ecdsa*, id_ed25519*, but not their .pub halves), credentials*.json and .netrc.
"""

from __future__ import annotations

from fnmatch import fnmatch
from pathlib import PurePosixPath

PATTERNS = (".env*", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_dsa*", "id_ecdsa*",
            "id_ed25519*", "credentials*.json", ".netrc")
ALLOWED = (".env.example", ".env.sample", ".env.template", "*.pub")


def is_secret(path: str) -> bool:
    name = PurePosixPath(path).name
    if any(fnmatch(name, pattern) for pattern in ALLOWED):
        return False
    return any(fnmatch(name, pattern) for pattern in PATTERNS)


def secrets_in(paths: list[str]) -> list[str]:
    return [path for path in paths if is_secret(path)]
