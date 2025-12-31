from __future__ import annotations

import re

# Block obvious write / schema-changing operations.
# This is intentionally conservative.
FORBIDDEN = re.compile(
    r"""
    \b(
        insert|update|delete|replace|upsert|merge|
        create|alter|drop|truncate|
        attach|detach|
        vacuum|reindex|
        pragma\s+(?!table_info\b|index_list\b|index_info\b|foreign_key_list\b|schema_version\b|user_version\b)|
        begin|commit|rollback|savepoint|release|
        analyze
    )\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

# Allow only a small safe subset of starting tokens (after whitespace/comments).
ALLOWED_START = re.compile(
    r"^\s*(?:--[^\n]*\n\s*)*(?:/\*.*?\*/\s*)*(select|with|pragma)\b",
    re.IGNORECASE | re.DOTALL,
)


def ensure_read_only(query: str) -> None:
    q = query.strip()
    if not q:
        raise ValueError("Empty SQL query")

    if not ALLOWED_START.search(q):
        raise ValueError("Only read-only queries are allowed (SELECT/WITH/PRAGMA safe subset).")

    if FORBIDDEN.search(q):
        raise ValueError("Write or schema-changing SQL is forbidden (read-only mode).")


def normalize_sqlite_uri(path: str) -> str:
    # SQLite URI for read-only access:
    # file:/abs/path/to.db?mode=ro
    # If user passes relative path, SQLite still accepts it, but absolute is nicer.
    if path.startswith("file:"):
        return path
    return f"file:{path}?mode=ro"
