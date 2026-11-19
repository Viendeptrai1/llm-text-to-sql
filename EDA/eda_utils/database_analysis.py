"""Read-only schema inspection and split selection for EDA."""

from vitext2sql.executor import execute


def read_database_schema(path):
    """Read actual user tables and columns through the project executor."""
    if not path.is_file():
        return {
            "schema_status": "Thiếu SQLite",
            "n_tables": None,
            "n_columns": None,
            "table_names": None,
            "columns": None,
        }
    result = execute(path, "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")
    if not result.ok:
        raise RuntimeError(f"Không đọc được schema {path}: {result.error}")
    names = [name for (name,) in result.rows if not name.lower().startswith("sqlite_")]
    columns = {}
    for name in names:
        quoted = '"' + name.replace('"', '""') + '"'
        result = execute(path, f"PRAGMA table_info({quoted})")
        if not result.ok:
            raise RuntimeError(f"Không đọc được bảng {name}: {result.error}")
        columns[name] = [(row[1], row[2]) for row in result.rows]
    return {
        "schema_status": "Đã đọc",
        "n_tables": len(names),
        "n_columns": sum(map(len, columns.values())),
        "table_names": names,
        "columns": columns,
    }


def select_split(db_stats, split, require_schema=False):
    """Select exactly one split; never substitute another split or partial schemas."""
    group = db_stats.loc[db_stats["split"] == split].copy()
    if group.empty:
        raise ValueError(f"Không có database trong split {split}.")
    if require_schema and group["n_tables"].isna().any():
        raise RuntimeError(
            f"Split {split} chưa đủ schema; tải SQLite và chạy lại cell nạp dữ liệu."
        )
    return group
