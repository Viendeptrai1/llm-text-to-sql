"""Audit source descriptions of SQL columns after SFT prompts have been created."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from sqlglot import ErrorLevel, exp, parse
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import Scope, traverse_scope

from vitext2sql.analysis.database import read_database_schema
from vitext2sql.data import db_path

from .record_audit import _DESCRIPTION
from .verified_column_notes import _csv_rows
from .vibird_prep import SFT_DIR, read_after_report

SNAPSHOT = Path("notebooks/EDA/02_xu_ly/column_review_snapshot.json")
REVIEW_FILE = "column_review_46.jsonl"
SUMMARY_FILE = "column_review_46_summary.json"


def _sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def physical_columns(sql, schema):
    """Resolve qualified physical columns; raise instead of guessing ambiguous references."""
    statements = [x for x in parse(sql, read="sqlite", error_level=ErrorLevel.RAISE) if x]
    if (
        len(statements) != 1
        or not isinstance(statements[0], (exp.Select, exp.SetOperation, exp.Subquery, exp.Values))
        or statements[0].find(exp.Command)
    ):
        raise ValueError("Expected exactly one supported SQLite query")
    tree = qualify(statements[0], dialect="sqlite", schema=schema, validate_qualify_columns=True)
    references = set()
    for scope in traverse_scope(tree):
        for column in scope.columns:
            if isinstance(column.this, exp.Star):
                raise ValueError("Unexpanded qualified wildcard")
            parent = scope
            source = None
            while parent is not None and source is None:
                source = parent.sources.get(column.table)
                parent = parent.parent
            if isinstance(source, exp.Table):
                references.add((source.name.casefold(), column.name.casefold()))
            elif not isinstance(source, Scope):
                raise ValueError(f"Unresolved column: {column.sql(dialect='sqlite')}")
    for star in tree.find_all(exp.Star):
        if not isinstance(star.parent, exp.Count):
            raise ValueError("Unexpanded wildcard")
    return references


def _selected_columns(descriptions):
    selected = set()
    for line in descriptions:
        match = _DESCRIPTION.match(line)
        if match is None:
            raise ValueError(f"Cannot identify a selected description: {line!r}")
        selected.add(tuple(match.group(i).replace('""', '"').casefold() for i in (1, 2)))
    return selected


def build_column_review(root, data_dir):
    """Audit the pinned 46-record snapshot. SQL is never used to select prompt contents."""
    root, data_dir = Path(root), Path(data_dir)
    report = read_after_report(root, data_dir)
    if report is None:
        raise FileNotFoundError("Build the English SFT dataset first.")
    snapshot_path = root / SNAPSHOT
    snapshot = json.loads(snapshot_path.read_bytes())
    if snapshot["source_sha256"] != report["source_sha256"]:
        raise ValueError("Column review snapshot uses a different ViBIRD source.")
    if len(snapshot["ids"]) != len(set(snapshot["ids"])):
        raise ValueError("Duplicate IDs in the column review snapshot.")
    out = data_dir / SFT_DIR
    source_files = defaultdict(set)
    with (out / "column_descriptions.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["split"] == "train":
                source_files[(row["db_id"], row["table"].casefold())].add(row["csv"])
    wanted = set(snapshot["ids"])
    decisions = {}
    for group in ("clean", "review", "rejected"):
        with (out / f"{group}.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                item = json.loads(line)
                if item["sample"]["id"] in wanted:
                    if item["sample"]["id"] in decisions:
                        raise ValueError("A reviewed record appears in more than one group.")
                    decisions[item["sample"]["id"]] = item
    if set(decisions) != wanted:
        raise ValueError("Some snapshot records are missing from the dataset decisions.")
    schema_cache, csv_cache, results = {}, {}, []
    for qid in snapshot["ids"]:
        item = decisions[qid]
        sample = item["sample"]
        db = sample["db_id"]
        if db not in schema_cache:
            raw_schema = read_database_schema(db_path("vibird", "train", db, data_dir))
            if raw_schema["schema_status"] != "Đã đọc":
                raise ValueError(f"Cannot read SQLite schema for {db}")
            schema_cache[db] = {
                table: {column: "TEXT" for column, _ in columns}
                for table, columns in raw_schema["columns"].items()
            }
        row = {
            "id": qid,
            "db_id": db,
            "question": sample["question"],
            "dataset_status": item["status"],
            "columns": [],
            "error": None,
        }
        selected = _selected_columns(item.get("selected_descriptions", []))
        try:
            references = physical_columns(sample["SQL"], schema_cache[db])
            for table, column in sorted(references):
                paths = source_files[(db, table)]
                if len(paths) != 1:
                    raise ValueError(f"Cannot uniquely match CSV for {table}")
                csv_path = next(iter(paths))
                if csv_path not in csv_cache:
                    csv_cache[csv_path] = _csv_rows((data_dir / csv_path).read_bytes())
                matches = [
                    source
                    for source in csv_cache[csv_path]
                    if (source.get("original_column_name") or "").strip().casefold() == column
                ]
                if len(matches) != 1:
                    raise ValueError(f"Cannot uniquely match CSV row for {table}.{column}")
                source = matches[0]
                description = (source.get("column_description") or "").strip()
                value = (source.get("value_description") or "").strip()
                kind = (
                    "column_description"
                    if description
                    else "value_description_only"
                    if value
                    else "missing"
                )
                row["columns"].append(
                    {
                        "table": table,
                        "column": column,
                        "source": csv_path,
                        "column_description": description,
                        "value_description": value,
                        "source_status": kind,
                        "selected": (table, column) in selected,
                    }
                )
        except (SqlglotError, ValueError, RecursionError, KeyError, OSError) as error:
            row["columns"] = []
            row["error"] = f"{type(error).__name__}: {error}"
        results.append(row)
    path = out / REVIEW_FILE
    temp = path.with_suffix(".jsonl.tmp")
    with temp.open("w", encoding="utf-8", newline="\n") as stream:
        for row in results:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    temp.replace(path)
    counts = Counter()
    for row in results:
        if row["error"]:
            counts["unresolved"] += 1
        elif row["dataset_status"] != "clean":
            counts["not_in_sft"] += 1
        elif not row["columns"]:
            counts["no_physical_columns"] += 1
        elif all(col["selected"] for col in row["columns"] if col["source_status"] != "missing"):
            counts["all_available_selected"] += 1
        else:
            counts["some_available_not_selected"] += 1
    source_counts = Counter(col["source_status"] for row in results for col in row["columns"])
    checked_columns = [
        col
        for row in results
        if not row["error"] and row["dataset_status"] == "clean"
        for col in row["columns"]
        if col["source_status"] != "missing"
    ]
    records_with_selected = sum(
        not row["error"]
        and row["dataset_status"] == "clean"
        and any(col["selected"] for col in row["columns"])
        for row in results
    )
    summary = {
        "snapshot_sha256": _sha256(snapshot_path),
        "prior_clean_sha256": snapshot["prior_clean_sha256"],
        "dataset_output_sha256": report["output_sha256"],
        "review_sha256": _sha256(path),
        "samples": len(results),
        "source_columns": dict(source_counts),
        "result": dict(counts),
        "available_columns_in_sft": len(checked_columns),
        "selected_columns_in_sft": sum(col["selected"] for col in checked_columns),
        "records_with_selected_referenced_column": records_with_selected,
    }
    summary_path = out / SUMMARY_FILE
    temp = summary_path.with_suffix(".json.tmp")
    temp.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(summary_path)
    return summary


def read_column_review(root, data_dir):
    root, data_dir = Path(root), Path(data_dir)
    report = read_after_report(root, data_dir)
    if report is None:
        raise FileNotFoundError("Build the English SFT dataset first.")
    out = data_dir / SFT_DIR
    summary = json.loads((out / SUMMARY_FILE).read_bytes())
    if (
        summary["snapshot_sha256"] != _sha256(root / SNAPSHOT)
        or summary["dataset_output_sha256"] != report["output_sha256"]
        or summary["review_sha256"] != _sha256(out / REVIEW_FILE)
    ):
        raise ValueError("Column review is stale; rerun notebook 02.")
    return summary


def read_before_column_review(root, data_dir):
    """Read the pinned before-state audit, even after the SFT dataset is rebuilt."""
    root, data_dir = Path(root), Path(data_dir)
    out = data_dir / SFT_DIR
    snapshot_path = root / SNAPSHOT
    snapshot = json.loads(snapshot_path.read_bytes())
    summary = json.loads((out / "column_review_46_before_summary.json").read_bytes())
    if (
        summary["snapshot_sha256"] != _sha256(snapshot_path)
        or summary["prior_clean_sha256"] != snapshot["prior_clean_sha256"]
        or summary["review_sha256"] != _sha256(out / "column_review_46_before.jsonl")
    ):
        raise ValueError("The before-state column review does not match its snapshot.")
    return summary
