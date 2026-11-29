"""Inspect prepared SFT records and their description coverage without changing prompts."""

import json
import re
from collections import defaultdict
from itertools import zip_longest
from pathlib import Path

import pandas as pd
from sqlglot.errors import SqlglotError

from vitext2sql.analysis.queries import physical_tables
from vitext2sql.column_descriptions import HEADING
from vitext2sql.data import evidence_status, normalize_english_evidence

_DESCRIPTION = re.compile(r'^- "((?:[^"]|"")+)"\."((?:[^"]|"")+)": ')


def _remove_suffix(text, suffix, qid, section):
    if not text.endswith(suffix):
        raise ValueError(f"{qid}: prompt does not match the logged {section}.")
    return text[: -len(suffix)]


def _prompt_schema(sample, descriptions, content):
    qid = sample["id"]
    question = (sample.get("question") or "").strip()
    evidence = normalize_english_evidence(sample.get("evidence"))
    content = _remove_suffix(content, f"\n\nQuestion: {question}", qid, "question")
    content = _remove_suffix(
        content, f"\n\nExternal knowledge: {evidence or 'Not provided.'}", qid, "evidence"
    )
    if descriptions:
        block = "\n\n" + "\n".join([HEADING, *descriptions])
        content = _remove_suffix(content, block, qid, "descriptions")
    prefix = "Database schema:\n"
    if not content.startswith(prefix):
        raise ValueError(f"{qid}: prompt is missing the schema heading.")
    return content[len(prefix) :]


def _selected_tables(descriptions):
    tables = set()
    for line in descriptions:
        match = _DESCRIPTION.match(line)
        if match is None:
            raise ValueError(f"Cannot identify the source table of a description: {line!r}")
        tables.add(match.group(1).replace('""', '"').casefold())
    return tables


def _coverage_index(out, coverage):
    tables = defaultdict(dict)
    with (out / "column_descriptions.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["split"] == "train" and (row.get("column_description") or "").strip():
                key = (row["db_id"], row["table"].casefold())
                tables[key][row["column"].casefold()] = {
                    "table": row["table"],
                    "column": row["column"],
                    "status": "có mô tả",
                }
    for row in coverage["missing_columns"]:
        key = (row["db_id"], row["table"].casefold())
        tables[key][row["column"].casefold()] = {
            "table": row["table"],
            "column": row["column"],
            "status": row["status"],
        }
    return tables


def _table_coverage(sql, db_id, selected, tables):
    try:
        references = physical_tables(sql)
    except (SqlglotError, ValueError, RecursionError) as error:
        return None, None, None, f"{type(error).__name__}: {error}"
    resolved = set()
    for parts in references:
        if len(parts) == 1:
            table = parts[0]
        elif len(parts) == 2 and parts[0] == "main":
            table = parts[1]
        else:
            return None, None, None, f"Không xác minh được bảng: {'.'.join(parts)}"
        if (db_id, table) not in tables:
            return None, None, None, f"Không xác minh được bảng: {table}"
        resolved.add(table)
    missing = []
    unknown = []
    for table in sorted(resolved):
        for column in tables[(db_id, table)].values():
            if column["status"] == "mô tả rỗng":
                missing.append(column)
            elif column["status"] != "có mô tả":
                unknown.append(column)
    without_selected = sorted(resolved - selected)
    return (
        sorted(resolved),
        missing,
        without_selected,
        ("Chưa xác minh được một số mô tả CSV" if unknown else None),
    )


def inspect_sft_records(data_dir, report):
    """Return one audit row per SFT record; SQL is used only for post-hoc statistics."""
    out = Path(data_dir) / "processed/vibird_sft_en"
    tables = _coverage_index(out, report["coverage"]["sft"])
    rows = []
    ids = set()
    with (
        (out / "clean.jsonl").open(encoding="utf-8") as clean,
        (out / "sft.jsonl").open(encoding="utf-8") as sft,
    ):
        for clean_line, sft_line in zip_longest(clean, sft):
            if clean_line is None or sft_line is None:
                raise ValueError("clean.jsonl and sft.jsonl have different lengths.")
            item = json.loads(clean_line)
            sample = item["sample"]
            qid = sample["id"]
            if qid in ids:
                raise ValueError(f"Duplicate record ID: {qid}")
            ids.add(qid)
            messages = json.loads(sft_line)["messages"]
            if [message["role"] for message in messages] != ["system", "user", "assistant"]:
                raise ValueError(f"{qid}: unexpected message roles.")
            descriptions = item["selected_descriptions"]
            schema = _prompt_schema(sample, descriptions, messages[1]["content"])
            sql = (sample.get("SQL") or "").strip()
            if messages[2]["content"] != f"```sql\n{sql}\n```":
                raise ValueError(f"{qid}: SQL answer differs from the logged sample.")
            references, missing, without_selected, error = _table_coverage(
                sql, sample["db_id"], _selected_tables(descriptions), tables
            )
            rows.append(
                {
                    "id": qid,
                    "db_id": sample["db_id"],
                    "question": (sample.get("question") or "").strip(),
                    "schema_present": bool(schema.strip()),
                    "question_present": bool((sample.get("question") or "").strip()),
                    "sql_present": bool(sql),
                    "system_present": bool(messages[0]["content"].strip()),
                    "evidence_status": evidence_status(sample.get("evidence")),
                    "description_count": len(descriptions),
                    "referenced_tables": references,
                    "missing_csv_columns": missing,
                    "tables_without_selected": without_selected,
                    "table_analysis_error": error,
                }
            )
    if len(rows) != report["fit_counts"]["clean"]:
        raise ValueError("The number of records does not match report.json.")
    return pd.DataFrame(rows)


def find_record(data_dir, record_id):
    """Return one complete SFT record, preserving its full schema and SQL."""
    out = Path(data_dir) / "processed/vibird_sft_en"
    with (
        (out / "clean.jsonl").open(encoding="utf-8") as clean,
        (out / "sft.jsonl").open(encoding="utf-8") as sft,
    ):
        for clean_line, sft_line in zip_longest(clean, sft):
            if clean_line is None or sft_line is None:
                raise ValueError("clean.jsonl and sft.jsonl have different lengths.")
            item = json.loads(clean_line)
            if item["sample"]["id"] == record_id:
                return item, json.loads(sft_line)
    raise KeyError(f"No SFT record with ID {record_id!r}.")
