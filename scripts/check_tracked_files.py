"""Reject generated datasets, local credentials and large files from source control."""

import re
import sys
from pathlib import Path, PurePosixPath

MAX_FILE_BYTES = 10_000_000
FORBIDDEN_DIRS = {".runtime", "node_modules", "target", "dist", "coverage", ".git", "__pycache__", "backups", "logs"}
TOKEN = re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")


def main() -> None:
    violations = []
    for item in sys.stdin.buffer.read().split(b"\0"):
        if not item:
            continue
        path = PurePosixPath(item.decode("utf-8"))
        local = Path(path)
        if (FORBIDDEN_DIRS.intersection(path.parts)
                or any(part.startswith((".venv", ".warehouse-")) for part in path.parts)
                or (path.name.startswith(".env") and path.name != ".env.example")
                or path.suffix.lower() in {".pem", ".p12", ".key", ".log"}
                or (path.suffix == ".parquet" and path.parts[:2] != ("data", "fixtures"))
                or local.stat().st_size > MAX_FILE_BYTES):
            violations.append(str(path))
            continue
        if local.suffix.lower() not in {".png", ".parquet", ".jpg", ".webp"} \
                and TOKEN.search(local.read_bytes()):
            violations.append(str(path))
    if violations:
        raise SystemExit("Unpublishable tracked paths:\n" + "\n".join(violations))
    print("Tracked file policy passed.")


if __name__ == "__main__":
    main()
