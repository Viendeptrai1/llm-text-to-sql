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
