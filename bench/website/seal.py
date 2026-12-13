"""Seal the annex: write the per-file sha256 listing inside sealed/ (LISTING.sha256) and commit only one digest
over that listing in SEALED.sha256, so no annex file name or content reaches the repository."""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEALED = HERE / "sealed"
SKIP = {"checks-report.json", "LISTING.sha256"}


def main() -> None:
    lines = []
    for path in sorted(p for p in SEALED.rglob("*") if p.is_file()):
        rel = path.relative_to(SEALED).as_posix()
        if path.name in SKIP or "__pycache__" in rel or rel.endswith(".pyc"):
            continue
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}")
    listing = "\n".join(lines) + "\n"
    total = hashlib.sha256(listing.encode()).hexdigest()
    (SEALED / "LISTING.sha256").write_text(listing)
    (HERE / "SEALED.sha256").write_text(f"{total}  sealed/LISTING.sha256 ({len(lines)} files)\n")
    print(total, len(lines), "files")


if __name__ == "__main__":
    main()
