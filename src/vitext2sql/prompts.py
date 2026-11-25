"""Prompt construction and SQL extraction, shared by all methods."""

from __future__ import annotations

import re
from dataclasses import replace

from .column_descriptions import (
    HEADING,
    ColumnDescriptionIndex,
    select_column_descriptions,
    select_grounded_evidence,
)
from .data import Example
from .schema import schema_text

SYSTEM = (
    "You are an expert in SQLite. Given a database schema and a question, "
    "write one SQLite query that answers the question. "
    "Table names, column names and stored values are in their original language, "
    "so use them exactly as they appear in the schema. "
    "Return only the SQL query inside a ```sql code block."
)


def question_block(
    ex: Example, sample_rows: int = 0, *, descriptions: ColumnDescriptionIndex | None = None
) -> str:
    if descriptions is not None and not ex.evidence:
        facts = select_grounded_evidence(ex, descriptions)
        if facts:
            ex = replace(ex, evidence=" ".join(fact.text for fact in facts))
    parts = [f"Database schema:\n{schema_text(ex.db_path, sample_rows)}"]
    if descriptions is not None:
        lines = select_column_descriptions(ex, descriptions)
        if lines:
            parts.append("\n".join([HEADING, *lines]))
    missing = (
        "Không có thông tin." if ex.meta.get("evidence_source") == "missing" else "Not provided."
    )
    parts.append(f"External knowledge: {ex.evidence or missing}")
    parts.append(f"Question: {ex.question}")
    return "\n\n".join(parts)


def zero_shot_messages(
    ex: Example, sample_rows: int = 0, *, descriptions: ColumnDescriptionIndex | None = None
) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question_block(ex, sample_rows, descriptions=descriptions)},
    ]


# Longest tag first: with "sql|sqlite" a ```sqlite fence would match "sql" and
# leave "ite" at the start of the query.
_FENCE = re.compile(r"```(?:sqlite|sql)?[ \t]*\n?(.*?)```", re.DOTALL | re.IGNORECASE)
_START = re.compile(r"\b(WITH|SELECT)\b", re.IGNORECASE)


def extract_sql(text: str) -> str:
    """Pull one SQL statement out of a model reply.

    Takes the last fenced block if there is one (models often restate a
    corrected query at the end), otherwise everything from the first
    SELECT/WITH. Returns "" when nothing SQL-like is found.
    """
    blocks = _FENCE.findall(text)
    if blocks:
        sql = blocks[-1]
    else:
        m = _START.search(text)
        sql = text[m.start() :] if m else ""
        sql = sql.split("```")[0]  # an unclosed fence at the end
    sql = sql.strip()
    # sqlite3 runs one statement at a time: keep the first one.
    sql = sql.split(";")[0].strip() if ";" in sql else sql
    return " ".join(sql.split())
