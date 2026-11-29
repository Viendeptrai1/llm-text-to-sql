"""Tests for the version-3 diagnostics. No model and no downloaded data needed."""

import sqlite3
from types import SimpleNamespace

import pytest

from vitext2sql.data import Example
from vitext2sql.diagnostics import (
    CODES,
    SUSPECTS,
    diagnose_error,
    explain_empty,
    explain_null,
    explain_timeout,
)
from vitext2sql.executor import execute
from vitext2sql.feedback import FeedbackConfig, build_feedback, parse_suspect, suspect_check
from vitext2sql.llm import Reply
from vitext2sql.methods import exec_feedback


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "trains.sqlite"
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE trains (id INTEGER PRIMARY KEY, direction TEXT);
        CREATE TABLE cars (id INTEGER PRIMARY KEY, train_id INTEGER REFERENCES trains (id),
                           shape TEXT, wheels INTEGER, "Load Count (K-12)" INTEGER);
        CREATE TABLE empty_log (id INTEGER, note TEXT);
        INSERT INTO trains VALUES (1, 'east'), (2, 'east'), (3, 'west');
        INSERT INTO cars VALUES (1, 1, 'rectangle', 2, 1), (2, 1, 'u_shaped', 3, NULL),
                                (3, 2, 'rectangle', 2, 2), (4, 3, 'hexagon', 3, 3);
        """
    )
    conn.close()
    return path


def codes(found):
    return found.code if found else None


def test_every_code_is_documented():
    assert set(SUSPECTS) == set(CODES["suspect"])
    for status in ("error", "timeout", "empty", "null"):
        assert CODES[status], status


@pytest.mark.parametrize(
    ("sql", "code", "needle"),
    [
        ("SELECT COUNT(*) FROM cars WHERE YEAR(id) = 1", "unknown_function", "STRFTIME('%Y'"),
        ("SELECT COUNT(*) FROM cars WHERE FOO(id) = 1", "unknown_function", "no function FOO"),
        ("SELECT Load Count (K-12) FROM cars", "unquoted_name", "`Load Count (K-12)`"),
        ("SELECT TOP 2 id FROM cars", "dialect_syntax", "LIMIT n"),
        ("SELECT id FROM cars WHERE COUNT(id) > 1", "aggregate_misuse", "HAVING"),
        ("SELECT nope FROM cars", "unknown_column", None),
    ],
)
def test_error_diagnosis(db, sql, code, needle):
    res = execute(db, sql)
    assert not res.ok
    found = diagnose_error(db, sql, res.error)
    assert found.code == code
    if needle:
        assert needle in " ".join(found.lines)


def test_no_sql_is_its_own_code(db):
    assert diagnose_error(db, None, "No SQL query found in your reply.").code == "no_sql"


def test_empty_filter_names_the_condition(db):
    found = explain_empty(db, "SELECT id FROM cars WHERE shape = 'rectangle' AND wheels = 9")
    assert found.code == "filter_empty"
    assert "wheels = 9" in found.lines[0] and "ranges from 2 to 3" in found.lines[0]
    assert "shape" not in found.lines[0]  # the condition that does match is not blamed


def test_empty_join_suggests_the_foreign_key(db):
    sql = "SELECT t.id FROM trains AS t JOIN cars AS c ON t.id = c.id + 100"
    found = explain_empty(db, sql)
    assert found.code == "join_empty"
    assert "cars.train_id = trains.id" in found.lines[0]


def test_conflicting_filters(db):
    found = explain_empty(db, "SELECT id FROM cars WHERE wheels = 2 AND shape = 'hexagon'")
    assert found.code == "filters_conflict"


def test_empty_table_and_having(db):
    assert codes(explain_empty(db, "SELECT note FROM empty_log WHERE id = 1")) == "empty_table"
    sql = "SELECT train_id FROM cars GROUP BY train_id HAVING COUNT(*) > 5"
    assert codes(explain_empty(db, sql)) == "having_empty"


def test_unparsable_or_compound_queries_are_skipped(db):
    assert explain_empty(db, "SELECT id FROM cars UNION SELECT id FROM trains") is None


def test_null_causes(db):
    assert codes(explain_null(db, "SELECT AVG(wheels) FROM cars WHERE shape = 'x'")) == (
        "aggregate_empty"
    )
    sql = "SELECT SUM(wheels) / SUM(CASE WHEN wheels > 9 THEN 1 ELSE 0 END) FROM cars"
    assert codes(explain_null(db, sql)) == "divide_by_zero"
    found = explain_null(db, 'SELECT "Load Count (K-12)" FROM cars WHERE id = 2')
    assert found.code == "null_column" and "3 of 4 rows" in found.lines[0]


def test_timeout_cross_join(db):
    assert codes(explain_timeout(db, "SELECT c.id FROM cars AS c, trains AS t")) == "cross_join"
    assert codes(explain_timeout(db, "SELECT id FROM cars")) == "slow"


@pytest.mark.parametrize(
    ("sql", "code"),
    [
        ("SELECT COUNT(*) FROM trains WHERE direction = 'đông'", "zero_result"),
        ("SELECT id FROM trains WHERE direction = 'đông' OR id = 1", "vi_literal"),
        ("SELECT SUM(wheels) / COUNT(*) FROM cars", "int_division"),
        ("SELECT COUNT(*) FROM trains WHERE direction = 'east'", None),
        ("SELECT CAST(SUM(wheels) AS REAL) / COUNT(*) FROM cars", None),
    ],
)
def test_suspect_checks(db, sql, code):
    res = execute(db, sql)
    assert res.ok and res.rows
    assert codes(suspect_check(db, sql, res, SUSPECTS)) == code


def test_zero_result_explains_the_filter(db):
    sql = "SELECT COUNT(*) FROM trains WHERE direction = 'đông'"
    found = suspect_check(db, sql, execute(db, sql), ("zero_result",))
    text = " ".join(found.lines)
    assert "direction = 'đông'" in text and "'east'" in text


def test_suspect_checks_only_run_when_enabled(db):
    sql = "SELECT COUNT(*) FROM trains WHERE direction = 'đông'"
    assert suspect_check(db, sql, execute(db, sql), ("int_division",)) is None


def test_config_slug_and_validation():
    assert FeedbackConfig().slug() == "empty-hints-schema-rows0-r2"  # version 2 unchanged
    v3 = FeedbackConfig(diagnostics=True, suspect=("vi_literal", "zero_result"))
    assert v3.slug() == "empty-hints-schema-diag-sus-zero+vi-rows0-r2"
    assert parse_suspect("zero_result, int_division") == ("zero_result", "int_division")
    with pytest.raises(ValueError):
        FeedbackConfig(suspect=("bogus",))
    with pytest.raises(ValueError):
        FeedbackConfig(trigger="error", suspect=("zero_result",))


def test_suspect_message_keeps_the_query_if_sure(db):
    sql = "SELECT COUNT(*) FROM trains WHERE direction = 'đông'"
    res = execute(db, sql)
    text = build_feedback(res, FeedbackConfig(), evidence=["- line"], suspect=True)
    assert "looks wrong" in text and "What the database shows:\n- line" in text
    assert "return the same query unchanged" in text


class FakeLLM:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def complete(self, messages, **_):
        self.seen.append([dict(m) for m in messages])
        return Reply(f"```sql\n{self.replies.pop(0)}\n```", 100, 10, "stop", 0.5)


def run(db, llm, **fb):
    cfg = SimpleNamespace(sample_rows=0, timeout=5.0, **{f"fb_{k}": v for k, v in fb.items()})
    ex = Example("x-1", "vibird", "dev", "trains", "câu hỏi", "", "SELECT 1", db, {})
    return exec_feedback(ex, llm, cfg)


ZERO = "SELECT COUNT(*) FROM trains WHERE direction = 'đông'"
FIXED = "SELECT COUNT(*) FROM trains WHERE direction = 'east'"


def test_loop_repairs_a_suspect_result(db):
    llm = FakeLLM(ZERO, FIXED)
    out = run(db, llm, suspect="zero_result")
    assert out["sql"] == FIXED and out["llm_calls"] == 2
    assert out["trace"][0]["status"] == "ok" and out["trace"][0]["suspect"] == "zero_result"
    assert "'east'" in llm.seen[1][-1]["content"]


def test_version_2_ignores_suspect_results(db):
    out = run(db, FakeLLM(ZERO))
    assert out["sql"] == ZERO and out["llm_calls"] == 1 and out["stop"] == "accepted"


def test_loop_sends_diagnosis_on_errors(db):
    llm = FakeLLM("SELECT COUNT(*) FROM cars WHERE YEAR(id) = 1", "SELECT COUNT(*) FROM cars")
    out = run(db, llm, diagnostics=True)
    assert out["trace"][0]["diagnosis"] == "unknown_function"
    assert "STRFTIME" in llm.seen[1][-1]["content"]
    plain = FakeLLM("SELECT COUNT(*) FROM cars WHERE YEAR(id) = 1", "SELECT COUNT(*) FROM cars")
    run(db, plain)
    assert "STRFTIME" not in plain.seen[1][-1]["content"]  # version 2 message unchanged


def test_analysis_reproduces_a_run_with_suspect_repairs(db):
    from vitext2sql.analyze import derive

    out = run(db, FakeLLM(ZERO, FIXED), suspect="zero_result")
    real = derive(out, "empty", 2)
    assert out["trace"][real["chosen"]]["sql"] == FIXED and real["n_calls"] == 2
    weaker = derive(out, "error", 2)  # suspect checks need the empty trigger
    assert out["trace"][weaker["chosen"]]["sql"] == ZERO and weaker["n_calls"] == 1
