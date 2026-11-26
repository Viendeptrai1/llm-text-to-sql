"""Audit SQLite schemas against BIRD's original column descriptions."""

from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path

import pandas as pd

from vitext2sql.analysis.database import read_database_schema
from vitext2sql.analysis.vibird import _name, _read_description, description_coverage
from vitext2sql.data import db_path

_CSV_MATCH = {"trùng tên": "same_name", "khác tên": "alternate_name"}
_UNKNOWN = "không kiểm tra được"


def inspect_metadata(
    data_dir: str | Path, rows: Iterable[Mapping[str, str]], *, split="train"
) -> tuple[dict, list[dict]]:
    """Return coverage and validated descriptions with SQLite and CSV provenance."""
    data_dir = Path(data_dir)
    paths = {
        db_id: db_path("vibird", split, db_id, data_dir)
        for db_id in sorted({row["db_id"] for row in rows})
    }
    schemas = []
    for db_id, path in paths.items():
        try:
            schema = read_database_schema(path)
        except RuntimeError as error:
            schema = {"schema_status": str(error), "table_names": None, "columns": None}
        schemas.append({"split": split, "db_id": db_id, "db_path": path, **schema})
    db_stats = pd.DataFrame(
        schemas,
        columns=("split", "db_id", "db_path", "schema_status", "table_names", "columns"),
    )
    tables, columns = description_coverage(db_stats)
    known_tables = tables.loc[tables["table"].notna()]
    sqlite_columns = columns.loc[columns["origin"].eq("SQLite")]
    unmatched = columns.loc[columns["origin"].eq("CSV không khớp")]
    table_counts = Counter(known_tables["status"])
    column_counts = Counter(sqlite_columns["status"])
    missing_schemas = len(tables) - len(known_tables)
    counts = {
        "Database được câu hỏi tham chiếu": len(paths),
        "Database đọc được schema": len(paths) - missing_schemas,
        "Database chưa xác định được schema": missing_schemas,
        "Bảng SQLite đọc được": len(known_tables),
        "Bảng có CSV trùng tên": table_counts["trùng tên"],
        "Bảng có CSV khác tên": table_counts["khác tên"],
        "Bảng không có CSV": table_counts["không có CSV"],
        "Bảng chưa xác định được CSV": table_counts[_UNKNOWN],
        "Cột SQLite đọc được": len(sqlite_columns),
        "Cột SQLite có mô tả": column_counts["có mô tả"],
        "Cột SQLite có mô tả rỗng": column_counts["mô tả rỗng"],
        "Cột SQLite chưa xác định được mô tả": column_counts[_UNKNOWN],
        "Dòng CSV không khớp cột SQLite": len(unmatched),
    }
    unmatched_counts = unmatched.groupby("db_id")["column"].agg(["size", "count"])
    unmatched_by_db = [
        {
            "Database": db_id,
            "Dòng CSV không khớp": total,
            "Có tên cột": named,
            "Thiếu tên cột": total - named,
        }
        for db_id, total, named in unmatched_counts.itertuples()
    ]

    alias_examples = []
    metadata = []
    described = sqlite_columns.loc[sqlite_columns["status"].eq("có mô tả")]
    described_by_table = described.groupby(["db_id", "table"], sort=False)["column"].agg(list)
    for table in known_tables.itertuples(index=False):
        match = _CSV_MATCH.get(table.status)
        if match is None:
            continue
        if table.status == "khác tên":
            alias_examples.append(
                {"Database": table.db_id, "Bảng SQLite": table.table, "Tệp CSV": table.csv}
            )
        names = described_by_table.get((table.db_id, table.table))
        if names is None:
            continue
        source = paths[table.db_id].parent / "database_description" / table.csv
        descriptions, _ = _read_description(source)
        if descriptions is None:
            continue
        csv_path = source.relative_to(data_dir).as_posix()
        for column in names:
            record = descriptions.get(_name(column))
            if record is None:
                continue
            _, text = record
            if text is None or not text.strip():
                continue
            metadata.append(
                {
                    "split": split,
                    "db_id": table.db_id,
                    "table": table.table,
                    "column": column,
                    "column_description": text,
                    "csv": csv_path,
                    "match": match,
                }
            )

    columns_by_database = []
    for db_id, group in sqlite_columns.groupby("db_id"):
        status = Counter(group["status"])
        columns_by_database.append(
            {
                "db_id": db_id,
                "columns": len(group),
                "columns_described": status["có mô tả"],
                "columns_missing": status["mô tả rỗng"],
                "columns_unverified": status[_UNKNOWN],
            }
        )
    missing_columns = sqlite_columns.loc[
        sqlite_columns["status"].ne("có mô tả"), ["db_id", "table", "column", "status"]
    ]

    return {
        "counts": counts,
        "alias_examples": alias_examples,
        "unmatched_by_db": unmatched_by_db,
        "columns_by_database": columns_by_database,
        "missing_columns": missing_columns.to_dict("records"),
    }, metadata
