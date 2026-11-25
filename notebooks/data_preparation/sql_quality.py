"""Read-only, bounded SQL audit for the data-preparation notebooks."""

import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from sqlite3 import Error as SQLiteError

from vitext2sql.data import db_path
from vitext2sql.executor import execute
from vitext2sql.feedback import diagnose

from .vibird_prep import MISSING_SCHEMA

AUDIT_TIMEOUT = 5.0
AUDIT_ROWS = 256
SYNTAX = re.compile(r"syntax error|incomplete input|unrecognized token|one statement", re.I)
STRUCTURE = re.compile(r"ambiguous column name|no such function|wrong number of arguments", re.I)
LABELS = {
    "ok": "Chạy được, có dữ liệu",
    "empty": "Chạy được, không có dòng",
    "null": "Chạy được, toàn NULL",
    "partial": "Chạy được, chưa đọc hết dòng",
    "schema": "Sai tên bảng/cột hoặc hàm",
    "syntax": "Sai cú pháp SQL",
    "error": "Lỗi khác",
    "timeout": "Quá thời gian",
    "unavailable": "Không mở được database",
}


def source_candidates(root, data_dir):
    train = json.loads((data_dir / "vibird/vibird_train.json").read_bytes())
    manifest = json.loads((root / "splits/vibird_train.json").read_bytes())
    held_out = set(manifest["tune_dbs"])
    return [row for row in train if row["db_id"] not in held_out]


def audit_candidate(data_dir, row):
    path = db_path("vibird", "train", row["db_id"], data_dir)
    try:
        result = execute(path, row["SQL"], timeout=AUDIT_TIMEOUT, max_rows=AUDIT_ROWS,
                         select_only=True)
    except (FileNotFoundError, SQLiteError) as error:
        return "unavailable", str(error)
    if result.timed_out or result.elapsed > AUDIT_TIMEOUT:
        return "timeout", result.error
    if not result.ok:
        error = result.error or ""
        if MISSING_SCHEMA.search(error) or STRUCTURE.search(error):
            return "schema", error
        if SYNTAX.search(error):
            return "syntax", error
        return "error", error
    if result.truncated:
        return "partial", None
    return diagnose(result), None


def audit_sql(data_dir, rows):
    def check(row):
        status, error = audit_candidate(data_dir, row)
        return {"id": row["id"], "db_id": row["db_id"], "status": status, "error": error}

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(check, rows))


def audit_counts(results):
    counts = Counter(row["status"] for row in results)
    return {status: counts[status] for status in LABELS}
