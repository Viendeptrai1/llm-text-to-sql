"""Attach explicitly reviewed value-description notes without inventing column descriptions."""

import csv
import hashlib
import io
from pathlib import Path


def _csv_rows(raw):
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
    if not reader.fieldnames or len(reader.fieldnames) != len(set(reader.fieldnames)):
        raise ValueError("CSV header is missing or duplicated")
    if not {"original_column_name", "column_description", "value_description"} <= set(
        reader.fieldnames
    ):
        raise ValueError("CSV does not contain the required description fields")
    rows = list(reader)
    if any(None in row for row in rows):
        raise ValueError("CSV has rows with unexpected extra fields")
    return rows


def attach_verified_column_notes(data_dir, metadata, descriptions, notes):
    """Append source-tagged notes only for verified SQLite columns with blank descriptions."""
    data_dir = Path(data_dir).resolve()
    descriptions = list(descriptions)
    missing = {
        (row["db_id"], row["table"].casefold(), row["column"].casefold()): row
        for row in metadata["missing_columns"]
        if row["status"] == "mô tả rỗng"
    }
    checks = []
    seen = set()
    for note in notes:
        key = (note["db_id"], note["table"].casefold(), note["column"].casefold())
        if key in seen:
            raise ValueError(f"Duplicate verified column note: {key}")
        seen.add(key)
        label = ".".join((note["db_id"], note["table"], note["column"]))
        row = missing.get(key)
        source = (data_dir / note["csv"]).resolve()
        table_sources = {
            entry["csv"]
            for entry in descriptions
            if entry["split"] == "train"
            and entry["db_id"] == note["db_id"]
            and entry["table"].casefold() == key[1]
        }
        if row is None or not source.is_relative_to(data_dir) or table_sources != {note["csv"]}:
            raise ValueError(f"Unverified SQLite column or CSV source: {label}")
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != note["csv_sha256"]:
            raise ValueError(f"CSV changed; reverify the column note: {label}")
        candidates = [
            entry
            for entry in _csv_rows(raw)
            if (entry.get("original_column_name") or "").strip().casefold() == key[2]
        ]
        if len(candidates) != 1:
            raise ValueError(f"CSV does not have a unique matching column: {label}")
        entry = candidates[0]
        value = (entry.get("value_description") or "").strip()
        if (
            (entry.get("column_description") or "").strip()
            or not value
            or note["source_fragment"] not in value
        ):
            raise ValueError(f"CSV column or value note changed: {label}")
        descriptions.append(
            {
                "split": "train",
                "db_id": row["db_id"],
                "table": row["table"],
                "column": row["column"],
                "column_description": "",
                "source_note": value,
                "csv": note["csv"],
                "match": "verified_value_description",
            }
        )
        checks.append({"column": label, "status": "verified", "csv": note["csv"]})
    return descriptions, checks
