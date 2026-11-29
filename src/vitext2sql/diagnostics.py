"""Diagnostics for execution feedback, design version 3.

Version 2 tells the model what happened (SQLite's error, "0 rows", "only NULL") plus
value and schema hints. Version 3 also says *why*, the way a compiler or a careful
reviewer would, from three kinds of evidence:

    static   the query's own text and AST (sqlglot): functions SQLite does not have,
             names with spaces left unquoted, joins without a condition
    dynamic  probe queries on the database: which join or filter removes every row,
             whether a denominator is 0, whether a division truncates, the query plan
    data     how the compared columns store their values (format, range, NULLs)

It also flags results that ran but look wrong ("suspect"): a single 0, or a filter on a
Vietnamese string the column does not store. Each check was kept only if it rarely
fires on correct answers (see notebooks/benchmark and report section 3.5).

The rules of `feedback.py` hold here too: the only inputs are the database and the
model's own query (never gold SQL), every probe is read-only and time-boxed, and the
result is a list of short evidence lines, never a corrected query.

Every outcome gets a code from CODES, so runs can count which diagnosis fired.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import sqlglot
from sqlglot import exp

from .executor import ExecResult, execute

PROBE_TIMEOUT = 5.0  # seconds per probe query
MAX_CONDITIONS = 8  # WHERE conjuncts tested one by one
BIG_TABLE = 100_000  # rows; full scans of smaller tables are not worth mentioning

# Every diagnosis code, by the execution status it explains. The report's table of
# states is this dictionary.
CODES = {
    "error": {
        "unknown_column": "SQLite: no such column",
        "unknown_table": "SQLite: no such table",
        "ambiguous_column": "SQLite: ambiguous column name",
        "unknown_function": "a function from another SQL dialect (YEAR, CONCAT, ...)",
        "unquoted_name": "a table/column name with spaces or symbols written without quotes",
        "dialect_syntax": "syntax from another dialect (TOP, ILIKE, ::, INTERVAL, EXTRACT)",
        "aggregate_misuse": "an aggregate in WHERE or nested in another aggregate",
        "no_sql": "the reply contains no SQL query",
        "syntax": "another syntax error",
        "other": "another error",
    },
    "timeout": {
        "cross_join": "tables combined without a join condition",
        "correlated_subquery": "a subquery re-run for every row",
        "full_scan": "full scans of large tables",
        "slow": "no specific cause found",
    },
    "empty": {
        "empty_table": "a table the query reads has no rows",
        "join_empty": "a join leaves no rows (keys do not match)",
        "filter_empty": "one WHERE condition matches no row",
        "filters_conflict": "each condition matches rows, but not all together",
        "having_empty": "HAVING removes every group",
        "empty_other": "rows exist before the final step (subquery, LIMIT/OFFSET, ...)",
    },
    "null": {
        "aggregate_empty": "an aggregate over no rows",
        "divide_by_zero": "a division by 0 (SQLite returns NULL)",
        "null_column": "the selected column is NULL in the matching rows",
        "null_other": "no specific cause found",
    },
    "suspect": {
        "zero_result": "the result is a single 0",
        "vi_literal": "a filter on a Vietnamese string the column does not store",
        "int_division": "an integer division truncates the result",
    },
}
SUSPECTS = tuple(CODES["suspect"])

# Functions models borrow from MySQL, SQL Server or PostgreSQL, with the SQLite form.
SQLITE_EQUIVALENT = {
    "YEAR": "STRFTIME('%Y', x) (returns text such as '1980')",
    "MONTH": "STRFTIME('%m', x) (returns text such as '05')",
    "DAY": "STRFTIME('%d', x)",
    "HOUR": "STRFTIME('%H', x)",
    "MINUTE": "STRFTIME('%M', x)",
    "DAYOFWEEK": "STRFTIME('%w', x) (0 = Sunday)",
    "WEEKDAY": "STRFTIME('%w', x) (0 = Sunday)",
    "DATEDIFF": "JULIANDAY(a) - JULIANDAY(b) (in days)",
    "TIMESTAMPDIFF": "JULIANDAY(a) - JULIANDAY(b) (in days; divide for other units)",
    "DATE_FORMAT": "STRFTIME(format, x)",
    "TO_CHAR": "STRFTIME(format, x)",
    "STR_TO_DATE": "DATE(x) (SQLite stores dates as text 'YYYY-MM-DD')",
    "TO_DATE": "DATE(x) (SQLite stores dates as text 'YYYY-MM-DD')",
    "NOW": "DATETIME('now')",
    "CURDATE": "DATE('now')",
    "GETDATE": "DATETIME('now')",
    "CONCAT": "a || b",
    "CONCAT_WS": "a || sep || b",
    "LEN": "LENGTH(x)",
    "CHAR_LENGTH": "LENGTH(x)",
    "ISNULL": "IFNULL(x, y)",
    "NVL": "IFNULL(x, y)",
    "LOCATE": "INSTR(text, part)",
    "POSITION": "INSTR(text, part)",
    "CHARINDEX": "INSTR(text, part)",
    "LEFT": "SUBSTR(x, 1, n)",
    "RIGHT": "SUBSTR(x, -n)",
    "TRUNCATE": "CAST(x AS INTEGER)",
    "STDDEV": "SQRT(AVG(x * x) - AVG(x) * AVG(x))",
    "MEDIAN": "ORDER BY x LIMIT 1 OFFSET (COUNT(*) - 1) / 2 in a subquery",
    "IF": "CASE WHEN cond THEN a ELSE b END (or IIF(cond, a, b))",
    "GROUP_CONCAT_WS": "GROUP_CONCAT(x, sep)",
    "STRING_AGG": "GROUP_CONCAT(x, sep)",
}
DIALECT_SYNTAX = (
    (
        re.compile(r"\bSELECT\s+(?:DISTINCT\s+)?TOP\s+\d", re.I),
        "SQLite has no TOP n: use LIMIT n at the end.",
    ),
    (
        re.compile(r"\bILIKE\b", re.I),
        "SQLite has no ILIKE: LIKE is already case-insensitive for ASCII.",
    ),
    (re.compile(r"::\s*\w+"), "SQLite has no :: casts: use CAST(x AS type)."),
    (
        re.compile(r"\bINTERVAL\b", re.I),
        "SQLite has no INTERVAL: use DATE(x, '+1 day') or JULIANDAY arithmetic.",
    ),
    (
        re.compile(r"\bEXTRACT\s*\(", re.I),
        "SQLite has no EXTRACT: use STRFTIME('%Y', x) and similar.",
    ),
)
_NO_FUNCTION = re.compile(r"no such function: (\w+)", re.I)
_NEAR = re.compile(r'near "([^"]*)": syntax error', re.I)
_VI_LETTERS = re.compile(r"[ăâđêôơưàảãạằẳẵặầẩẫậèẻẽẹềểễệìỉĩịòỏõọồổỗộờởỡợùủũụừửữựỳỷỹỵấắếốớứ]", re.I)


@dataclass
class Diagnosis:
    code: str  # a key of CODES[status]
    lines: list[str] = field(default_factory=list)  # evidence shown to the model


def _sql(node: exp.Expression) -> str:
    return node.sql(dialect="sqlite")


def _probe(db_path: Path, sql: str) -> ExecResult:
    return execute(db_path, sql, timeout=PROBE_TIMEOUT, max_rows=1000)


def _has_rows(db_path: Path, sql: str) -> bool | None:
    """True/False, or None when the probe itself failed or timed out."""
    res = _probe(db_path, sql)
    return bool(res.rows) if res.ok else None


def _parse(sql: str) -> exp.Select | None:
    """The query as one plain SELECT, or None (unparsable, UNION, several statements)."""
    try:
        tree = sqlglot.parse(sql, read="sqlite")
    except sqlglot.errors.SqlglotError:
        return None
    if len(tree) != 1 or not isinstance(tree[0], exp.Select):
        return None
    return tree[0]


def _quote(name: str) -> str:
    return "`" + name.replace("`", "``") + "`"


@dataclass(frozen=True)
class _Schema:
    tables: dict[str, str]  # lower(name) -> name
    columns: dict[str, list[str]]  # table -> column names
    foreign_keys: dict[str, list[tuple[str, str, str]]]  # table -> (column, table, column)


_SCHEMAS: dict[Path, _Schema] = {}


def _schema(db_path: Path) -> _Schema:
    if db_path not in _SCHEMAS:
        names = (
            execute(
                db_path,
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'",
            ).rows
            or []
        )
        tables, columns, fks = {}, {}, {}
        for (name,) in names:
            tables[name.lower()] = name
            q = '"' + name.replace('"', '""') + '"'
            columns[name] = [r[1] for r in execute(db_path, f"PRAGMA table_info({q})").rows or []]
            fks[name] = [
                (r[3], r[2], r[4])
                for r in execute(db_path, f"PRAGMA foreign_key_list({q})").rows or []
            ]
        _SCHEMAS[db_path] = _Schema(tables, columns, fks)
    return _SCHEMAS[db_path]


def _row_count(db_path: Path, table: str) -> int | None:
    res = _probe(db_path, f"SELECT MAX(rowid) FROM {_quote(table)}")  # fast estimate
    return res.rows[0][0] if res.ok and res.rows else None


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


def _unquoted_names(db_path: Path, sql: str) -> list[str]:
    """Names with spaces or symbols that appear in the query without quotes."""
    schema = _schema(db_path)
    names = set(schema.tables.values()) | {c for cols in schema.columns.values() for c in cols}
    out = []
    for name in sorted(names, key=len, reverse=True):
        if re.fullmatch(r"\w+", name):
            continue
        for m in re.finditer(re.escape(name), sql, re.I):
            before = sql[m.start() - 1] if m.start() else " "
            if before not in "`\"['":
                out.append(name)
                break
    return out


def diagnose_error(db_path: Path, sql: str | None, error: str) -> Diagnosis:
    if not sql:
        return Diagnosis("no_sql")
    message = error.split(": ", 1)[1] if ": " in error else error
    lower = message.lower()
    if lower.startswith("no such column"):
        return Diagnosis("unknown_column")  # schema_hints explains it
    if lower.startswith("no such table"):
        return Diagnosis("unknown_table")
    if lower.startswith("ambiguous column"):
        return Diagnosis("ambiguous_column")
    if m := _NO_FUNCTION.search(message):
        name = m.group(1).upper()
        if name in SQLITE_EQUIVALENT:
            return Diagnosis(
                "unknown_function",
                [f"- SQLite has no function {name}. Use {SQLITE_EQUIVALENT[name]} instead."],
            )
        return Diagnosis("unknown_function", [f"- SQLite has no function {name}."])
    if "misuse of aggregate" in lower:
        return Diagnosis(
            "aggregate_misuse",
            [
                "- An aggregate (COUNT, SUM, AVG, MIN, MAX) cannot appear in WHERE or inside "
                "another aggregate. Filter groups with HAVING, compare with a subquery, or "
                "use ORDER BY ... LIMIT 1 for the largest or smallest row."
            ],
        )
    if "syntax error" in lower or "incomplete input" in lower:
        names = _unquoted_names(db_path, sql)
        if names:
            return Diagnosis(
                "unquoted_name",
                [
                    f"- The name {_quote(n)} contains spaces or symbols: write it in backticks "
                    f"exactly as {_quote(n)}."
                    for n in names[:3]
                ],
            )
        lines = [text for pattern, text in DIALECT_SYNTAX if pattern.search(sql)]
        if lines:
            return Diagnosis("dialect_syntax", [f"- {line}" for line in lines])
        return Diagnosis("syntax")
    return Diagnosis("other")


# --------------------------------------------------------------------------
# Probes on the FROM/JOIN/WHERE part of a query
# --------------------------------------------------------------------------


def _base(select: exp.Select, conditions: list[exp.Expression] | None, joins: int | None = None):
    """SELECT 1 FROM <from> <first `joins` joins> WHERE <conditions> LIMIT 1."""
    probe = exp.select("1").from_(select.args["from_"].this.copy())
    for join in (select.args.get("joins") or [])[:joins]:
        probe = probe.join(join.copy())
    if conditions:
        probe = probe.where(exp.and_(*[c.copy() for c in conditions]))
    return _sql(probe.limit(1))


def _conjuncts(select: exp.Select) -> list[exp.Expression]:
    where = select.args.get("where")
    if not where:
        return []
    cond = where.this
    return list(cond.flatten()) if isinstance(cond, exp.And) else [cond]


def _table_of(node: exp.Expression) -> str | None:
    table = node if isinstance(node, exp.Table) else node.find(exp.Table)
    return table.name if table else None


def _join_keys(schema: _Schema, a: str, b: str) -> list[str]:
    """Foreign keys between tables a and b, as 'a.x = b.y'."""
    out = []
    for left, right in ((a, b), (b, a)):
        for column, target, target_col in schema.foreign_keys.get(left, []):
            if target.lower() == right.lower():
                out.append(f"{left}.{column} = {right}.{target_col or column}")
    return out


def _resolve_table(db_path: Path, select: exp.Select, column: exp.Column) -> str | None:
    """The table a column reference belongs to, through aliases; None if unclear."""
    schema = _schema(db_path)
    aliases = {}
    for table in select.find_all(exp.Table):
        name = schema.tables.get(table.name.lower())
        if name:
            aliases[(table.alias or table.name).lower()] = name
    if column.table:
        return aliases.get(column.table.lower())
    holders = {
        t
        for t in aliases.values()
        if column.name.lower() in (c.lower() for c in schema.columns.get(t, []))
    }
    return holders.pop() if len(holders) == 1 else None


def _column_profile(db_path: Path, select: exp.Select, cond: exp.Expression) -> str | None:
    """How the column compared in `cond` stores its values (range or format)."""
    column = cond.find(exp.Column)
    if column is None or isinstance(cond, exp.Or):
        return None
    table = _resolve_table(db_path, select, column)
    if table is None:
        return None
    t, c = _quote(table), _quote(column.name)
    res = _probe(
        db_path,
        f"SELECT MIN({c}), MAX({c}), COUNT({c}), COUNT(*), "
        f"(SELECT {c} FROM {t} WHERE {c} IS NOT NULL LIMIT 1) FROM {t}",
    )
    if not res.ok or not res.rows:
        return None
    low, high, filled, total, sample = res.rows[0]
    if not filled:
        return f"{table}.{column.name} is NULL in all {total} rows."
    if isinstance(sample, str) and not isinstance(low, (int, float)):
        return f"{table}.{column.name} stores text such as {sample!r} (from {low!r} to {high!r})."
    return f"{table}.{column.name} ranges from {low} to {high}."


def explain_empty(db_path: Path, sql: str) -> Diagnosis | None:
    """Which join or filter removes every row. None if the query cannot be probed."""
    select = _parse(sql)
    if select is None or not select.args.get("from_"):
        return None
    schema = _schema(db_path)
    joins = select.args.get("joins") or []

    for table in [select.args["from_"].this, *[j.this for j in joins]]:
        name = schema.tables.get((_table_of(table) or "").lower())
        if name and _has_rows(db_path, f"SELECT 1 FROM {_quote(name)} LIMIT 1") is False:
            return Diagnosis("empty_table", [f"- Table {name} has no rows at all."])

    if _has_rows(db_path, _base(select, None)) is False:
        for k in range(1, len(joins) + 1):
            if _has_rows(db_path, _base(select, None, joins=k)) is False:
                join = joins[k - 1]
                on = join.args.get("on")
                left = _table_of(select.args["from_"].this) or "?"
                right = _table_of(join.this) or "?"
                line = (
                    f"- After joining {right}"
                    + (f" ON {_sql(on)}" if on else "")
                    + " no rows are left."
                )
                keys = _join_keys(schema, left, right) if left != "?" else []
                if keys:
                    line += " The foreign keys between these tables are: " + "; ".join(keys) + "."
                return Diagnosis("join_empty", [line])
        return None

    conditions = _conjuncts(select)[:MAX_CONDITIONS]
    if conditions and _has_rows(db_path, _base(select, conditions)) is False:
        lines = []
        for cond in conditions:
            if _has_rows(db_path, _base(select, [cond])) is False:
                line = f"- The condition {_sql(cond)} alone matches no row."
                # String comparisons are explained by the value hints; describe the rest.
                has_string = any(lit.is_string for lit in cond.find_all(exp.Literal))
                profile = None if has_string else _column_profile(db_path, select, cond)
                lines.append(line + (f" {profile}" if profile else ""))
        if lines:
            return Diagnosis("filter_empty", lines)
        kept = []
        for cond in conditions:
            if _has_rows(db_path, _base(select, kept + [cond])) is False:
                return Diagnosis(
                    "filters_conflict",
                    [
                        f"- Each condition matches some rows, but none is left once "
                        f"{_sql(cond)} is added to {' AND '.join(_sql(c) for c in kept)}."
                    ],
                )
            kept.append(cond)
        return None

    if select.args.get("having"):
        return Diagnosis(
            "having_empty",
            [
                f"- Rows match the FROM/WHERE part, but HAVING {_sql(select.args['having'].this)} "
                "removes every group."
            ],
        )
    return Diagnosis(
        "empty_other",
        ["- Rows match the FROM/WHERE part of the query; the rest of the query removes them."],
    )


# --------------------------------------------------------------------------
# NULL results, timeouts, suspicious results
# --------------------------------------------------------------------------


def _with_projection(select: exp.Select, expressions: list[exp.Expression]) -> str:
    probe = select.copy()
    probe.set("expressions", [e.copy() for e in expressions])
    probe.set("distinct", None)
    return _sql(probe)


def _divisions(select: exp.Select) -> list[exp.Div]:
    return [d for e in select.expressions for d in e.find_all(exp.Div)]


def explain_null(db_path: Path, sql: str) -> Diagnosis | None:
    select = _parse(sql)
    if select is None or not select.args.get("from_"):
        return None
    conditions = _conjuncts(select)
    has_aggregate = any(e.find(exp.AggFunc) for e in select.expressions)
    if has_aggregate and _has_rows(db_path, _base(select, conditions)) is False:
        why = explain_empty(db_path, sql)
        lines = ["- The aggregate runs over no rows: the FROM/WHERE part matches nothing."]
        return Diagnosis("aggregate_empty", lines + (why.lines if why else []))
    for div in _divisions(select):
        res = _probe(db_path, _with_projection(select, [div.expression]))
        if res.ok and res.rows and all(r[0] in (0, None) for r in res.rows):
            return Diagnosis(
                "divide_by_zero",
                [
                    f"- The denominator {_sql(div.expression)} is 0 or NULL, and SQLite returns "
                    "NULL for a division by 0."
                ],
            )
    lines = []
    for e in select.expressions:
        column = e.unalias() if isinstance(e, exp.Alias) else e
        if not isinstance(column, exp.Column):
            continue
        table = _resolve_table(db_path, select, column)
        if table is None:
            continue
        c = _quote(column.name)
        res = _probe(db_path, f"SELECT COUNT({c}), COUNT(*) FROM {_quote(table)}")
        if res.ok and res.rows:
            filled, total = res.rows[0]
            where = (
                "in every row of the table"
                if not filled
                else (f"in the rows the query selects (it has a value in {filled} of {total} rows)")
            )
            lines.append(f"- {table}.{column.name} is NULL {where}.")
    if lines:
        return Diagnosis("null_column", lines)
    return Diagnosis("null_other")


def explain_timeout(db_path: Path, sql: str) -> Diagnosis:
    select = _parse(sql)
    if select is not None:
        lonely = [
            _table_of(j.this)
            for j in select.args.get("joins") or []
            if not j.args.get("on") and not j.args.get("using")
        ]
        if lonely and not any(c.find(exp.EQ) for c in _conjuncts(select)):
            return Diagnosis(
                "cross_join",
                [
                    f"- {', '.join(t or '?' for t in lonely)} "
                    f"{'is' if len(lonely) == 1 else 'are'} joined without a join condition, "
                    "so every row is paired with every row of the other tables. Add ON ... ."
                ],
            )
    plan = execute(db_path, "EXPLAIN QUERY PLAN " + sql, timeout=PROBE_TIMEOUT)
    details = [row[-1] for row in plan.rows or []] if plan.ok else []
    if any("CORRELATED" in d for d in details):
        return Diagnosis(
            "correlated_subquery",
            [
                "- A correlated subquery runs again for every row of the outer query: "
                "rewrite it as a JOIN with GROUP BY, or compute it once in a subquery."
            ],
        )
    big = []
    for d in details:
        m = re.match(r"SCAN (\w+)", d)
        if m and "INDEX" not in d:
            name = _schema(db_path).tables.get(m.group(1).lower())
            n = _row_count(db_path, name) if name else None
            if n and n >= BIG_TABLE:
                big.append(f"{name} ({n:,} rows)")
    if len(big) > 1:
        return Diagnosis(
            "full_scan",
            [
                "- The plan reads these large tables in full, one inside the other: "
                f"{', '.join(big)}. Filter them first or join on indexed key columns."
            ],
        )
    return Diagnosis("slow")


def _string_literals(select: exp.Select) -> list[str]:
    return [lit.this for lit in select.find_all(exp.Literal) if lit.is_string]


def suspicions(
    db_path: Path, sql: str, res: ExecResult, checks: tuple[str, ...], value_hints
) -> Diagnosis | None:
    """The first enabled suspect check that fires on a query that ran and returned rows.

    `value_hints` is feedback.value_hints (passed in to avoid an import cycle).
    """
    select = _parse(sql)
    rows = res.rows or []
    if "zero_result" in checks and len(rows) == 1 and len(rows[0]) == 1 and rows[0][0] in (0, 0.0):
        lines = [
            "- The result is a single 0. If the question expects a non-zero count or "
            "total, a filter or join probably does not match the stored data."
        ]
        why = explain_empty(db_path, sql)  # a COUNT or SUM of 0 often counts no rows
        if why and why.code in ("empty_table", "join_empty", "filter_empty", "filters_conflict"):
            lines += why.lines
        return Diagnosis("zero_result", lines + value_hints(db_path, sql))
    if "vi_literal" in checks and select is not None:
        if any(_VI_LETTERS.search(s) for s in _string_literals(select)):
            hints = [
                h
                for h in value_hints(db_path, sql)
                if _VI_LETTERS.search(h.split(" has no value ")[-1])
            ]
            if hints:
                return Diagnosis(
                    "vi_literal",
                    [
                        "- The query compares a column with a Vietnamese string, but the column "
                        "stores its values in the original language."
                    ]
                    + hints,
                )
    if "int_division" in checks and select is not None:
        for div in _divisions(select):
            probe = _probe(db_path, _with_projection(select, [div.this, div.expression]))
            for num, den in (probe.rows or [])[:20] if probe.ok else []:
                if isinstance(num, int) and isinstance(den, int) and den and num % den:
                    return Diagnosis(
                        "int_division",
                        [
                            f"- {_sql(div)} divides two integers ({num} / {den}), and SQLite then "
                            f"truncates the result to {num // den}. Write CAST(... AS REAL) for a "
                            "fractional result."
                        ],
                    )
    return None
