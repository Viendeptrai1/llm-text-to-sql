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


def schema_block(
    ex: Example, sample_rows: int = 0, *, descriptions: ColumnDescriptionIndex | None = None
) -> str:
    parts = [f"Database schema:\n{schema_text(ex.db_path, sample_rows)}"]
    if descriptions is not None:
        lines = select_column_descriptions(ex, descriptions)
        if lines:
            parts.append("\n".join([HEADING, *lines]))
    return "\n\n".join(parts)


def task_block(ex: Example, *, descriptions: ColumnDescriptionIndex | None = None) -> str:
    if descriptions is not None and not ex.evidence:
        facts = select_grounded_evidence(ex, descriptions)
        if facts:
            ex = replace(ex, evidence=" ".join(fact.text for fact in facts))
    missing = (
        "Không có thông tin." if ex.meta.get("evidence_source") == "missing" else "Not provided."
    )
    return "\n\n".join(
        [f"External knowledge: {ex.evidence or missing}", f"Question: {ex.question}"]
    )


def question_block(
    ex: Example, sample_rows: int = 0, *, descriptions: ColumnDescriptionIndex | None = None
) -> str:
    if descriptions is not None and not ex.evidence:
        facts = select_grounded_evidence(ex, descriptions)
        if facts:
            ex = replace(ex, evidence=" ".join(fact.text for fact in facts))
    return f"{schema_block(ex, sample_rows, descriptions=descriptions)}\n\n{task_block(ex)}"


def zero_shot_messages(
    ex: Example, sample_rows: int = 0, *, descriptions: ColumnDescriptionIndex | None = None
) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question_block(ex, sample_rows, descriptions=descriptions)},
    ]


def shot_block(shot: Example) -> str:
    """One solved example: question (+ external knowledge) and its SQL, no schema."""
    parts = [f"Question: {shot.question}"]
    if shot.evidence:
        parts.append(f"External knowledge: {shot.evidence}")
    parts.append(f"SQL: {' '.join(shot.gold_sql.split())}")
    return "\n".join(parts)


def few_shot_messages(
    ex: Example,
    shots: list[Example],
    sample_rows: int = 0,
    *,
    descriptions: ColumnDescriptionIndex | None = None,
) -> list[dict]:
    """Zero-shot prompt with solved examples from other databases between the schema
    and the task.

    Same system message, schema and task block as zero-shot, so the two differ only
    by the examples; with no shots this is exactly zero_shot_messages. The schema stays
    first so that questions on the same database share a prompt prefix (vLLM prefix
    caching): with the examples in front, every prompt was computed from scratch.
    """
    if not shots:
        return zero_shot_messages(ex, sample_rows, descriptions=descriptions)
    if descriptions is not None and not ex.evidence:
        facts = select_grounded_evidence(ex, descriptions)
        if facts:
            ex = replace(ex, evidence=" ".join(fact.text for fact in facts))
    examples = "\n\n".join(shot_block(s) for s in shots)
    content = (
        f"{schema_block(ex, sample_rows, descriptions=descriptions)}\n\n"
        "Examples of questions and their SQL queries, on other databases:\n\n"
        f"{examples}\n\n"
        "Now write the query for the database above.\n\n"
        f"{task_block(ex)}"
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": content}]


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
