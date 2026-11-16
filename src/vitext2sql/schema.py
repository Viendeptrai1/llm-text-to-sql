"""Turn a SQLite database into the schema text shown to the model."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from .executor import execute


def _fmt(value) -> str:
    if value is None:
        return "NULL"
    text = repr(value) if isinstance(value, str) else str(value)
    return text if len(text) <= 60 else text[:57] + "..."


@cache
def schema_text(db_path: Path, sample_rows: int = 0) -> str:
    """CREATE TABLE statements, optionally followed by a few example rows per table."""
    tables = execute(
        db_path,
        "SELECT name, sql FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY rowid",
    )
    if not tables.ok:
        raise RuntimeError(f"cannot read schema of {db_path}: {tables.error}")

    parts = []
    for name, ddl in tables.rows:
        block = (ddl or f"CREATE TABLE {name} (...)").strip().rstrip(";") + ";"
        if sample_rows > 0:
            quoted = '"' + name.replace('"', '""') + '"'
            res = execute(db_path, f"SELECT * FROM {quoted} LIMIT {int(sample_rows)}")
            if res.ok and res.rows:
                lines = [" | ".join(res.columns)]
                lines += [" | ".join(_fmt(v) for v in row) for row in res.rows]
                block += f"\n/* {len(res.rows)} example rows:\n" + "\n".join(lines) + "\n*/"
        parts.append(block)
    return "\n\n".join(parts)
