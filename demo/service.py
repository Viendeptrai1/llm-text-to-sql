"""Text-to-SQL and database metadata for the local demo."""

from __future__ import annotations

import math
import os
import re
import time
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

from openai import OpenAI

from vitext2sql.column_descriptions import ColumnDescriptionIndex, load_column_descriptions
from vitext2sql.data import DATA_DIR, Example, db_path, load_examples
from vitext2sql.executor import ExecResult, execute
from vitext2sql.feedback import FeedbackConfig, diagnose
from vitext2sql.llm import Reply
from vitext2sql.methods import exec_feedback, zero_shot
from vitext2sql.prompts import SYSTEM

MODEL_REPO = "Qwen/Qwen2.5-Coder-3B-Instruct"
MODEL_REVISION = "488639f1ff808d1d3d0ba301aef8c11461451ec5"
MAX_QUESTION = 1_500
MAX_EVIDENCE = 1_500
MAX_ROWS = 100
MAX_TOKENS = 512
SQL_TIMEOUT = 5.0
FEEDBACK = FeedbackConfig()
# Same column descriptions as the experiments' input D (the SFT package metadata).
DESCRIPTIONS_PATH = Path(
    os.environ.get("VISQL_DESCRIPTIONS")
    or DATA_DIR / "processed" / "vibird_sft_vi" / "metadata.jsonl"
)

# The columns of the report's final table: each mode adds one component of execution
# feedback (PHTT), plus the self-review control. Values are FeedbackConfig overrides.
MODES = {
    "zero_shot": ("Zero-shot", "Sinh SQL một lần, không chạy thử để sửa.", None),
    "error_only": (
        "+ Báo lỗi/rỗng",
        "Gửi lại lỗi SQLite hoặc báo kết quả rỗng/NULL, không kèm gợi ý.",
        {"fb_value_hints": False, "fb_schema_hints": False},
    ),
    "value": (
        "+ Gợi ý giá trị",
        "Thêm các giá trị thật trong cột khi kết quả rỗng hoặc toàn NULL.",
        {"fb_schema_hints": False},
    ),
    "schema": (
        "+ Gợi ý lược đồ",
        "Thêm gợi ý lược đồ khi SQLite báo sai tên bảng hoặc cột.",
        {},
    ),
    "suspect": (
        "+ Kết quả đáng ngờ",
        "Gửi phản hồi cả khi kết quả chạy được nhưng đáng ngờ: chỉ là một số 0, hoặc lọc "
        "theo chuỗi tiếng Việt không có trong cột.",
        {"fb_suspect": "zero_result,vi_literal"},
    ),
    "full": (
        "PHTT (bản cuối)",
        "Thêm chẩn đoán nguyên nhân: phép nối hoặc điều kiện làm rỗng, hàm không có trong "
        "SQLite, chia cho 0…",
        {"fb_diagnostics": True, "fb_suspect": "zero_result,vi_literal"},
    ),
    "self_review": (
        "Tự xem lại (đối chứng)",
        "Gọi lại mô hình với mọi câu nhưng không cho biết kết quả chạy SQL.",
        {"fb_trigger": "always", "fb_content": "none"},
    ),
}
DEFAULT_MODE = "full"
TRIGGER_REASONS = {
    "error": "SQLite báo lỗi",
    "timeout": "truy vấn chạy quá thời gian",
    "empty": "kết quả trả về 0 dòng",
    "null": "kết quả chỉ có NULL",
    "ok": "chế độ tự xem lại gọi lại mọi câu",
}

SUSPECT_REASONS = {
    "zero_result": "kết quả chỉ là một số 0 (đáng ngờ)",
    "vi_literal": "lọc bằng chuỗi tiếng Việt mà cột không lưu (đáng ngờ)",
    "int_division": "phép chia số nguyên làm tròn kết quả (đáng ngờ)",
}

# Blind spots of execution feedback (report section 4.6.3).
VI_LETTERS = re.compile(
    r"[ăâđêôơưàảãạằẳẵặầẩẫậèẻẽẹềểễệìỉĩịòỏõọồổỗộờởỡợùủũụừửữựỳỷỹỵấắếốớứ]", re.IGNORECASE
)
LITERAL = re.compile(r"'((?:[^']|'')*)'")
OUTPUT_POSITION = re.compile(r"(?:\bTHEN|\bELSE|\bAS|SELECT|,)\s*$", re.IGNORECASE)
WARNINGS = {
    "count_zero": (
        "Truy vấn đếm trả về 0. Phản hồi thực thi coi đây là kết quả hợp lệ nên không sửa; "
        "nếu câu hỏi kỳ vọng có dữ liệu, điều kiện lọc có thể không khớp giá trị được lưu."
    ),
    "vi_filter": (
        "Câu SQL lọc theo chuỗi tiếng Việt '{literal}'. Giá trị trong cơ sở dữ liệu thường "
        "là tiếng Anh; hãy kiểm tra lại điều kiện lọc."
    ),
    "vi_output": (
        "Câu SQL trả về nhãn tiếng Việt '{literal}'. Nội dung có thể đúng, nhưng nếu so với "
        "đáp án chuẩn (thường là tiếng Anh), EX sẽ chấm sai."
    ),
}


@cache
def descriptions() -> ColumnDescriptionIndex | None:
    if not DESCRIPTIONS_PATH.is_file():
        return None
    return load_column_descriptions(DESCRIPTIONS_PATH)


def run_config(mode: str, use_descriptions: bool) -> SimpleNamespace:
    overrides = MODES[mode][2] or {}
    cfg = SimpleNamespace(
        sample_rows=0,
        timeout=SQL_TIMEOUT,
        descriptions=descriptions() if use_descriptions else None,
        **overrides,
    )
    FeedbackConfig.from_cfg(cfg)  # validates the combination
    return cfg


@dataclass(frozen=True)
class Database:
    id: str
    label: str
    description: str
    samples: tuple[tuple[str, str], ...]  # (question, evidence)
    split: str = "train"

    @property
    def path(self) -> Path:
        return db_path("vibird", self.split, self.id)

    def describe(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "description": self.description,
            "group": SPLIT_LABELS[self.split],
            "samples": [{"question": q, "evidence": e} for q, e in self.samples],
        }


SPLIT_LABELS = {"train": "Tập nguồn ViBIRD-train", "dev": "Tập kiểm tra (ViBIRD dev)"}
SAMPLES_PER_DATABASE = 4
CJK = re.compile(r"[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]")  # leftover translation errors
# Hand-written labels and questions for the databases shown first.
CURATED = {
    "trains": (
        "Đoàn tàu",
        "Đoàn tàu, hướng chạy và các toa tàu.",
        (
            ("Có bao nhiêu đoàn tàu?", ""),
            ("Có bao nhiêu đoàn tàu chạy theo hướng đông?", ""),
            ("Có bao nhiêu toa trên đoàn tàu số 1?", ""),
        ),
    ),
    "retail_world": (
        "Cửa hàng bán lẻ",
        "Sản phẩm, nhà cung cấp, khách hàng và đơn hàng.",
        (
            ("Có bao nhiêu sản phẩm?", ""),
            ("Liệt kê tên các sản phẩm có nhà cung cấp ở Nhật Bản.", ""),
        ),
    ),
}


def dataset_samples(examples: list[Example]) -> tuple[tuple[str, str], ...]:
    """A few ViBIRD questions of increasing length, spread over the database's questions."""
    clean = [
        example for example in examples
        if not CJK.search(example.question + example.evidence)
    ] or examples  # fmt: skip
    ranked = sorted(clean, key=lambda example: (len(example.question), example.id))
    picks = [ranked[len(ranked) * (2 * i + 1) // (2 * SAMPLES_PER_DATABASE + 2)]
             for i in range(SAMPLES_PER_DATABASE)]  # fmt: skip
    return tuple(dict.fromkeys((example.question, example.evidence) for example in picks))


def load_databases() -> dict[str, Database]:
    """The curated databases first, then every ViBIRD database found in the dataset."""
    found: dict[str, Database] = {}
    for split in SPLIT_LABELS:
        try:
            examples = load_examples("vibird", split, "vi")
        except FileNotFoundError:
            continue
        by_db: dict[str, list[Example]] = {}
        for example in examples:
            by_db.setdefault(example.db_id, []).append(example)
        for db_id, rows in by_db.items():
            if db_id in CURATED:
                label, description, samples = CURATED[db_id]
                samples = samples + dataset_samples(rows)[:2]
            else:
                label = db_id.replace("_", " ")
                description = f"{len(rows)} câu hỏi ViBIRD trên cơ sở dữ liệu này."
                samples = dataset_samples(rows)
            found[db_id] = Database(db_id, label, description, samples, split)
    for db_id, (label, description, samples) in CURATED.items():
        found.setdefault(db_id, Database(db_id, label, description, samples))
    rest = sorted(
        (db for db_id, db in found.items() if db_id not in CURATED),
        key=lambda db: (list(SPLIT_LABELS).index(db.split), db.label),
    )
    return {db.id: db for db in [found[db_id] for db_id in CURATED] + rest}


DATABASES = load_databases()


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


@dataclass(frozen=True)
class LocalModel:
    """A checkpoint the demo can serve itself with MLX from the Hugging Face cache."""

    id: str
    label: str
    repo: str
    revision: str
    template_args: dict | None = None  # passed to the chat template (mlx_lm.server)


LOCAL_MODELS = {
    model.id: model
    for model in (
        LocalModel("qwen2.5-coder-3b", "Qwen2.5-Coder-3B · BF16", MODEL_REPO, MODEL_REVISION),
        LocalModel(
            "qwen3.5-0.8b",
            "Qwen3.5-0.8B · BF16",
            "mlx-community/Qwen3.5-0.8B-bf16",
            "3067585164dbcc505eec73d554349de6a27571a4",
            {"enable_thinking": False},  # answer with SQL directly, no reasoning block
        ),
    )
}
DEFAULT_LOCAL_MODEL = "qwen2.5-coder-3b"


class Model:
    def __init__(self, url: str, name: str, label: str, api_key: str, source: str = "api"):
        self.client = OpenAI(base_url=url, api_key=api_key, timeout=90, max_retries=0)
        self.url = url
        self.name = name
        self.label = label
        self.source = source  # a LOCAL_MODELS key, or "api"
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


def blind_spots(sql: str, result: dict) -> list[dict]:
    """Warnings for answers that execute fine but that execution feedback cannot check."""
    warnings = []
    rows = result["rows"]
    numbers = [value for value in rows[0] if isinstance(value, (int, float))] if rows else []
    if (
        result["status"] == "ok"
        and re.search(r"\bCOUNT\s*\(", sql, re.IGNORECASE)
        and len(rows) == 1
        and numbers
        and all(value == 0 for value in numbers)
    ):
        warnings.append({"kind": "count_zero", "message": WARNINGS["count_zero"]})
    for match in LITERAL.finditer(sql):
        literal = match.group(1)
        if not VI_LETTERS.search(literal):
            continue
        kind = "vi_output" if OUTPUT_POSITION.search(sql[: match.start()]) else "vi_filter"
        warnings.append({"kind": kind, "message": WARNINGS[kind].format(literal=literal)})
    return warnings


def call_summary(call: dict, messages: list[dict]) -> dict:
    return {
        "messages": messages,
        "raw": call.get("raw", ""),
        "prompt_tokens": call.get("prompt_tokens"),
        "completion_tokens": call.get("completion_tokens"),
        "seconds": call.get("seconds"),
        "finish_reason": call.get("finish_reason"),
    }


def run_question(
    database: Database,
    question: str,
    evidence: str,
    mode: str,
    use_descriptions: bool,
    model: Model,
) -> dict:
    example = Example(
        id="demo",
        dataset="vibird",
        split="train",
        db_id=database.id,
        question=question,
        evidence=evidence,
        gold_sql="",
        db_path=database.path,
    )
    cfg = run_config(mode, use_descriptions)
    session = QuerySession(model)
    start = time.monotonic()
    if mode == "zero_shot":
        result = zero_shot(example, session, cfg)
        if result["sql"]:
            session.run_sql(database.path, result["sql"], SQL_TIMEOUT)
    else:
        result = exec_feedback(example, session, cfg, run_query=session.run_sql)
    initial = result.get("sql_initial", result["sql"])
    calls = [
        call_summary(call, messages)
        for call, messages in zip(result["calls"], session.requests, strict=True)
    ]
    attempts = []
    for index, step in enumerate(result.get("trace", [{"sql": initial}])):
        attempt = query_result(step["sql"], session.results.get(step["sql"]))
        triggered = bool(step.get("feedback"))
        attempts.append(
            attempt
            | {
                "feedback": step.get("feedback"),
                "value_hints": step.get("hints") or [],
                "schema_hints": step.get("schema_hints") or [],
                "evidence": step.get("evidence") or [],
                "diagnosis": step.get("diagnosis") or step.get("suspect"),
                "triggered": triggered,
                "reason": (
                    SUSPECT_REASONS.get(step.get("suspect"))
                    or TRIGGER_REASONS.get(attempt["status"])
                )
                if triggered
                else None,
                "call": calls[index] if index < len(calls) else None,
            }
        )
    final = query_result(result["sql"], session.results.get(result["sql"]))
    prompt_tokens = [call["prompt_tokens"] or 0 for call in calls]
    completion_tokens = [call["completion_tokens"] or 0 for call in calls]
    return {
        "question": question,
        "evidence": evidence,
        "database": database.id,
        "mode": mode,
        "mode_label": MODES[mode][0],
        "descriptions": cfg.descriptions is not None,
        "repair": mode != "zero_shot",
        "baseline": attempts[0],
        "final": final,
        "warnings": blind_spots(result["sql"], final),
        "attempts": attempts,
        "calls": calls,
        "cost": {
            "calls": len(calls),
            "prompt_tokens": sum(prompt_tokens),
            "completion_tokens": sum(completion_tokens),
            "first_prompt_tokens": prompt_tokens[0] if prompt_tokens else 0,
            "llm_seconds": round(sum(call["seconds"] or 0 for call in calls), 2),
        },
        "stop": result.get("stop"),
        "chosen_attempt": result.get("chosen_attempt", 0),
        "seconds": round(time.monotonic() - start, 2),
    }


def config(model: Model) -> dict:
    return {
        "model": model.label,
        "system": SYSTEM,
        "sample_rows": 0,
        "rounds": FEEDBACK.max_rounds,
        "max_question": MAX_QUESTION,
        "max_evidence": MAX_EVIDENCE,
        "max_tokens": MAX_TOKENS,
        "modes": [
            {"id": key, "label": label, "description": text}
            for key, (label, text, _) in MODES.items()
        ],
        "default_mode": DEFAULT_MODE,
        "descriptions_available": descriptions() is not None,
        "databases": [
            database.describe() for database in DATABASES.values() if database.path.is_file()
        ],
    }
