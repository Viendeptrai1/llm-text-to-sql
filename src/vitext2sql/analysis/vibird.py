"""ViBIRD description, evidence, difficulty and saved-gold summaries.

Description coverage measures only whether ``column_description`` is nonempty;
that is not a judgment of its accuracy. Saved gold results are not recomputed
and have no recorded run provenance.
"""

import csv
import io
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

_TABLE_COLUMNS = ("split", "db_id", "table", "csv", "status")
_COLUMN_COLUMNS = ("split", "db_id", "table", "column", "status", "origin")
_QUESTION_COLUMNS = ("split", "id", "db_id", "status")
_UNKNOWN = "không kiểm tra được"
_SPLITS = ("train", "dev")
EVIDENCE_LABELS = {
    "present": "Có evidence",
    "missing": "Thiếu evidence",
    "invalid": "Evidence không hợp lệ",
}
_GOLD_STATUSES = ("ok", "empty", "null", "error", "timeout", "chưa kiểm tra")


def _name(value):
    return value.strip().casefold()


def _read_description(path):
    """Read named CSV rows, retaining uncertainty at the individual column."""
    try:
        raw = path.read_bytes()
    except OSError:
        return None, []
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    names = []
    try:
        rows = csv.reader(io.StringIO(text, newline=""), strict=True)
        header = next(rows, None)
        if not header:
            return None, names
        normalized_header = [_name(field) for field in header]
        named_header = [field for field in normalized_header if field]
        if len(named_header) != len(set(named_header)):
            return None, names
        if not {"original_column_name", "column_description"} <= set(named_header):
            return None, names
        name_index = normalized_header.index("original_column_name")
        description_index = normalized_header.index("column_description")
        result = {}
        for row in rows:
            if not row:
                continue
            original = row[name_index].strip() if name_index < len(row) else ""
            names.append(original or None)
            key = _name(original)
            if not key:
                continue
            if key in result:
                result[key] = (original, None)
            else:
                description = (
                    row[description_index]
                    if description_index < len(row) and len(row) <= len(header)
                    else None
                )
                result[key] = (original, description)
        return result, names
    except csv.Error:
        return None, names


def _candidate_is_complete(result):
    descriptions, names = result
    return descriptions is not None and all(names) and len(names) == len(descriptions)


def description_coverage(db_stats):
    """Return table and column coverage without inventing missing schemas.

    A different filename is linked only by a unique exact column-set match.
    Extra CSV rows are retained separately from SQLite columns; absent SQLite
    columns and unusable files are unknown. A missing schema is represented by
    a single database-level row in each frame.
    """
    tables, columns = [], []
    for db in db_stats.itertuples(index=False):
        common = {"split": db.split, "db_id": db.db_id}
        if db.schema_status != "Đã đọc" or not isinstance(db.columns, dict):
            tables.append({**common, "table": None, "csv": None, "status": _UNKNOWN})
            columns.append({**common, "table": None, "column": None, "status": _UNKNOWN})
            continue
        table_names = list(db.table_names) if db.table_names is not None else list(db.columns)
        if any(table not in db.columns for table in table_names):
            tables.append({**common, "table": None, "csv": None, "status": _UNKNOWN})
            columns.append({**common, "table": None, "column": None, "status": _UNKNOWN})
            continue
        directory = Path(db.db_path).parent / "database_description" if db.db_path else None
        try:
            files = (
                None
                if directory is None
                else sorted(
                    (
                        path
                        for path in directory.iterdir()
                        if path.is_file() and path.suffix.casefold() == ".csv"
                    ),
                    key=lambda path: path.name.casefold(),
                )
            )
        except FileNotFoundError:
            files = []
        except OSError:
            files = None
        by_stem = defaultdict(list)
        if files is not None:
            for path in files:
                by_stem[_name(path.stem)].append(path)
        normalized_tables = {_name(table) for table in table_names}
        extra_files = [path for path in files or [] if _name(path.stem) not in normalized_tables]
        parsed = {path: _read_description(path) for path in files or []}
        unresolved = [table for table in table_names if not by_stem[_name(table)]]
        signatures = {
            table: frozenset(_name(column) for column, _ in db.columns[table])
            for table in unresolved
        }
        candidates = {
            table: [
                path
                for path in extra_files
                if _candidate_is_complete(parsed[path])
                and frozenset(parsed[path][0]) == signatures[table]
            ]
            for table in unresolved
        }
        candidate_tables = Counter(path for matches in candidates.values() for path in matches)
        unknown_extra = any(not _candidate_is_complete(parsed[path]) for path in extra_files)
        for table in table_names:
            table_columns = db.columns[table]
            direct = by_stem[_name(table)]
            chosen = None
            if files is None or len(direct) > 1:
                status = _UNKNOWN
            elif direct:
                chosen = direct[0]
                status = "trùng tên"
            else:
                matches = candidates[table]
                if (
                    unknown_extra
                    or len(matches) > 1
                    or (matches and candidate_tables[matches[0]] > 1)
                ):
                    status = _UNKNOWN
                elif matches:
                    chosen = matches[0]
                    status = "khác tên"
                else:
                    status = "không có CSV"
            tables.append(
                {**common, "table": table, "csv": chosen.name if chosen else None, "status": status}
            )
            descriptions, csv_names = parsed[chosen] if chosen is not None else (None, [])
            schema_names = {_name(column) for column, _ in table_columns}
            for column, _ in table_columns:
                record = descriptions.get(_name(column)) if descriptions is not None else None
                column_status = (
                    _UNKNOWN
                    if record is None or record[1] is None
                    else ("có mô tả" if record[1].strip() else "mô tả rỗng")
                )
                columns.append(
                    {
                        **common,
                        "table": table,
                        "column": column,
                        "status": column_status,
                        "origin": "SQLite",
                    }
                )
            # Preserve identifiable unmatched rows, including in invalid CSVs.
            for original in csv_names:
                if original is None or _name(original) not in schema_names:
                    columns.append(
                        {
                            **common,
                            "table": table,
                            "column": original,
                            "status": _UNKNOWN,
                            "origin": "CSV không khớp",
                        }
                    )
    return (
        pd.DataFrame(tables, columns=_TABLE_COLUMNS),
        pd.DataFrame(columns, columns=_COLUMN_COLUMNS),
    )


def _saved_results(path):
    try:
        with path.open(encoding="utf-8-sig") as source:
            records = []
            for line in source:
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict) or not isinstance(record.get("id"), str):
                    raise ValueError("Dòng kết quả không có id hợp lệ")
                records.append(record)
    except FileNotFoundError:
        return None, "chưa kiểm tra"
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        warnings.warn(f"Không đọc được kết quả đã lưu {path}: {error}", stacklevel=2)
        return None, "không đọc được kết quả"
    indexed = defaultdict(list)
    for record in records:
        indexed[record["id"]].append(record)
    return indexed, None


def gold_status(questions_by_split, gold_dir):
    """Join cached gold status by split, id and db_id, without executing SQL."""
    rows = []
    for split, questions in questions_by_split.items():
        saved, unavailable = (
            (None, "chưa kiểm tra")
            if gold_dir is None
            else _saved_results(Path(gold_dir) / f"vibird_{split}.jsonl")
        )
        input_ids = Counter(question.get("id") for question in questions)
        for question in questions:
            qid, db_id = question.get("id"), question.get("db_id")
            if not isinstance(qid, str) or not qid or not isinstance(db_id, str) or not db_id:
                status = "thiếu id/db_id"
            elif input_ids[qid] > 1:
                status = "id trùng trong câu hỏi"
            elif unavailable:
                status = unavailable
            else:
                records = saved.get(qid, [])
                if not records:
                    status = "chưa kiểm tra"
                elif len(records) > 1:
                    status = "id trùng trong kết quả"
                elif records[0].get("db_id") != db_id:
                    status = "db_id không khớp"
                elif records[0].get("status") not in _GOLD_STATUSES[:5]:
                    status = "trạng thái không hợp lệ"
                else:
                    status = records[0]["status"]
            rows.append({"split": split, "id": qid, "db_id": db_id, "status": status})
    return pd.DataFrame(rows, columns=_QUESTION_COLUMNS)
