"""Prompt construction and SQL extraction, shared by all methods."""

from __future__ import annotations

import re

from .data import Example
from .schema import schema_text

SYSTEM = (
    "You are an expert in SQLite. Given a database schema and a question, "
    "write one SQLite query that answers the question. The question may be in Vietnamese; "
    "table names, column names and stored values are in their original language, "
    "so use them exactly as they appear in the schema. "
    "Return only the SQL query inside a ```sql code block."
)


def question_block(ex: Example, sample_rows: int = 0) -> str:
    parts = [f"Database schema:\n{schema_text(ex.db_path, sample_rows)}"]
    if ex.evidence:
        parts.append(f"External knowledge: {ex.evidence}")
    parts.append(f"Question: {ex.question}")
    return "\n\n".join(parts)


def zero_shot_messages(ex: Example, sample_rows: int = 0) -> list[dict]:
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question_block(ex, sample_rows)},
    ]


def shot_block(shot: Example) -> str:
    """One solved example: question (+ external knowledge) and its SQL, no schema."""
    parts = [f"Question: {shot.question}"]
    if shot.evidence:
        parts.append(f"External knowledge: {shot.evidence}")
    parts.append(f"SQL: {' '.join(shot.gold_sql.split())}")
    return "\n".join(parts)


def few_shot_messages(ex: Example, shots: list[Example], sample_rows: int = 0) -> list[dict]:
    """Zero-shot prompt with solved examples from other databases in front of the task.

    Same system message and task block as zero-shot, so the two differ only by the
    examples. With no shots this is exactly zero_shot_messages.
    """
    if not shots:
        return zero_shot_messages(ex, sample_rows)
    examples = "\n\n".join(shot_block(s) for s in shots)
    content = (
        "Examples of questions and their SQL queries, on other databases:\n\n"
        f"{examples}\n\n"
        "Now write the query for this database and question.\n\n"
        f"{question_block(ex, sample_rows)}"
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
