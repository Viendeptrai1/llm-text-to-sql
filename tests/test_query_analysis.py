"""Consumer-level EDA regressions; no downloaded data or SQL execution needed."""

import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("sqlglot")

from vitext2sql.analysis.queries import (  # noqa: E402
    COMPONENTS,
    analyze_questions,
    physical_tables,
)


def analyze(sql, **metadata):
    record = {"id": "q1", "db_id": "example", "SQL": sql, **metadata}
    return analyze_questions({"dev": [record]}).iloc[0]


@pytest.mark.parametrize(
    "sql, n_tables, n_joins",
    [
        ("SELECT * FROM t AS a JOIN t AS b ON a.id = b.id", 1, 1),
        ('SELECT * FROM "T" AS a JOIN t AS b ON a.id = b.id', 1, 1),
        ("SELECT * FROM a, b CROSS JOIN c", 3, 2),
        ('SELECT * FROM "Main"."T" AS a JOIN main.t AS b ON a.id = b.id', 1, 1),
        ("SELECT * FROM main.t, aux.t", 2, 1),
        # Explicit qualification is retained; no connection is opened to resolve t.
        ("SELECT * FROM t, main.t", 2, 1),
        ("SELECT 1", 0, 0),
    ],
)
def test_physical_table_identity_and_join_counts(sql, n_tables, n_joins):
    row = analyze(sql)
    assert row.parse_ok, row.parse_error
    assert row.n_tables == n_tables
    assert row.n_joins == n_joins
    assert bool(row["JOIN"]) == (n_joins > 0)


@pytest.mark.parametrize(
    "sql, n_tables, depth",
    [
        ("WITH c AS (SELECT * FROM base) SELECT * FROM C", 1, 1),
        (
            "WITH c AS (SELECT * FROM base), d AS (SELECT * FROM C) SELECT * FROM d",
            1,
            1,
        ),
        # A qualified physical name is not hidden by an identically named CTE.
        ("WITH c AS (SELECT * FROM main.c) SELECT * FROM C", 1, 1),
        # SQLite makes forward CTE names visible in earlier definitions as well.
        (
            "WITH first AS (SELECT * FROM later), later AS (SELECT * FROM base) "
            "SELECT * FROM first",
            1,
            1,
        ),
        # The nested CTE must not hide a physical c in a sibling/outer scope.
        (
            "SELECT * FROM (WITH c AS (SELECT * FROM base) SELECT * FROM c) AS x JOIN c ON 1 = 1",
            2,
            2,
        ),
        # Inner shadowing does not discard either definition's physical tables.
        (
            "WITH C AS (SELECT * FROM base) "
            "SELECT * FROM (WITH c AS (SELECT * FROM other) SELECT * FROM c) AS x "
            "JOIN C ON 1 = 1",
            2,
            2,
        ),
        (
            "WITH RECURSIVE seq(n) AS "
            "(SELECT 1 UNION ALL SELECT n + 1 FROM seq WHERE n < 3) SELECT * FROM seq",
            0,
            1,
        ),
        # Unused definitions are still part of the supplied SQL structure.
        ("WITH unused AS (SELECT * FROM base) SELECT 1", 1, 1),
    ],
)
def test_cte_lexical_scopes_and_definition_depth(sql, n_tables, depth):
    row = analyze(sql)
    assert row.parse_ok, row.parse_error
    assert row.n_tables == n_tables
    assert row.subquery_depth == depth


def test_physical_table_names_exclude_cte_aliases_but_keep_qualified_tables():
    sql = (
        "WITH chosen AS (SELECT * FROM main.People) "
        "SELECT * FROM chosen JOIN Orders ON chosen.id = Orders.person_id"
    )
    assert physical_tables(sql) == {("main", "people"), ("orders",)}
    with pytest.raises(ValueError, match="exactly one"):
        physical_tables("SELECT 1; SELECT 2")


@pytest.mark.parametrize(
    "sql, depth",
    [
        ("(SELECT * FROM t)", 0),
        ("SELECT * FROM t UNION SELECT * FROM u EXCEPT SELECT * FROM v", 0),
        ("SELECT * FROM (SELECT * FROM t UNION SELECT * FROM u) AS x", 1),
        ("SELECT * FROM (SELECT * FROM (SELECT * FROM t) AS x) AS y", 2),
        ("SELECT (SELECT MAX(value) FROM u) FROM t", 1),
        (
            "SELECT * FROM t WHERE EXISTS (SELECT 1 FROM u WHERE u.id IN (SELECT id FROM v))",
            2,
        ),
        (
            "WITH x AS (WITH y AS (SELECT * FROM t) SELECT * FROM y) SELECT * FROM x",
            2,
        ),
    ],
)
def test_nested_queries_and_set_branches_have_distinct_depth_rules(sql, depth):
    row = analyze(sql)
    assert row.parse_ok, row.parse_error
    assert row.subquery_depth == depth


def test_comments_and_string_keywords_are_not_structural_components():
    sql = (
        "SELECT 'WHERE JOIN; GROUP BY HAVING ORDER BY LIMIT DISTINCT UNION "
        "INTERSECT EXCEPT SUM(x)' AS message /* JOIN other */ FROM t; -- WHERE x = 1"
    )
    row = analyze(sql)
    assert row.parse_ok, row.parse_error
    assert row.token_count == 6
    assert not row[list(COMPONENTS)].any()
    assert row.n_tables == 1
    assert row.n_joins == 0
    assert row.subquery_depth == 0


def test_components_include_clauses_and_aggregates_in_nested_blocks():
    row = analyze(
        "SELECT DISTINCT SUM(a.value) FROM a JOIN b ON a.id = b.id "
        "WHERE a.value > 0 GROUP BY a.id HAVING SUM(a.value) > 1 "
        "ORDER BY a.id LIMIT 3"
    )
    assert row.parse_ok, row.parse_error
    expected = {"WHERE", "JOIN", "GROUP BY", "HAVING", "ORDER BY", "LIMIT", "DISTINCT", "AGGREGATE"}
    assert {label for label in COMPONENTS if row[label]} == expected
    nested = analyze("SELECT * FROM t WHERE id IN (SELECT MAX(id) FROM u GROUP BY name)")
    assert nested.parse_ok, nested.parse_error
    assert nested["AGGREGATE"]
    assert nested["GROUP BY"]


@pytest.mark.parametrize("operator", ["UNION", "INTERSECT", "EXCEPT"])
def test_set_operations_are_components_not_joins(operator):
    row = analyze(f"SELECT id FROM t {operator} SELECT id FROM u")
    assert row.parse_ok, row.parse_error
    assert row[operator]
    assert row.n_tables == 2
    assert row.n_joins == 0
    assert not row["JOIN"]
    assert row.subquery_depth == 0


def test_broken_sql_preserves_every_record_missing_labels_and_known_tokens():
    sql = "  SELECT * FROM  "
    records = [
        {
            "id": f"q{index}",
            "db_id": "example",
            "question": "English question?",
            "question_vi": "Câu hỏi?",
            "SQL": sql,
            "sql_class": label,
        }
        for index, label in enumerate([None, "", "  ", "  easy  "])
    ]
    frame = analyze_questions({"train": records, "dev": [records[0]]})
    assert len(frame) == 5
    assert frame["split"].tolist() == ["train"] * 4 + ["dev"]
    assert frame["id"].tolist() == ["q0", "q1", "q2", "q3", "q0"]
    assert frame["sql"].tolist() == [sql] * 5
    assert frame["question"].tolist() == ["English question?"] * 5
    assert "question_vi" not in frame
    assert frame["sql_class"].tolist() == ["Chưa có nhãn"] * 3 + ["easy", "Chưa có nhãn"]
    assert frame["sql_class_missing"].tolist() == [True, True, True, False, True]
    assert not frame["parse_ok"].any()
    assert frame["parse_error"].str.contains("ParseError").all()
    assert frame["token_count"].tolist() == [3] * 5
    assert frame[["n_tables", "n_joins", "subquery_depth", *COMPONENTS]].isna().all().all()
    for column in ["token_count", "n_tables", "n_joins", "subquery_depth"]:
        assert str(frame[column].dtype) == "Int64"
    for column in COMPONENTS:
        assert str(frame[column].dtype) == "boolean"


@pytest.mark.parametrize(
    "sql, tokens_known",
    [
        ("SELECT 'unterminated", False),
        ("SHOW TABLES", True),
        ("SELECT 1; SELECT 2", True),
        ("-- only a comment", True),
    ],
)
def test_unusable_or_unsupported_queries_have_diagnostics_not_zero_features(sql, tokens_known):
    row = analyze(sql)
    assert not row.parse_ok
    assert isinstance(row.parse_error, str) and row.parse_error
    assert pd.notna(row.token_count) == tokens_known
    assert row[["n_tables", "n_joins", "subquery_depth", *COMPONENTS]].isna().all()


def test_duplicate_queries_preserve_records_and_supplied_labels():
    records = [
        {"id": "a", "SQL": "SELECT 1", "sql_class": "easy", "question": "Which one?"},
        {"id": "b", "SQL": "SELECT 1", "sql_class": "hard", "question": "How many?"},
    ]
    frame = analyze_questions({"dev": records})
    assert frame["id"].tolist() == ["a", "b"]
    assert frame["sql_class"].tolist() == ["easy", "hard"]
    assert frame["question"].tolist() == ["Which one?", "How many?"]
    assert frame["parse_ok"].all()
    assert frame["parse_error"].isna().all()


def test_empty_input_retains_exported_schema_and_nullable_types():
    frame = analyze_questions({"dev": []})
    assert frame.empty
    assert tuple(frame.columns[-len(COMPONENTS) :]) == COMPONENTS
    assert str(frame["token_count"].dtype) == "Int64"
    assert str(frame["WHERE"].dtype) == "boolean"
    assert str(frame["parse_ok"].dtype) == "bool"


def test_comparison_does_not_clip_larger_second_split():
    plt = pytest.importorskip("matplotlib.pyplot")
    import sys
    from pathlib import Path

    plots_dir = Path(__file__).resolve().parents[1] / "notebooks/EDA/01_truoc_xu_ly/plots"
    sys.path.insert(0, str(plots_dir))
    from raw_plots import plot_table_counts

    frame = pd.DataFrame(
        {
            "split": ["train", "train", "dev", "dev"],
            "parse_ok": [True, True, True, True],
            "n_tables": [1, 2, 2, 2],
        }
    )
    figures = []
    plot_table_counts(
        frame,
        dataset="ViBIRD",
        palette={"blue_main": "#0F4D92", "green": "#8BCF8B"},
        finalize=lambda fig, name: figures.append(fig),
    )
    try:
        ax = figures[0].axes[1]
        assert max(bar.get_height() for bar in ax.patches) == 100
        assert ax.get_ylim()[1] > 100
    finally:
        plt.close(figures[0])
