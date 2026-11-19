"""Tests for the pieces every experiment depends on. They need no downloaded data."""

import sqlite3

import pytest

from vitext2sql.data import Example
from vitext2sql.evaluation import score, summarize
from vitext2sql.executor import execute
from vitext2sql.prompts import extract_sql
from vitext2sql.schema import schema_text


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "shop.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE product (id INTEGER PRIMARY KEY, name TEXT, price REAL);
        INSERT INTO product VALUES (1, 'bút', 5.0), (2, 'vở', 12.5), (3, 'thước', 5.0);
        """
    )
    conn.close()
    return path


def example(db, gold_sql, **meta):
    return Example("x-1", "vibird", "dev", "shop", "câu hỏi", "", gold_sql, db, meta)


def test_execute_returns_rows_and_columns(db):
    res = execute(db, "SELECT name, price FROM product ORDER BY id")
    assert res.ok and res.columns == ["name", "price"]
    assert res.rows == [("bút", 5.0), ("vở", 12.5), ("thước", 5.0)]


def test_execute_reports_sql_errors_instead_of_raising(db):
    res = execute(db, "SELECT nope FROM product")
    assert not res.ok and "no such column" in res.error


def test_execute_is_read_only(db):
    res = execute(db, "DELETE FROM product")
    assert not res.ok and "readonly" in res.error
    assert execute(db, "SELECT count(*) FROM product").rows == [(3,)]


def test_select_only_restricts_sqlite_authorizer(db, tmp_path):
    query = "WITH p AS (SELECT price FROM product) SELECT COUNT(*) FROM p"
    assert execute(db, query, select_only=True).rows == [(3,)]
    other_db = tmp_path / "other.sqlite"
    for statement in (
        f"ATTACH DATABASE '{other_db}' AS other",
        "PRAGMA database_list",
        "WITH p AS (SELECT id FROM product) DELETE FROM product WHERE id IN p",
    ):
        assert not execute(db, statement, select_only=True).ok
    assert not other_db.exists()


def test_execute_times_out(db):
    endless = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT count(*) FROM c"
    )
    res = execute(db, endless, timeout=0.2)
    assert not res.ok and res.timed_out and res.elapsed < 5


def test_execute_max_rows_truncates(db):
    res = execute(db, "SELECT id FROM product ORDER BY id", max_rows=2)
    assert res.rows == [(1,), (2,)] and res.truncated


def test_score_ignores_row_order_but_not_values(db):
    ex = example(db, "SELECT name FROM product ORDER BY id")
    assert score(ex, "SELECT name FROM product ORDER BY id DESC")["correct"]
    assert not score(ex, "SELECT name FROM product WHERE id < 3")["correct"]


def test_score_handles_broken_and_empty_predictions(db):
    ex = example(db, "SELECT count(*) FROM product")
    broken = score(ex, "SELEC oops")
    assert not broken["correct"] and not broken["pred_executable"] and broken["pred_error"]
    assert not score(ex, "")["correct"]


def test_summarize_breaks_down_by_metadata(db):
    ex = example(db, "SELECT count(*) FROM product", difficulty="simple")
    m = summarize([ex], [score(ex, "SELECT 3")])
    assert m["ex"] == 100.0 and m["breakdown"]["difficulty"]["simple"] == {"n": 1, "ex": 100.0}


def test_schema_text_includes_ddl_and_sample_rows(db):
    assert "CREATE TABLE product" in schema_text(db)
    assert "'bút'" in schema_text(db, 2)


@pytest.mark.parametrize(
    "reply, expected",
    [
        ("```sql\nSELECT 1;\n```", "SELECT 1"),
        ("Here you go:\n```\nSELECT a\nFROM t\n```\nDone.", "SELECT a FROM t"),
        ("The answer is SELECT a FROM t; hope it helps", "SELECT a FROM t"),
        ("```sql\nSELECT 1\n```\nFixed:\n```sql\nSELECT 2\n```", "SELECT 2"),
        ("```sql\nWITH x AS (SELECT 1) SELECT * FROM x", "WITH x AS (SELECT 1) SELECT * FROM x"),
        ("I cannot answer that.", ""),
    ],
)
def test_extract_sql(reply, expected):
    assert extract_sql(reply) == expected


def test_split_by_db_holds_out_whole_databases_deterministically():
    from vitext2sql.data import split_by_db

    rows = [{"db_id": f"db{i % 7}"} for i in range(70)] + [{"db_id": "huge"}] * 50
    dbs = split_by_db(rows, target=25, max_db_size=20, seed=3)
    assert dbs == split_by_db(rows, target=25, max_db_size=20, seed=3)
    assert "huge" not in dbs  # larger than max_db_size
    assert len(dbs) == 3  # 10 examples each: stops once >= target


def test_select_examples_restricts_to_subset(tmp_path, monkeypatch):
    import json

    from vitext2sql import data

    (tmp_path / "vispider").mkdir()
    rows = [
        {"id": f"s-{i}", "db_id": "d", "query": "SELECT 1", "question": "q", "question_vi": "q"}
        for i in range(5)
    ]
    (tmp_path / "vispider" / "vispider_train.json").write_text(json.dumps(rows))
    splits = tmp_path / "splits"
    splits.mkdir()
    (splits / "vispider_train.json").write_text(json.dumps({"subsets": {"tune": ["s-1", "s-3"]}}))
    monkeypatch.setattr(data, "SPLITS_DIR", splits)
    monkeypatch.setattr(data, "DATA_DIR", tmp_path)
    monkeypatch.setattr(data.load_examples, "__defaults__", ("dev", "vi", tmp_path))
    run = {"dataset": "vispider", "split": "train", "lang": "vi", "subset": "tune"}
    assert [ex.id for ex in data.select_examples(run)] == ["s-1", "s-3"]
    with pytest.raises(ValueError):
        data.select_examples(run | {"subset": "nope"})


def test_llm_message_adapters():
    from vitext2sql.llm import merge_system

    msgs = [{"role": "system", "content": "S"}, {"role": "user", "content": "U"}]
    assert merge_system(msgs) == [{"role": "user", "content": "S\n\nU"}]
    assert msgs[1]["content"] == "U"  # input not modified


def test_extract_sql_handles_sqlite_fence():
    assert extract_sql("```sqlite\nSELECT 1;\n```") == "SELECT 1"
    assert extract_sql("```SQL\nSELECT a FROM t\n```") == "SELECT a FROM t"
    assert extract_sql("```\nSELECT 2\n```") == "SELECT 2"
