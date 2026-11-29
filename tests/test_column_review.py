"""SQL column lineage is for post-hoc auditing, not for prompt construction."""

import pytest

pytest.importorskip("pandas")
pytest.importorskip("sqlglot")

from sqlglot.errors import SqlglotError  # noqa: E402

from vitext2sql.preparation.column_review import physical_columns  # noqa: E402


def test_physical_columns_resolve_aliases_ctes_joins_and_wildcards():
    schema = {
        "customers": {"id": "TEXT", "name": "TEXT"},
        "orders": {"id": "TEXT", "customer_id": "TEXT"},
    }
    query = (
        "WITH recent AS (SELECT customer_id FROM orders WHERE id > 10) "
        "SELECT customers.name FROM customers JOIN recent ON customers.id = recent.customer_id"
    )
    assert physical_columns(query, schema) == {
        ("orders", "customer_id"),
        ("orders", "id"),
        ("customers", "id"),
        ("customers", "name"),
    }
    assert physical_columns("SELECT customers.* FROM customers", schema) == {
        ("customers", "id"),
        ("customers", "name"),
    }
    assert physical_columns("SELECT COUNT(*) FROM customers", schema) == set()


def test_physical_columns_refuse_ambiguous_or_multiple_queries():
    schema = {"customers": {"id": "TEXT"}, "orders": {"id": "TEXT"}}
    with pytest.raises(SqlglotError):
        physical_columns("SELECT id FROM customers JOIN orders ON customers.id = orders.id", schema)
    with pytest.raises(ValueError, match="exactly one"):
        physical_columns("SELECT 1; SELECT 2", schema)
