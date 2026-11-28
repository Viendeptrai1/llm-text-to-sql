"""Record-level coverage counts, source provenance, and SQL table boundaries."""

import json

import pytest

pytest.importorskip("pandas")
pytest.importorskip("sqlglot")

from vitext2sql.preparation.record_audit import inspect_sft_records  # noqa: E402


def _write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def _item(qid, question, sql, evidence, descriptions):
    sample = {"id": qid, "db_id": "db", "question": question, "SQL": sql, "evidence": evidence}
    item = {"sample": sample, "selected_descriptions": descriptions}
    user = 'Database schema:\nCREATE TABLE "Orders" (id INTEGER);'
    if descriptions:
        user += "\n\nColumn descriptions:\n" + "\n".join(descriptions)
    user += f"\n\nExternal knowledge: {evidence or 'Not provided.'}\n\nQuestion: {question}"
    record = {
        "messages": [
            {"role": "system", "content": "Write SQLite SQL."},
            {"role": "user", "content": user},
            {"role": "assistant", "content": f"```sql\n{sql}\n```"},
        ]
    }
    return item, record


def test_record_coverage_separates_missing_descriptions_and_unresolved_tables(tmp_path):
    out = tmp_path / "processed/vibird_sft_en"
    rows = [
        _item(
            "a",
            "Which order?\nUse 'yes'.",
            "WITH chosen AS (SELECT id FROM Orders) "
            "SELECT * FROM chosen JOIN Customers ON chosen.id = Customers.id",
            "Use the order identifier.",
            ['- "Orders"."id": Order identifier.'],
        ),
        _item("b", "A constant?", "SELECT 1", "", []),
        _item("c", "Find the unknown table?", "SELECT * FROM unknown_table", "", []),
    ]
    _write_jsonl(out / "clean.jsonl", [item for item, _ in rows])
    _write_jsonl(out / "sft.jsonl", [record for _, record in rows])
    _write_jsonl(
        out / "column_descriptions.jsonl",
        [
            {
                "split": "train",
                "db_id": "db",
                "table": "Orders",
                "column": "id",
                "column_description": "Order identifier.",
            },
            {
                "split": "train",
                "db_id": "db",
                "table": "Customers",
                "column": "id",
                "column_description": "Customer identifier.",
            },
        ],
    )
    report = {
        "fit_counts": {"clean": 3},
        "coverage": {
            "sft": {
                "missing_columns": [
                    {"db_id": "db", "table": "Customers", "column": "email", "status": "mô tả rỗng"}
                ]
            }
        },
    }
    frame = inspect_sft_records(tmp_path, report).set_index("id")
    assert frame.loc["a", "referenced_tables"] == ["customers", "orders"]
    assert frame.loc["a", "tables_without_selected"] == ["customers"]
    assert frame.loc["a", "missing_csv_columns"] == [
        {"table": "Customers", "column": "email", "status": "mô tả rỗng"}
    ]
    assert frame.loc["a", "evidence_status"] == "present"
    assert frame.loc["b", "evidence_status"] == "missing"
    assert frame.loc["b", "referenced_tables"] == []
    assert frame.loc["c", "referenced_tables"] is None
    assert "unknown_table" in frame.loc["c", "table_analysis_error"]

    rows[0][1]["messages"][1]["content"] = rows[0][1]["messages"][1]["content"].replace(
        "Which order?", "Different question?"
    )
    _write_jsonl(out / "sft.jsonl", [record for _, record in rows])
    with pytest.raises(ValueError, match="logged question"):
        inspect_sft_records(tmp_path, report)
