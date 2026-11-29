"""Attach only manually approved, source-checked facts to metadata."""

import hashlib
from pathlib import Path
from sqlite3 import Error as SQLiteError

from vitext2sql.data import db_path
from vitext2sql.executor import execute


def _quote(value, marker):
    return marker + value.replace(marker, marker * 2) + marker


def attach_verified_rules(data_dir, descriptions, rules):
    """Verify CSV provenance and stored codes before enabling any evidence rule."""
    data_dir = Path(data_dir).resolve()
    descriptions = [row.copy() for row in descriptions]
    results = []
    by_column = {(r["split"], r["db_id"], r["table"], r["column"]): r for r in descriptions}
    for rule in rules:
        key = tuple(rule[k] for k in ("split", "db_id", "table", "column"))
        source = (data_dir / rule["csv"]).resolve()
        record = by_column.get(key)
        reason = None
        if not source.is_relative_to(data_dir):
            reason = "CSV path is outside the data directory"
        elif record is None or record["csv"] != rule["csv"]:
            reason = "Column metadata does not match the approved source"
        else:
            try:
                raw = source.read_bytes()
                text = raw.decode("utf-8-sig")
                if hashlib.sha256(raw).hexdigest() != rule["csv_sha256"]:
                    reason = "CSV checksum changed"
                elif not all(fragment in text for fragment in rule["source_fragments"]):
                    reason = "Approved source text is missing"
                else:
                    col, table = (_quote(rule[k], '"') for k in ("column", "table"))
                    expected = rule["expected_values"]
                    values = ", ".join(_quote(value, "'") for value in expected)
                    qualified = f"{table}.{col}"
                    predicate = f"{qualified} IN ({values})" if expected else "0"
                    sql = f"SELECT DISTINCT {qualified} FROM {table} WHERE {predicate}"
                    path = db_path("vibird", rule["split"], rule["db_id"], data_dir)
                    result = execute(
                        path, sql, timeout=10, max_rows=len(expected), select_only=True
                    )
                    if (
                        not result.ok
                        or result.truncated
                        or {str(row[0]) for row in result.rows} != set(expected)
                    ):
                        reason = "Expected column or codes could not be verified in SQLite"
            except (OSError, UnicodeError, SQLiteError) as error:
                reason = str(error)
        if reason is None:
            record.setdefault("evidence_rules", []).append(
                {
                    "id": rule["id"],
                    "text": rule["text"],
                    "source": rule["csv"],
                    "triggers": rule["triggers"],
                }
            )
        results.append(
            {
                "rule_id": rule["id"],
                "status": "verified" if reason is None else "unavailable",
                "reason": reason,
            }
        )
    return descriptions, results
