"""Commit guard (DEC-95): refuse documents, mail, data files and keys, except the few already known to be safe.

Used by scripts/githooks/pre-commit (staged files) and by CI (every tracked file).
"""

import sys
from pathlib import PurePosixPath

BLOCKED_SUFFIXES = {
    # Mail and documents the app reads
    ".eml", ".msg", ".mbox", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".tif", ".tiff",
    # Databases and backups
    ".db", ".db-wal", ".db-shm", ".sqlite", ".sqlite3", ".llbackup",
    # Keys
    ".pem", ".key", ".p12", ".pfx",
}  # fmt: skip

# Exact paths, checked by a person: a public court opinion used by the tests, and the project's own requirements.
ALLOWED = {
    "backend/tests/slow/data/in_re_es_iowa_2026.pdf",
    "LegalLens_BRD_v0.1.docx",
    "LegalLens_BRD_v0.1.pdf",
}


def blocked(path: str) -> bool:
    if path in ALLOWED:
        return False
    p = PurePosixPath(path)
    is_env = (p.name == ".env" or p.name.startswith(".env.") or p.name == "env.docker") and not p.name.endswith(
        ".example"
    )
    return is_env or p.suffix.lower() in BLOCKED_SUFFIXES


def main(files: list[str]) -> int:
    bad = [f for f in files if blocked(f)]
    for f in bad:
        print(f"refused: {f} (documents, data and keys stay out of Git; see scripts/check_no_real_docs.py)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
