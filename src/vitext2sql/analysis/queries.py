"""Analysis-only question/SQL metrics for the ViBIRD EDA notebook.

Public API: ``COMPONENTS`` fixes the ordered nullable-boolean feature columns;
``analyze_questions(questions_by_split)`` returns one row per input record.
SQL is retained verbatim and never executed, repaired, or used to infer class labels.
Token counts are SQLite SQLGlot lexer tokens, excluding comments and semicolons,
not LLM tokens. Structural features describe the entire parsed query, including CTE
bodies and all set-operation branches. Parse success is not SQLite schema validation.

Physical tables are distinct case-insensitive tuples of explicit catalog/schema/name
parts; aliases and in-scope CTE references are excluded. Explicit qualifications are
preserved: without a database connection, ``t`` and ``main.t`` cannot be reconciled.
Depth is the maximum query-block nesting: the outer query is zero, a CTE definition
or nested query (including EXISTS) adds one, and UNION/INTERSECT/EXCEPT branches add
none. Referencing a CTE does not add depth; its definition contributes even if unused.
Failures retain their input rows and diagnostics, with nullable structural features.
"""

from functools import lru_cache

import pandas as pd
from sqlglot import Dialect, ErrorLevel, exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.scope import ScopeType, traverse_scope
from sqlglot.tokens import TokenType

__all__ = ["COMPONENTS", "analyze_questions", "physical_tables"]

COMPONENTS: tuple[str, ...] = (
    "WHERE",
    "JOIN",
    "GROUP BY",
    "HAVING",
    "ORDER BY",
    "LIMIT",
    "DISTINCT",
    "UNION",
    "INTERSECT",
    "EXCEPT",
    "AGGREGATE",
)

_COMPONENT_TYPES = (
    exp.Where,
    exp.Join,
    exp.Group,
    exp.Having,
    exp.Order,
    exp.Limit,
    exp.Distinct,
    exp.Union,
    exp.Intersect,
    exp.Except,
    exp.AggFunc,
)
_INTEGER_COLUMNS = ("token_count", "n_tables", "n_joins", "subquery_depth")
_COLUMNS = (
    "split",
    "id",
    "db_id",
    "question",
    "sql",
    "sql_class",
    "sql_class_missing",
    "parse_ok",
    "parse_error",
    *_INTEGER_COLUMNS,
    *COMPONENTS,
)
_SQLITE = Dialect.get_or_raise("sqlite")


def _physical_tables(tree: exp.Expression) -> set[tuple[str, ...]]:
    """Resolve lexical WITH scopes, including SQLite forward/recursive CTE names."""
    tables: set[tuple[str, ...]] = set()
    stack = [(tree, frozenset())]
    while stack:
        node, cte_names = stack.pop()
        with_clause = node.args.get("with_")
        if with_clause is not None:
            # A WITH namespace belongs only to this query and its descendants, not
            # siblings. SQLite permits references to later CTE definitions as well.
            cte_names = cte_names.union(cte.alias.casefold() for cte in with_clause.expressions)
        if isinstance(node, exp.Table) and isinstance(node.this, exp.Identifier):
            qualified = node.args.get("db") is not None or node.args.get("catalog") is not None
            if qualified or node.name.casefold() not in cte_names:
                tables.add(tuple(part.name.casefold() for part in node.parts))
        stack.extend((child, cte_names) for child in node.iter_expressions())
    return tables


def _parse_statement(tokens, sql: str) -> exp.Expression:
    statements = [
        statement
        for statement in _SQLITE.parser(error_level=ErrorLevel.RAISE).parse(tokens, sql)
        if statement is not None and not isinstance(statement, exp.Semicolon)
    ]
    if len(statements) != 1:
        raise ValueError("Expected exactly one SQL query statement")
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.SetOperation, exp.Subquery, exp.Values)):
        raise ValueError(f"Unsupported query expression: {type(tree).__name__}")
    if tree.find(exp.Command) is not None:
        raise ValueError("Unsupported SQLGlot Command fallback in query")
    return tree


def physical_tables(sql: str) -> set[tuple[str, ...]]:
    """Return physical table names with CTEs excluded; raise if SQL cannot be analysed."""
    return _physical_tables(_parse_statement(_SQLITE.tokenize(sql), sql))


def _subquery_depth(tree: exp.Expression) -> int:
    """Use query scopes so EXISTS counts even without an AST Subquery wrapper."""
    boundaries = {ScopeType.CTE, ScopeType.SUBQUERY, ScopeType.DERIVED_TABLE}
    maximum = 0
    for scope in traverse_scope(tree.unnest()):
        depth = 0
        while scope.parent is not None:
            depth += scope.scope_type in boundaries
            scope = scope.parent
        maximum = max(maximum, depth)
    return maximum


@lru_cache(maxsize=32768)
def _sql_metrics(sql: str) -> dict:
    """Cache only derived metrics by exact SQL, leaving input records independent."""
    metrics = {
        "parse_ok": False,
        "parse_error": None,
        **dict.fromkeys(_INTEGER_COLUMNS),
        **dict.fromkeys(COMPONENTS),
    }
    try:
        tokens = _SQLITE.tokenize(sql)
        # SQLGlot attaches comments to tokens rather than emitting comment tokens.
        metrics["token_count"] = sum(token.token_type != TokenType.SEMICOLON for token in tokens)
        tree = _parse_statement(tokens, sql)
        # Compute everything before updating: any failure leaves all structural
        # metrics missing, never a misleading partly successful feature vector.
        structure = {
            "n_tables": len(_physical_tables(tree)),
            "n_joins": sum(1 for _ in tree.find_all(exp.Join)),
            "subquery_depth": _subquery_depth(tree),
            **{
                label: tree.find(node_type) is not None
                for label, node_type in zip(COMPONENTS, _COMPONENT_TYPES, strict=True)
            },
        }
    except (SqlglotError, ValueError, RecursionError) as error:
        metrics["parse_error"] = f"{type(error).__name__}: {error}"
    else:
        metrics.update(structure)
        metrics["parse_ok"] = True
    return metrics


def analyze_questions(questions_by_split: dict[str, list[dict]]) -> pd.DataFrame:
    """Return the per-record EDA frame, preserving split and record order.

    Metadata columns are split/id/db_id/question/sql/sql_class, plus
    sql_class_missing, parse_ok and parse_error. Empty/null class labels become
    'Chưa có nhãn'; nonempty supplied labels are trimmed, never inferred. Numeric
    metrics use pandas Int64 and COMPONENTS use nullable boolean, including for an
    empty input. On parse failure token_count survives if lexing succeeded, while
    n_tables/n_joins/subquery_depth and every component are NA. No rows are deduped.
    """
    rows = []
    for split, questions in questions_by_split.items():
        for question in questions:
            sql = question.get("SQL", "")
            supplied_class = question.get("sql_class")
            label = "" if pd.isna(supplied_class) else str(supplied_class).strip()
            rows.append(
                {
                    "split": split,
                    "id": question.get("id"),
                    "db_id": question.get("db_id"),
                    "question": question.get("question", ""),
                    "sql": sql,
                    "sql_class": label or "Chưa có nhãn",
                    "sql_class_missing": not label,
                    **_sql_metrics(sql),
                }
            )
    frame = pd.DataFrame(rows, columns=_COLUMNS, dtype=object)
    return frame.astype(
        {
            **dict.fromkeys(_INTEGER_COLUMNS, "Int64"),
            **dict.fromkeys(COMPONENTS, "boolean"),
            "sql_class_missing": "bool",
            "parse_ok": "bool",
        }
    )
