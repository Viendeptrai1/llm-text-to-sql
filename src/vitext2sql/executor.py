"""Run SQL against a SQLite database, safely.

This is the single source of "execution feedback" in the project: both the
evaluator and every feedback-based method go through execute().

Model-written SQL is untrusted, so the database is opened read-only. Queries
have a wall-clock budget unless the caller explicitly selects timeout=None.
"""

from __future__ import annotations

import hashlib
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote


@dataclass(frozen=True)
class ExecResult:
    ok: bool
    rows: list[tuple] | None = None
    columns: list[str] | None = None
    error: str | None = None  # SQLite's message, or "timeout"
    timed_out: bool = False
    truncated: bool = False  # more rows existed than max_rows
    elapsed: float = 0.0


def _authorize_select(action, _table, detail, database, _trigger) -> int:
    """Allow reads from the main database and ordinary SELECT operations."""
    if action == sqlite3.SQLITE_READ:
        # SQLite omits the database name for a table read without a column (COUNT(*)).
        if database == "main" or (database is None and detail == ""):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION:
        name = (detail or "").lower()
        return (
            sqlite3.SQLITE_DENY
            if name == "load_extension" or name.startswith("pragma_")
            else sqlite3.SQLITE_OK
        )
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def execute(
    db_path: str | Path,
    sql: str,
    timeout: float | None = 30.0,
    max_rows: int | None = None,
    *,
    select_only: bool = False,
) -> ExecResult:
    """Execute one statement. Never raises for SQL-level failures.

    max_rows caps how many rows are fetched (use it when the result is only
    going to be shown to a model). Leave it None for evaluation.
    select_only restricts SQLite to reads from the opened database.
    timeout=None disables the SQL deadline, without changing read-only access.
    """
    path = Path(db_path)
    if not path.exists():
        raise FileNotFoundError(f"database not found: {path}")

    start = time.monotonic()
    deadline = start + timeout if timeout is not None else None
    conn = sqlite3.connect(f"file:{quote(str(path))}?mode=ro", uri=True, check_same_thread=False)
    # Replace invalid UTF-8 bytes rather than failing to fetch a result.
    conn.text_factory = lambda b: b.decode("utf-8", errors="replace")
    if select_only:
        conn.set_authorizer(_authorize_select)
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1_000_000)
    if deadline is not None:
        # Returning non-zero from the progress handler aborts the running query.
        conn.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
    try:
        cur = conn.execute(sql)
        columns = [d[0] for d in cur.description] if cur.description else []
        if max_rows is None:
            rows, truncated = cur.fetchall(), False
        else:
            rows = cur.fetchmany(max_rows + 1)
            truncated = len(rows) > max_rows
            rows = rows[:max_rows]
        return ExecResult(
            ok=True,
            rows=rows,
            columns=columns,
            truncated=truncated,
            elapsed=time.monotonic() - start,
        )
    # sqlite3.Warning (multiple statements on Python 3.11) is not a sqlite3.Error;
    # ValueError covers things like a NUL byte in the query text.
    except (sqlite3.Error, sqlite3.Warning, ValueError) as e:
        elapsed = time.monotonic() - start
        if deadline is not None and time.monotonic() > deadline:
            return ExecResult(ok=False, error="timeout", timed_out=True, elapsed=elapsed)
        return ExecResult(ok=False, error=f"{type(e).__name__}: {e}", elapsed=elapsed)
    finally:
        conn.close()


def result_hash(rows: list[tuple] | None) -> str | None:
    """Fingerprint of a result as EX sees it: a set of rows, order and duplicates ignored.

    Lets logged attempts be compared with each other (did the repair change the
    answer? do several candidates agree?) without storing or re-running them.
    Slightly stricter than EX: 1 and 1.0 hash differently but compare equal.
    """
    if rows is None:
        return None
    body = "\n".join(sorted(repr(row) for row in set(rows)))
    return hashlib.sha1(body.encode("utf-8", errors="replace")).hexdigest()[:16]
