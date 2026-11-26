"""Focused checks for description matching, English evidence, and cached SQL status."""

import json

import pytest

pd = pytest.importorskip("pandas")

from vitext2sql.analysis.vibird import (  # noqa: E402
    description_coverage,
    gold_status,
)
from vitext2sql.preparation.vibird_prep import evidence_counts, evidence_status  # noqa: E402


def _database(tmp_path, tables, *, schema_status="Đã đọc"):
    directory = tmp_path / "sample" / "database_description"
    directory.mkdir(parents=True)
    return directory, pd.DataFrame(
        [
            {
                "split": "train",
                "db_id": "sample",
                "db_path": str(directory.parent / "sample.sqlite"),
                "schema_status": schema_status,
                "table_names": list(tables),
                "columns": {
                    table: [(name, "TEXT") for name in names] for table, names in tables.items()
                },
            }
        ]
    )


def _csv(directory, name, rows, encoding="utf-8"):
    text = "original_column_name,column_description\n" + "".join(
        f"{column},{description}\n" for column, description in rows
    )
    (directory / name).write_bytes(text.encode(encoding))


def test_case_insensitive_and_unique_column_set_match(tmp_path):
    directory, db = _database(tmp_path, {"Named": ["ID", "Title"], "alias": ["Unique"]})
    _csv(directory, "named.CSV", [("id", ""), ("title", "café")], "cp1252")
    _csv(directory, "other.csv", [("unique", "detail")])
    tables, columns = description_coverage(db)
    assert tables.set_index("table")["status"].to_dict() == {
        "Named": "trùng tên",
        "alias": "khác tên",
    }
    assert columns.set_index("column")["status"].to_dict() == {
        "ID": "mô tả rỗng",
        "Title": "có mô tả",
        "Unique": "có mô tả",
    }


def test_ambiguous_candidates_never_guess(tmp_path):
    directory, db = _database(tmp_path, {"first": ["id"], "second": ["id"]})
    _csv(directory, "unrelated.csv", [("id", "described")])
    tables, columns = description_coverage(db)
    assert tables["status"].tolist() == ["không kiểm tra được"] * 2
    assert columns["status"].tolist() == ["không kiểm tra được"] * 2


def test_missing_unmatched_and_invalid_csv_columns_are_explicit(tmp_path):
    directory, db = _database(tmp_path, {"partial": ["id", "missing"], "bad": ["id"]})
    _csv(directory, "partial.csv", [("id", "ok"), ("extra", "ok")])
    _csv(directory, "bad.csv", [("id", "one"), ("ID", "two")])
    tables, columns = description_coverage(db)
    assert tables.set_index("table").loc["bad", "status"] == "trùng tên"
    partial = columns[columns["table"] == "partial"].set_index("column")["status"]
    assert partial.to_dict() == {
        "id": "có mô tả",
        "missing": "không kiểm tra được",
        "extra": "không kiểm tra được",
    }
    assert columns[columns["table"] == "bad"]["status"].tolist() == ["không kiểm tra được"]


def test_missing_schema_is_not_zero_tables(tmp_path):
    _, db = _database(tmp_path, {}, schema_status="Thiếu SQLite")
    tables, columns = description_coverage(db)
    assert len(tables) == len(columns) == 1
    assert tables.iloc[0]["table"] is None and columns.iloc[0]["column"] is None
    assert tables.iloc[0]["status"] == columns.iloc[0]["status"] == "không kiểm tra được"


def test_missing_description_directory_is_reported_as_no_csv(tmp_path):
    directory, db = _database(tmp_path, {"example": ["id"]})
    directory.rmdir()
    tables, columns = description_coverage(db)
    assert tables.iloc[0]["status"] == "không có CSV"
    assert columns.iloc[0]["status"] == "không kiểm tra được"


def test_short_rows_and_unnamed_rows_preserve_known_column_descriptions(tmp_path):
    directory, db = _database(tmp_path, {"example": ["id", "name"]})
    (directory / "example.csv").write_text(
        "original_column_name,column_description,value_description\n"
        "id,identifier\n"
        ",unmatched,\n"
        "name,,\n",
        encoding="utf-8",
    )
    tables, columns = description_coverage(db)
    assert tables.iloc[0]["status"] == "trùng tên"
    sqlite_columns = columns.loc[columns["origin"].eq("SQLite")]
    assert sqlite_columns.set_index("column")["status"].to_dict() == {
        "id": "có mô tả",
        "name": "mô tả rỗng",
    }
    unmatched = columns.loc[columns["origin"].eq("CSV không khớp")]
    assert len(unmatched) == 1
    assert pd.isna(unmatched.iloc[0]["column"])
    assert unmatched.iloc[0]["status"] == "không kiểm tra được"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "missing"),
        (" \t", "missing"),
        ("  (NO EVIDENCE) ", "invalid"),
        (123, "invalid"),
        (" a + b ", "present"),
    ],
)
def test_english_evidence_distinguishes_missing_values_from_placeholders(value, expected):
    assert evidence_status(value) == expected


def test_evidence_counts_use_english_field_and_keep_zero_categories():
    rows = [
        {"evidence_vi": "Bản dịch"},
        {"evidence": "A + B"},
    ]
    assert evidence_counts(iter(rows)) == {"present": 1, "missing": 1, "invalid": 0}


def test_gold_status_preserves_missing_duplicate_and_mismatched_records(tmp_path):
    questions = {
        "train": [{"id": key, "db_id": "example"} for key in ("ok", "dup", "wrong", "absent")],
        "dev": [{"id": "dev", "db_id": "example"}],
    }
    records = [
        {"id": "ok", "db_id": "example", "status": "empty"},
        {"id": "dup", "db_id": "example", "status": "ok"},
        {"id": "dup", "db_id": "example", "status": "timeout"},
        {"id": "wrong", "db_id": "other", "status": "ok"},
    ]
    (tmp_path / "vibird_train.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )
    frame = gold_status(questions, tmp_path)
    assert frame["status"].tolist() == [
        "empty",
        "id trùng trong kết quả",
        "db_id không khớp",
        "chưa kiểm tra",
        "chưa kiểm tra",
    ]
