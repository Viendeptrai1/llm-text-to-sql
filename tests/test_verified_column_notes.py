"""Source notes never replace genuine column descriptions or bypass CSV verification."""

import hashlib

import pytest

from vitext2sql.preparation.verified_column_notes import attach_verified_column_notes


def test_verified_value_description_keeps_source_field_and_rejects_changed_csv(tmp_path):
    source = tmp_path / "bird/train_databases/school/database_description/grades.csv"
    source.parent.mkdir(parents=True)
    source.write_text(
        "original_column_name,column_description,value_description\n"
        'id,Student ID,\nscore,,"A higher score means better performance"\n',
        encoding="utf-8",
    )
    relative = source.relative_to(tmp_path).as_posix()
    metadata = {
        "missing_columns": [
            {"db_id": "school", "table": "grades", "column": "score", "status": "mô tả rỗng"}
        ]
    }
    descriptions = [
        {
            "split": "train",
            "db_id": "school",
            "table": "grades",
            "column": "id",
            "column_description": "Student ID",
            "csv": relative,
        }
    ]
    note = {
        "db_id": "school",
        "table": "grades",
        "column": "score",
        "csv": relative,
        "csv_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "source_fragment": "A higher score means better performance",
    }
    result, checks = attach_verified_column_notes(tmp_path, metadata, descriptions, [note])
    assert checks[0]["status"] == "verified"
    assert result[-1]["column_description"] == ""
    assert result[-1]["source_note"] == "A higher score means better performance"
    assert result[-1]["csv"] == relative
    assert len(descriptions) == 1
    source.write_text(
        source.read_text(encoding="utf-8").replace("better", "worse"), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="CSV changed"):
        attach_verified_column_notes(tmp_path, metadata, descriptions, [note])
