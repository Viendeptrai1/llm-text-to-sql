"""Text-to-SQL and database metadata for the local demo."""

from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

from openai import OpenAI

from vitext2sql.data import Example, db_path
from vitext2sql.executor import ExecResult, execute
from vitext2sql.feedback import FeedbackConfig, diagnose
from vitext2sql.llm import Reply
from vitext2sql.methods import exec_feedback, zero_shot
from vitext2sql.prompts import SYSTEM

MODEL_REPO = "Qwen/Qwen2.5-Coder-3B-Instruct"
MODEL_REVISION = "488639f1ff808d1d3d0ba301aef8c11461451ec5"
MAX_QUESTION = 1_500
MAX_ROWS = 100
MAX_TOKENS = 512
SQL_TIMEOUT = 5.0
RUN_CONFIG = SimpleNamespace(sample_rows=0, timeout=SQL_TIMEOUT)
FEEDBACK = FeedbackConfig()


@dataclass(frozen=True)
class Database:
    id: str
    label: str
    description: str
    samples: tuple[str, ...]

    @property
    def path(self) -> Path:
        return db_path("vispider", "train", self.id)

    def describe(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "samples": self.samples,
        }


DATABASES = {
    database.id: database
    for database in (
        Database(
            "department_store",
            "Cửa hàng bách hóa",
            "Sản phẩm, khách hàng và đơn hàng.",
            (
                "Tìm số lượng các loại sản phẩm khác nhau.",
                "Cho tôi xem mã đơn hàng và mã khách hàng của các đơn đã hủy, theo ngày đặt.",
                "Giá trung bình của quần áo là bao nhiêu?",
            ),
        ),
        Database(
            "store_product",
            "Chuỗi cửa hàng",
            "Cửa hàng, sản phẩm và khu vực hoạt động.",
            (
                "Có bao nhiêu cửa hàng?",
                "Tên của tất cả các cửa hàng nằm trong District Khanewal là gì?",
            ),
        ),
    )
}


def metadata_rows(path: Path, sql: str) -> list[tuple]:
    result = execute(path, sql, timeout=SQL_TIMEOUT)
    if not result.ok:
        raise RuntimeError(result.error)
    return result.rows or []


@cache
def metadata(database: Database) -> dict:
    path = database.path
    names = metadata_rows(
        path,
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
        "ORDER BY rowid",
    )
    tables = []
    for (name,) in names:
        identifier = '"' + name.replace('"', '""') + '"'
        columns = metadata_rows(path, f"PRAGMA table_info({identifier})")
        foreign_keys = metadata_rows(path, f"PRAGMA foreign_key_list({identifier})")
        tables.append(
            {
                "name": name,
                "columns": [
                    {"name": col, "type": kind, "not_null": bool(required), "pk": pk}
                    for _, col, kind, required, _, pk in columns
                ],
                "foreign_keys": [
                    {"column": col, "table": target, "target_column": target_col}
                    for _, _, target, col, target_col, *_ in foreign_keys
                ],
            }
        )
    return database.describe() | {"tables": tables}


class Model:
    def __init__(self, url: str, name: str, label: str, api_key: str):
        self.client = OpenAI(base_url=url, api_key=api_key, timeout=90, max_retries=0)
        self.name = name
        self.label = label
        self.lock = Lock()


class QuerySession:
    def __init__(self, model: Model):
        self.model = model
        self.requests = []
        self.results = {}

    def complete(self, messages: list[dict]) -> Reply:
        self.requests.append([message.copy() for message in messages])
        start = time.monotonic()
        response = self.model.client.chat.completions.create(
            model=self.model.name, messages=messages, temperature=0, max_tokens=MAX_TOKENS
        )
        choice = response.choices[0]
        usage = response.usage
        return Reply(
            text=choice.message.content or "",
            prompt_tokens=usage.prompt_tokens if usage else None,
            completion_tokens=usage.completion_tokens if usage else None,
            finish_reason=choice.finish_reason,
            seconds=round(time.monotonic() - start, 2),
        )

    def run_sql(self, path: Path, sql: str, timeout: float) -> ExecResult:
        if re.match(r"^\s*(SELECT|WITH)\b", sql, re.IGNORECASE):
            result = execute(path, sql, timeout, max_rows=MAX_ROWS, select_only=True)
        else:
            result = ExecResult(ok=False, error="Return a SELECT or WITH … SELECT statement.")
        self.results[sql] = result
        return result


def display_cell(value):
    if isinstance(value, bytes):
        return f"[BLOB · {len(value)} byte]"
    if isinstance(value, str) and len(value) > 800:
        return value[:800] + "…"
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def query_result(sql: str, result: ExecResult | None) -> dict:
    result = result or ExecResult(ok=False, error="No SQL query found in the reply.")
    return {
        "sql": sql,
        "status": diagnose(result),
        "error": result.error,
        "columns": result.columns or [],
        "rows": [[display_cell(value) for value in row] for row in result.rows or []],
        "truncated": result.truncated,
        "seconds": round(result.elapsed, 3),
    }


def run_question(database: Database, question: str, repair: bool, model: Model) -> dict:
    example = Example(
        id="demo",
        dataset="vispider",
        split="train",
        db_id=database.id,
        question=question,
        evidence="",
        gold_sql="",
        db_path=database.path,
    )
    session = QuerySession(model)
    start = time.monotonic()
    if repair:
        result = exec_feedback(example, session, RUN_CONFIG, run_query=session.run_sql)
    else:
        result = zero_shot(example, session, RUN_CONFIG)
        if result["sql"]:
            session.run_sql(database.path, result["sql"], SQL_TIMEOUT)
    initial = result.get("sql_initial", result["sql"])
    attempts = [
        query_result(step["sql"], session.results.get(step["sql"]))
        | {"feedback": step.get("feedback")}
        for step in result.get("trace", [{"sql": initial}])
    ]
    calls = [
        call | {"messages": messages}
        for call, messages in zip(result["calls"], session.requests, strict=True)
    ]
    return {
        "question": question,
        "database": database.id,
        "repair": repair,
        "baseline": attempts[0],
        "final": query_result(result["sql"], session.results.get(result["sql"])),
        "attempts": attempts,
        "calls": calls,
        "stop": result.get("stop"),
        "chosen_attempt": result.get("chosen_attempt", 0),
        "seconds": round(time.monotonic() - start, 2),
    }


def config(model: Model) -> dict:
    return {
        "model": model.label,
        "system": SYSTEM,
        "sample_rows": RUN_CONFIG.sample_rows,
        "rounds": FEEDBACK.max_rounds,
        "max_question": MAX_QUESTION,
        "max_tokens": MAX_TOKENS,
        "databases": [
            database.describe() for database in DATABASES.values() if database.path.is_file()
        ],
    }
